"""
Shared configuration for the DeBERTa-v3-small / DINOv2-small / GMU training code.

Design source of truth: ../../multimodal_deberta_dinov2_gmu_recommendation_20260911.md
Data source of truth:   ../../EDA/fashion_full_v2_{train,tuning_validation,model_selection,final_test}.parquet

Observed data facts (verified 2026-09-12 by directly reading the parquet files with
/opt/anaconda3/bin/python3 + pandas 2.3.3; see the worker report for the exact commands):

    split              rows    unique parent_asin   positive rate (helpful_vote>=1)
    train              64004   16913                0.6065
    tuning_validation  21335   10868                0.5844
    model_selection    10667    7699                0.5690
    final_test         10667    7699                0.5746
    TOTAL             106673

    - Ratios are exactly 60.0% / 20.0% / 10.0% / 10.0% of 106,673 rows.
    - parent_asin sets are pairwise disjoint across all four splits (checked all 6 pairs,
      0 overlap in every pair) -- the group-disjoint split principle already holds in the
      files as provided; nothing to re-split here.
    - No missing values in any column in any split.
    - Columns: rating, title, text, images, asin, parent_asin, user_id, timestamp,
      helpful_vote, verified_purchase, split.
    - `images` is an array with exactly 1 element per row in every row checked (train split:
      64004/64004 rows have len(images) == 1). Each element is a dict with
      large_image_url / medium_image_url / small_image_url keys.
    - text length: mean 192 chars, median 147, max 3983 (train split).

Do not silently reconcile these numbers with older notes describing a 42,779-row /
5,809-product scheme -- that was a different, earlier scheme. These four parquet files are
the ones actually used here, and the numbers above are what was actually observed in them.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Literal

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------

TRAINING_DIR = Path(__file__).resolve().parent          # .../Clothes/<project>/training
PROJECT_DIR = TRAINING_DIR.parent                        # .../Clothes/<project>
CLOTHES_DIR = PROJECT_DIR.parent                         # .../Clothes
EDA_DIR = CLOTHES_DIR / "EDA"
IMAGE_CACHE_DIR = PROJECT_DIR / "experiments" / "image_cache_shared"

SPLIT_FILES = {
    "train": EDA_DIR / "fashion_full_v2_train.parquet",
    "tuning_validation": EDA_DIR / "fashion_full_v2_tuning_validation.parquet",
    "model_selection": EDA_DIR / "fashion_full_v2_model_selection.parquet",
    "final_test": EDA_DIR / "fashion_full_v2_final_test.parquet",
}

SplitName = Literal["train", "tuning_validation", "model_selection", "final_test"]

# ---------------------------------------------------------------------------
# Model identifiers (final decisions -- do not change here)
# ---------------------------------------------------------------------------

TEXT_MODEL_ID = "microsoft/deberta-v3-small"
IMAGE_MODEL_ID = "facebook/dinov2-small"

# Exact HF Hub `main`-branch commit SHAs for the two models above, resolved 2026-09-13 via
# `curl -s https://huggingface.co/api/models/<model_id>` (the API's `sha` field, equivalent to
# `huggingface_hub.HfApi().model_info(model_id).sha`). Pinning these means every team member's
# machine loads the exact same snapshot of weights/config/tokenizer/processor files for Stage1
# Optuna search, instead of whatever `main` happens to resolve to at download time on each
# machine. Threaded as `revision=` into every from_pretrained call for these two models (see
# models.load_encoder, smoke_test.py, optuna_search.py). Do not change without re-resolving and
# re-verifying (smoke_test.py) -- a stale/wrong SHA here would break every machine at once.
TEXT_MODEL_REVISION = "a36c739020e01763fe789b4b85e2df55d6180012"   # microsoft/deberta-v3-small @ main
IMAGE_MODEL_REVISION = "ed25f3a31f01632728cabb09d1542f84ab7b0056"  # facebook/dinov2-small @ main

# ---------------------------------------------------------------------------
# Fixed training knobs (given, not searched)
# ---------------------------------------------------------------------------

BATCH_SIZE = 8  # fixed by requirement -- not an Optuna search dimension
MAX_TEXT_LENGTH = 256  # covers the vast majority of train `text`+`title`; see data_inspect.py
FUSION_DIM = 256  # common projection dim for GMU (matches 3_model_CH.md's Image/Text MLP width)
RANDOM_SEED = 42

# ---------------------------------------------------------------------------
# Epoch recommendation (derived from observed data, not "10-100" guesswork)
# ---------------------------------------------------------------------------
# Steps/epoch at batch_size=8 on the observed train split:
#   64004 rows / 8 = 8000.5 -> 8001 optimizer steps per epoch (train split).
# That is already a large number of gradient updates per epoch. The design doc's staged
# plan (SS7-SS8: A. verify execution -> B. frozen-encoder head training -> C. partial/full
# fine-tuning, only if warranted) implies two very different epoch regimes:
#
#   Stage A/B - frozen encoders, train projection+GMU+head only:
#       - Only a small MLP-sized parameter set receives gradients; no risk of catastrophically
#         disturbing pretrained representations, so a higher epoch ceiling is safe.
#       - Each epoch is comparatively cheap (no backbone backward pass through DeBERTa/DINOv2).
#       - Recommended ceiling: STAGE1_MAX_EPOCHS below, with early stopping so this is a cap,
#         not a target -- most runs are expected to stop well before the ceiling given ~8000
#         steps/epoch already provides many updates to a small head.
#
#   Stage C - partial unfreeze / full fine-tuning of the encoders:
#       - Full-model fine-tuning of transformer/ViT encoders on a downstream task
#         conventionally needs far fewer epochs than head-only training (classic BERT-style
#         fine-tuning guidance uses on the order of 2-4 epochs; going far beyond that on a
#         ~64k-row dataset risks overfitting/catastrophic forgetting of pretrained weights).
#       - With ~8000 steps/epoch already, 2-4 epochs is 16000-32000 optimizer updates on the
#         unfrozen parameters -- a lot, even before considering ceiling headroom.
#       - Recommended ceiling: STAGE2_MAX_EPOCHS below, again enforced only as a ceiling via
#         early stopping.
#
# Neither ceiling has been validated by an actual multi-epoch run in this session (per the
# no-full-training-run instruction); they are derived from the observed row count/batch size
# and standard fine-tuning practice, not from measured convergence curves. Revisit once early
# stopping curves from a real (delegated) run are available.

STAGE1_MAX_EPOCHS = 20     # frozen-encoder / head-only training ceiling
STAGE1_EARLY_STOP_PATIENCE = 4
STAGE2_MAX_EPOCHS = 6      # partial-unfreeze / fine-tuning ceiling
STAGE2_EARLY_STOP_PATIENCE = 2
EARLY_STOP_MIN_DELTA = 1e-4

# ---------------------------------------------------------------------------
# Optuna search space (learning rate + dropout only; batch size fixed above)
# ---------------------------------------------------------------------------
# Stage 1 (frozen encoder, head-only) search range:
#   Only the projection/GMU/classification head (a few hundred-thousand params at most)
#   receives gradients, so a comparatively large LR is safe and standard for linear/MLP
#   probing on top of frozen pretrained features (commonly 1e-4 to 1e-2 in probing literature).
STAGE1_LR_LOW, STAGE1_LR_HIGH = 1e-4, 1e-2  # log-uniform

# Stage 2 (partial unfreeze / fine-tuning) search range:
#   Once encoder parameters are unfrozen, standard transformer fine-tuning practice uses much
#   smaller learning rates (1e-6 to 5e-5) to avoid destroying pretrained representations.
STAGE2_LR_LOW, STAGE2_LR_HIGH = 1e-6, 5e-5  # log-uniform

# Dropout range: shared between stages. 0.1-0.5 is a conventional sweep for classification
# heads; below 0.1 rarely regularizes a small head meaningfully, above 0.5 tends to destabilize
# training on datasets this size (tens of thousands of rows, not millions).
DROPOUT_LOW, DROPOUT_HIGH = 0.1, 0.5  # uniform

N_OPTUNA_TRIALS_DEFAULT = 5  # lowered from 20 on 2026-09-13 after real per-epoch timing on this
# Mac (notebooks/timing_test.ipynb): 20 trials was 17.8-243.6h per model even in the optimistic
# (4-epoch early-stop) case -- not realistic on a single Mac. 5 trials keeps the optimistic case
# in the 4.4-12.2h/model range; still large for the worst case, revisit after Stage1 actually runs.


@dataclass
class TrainConfig:
    """Config for one training run (one stage, one model kind)."""

    model_kind: Literal["text_only", "image_only", "multimodal_gmu", "multimodal_concat"]
    stage: Literal["frozen", "finetune"] = "frozen"
    lr: float = 1e-3
    dropout: float = 0.2
    batch_size: int = BATCH_SIZE
    max_epochs: int = STAGE1_MAX_EPOCHS
    early_stop_patience: int = STAGE1_EARLY_STOP_PATIENCE
    early_stop_min_delta: float = EARLY_STOP_MIN_DELTA
    max_text_length: int = MAX_TEXT_LENGTH
    fusion_dim: int = FUSION_DIM
    seed: int = RANDOM_SEED
    device: str = os.environ.get("CH_DEVICE", "auto")

    def __post_init__(self) -> None:
        if self.stage == "finetune":
            # Keep ceilings consistent with the stage even if caller forgot to set them.
            if self.max_epochs == STAGE1_MAX_EPOCHS:
                self.max_epochs = STAGE2_MAX_EPOCHS
            if self.early_stop_patience == STAGE1_EARLY_STOP_PATIENCE:
                self.early_stop_patience = STAGE2_EARLY_STOP_PATIENCE
