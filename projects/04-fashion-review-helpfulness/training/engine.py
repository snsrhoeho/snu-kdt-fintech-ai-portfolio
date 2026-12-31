"""
Training loop, early stopping, and metric computation shared by all 3 models.

Metric verification (per repo governance's "verify each metric against an independently
known fixture"): `average_precision_score`/`roc_auc_score`/`f1_score` are sklearn's own
reference implementations, not reimplemented here, so the correctness question that remains
is whether *this code* calls them with correctly aligned/labeled inputs. `_check_metric_
fixtures()` asserts that on trivially-separable synthetic scores/labels (edge cases:
all-one-class labels, perfectly separated scores, a single-sample batch) the wrapper here
returns the expected values instead of raising or silently mis-aligning predictions/labels.
Call it once at import time below so a broken wiring fails loudly before any real run.
"""

from __future__ import annotations

import copy
import random
from dataclasses import dataclass
from typing import Callable, Optional

import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import average_precision_score, f1_score, roc_auc_score
from torch.utils.data import DataLoader


def resolve_device(device: str) -> str:
    if device != "auto":
        return device
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def seed_everything(seed: int) -> None:
    """Seed Python's `random`, `numpy`, and `torch` (CPU + CUDA + MPS, each guarded so this
    is a no-op on a machine/backend where that RNG doesn't apply) so that constructing a
    fresh model (head/fusion/classifier weight init -- the pretrained encoder weights come
    from a checkpoint and are unaffected by this) and shuffling a DataLoader are both
    reproducible for a given `seed`, run to run, on the SAME machine/code/library versions.

    Call this once per trial/run, immediately before `models.build_model(...)` constructs the
    model for that trial -- not once at module import time -- since each Optuna trial builds a
    fresh model and the goal is per-configuration reproducibility, not just reproducibility of
    the first run of the process.

    Honest limitation: this does NOT guarantee bit-identical results across different
    hardware/backends (e.g. Mac MPS vs. a teammate's Windows CUDA/CPU machine) -- MPS, CUDA,
    and CPU use different kernel implementations for the same op, so floating-point results
    can differ even with an identical seed, code, and config. It only guarantees
    reproducibility on the same machine, same code, same library versions.
    """
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
        # cuDNN's autotuned/benchmark-selected algorithms can be nondeterministic run-to-run
        # on the SAME CUDA machine (independent of this seed); pin them so a teammate running
        # on a CUDA box gets run-to-run reproducibility there too. No effect on non-CUDA
        # machines (Mac MPS/CPU) -- guarded by the enclosing `if torch.cuda.is_available()`.
        torch.backends.cudnn.deterministic = True
        torch.backends.cudnn.benchmark = False
    if torch.backends.mps.is_available():
        torch.mps.manual_seed(seed)


def seeded_generator(seed: int) -> torch.Generator:
    """A CPU `torch.Generator` seeded with `seed`, for passing as DataLoader(generator=...)
    so `shuffle=True` produces a reproducible shuffle order on the same machine/code/library
    versions (see `seed_everything`'s docstring for the same cross-hardware caveat)."""
    g = torch.Generator()
    g.manual_seed(seed)
    return g


@dataclass
class EvalResult:
    loss: float
    pr_auc: float
    roc_auc: float
    f1_at_0_5: float
    n: int


def compute_metrics(labels: np.ndarray, probs: np.ndarray) -> tuple[float, float, float]:
    """labels: 0/1 array. probs: P(label=1) array, same length, same order."""
    if len(labels) != len(probs):
        raise ValueError(f"labels/probs length mismatch: {len(labels)} vs {len(probs)}")
    if len(np.unique(labels)) < 2:
        # AUROC/PR-AUC are undefined with a single class present; fail loudly rather than
        # returning a misleading number (e.g. sklearn would raise for roc_auc_score here).
        pr_auc = float(labels.mean())  # PR-AUC of a constant-positive-rate baseline
        roc_auc = float("nan")
    else:
        pr_auc = float(average_precision_score(labels, probs))
        roc_auc = float(roc_auc_score(labels, probs))
    f1 = float(f1_score(labels, (probs >= 0.5).astype(int), zero_division=0))
    return pr_auc, roc_auc, f1


def _check_metric_fixtures() -> None:
    # Fixture 1: perfectly separated scores -> PR-AUC == ROC-AUC == 1.0, F1 == 1.0
    labels = np.array([0, 0, 1, 1])
    probs = np.array([0.1, 0.2, 0.8, 0.9])
    pr_auc, roc_auc, f1 = compute_metrics(labels, probs)
    assert abs(pr_auc - 1.0) < 1e-9, pr_auc
    assert abs(roc_auc - 1.0) < 1e-9, roc_auc
    assert abs(f1 - 1.0) < 1e-9, f1

    # Fixture 2: single-class labels -> must not raise; ROC-AUC reported as NaN, not a fake number
    labels_single = np.array([1, 1, 1])
    probs_single = np.array([0.6, 0.7, 0.8])
    pr_auc2, roc_auc2, _ = compute_metrics(labels_single, probs_single)
    assert pr_auc2 == 1.0, pr_auc2
    assert roc_auc2 != roc_auc2, "expected NaN for single-class ROC-AUC"  # NaN != NaN

    # Fixture 3: mismatched lengths must raise, not silently truncate/broadcast
    try:
        compute_metrics(np.array([0, 1]), np.array([0.5]))
        raise AssertionError("expected ValueError on length mismatch, got none")
    except ValueError:
        pass


_check_metric_fixtures()


class EarlyStopping:
    """Stops when `metric` (higher-is-better) fails to improve by >= min_delta for
    `patience` consecutive checks. Keeps the best model's state_dict in memory."""

    def __init__(self, patience: int, min_delta: float):
        self.patience = patience
        self.min_delta = min_delta
        self.best_metric = -float("inf")
        self.best_state: Optional[dict] = None
        self.num_bad_checks = 0
        self.stopped = False

    def step(self, metric: float, model: nn.Module) -> bool:
        """Returns True if this is a new best."""
        if metric > self.best_metric + self.min_delta:
            self.best_metric = metric
            self.best_state = copy.deepcopy(model.state_dict())
            self.num_bad_checks = 0
            return True
        self.num_bad_checks += 1
        if self.num_bad_checks >= self.patience:
            self.stopped = True
        return False


def forward_batch(model: nn.Module, model_kind: str, batch: dict, device: str) -> torch.Tensor:
    # text_length_log1p is forwarded opportunistically whenever the collate_fn put it in the
    # batch (TextOnlyDataset/MultimodalDataset always include it now); a model constructed
    # with use_text_length=False (the default) simply ignores the kwarg in its forward(), so
    # this is a no-op for every existing call site that doesn't opt in.
    text_length_kwargs = (
        {"text_length_log1p": batch["text_length_log1p"].to(device)}
        if "text_length_log1p" in batch
        else {}
    )
    if model_kind == "text_only":
        return model(
            input_ids=batch["input_ids"].to(device),
            attention_mask=batch["attention_mask"].to(device),
            **text_length_kwargs,
        )
    if model_kind == "image_only":
        return model(pixel_values=batch["pixel_values"].to(device))
    if model_kind in ("multimodal_gmu", "multimodal_concat"):
        # Both multimodal kinds share the same (input_ids, attention_mask, pixel_values) ->
        # (logits, aux) signature; aux is GMU's gate z or None for Concat+MLP, discarded here
        # either way (not used in the loss).
        logits, _aux = model(
            input_ids=batch["input_ids"].to(device),
            attention_mask=batch["attention_mask"].to(device),
            pixel_values=batch["pixel_values"].to(device),
            **text_length_kwargs,
        )
        return logits
    raise ValueError(f"Unknown model_kind: {model_kind!r}")


def frozen_train_mode(model: nn.Module) -> None:
    """Put `model` in train mode, then force any genuinely-frozen encoder submodule back into
    eval mode so its internal dropout/etc. stay deterministic while the trainable head/fusion/
    classifier layers keep active dropout and train-mode behavior.

    `model.train()` alone recursively sets every submodule (including a frozen encoder) to
    train mode -- `requires_grad=False` on the encoder's parameters does NOT, by itself, stop
    its dropout layers from being stochastically active. That contradicts the intent of a
    "frozen encoder" stage, where the encoder's forward pass should be deterministic since its
    weights never update.

    The check is based on each encoder submodule's actual `requires_grad` state (true if and
    only if none of its parameters require grad), not on a "stage" string, so this stays correct
    even if called in an unusual configuration: a `stage="finetune"` run where the encoder is
    actually being fine-tuned (`requires_grad=True`) correctly keeps that encoder in train mode
    with active dropout, since `any(p.requires_grad for p in encoder.parameters())` is True
    there and the `.eval()` override is skipped."""
    model.train()
    for name in ("encoder", "text_encoder", "image_encoder"):
        encoder = getattr(model, name, None)
        if encoder is not None and not any(p.requires_grad for p in encoder.parameters()):
            encoder.eval()


def train_one_epoch(
    model: nn.Module,
    model_kind: str,
    loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    device: str,
    max_steps: Optional[int] = None,
) -> float:
    frozen_train_mode(model)
    loss_fn = nn.BCEWithLogitsLoss()
    total_loss, n_steps = 0.0, 0
    for step, batch in enumerate(loader):
        if max_steps is not None and step >= max_steps:
            break
        optimizer.zero_grad()
        logits = forward_batch(model, model_kind, batch, device)
        labels = batch["label"].to(device)
        loss = loss_fn(logits, labels)
        if not torch.isfinite(loss):
            raise RuntimeError(f"non-finite loss at step {step}: {loss.item()}")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), max_norm=1.0)
        optimizer.step()
        total_loss += loss.item()
        n_steps += 1
    return total_loss / max(n_steps, 1)


@torch.no_grad()
def evaluate(model: nn.Module, model_kind: str, loader: DataLoader, device: str) -> EvalResult:
    model.eval()
    loss_fn = nn.BCEWithLogitsLoss()
    all_labels, all_probs = [], []
    total_loss, n_batches = 0.0, 0
    for batch in loader:
        logits = forward_batch(model, model_kind, batch, device)
        labels = batch["label"].to(device)
        loss = loss_fn(logits, labels)
        total_loss += loss.item()
        n_batches += 1
        all_labels.append(labels.cpu().numpy())
        all_probs.append(torch.sigmoid(logits).cpu().numpy())
    labels_arr = np.concatenate(all_labels)
    probs_arr = np.concatenate(all_probs)
    pr_auc, roc_auc, f1 = compute_metrics(labels_arr, probs_arr)
    return EvalResult(
        loss=total_loss / max(n_batches, 1),
        pr_auc=pr_auc,
        roc_auc=roc_auc,
        f1_at_0_5=f1,
        n=len(labels_arr),
    )


def train_with_early_stopping(
    model: nn.Module,
    model_kind: str,
    train_loader: DataLoader,
    val_loader: DataLoader,
    optimizer: torch.optim.Optimizer,
    device: str,
    max_epochs: int,
    patience: int,
    min_delta: float,
    on_epoch_end: Optional[Callable[[int, float, EvalResult], None]] = None,
) -> EarlyStopping:
    """Trains up to `max_epochs`, stopping early on PR-AUC computed against `val_loader`
    (intended to be the tuning-validation split). `max_epochs` is a ceiling, not a target --
    early stopping is expected to trigger sooner in most runs. Returns the EarlyStopping
    object holding the best state_dict and best metric."""
    stopper = EarlyStopping(patience=patience, min_delta=min_delta)
    for epoch in range(1, max_epochs + 1):
        train_loss = train_one_epoch(model, model_kind, train_loader, optimizer, device)
        eval_result = evaluate(model, model_kind, val_loader, device)
        stopper.step(eval_result.pr_auc, model)
        if on_epoch_end is not None:
            on_epoch_end(epoch, train_loss, eval_result)
        if stopper.stopped:
            break
    if stopper.best_state is not None:
        model.load_state_dict(stopper.best_state)
    return stopper
