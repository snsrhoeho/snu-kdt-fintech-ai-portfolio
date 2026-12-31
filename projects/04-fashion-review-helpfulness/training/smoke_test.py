"""
Tiny end-to-end smoke test: import -> preprocessing -> batch -> forward -> finite loss ->
backward/optimizer step -> checkpoint save/reload -> inference, for all 3 models, a few
steps only. This is the ceiling of what this task authorizes running (no full Optuna search,
no multi-epoch training) -- see repo governance's "long-running training" smoke-test check.

Uses only rows already present in the local shared image cache (no network downloads), a
handful of them (SMOKE_N below), and 2 optimizer steps per model on batch_size=8.

Run with:  /opt/anaconda3/bin/python3 -m training.smoke_test
(from the <project>/ directory, or adjust sys.path as done below)
"""

from __future__ import annotations

import platform
import sys
import time
from pathlib import Path

import torch
from torch.utils.data import DataLoader
from transformers import AutoImageProcessor, AutoTokenizer

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # allow `python smoke_test.py`

from training import models
from training.config import (
    BATCH_SIZE,
    FUSION_DIM,
    IMAGE_MODEL_ID,
    IMAGE_MODEL_REVISION,
    MAX_TEXT_LENGTH,
    RANDOM_SEED,
    TEXT_MODEL_ID,
    TEXT_MODEL_REVISION,
)
from training.datasets import (
    ImageOnlyDataset,
    MultimodalDataset,
    TextOnlyDataset,
    filter_to_cached_images,
    image_collate_fn,
    load_split,
    multimodal_collate_fn,
    text_collate_fn,
)
from training.engine import (
    evaluate,
    forward_batch,
    resolve_device,
    seed_everything,
    seeded_generator,
    train_one_epoch,
)

SMOKE_N_TEXT = 32   # rows for text-only (no image requirement)
SMOKE_N_IMAGE = 32  # rows requested before filtering to cached-image-only
SMOKE_STEPS = 2


def report_versions():
    import transformers

    print("=== environment ===")
    print("python:", sys.version.split()[0])
    print("platform:", platform.platform())
    print("torch:", torch.__version__)
    print("transformers:", transformers.__version__)
    print("mps available:", torch.backends.mps.is_available())


def smoke_text_only(device: str, seed: int = RANDOM_SEED):
    print("\n=== smoke: text_only (DeBERTa-v3-small) ===")
    df = load_split("train").head(SMOKE_N_TEXT)
    tokenizer = AutoTokenizer.from_pretrained(TEXT_MODEL_ID, revision=TEXT_MODEL_REVISION)
    ds = TextOnlyDataset(df, tokenizer, max_length=MAX_TEXT_LENGTH)
    loader = DataLoader(ds, batch_size=BATCH_SIZE, shuffle=True,
                         collate_fn=lambda b: text_collate_fn(b, tokenizer),
                         generator=seeded_generator(seed))
    # Seed immediately before build_model so the freshly-initialized MLP/classifier head
    # weights are reproducible for this `seed` (encoder weights come from a checkpoint and
    # are unaffected). See engine.seed_everything's docstring for the same-machine-only caveat.
    seed_everything(seed)
    model = models.build_model("text_only", FUSION_DIM, dropout=0.2, freeze_encoders=True,
                               text_model_id=TEXT_MODEL_ID, image_model_id=IMAGE_MODEL_ID,
                               text_model_revision=TEXT_MODEL_REVISION,
                               image_model_revision=IMAGE_MODEL_REVISION).to(device)
    optimizer = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad), lr=1e-3)

    t0 = time.time()
    loss = train_one_epoch(model, "text_only", loader, optimizer, device, max_steps=SMOKE_STEPS)
    if device == "mps":
        torch.mps.synchronize()
    print(f"train_one_epoch (max_steps={SMOKE_STEPS}) mean loss={loss:.4f} in {time.time()-t0:.2f}s")
    assert loss == loss and loss > 0, f"non-finite/invalid loss: {loss}"

    eval_result = evaluate(model, "text_only", loader, device)
    print("eval:", eval_result)
    return model, optimizer


def smoke_image_only(device: str, seed: int = RANDOM_SEED):
    print("\n=== smoke: image_only (DINOv2-small) ===")
    df = load_split("train").head(SMOKE_N_IMAGE)
    df = filter_to_cached_images(df)
    processor = AutoImageProcessor.from_pretrained(IMAGE_MODEL_ID, revision=IMAGE_MODEL_REVISION)
    ds = ImageOnlyDataset(df, processor)
    n_this_batch = min(BATCH_SIZE, len(ds))
    loader = DataLoader(ds, batch_size=n_this_batch, shuffle=True, collate_fn=image_collate_fn,
                         generator=seeded_generator(seed))
    seed_everything(seed)
    model = models.build_model("image_only", FUSION_DIM, dropout=0.2, freeze_encoders=True,
                               text_model_id=TEXT_MODEL_ID, image_model_id=IMAGE_MODEL_ID,
                               text_model_revision=TEXT_MODEL_REVISION,
                               image_model_revision=IMAGE_MODEL_REVISION).to(device)
    optimizer = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad), lr=1e-3)

    t0 = time.time()
    loss = train_one_epoch(model, "image_only", loader, optimizer, device, max_steps=SMOKE_STEPS)
    if device == "mps":
        torch.mps.synchronize()
    print(f"train_one_epoch (max_steps={SMOKE_STEPS}) mean loss={loss:.4f} in {time.time()-t0:.2f}s")
    assert loss == loss and loss > 0, f"non-finite/invalid loss: {loss}"

    eval_result = evaluate(model, "image_only", loader, device)
    print("eval:", eval_result)
    return model, optimizer


def smoke_multimodal(device: str, seed: int = RANDOM_SEED):
    print("\n=== smoke: multimodal_gmu (DeBERTa-v3-small + DINOv2-small + GMU) ===")
    df = load_split("train").head(SMOKE_N_IMAGE)
    df = filter_to_cached_images(df)
    tokenizer = AutoTokenizer.from_pretrained(TEXT_MODEL_ID, revision=TEXT_MODEL_REVISION)
    processor = AutoImageProcessor.from_pretrained(IMAGE_MODEL_ID, revision=IMAGE_MODEL_REVISION)
    ds = MultimodalDataset(df, tokenizer, processor, max_length=MAX_TEXT_LENGTH)
    n_this_batch = min(BATCH_SIZE, len(ds))
    loader = DataLoader(ds, batch_size=n_this_batch, shuffle=True,
                         collate_fn=lambda b: multimodal_collate_fn(b, tokenizer),
                         generator=seeded_generator(seed))
    seed_everything(seed)
    model = models.build_model("multimodal_gmu", FUSION_DIM, dropout=0.2, freeze_encoders=True,
                               text_model_id=TEXT_MODEL_ID, image_model_id=IMAGE_MODEL_ID,
                               text_model_revision=TEXT_MODEL_REVISION,
                               image_model_revision=IMAGE_MODEL_REVISION).to(device)
    optimizer = torch.optim.AdamW((p for p in model.parameters() if p.requires_grad), lr=1e-3)

    t0 = time.time()
    loss = train_one_epoch(model, "multimodal_gmu", loader, optimizer, device, max_steps=SMOKE_STEPS)
    if device == "mps":
        torch.mps.synchronize()
    print(f"train_one_epoch (max_steps={SMOKE_STEPS}) mean loss={loss:.4f} in {time.time()-t0:.2f}s")
    assert loss == loss and loss > 0, f"non-finite/invalid loss: {loss}"

    eval_result = evaluate(model, "multimodal_gmu", loader, device)
    print("eval:", eval_result)

    # checkpoint save/reload/inference check (governance: "long-running training" smoke test
    # includes checkpoint save/reload -> inference)
    ckpt_path = Path(__file__).resolve().parent / "_smoke_ckpt.pt"
    torch.save(model.state_dict(), ckpt_path)
    reloaded = models.build_model("multimodal_gmu", FUSION_DIM, dropout=0.2, freeze_encoders=True,
                                   text_model_id=TEXT_MODEL_ID, image_model_id=IMAGE_MODEL_ID,
                                   text_model_revision=TEXT_MODEL_REVISION,
                                   image_model_revision=IMAGE_MODEL_REVISION).to(device)
    reloaded.load_state_dict(torch.load(ckpt_path, map_location=device, weights_only=True))
    reloaded.eval()
    batch = next(iter(loader))
    with torch.no_grad():
        logits_before = forward_batch(model, "multimodal_gmu", batch, device)
        logits_after = forward_batch(reloaded, "multimodal_gmu", batch, device)
    max_diff = (logits_before - logits_after).abs().max().item()
    print(f"checkpoint save/reload max logit diff: {max_diff:.8f}")
    assert max_diff < 1e-5, f"reloaded model diverges from saved model: max_diff={max_diff}"
    ckpt_path.unlink()
    return model, optimizer


def main():
    report_versions()
    device = resolve_device("auto")
    print("resolved device:", device)

    smoke_text_only(device)
    smoke_image_only(device)
    smoke_multimodal(device)

    print("\nSMOKE TEST PASSED: all 3 models ran forward+backward+optimizer.step() with "
          "finite loss; multimodal_gmu checkpoint save/reload/inference verified.")


if __name__ == "__main__":
    main()
