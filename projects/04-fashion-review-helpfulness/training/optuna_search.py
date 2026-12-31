"""
Optuna search over learning rate and dropout only (batch size fixed at 8 per requirement).

NOT executed in this session -- writing this module and, at most, a tiny smoke test of the
training loop is the ceiling of what this task authorizes. Running `run_study` for real is
the requester's job.

Design choice: the search defaults to stage="frozen" (Stage A/B of the design doc: frozen
DeBERTa-v3-small / DINOv2-small encoders, only the projection/GMU/classifier head trains).
This is the stage the design doc says to run first on the Mac (SS7-SS8), and it is also the
stage where searching a wide learning-rate range is cheap and safe (no risk of damaging
pretrained encoder weights). A stage="finetune" pass (Stage C, partial/full unfreeze) is
supported by the same `build_objective` for later use, once the frozen-stage results and the
Mac vs. Colab/CUDA decision (design doc SS7-SS8) have actually been measured -- do not run
Stage C search before that measurement exists.
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Literal

import optuna
import torch
from torch.utils.data import DataLoader

from . import models
from .config import (
    BATCH_SIZE,
    DROPOUT_HIGH,
    DROPOUT_LOW,
    FUSION_DIM,
    IMAGE_MODEL_ID,
    IMAGE_MODEL_REVISION,
    MAX_TEXT_LENGTH,
    RANDOM_SEED,
    STAGE1_EARLY_STOP_PATIENCE,
    STAGE1_LR_HIGH,
    STAGE1_LR_LOW,
    STAGE1_MAX_EPOCHS,
    STAGE2_EARLY_STOP_PATIENCE,
    STAGE2_LR_HIGH,
    STAGE2_LR_LOW,
    STAGE2_MAX_EPOCHS,
    TEXT_MODEL_ID,
    TEXT_MODEL_REVISION,
)
from .engine import resolve_device, seed_everything, train_with_early_stopping


def build_objective(
    model_kind: Literal["text_only", "image_only", "multimodal_gmu", "multimodal_concat"],
    stage: Literal["frozen", "finetune"],
    train_loader: DataLoader,
    val_loader: DataLoader,
    device: str = "auto",
    seed: int = RANDOM_SEED,
    max_epochs: int | None = None,
    patience: int | None = None,
    min_delta: float | None = None,
):
    """`train_loader`/`val_loader` must already be built from the `train` and
    `tuning_validation` splits respectively (never `model_selection` or `final_test` --
    those are reserved for model selection and the final held-out claim per the design doc's
    split principle). Returns an Optuna objective function maximizing tuning-validation
    PR-AUC.

    `max_epochs`/`patience`/`min_delta` default to `None`, meaning "use the existing
    STAGE1_MAX_EPOCHS/STAGE1_EARLY_STOP_PATIENCE (or the Stage2 equivalents for
    stage='finetune') exactly as before" -- so existing call sites that don't pass these three
    keep their current behavior unchanged. Pass an explicit value to override the ceiling for,
    e.g., a cheap smoke-scale demo run; mutating `training.config.STAGE1_MAX_EPOCHS` etc. after
    import has NO effect here since these names were already bound at module-import time via
    `from .config import ...` -- these parameters are the reliable way to override them.

    Reproducibility: each call to the returned objective (i.e. each Optuna trial) reseeds
    Python/numpy/torch via `engine.seed_everything(seed)` immediately before constructing that
    trial's model, so the freshly-initialized head/fusion/classifier weights are reproducible
    for a given `seed` -- the pretrained encoder weights themselves come from a checkpoint and
    are unaffected. If `train_loader`/`val_loader` were built with a seeded
    `generator=engine.seeded_generator(seed)` (see engine.seeded_generator), their `shuffle=True`
    order is reset to the same seeded state at the start of every trial too, via
    `loader.generator.manual_seed(seed)` below -- this keeps every trial's data order and init
    identical run-to-run, isolating the effect of the searched lr/dropout from init/shuffle
    noise. This guarantees reproducibility only on the same machine/code/library versions, not
    bit-identical results across different hardware/backends (e.g. Mac MPS vs. a teammate's
    CUDA/CPU machine)."""
    device = resolve_device(device)
    if stage == "frozen":
        lr_low, lr_high = STAGE1_LR_LOW, STAGE1_LR_HIGH
        default_max_epochs, default_patience = STAGE1_MAX_EPOCHS, STAGE1_EARLY_STOP_PATIENCE
        freeze_encoders = True
    elif stage == "finetune":
        lr_low, lr_high = STAGE2_LR_LOW, STAGE2_LR_HIGH
        default_max_epochs, default_patience = STAGE2_MAX_EPOCHS, STAGE2_EARLY_STOP_PATIENCE
        freeze_encoders = False
    else:
        raise ValueError(f"Unknown stage: {stage!r}")
    # Explicit per-call overrides win when passed; otherwise fall back to the stage's default
    # from config.py, matching current/previous behavior exactly for callers that pass none.
    max_epochs = default_max_epochs if max_epochs is None else max_epochs
    patience = default_patience if patience is None else patience
    min_delta = 1e-4 if min_delta is None else min_delta

    def objective(trial: optuna.Trial) -> float:
        lr = trial.suggest_float("lr", lr_low, lr_high, log=True)
        dropout = trial.suggest_float("dropout", DROPOUT_LOW, DROPOUT_HIGH)

        # Seed before building this trial's model so head/fusion/classifier init is
        # reproducible (must happen before build_model constructs those layers). Also reset
        # any seeded DataLoader generator(s) so shuffling order is reproducible per trial
        # rather than continuing to advance across trials/re-runs.
        seed_everything(seed)
        for loader in (train_loader, val_loader):
            generator = getattr(loader, "generator", None)
            if generator is not None:
                generator.manual_seed(seed)

        model = models.build_model(
            model_kind=model_kind,
            fusion_dim=FUSION_DIM,
            dropout=dropout,
            freeze_encoders=freeze_encoders,
            text_model_id=TEXT_MODEL_ID,
            image_model_id=IMAGE_MODEL_ID,
            text_model_revision=TEXT_MODEL_REVISION,
            image_model_revision=IMAGE_MODEL_REVISION,
        ).to(device)
        optimizer = torch.optim.AdamW(
            (p for p in model.parameters() if p.requires_grad), lr=lr
        )

        def report(epoch, train_loss, eval_result):
            trial.report(eval_result.pr_auc, step=epoch)
            if trial.should_prune():
                raise optuna.TrialPruned()

        stopper = train_with_early_stopping(
            model, model_kind, train_loader, val_loader, optimizer, device,
            max_epochs=max_epochs, patience=patience, min_delta=min_delta,
            on_epoch_end=report,
        )
        return stopper.best_metric

    return objective


def run_study(
    model_kind: Literal["text_only", "image_only", "multimodal_gmu", "multimodal_concat"],
    stage: Literal["frozen", "finetune"],
    train_loader: DataLoader,
    val_loader: DataLoader,
    n_trials: int,
    device: str = "auto",
    study_name: str | None = None,
    seed: int = RANDOM_SEED,
    max_epochs: int | None = None,
    patience: int | None = None,
    min_delta: float | None = None,
) -> optuna.Study:
    """`max_epochs`/`patience`/`min_delta` are optional overrides forwarded to
    `build_objective` (see its docstring) -- `None` (the default) preserves existing behavior
    exactly; pass an explicit value for a cheap demo run with a smaller epoch ceiling."""
    objective = build_objective(
        model_kind, stage, train_loader, val_loader, device=device, seed=seed,
        max_epochs=max_epochs, patience=patience, min_delta=min_delta,
    )
    study = optuna.create_study(
        direction="maximize",
        study_name=study_name or f"{model_kind}_{stage}",
        pruner=optuna.pruners.MedianPruner(n_warmup_steps=2),
        sampler=optuna.samplers.TPESampler(seed=seed),
    )
    study.optimize(objective, n_trials=n_trials)
    return study
