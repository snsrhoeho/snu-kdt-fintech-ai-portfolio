#!/usr/bin/env python3
"""Create product-exclusive 6:2:1:1 splits from every cleaned v2 review."""

from pathlib import Path
import json
import numpy as np
import pandas as pd


PROJECT_DIR = Path(__file__).resolve().parent
SOURCE = PROJECT_DIR / "data" / "Fashion_EDA_final_v2.parquet"
OUTPUT_DIR = PROJECT_DIR / "data_full_v2_6_2_1_1"
SEED = 42
SPLITS = ("train", "tuning_validation", "model_selection", "final_test")
RATIOS = np.array((0.6, 0.2, 0.1, 0.1), dtype=float)


def main():
    if not SOURCE.is_file():
        raise FileNotFoundError(f"Source data not found: {SOURCE}")
    df = pd.read_parquet(SOURCE)
    # This script preserves the original v2 schema exactly; no model-input
    # filtering or derived-column requirement is imposed here.
    required = {"parent_asin"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Source is missing required columns: {sorted(missing)}")
    if df.parent_asin.isna().any():
        raise ValueError("parent_asin has missing values; product-exclusive splitting is not safe.")

    # All reviews are retained. Large products are assigned first so row totals
    # stay close to 6:2:1:1 without splitting one product across partitions.
    group_sizes = df.groupby("parent_asin", sort=False).size()
    rng = np.random.default_rng(SEED)
    tie_breaker = dict(zip(group_sizes.index, rng.random(len(group_sizes))))
    products = sorted(group_sizes.index, key=lambda asin: (-int(group_sizes[asin]), tie_breaker[asin]))
    targets = RATIOS * len(df)
    assigned = np.zeros(len(SPLITS), dtype=np.int64)
    allocation = {}
    for asin in products:
        # Choose the split furthest below its target in absolute review count.
        target_index = int(np.argmax(targets - assigned))
        allocation[asin] = SPLITS[target_index]
        assigned[target_index] += int(group_sizes[asin])

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df = df.copy()
    df["split"] = df.parent_asin.map(allocation)
    summary = {"source": str(SOURCE), "seed": SEED, "ratios": dict(zip(SPLITS, RATIOS.tolist())),
               "total_reviews": int(len(df)), "total_products": int(df.parent_asin.nunique()), "splits": {}}
    for split in SPLITS:
        part = df[df.split.eq(split)].reset_index(drop=True)
        path = OUTPUT_DIR / f"fashion_full_v2_{split}.parquet"
        part.to_parquet(path, index=False)
        summary["splits"][split] = {
            "reviews": int(len(part)),
            "products": int(part.parent_asin.nunique()),
            "review_ratio": float(len(part) / len(df)),
            "path": str(path),
        }

    product_sets = [set(df[df.split.eq(split)].parent_asin) for split in SPLITS]
    assert sum(len(x) for x in product_sets) == len(set.union(*product_sets))
    assert sum(item["reviews"] for item in summary["splits"].values()) == len(df)
    (OUTPUT_DIR / "split_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
