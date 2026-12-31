"""
Dataset classes for the three models (text-only DeBERTa-v3-small, image-only DINOv2-small,
multimodal DeBERTa+DINOv2+GMU), reading directly from the 4 verified split parquet files in
config.SPLIT_FILES.

Data contract enforced here (see also config.py docstring for the verified numbers):
    - Label: int(helpful_vote >= 1) -- binary target as scoped by this task
      ("predicting whether ... will get helpful_vote >= 1"). 3_model_CH.md also proposes an
      auxiliary log1p(helpful_vote) regression head; that is NOT implemented here because the
      task text scopes this to the binary target only, and the team has not confirmed the
      aux-head/loss-weighting decision in 3_model_CH.md SS5 (lambda choice) is final. Add it
      later as `df["helpful_vote"].astype("float32").apply(np.log1p)` if/when the team
      confirms.
    - Text input: title + " " + text (mirrors 3_model_CH.md model A: "제목 + 본문").
    - Image input: the single cached image at images[0].large_image_url, per
      image_cache.extract_large_image_url. Rows without a locally cached image are dropped
      by ImageOnlyDataset/MultimodalDataset with a loud, counted warning -- NOT silently
      skipped -- because most of the new ~106k-row split is not yet in the shared image
      cache (only ~42.7k cached files exist; see image_cache.py docstring). A full prefetch
      pass over the missing URLs is a prerequisite for a real (non-smoke) training run and is
      out of scope for this code-writing task.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd
import torch
from PIL import Image
from torch.utils.data import Dataset

from .config import SPLIT_FILES, SplitName
from .image_cache import cached_image_path, extract_large_image_url


def load_split(split: SplitName) -> pd.DataFrame:
    path = SPLIT_FILES[split]
    if not path.is_file():
        raise FileNotFoundError(f"Split file not found: {path}")
    df = pd.read_parquet(path)
    df = df.reset_index(drop=True)
    df["label"] = (df["helpful_vote"] >= 1).astype("float32")
    df["text_input"] = (df["title"].fillna("") + " " + df["text"].fillna("")).str.strip()
    # text_length: raw character count of text_input. Kept per the 20260913.md model-selection
    # meeting ("메타데이터 사용" row -- text_length explicitly NOT excluded, unlike timestamp/
    # parent_asin) and EDA_final_v2.md SS5-4/SS5-5 (numeric feature most correlated with the
    # target, r=0.155). log1p is applied downstream in the *Dataset classes, not here, so this
    # column stays interpretable (a plain char count) for anyone inspecting the dataframe.
    df["text_length"] = df["text_input"].str.len().astype("int64")
    df["large_image_url"] = df["images"].apply(extract_large_image_url)
    return df


def filter_to_cached_images(df: pd.DataFrame, verbose: bool = True) -> pd.DataFrame:
    """Keep only rows whose image is already present in the local shared cache. Returns a
    NEW dataframe (does not mutate `df`). Raises if the result is empty -- a silent empty
    dataset is a correctness bug, not a valid outcome."""
    paths = df["large_image_url"].apply(cached_image_path)
    kept = df[paths.notna()].copy()
    kept["image_path"] = paths[paths.notna()]
    if verbose:
        print(
            f"filter_to_cached_images: kept {len(kept)}/{len(df)} rows "
            f"({len(df) - len(kept)} dropped: image not in local cache)"
        )
    if len(kept) == 0:
        raise ValueError(
            "filter_to_cached_images produced 0 rows -- the local image cache does not "
            "cover any row of this split. Run an explicit prefetch (image_cache."
            "ensure_image_downloaded) before building an image-consuming dataset."
        )
    return kept.reset_index(drop=True)


class TextOnlyDataset(Dataset):
    def __init__(self, df: pd.DataFrame, tokenizer, max_length: int):
        self.texts = df["text_input"].tolist()
        self.labels = df["label"].to_numpy(dtype="float32")
        # log1p(text_length): the raw distribution is right-skewed (median 150 vs. max 4,934
        # chars, EDA_final_v2.md SS5-1/SS5-4), so log1p keeps the signal usable without letting
        # long-tail reviews dominate the scale of the other classifier inputs.
        self.text_length_log1p = np.log1p(df["text_length"].to_numpy(dtype="float32")).astype("float32")
        self.tokenizer = tokenizer
        self.max_length = max_length

    def __len__(self) -> int:
        return len(self.texts)

    def __getitem__(self, idx: int):
        enc = self.tokenizer(
            self.texts[idx],
            truncation=True,
            max_length=self.max_length,
            padding=False,
        )
        return {
            "input_ids": enc["input_ids"],
            "attention_mask": enc["attention_mask"],
            "text_length_log1p": self.text_length_log1p[idx],
            "label": self.labels[idx],
        }


def text_collate_fn(batch, tokenizer):
    labels = torch.tensor([b["label"] for b in batch], dtype=torch.float32)
    padded = tokenizer.pad(
        [{"input_ids": b["input_ids"], "attention_mask": b["attention_mask"]} for b in batch],
        return_tensors="pt",
    )
    padded["label"] = labels
    padded["text_length_log1p"] = torch.tensor(
        [b["text_length_log1p"] for b in batch], dtype=torch.float32
    )
    return padded


class ImageOnlyDataset(Dataset):
    def __init__(self, df: pd.DataFrame, image_processor):
        # Caller must have already run filter_to_cached_images (asserted via column check
        # instead of silently re-filtering, so a caller mistake fails loudly).
        if "image_path" not in df.columns:
            raise ValueError(
                "ImageOnlyDataset requires df to have an 'image_path' column "
                "(call filter_to_cached_images first)."
            )
        self.image_paths = df["image_path"].tolist()
        self.labels = df["label"].to_numpy(dtype="float32")
        self.image_processor = image_processor

    def __len__(self) -> int:
        return len(self.image_paths)

    def __getitem__(self, idx: int):
        with Image.open(self.image_paths[idx]) as im:
            im = im.convert("RGB")
            pixel_values = self.image_processor(images=im, return_tensors="pt")["pixel_values"][0]
        return {"pixel_values": pixel_values, "label": self.labels[idx]}


def image_collate_fn(batch):
    pixel_values = torch.stack([b["pixel_values"] for b in batch])
    labels = torch.tensor([b["label"] for b in batch], dtype=torch.float32)
    return {"pixel_values": pixel_values, "label": labels}


class MultimodalDataset(Dataset):
    def __init__(self, df: pd.DataFrame, tokenizer, image_processor, max_length: int):
        if "image_path" not in df.columns:
            raise ValueError(
                "MultimodalDataset requires df to have an 'image_path' column "
                "(call filter_to_cached_images first)."
            )
        self.texts = df["text_input"].tolist()
        self.image_paths = df["image_path"].tolist()
        self.labels = df["label"].to_numpy(dtype="float32")
        self.text_length_log1p = np.log1p(df["text_length"].to_numpy(dtype="float32")).astype("float32")
        self.tokenizer = tokenizer
        self.image_processor = image_processor
        self.max_length = max_length

    def __len__(self) -> int:
        return len(self.texts)

    def __getitem__(self, idx: int):
        enc = self.tokenizer(
            self.texts[idx],
            truncation=True,
            max_length=self.max_length,
            padding=False,
        )
        with Image.open(self.image_paths[idx]) as im:
            im = im.convert("RGB")
            pixel_values = self.image_processor(images=im, return_tensors="pt")["pixel_values"][0]
        return {
            "input_ids": enc["input_ids"],
            "attention_mask": enc["attention_mask"],
            "pixel_values": pixel_values,
            "text_length_log1p": self.text_length_log1p[idx],
            "label": self.labels[idx],
        }


def multimodal_collate_fn(batch, tokenizer):
    labels = torch.tensor([b["label"] for b in batch], dtype=torch.float32)
    padded = tokenizer.pad(
        [{"input_ids": b["input_ids"], "attention_mask": b["attention_mask"]} for b in batch],
        return_tensors="pt",
    )
    pixel_values = torch.stack([b["pixel_values"] for b in batch])
    return {
        "input_ids": padded["input_ids"],
        "attention_mask": padded["attention_mask"],
        "pixel_values": pixel_values,
        "text_length_log1p": torch.tensor(
            [b["text_length_log1p"] for b in batch], dtype=torch.float32
        ),
        "label": labels,
    }
