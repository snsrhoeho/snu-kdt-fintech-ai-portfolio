"""
Bulk image prefetch for the 4 splits in config.SPLIT_FILES.

This is the explicit, deliberate prefetch step referenced by image_cache.py's docstring
("ensure_image_downloaded ... provided for a future prefetch step but is not invoked
anywhere in this package's training/smoke-test code") and by datasets.py's docstring
("A full prefetch pass over the missing URLs is a prerequisite for a real (non-smoke)
training run and is out of scope for this code-writing task"). Running it is the
requester's explicit call -- this module only builds the tool and (per its own CLI) can be
run at small/dry-run scale for verification without committing to a full bulk download.

What it does, per split (train / tuning_validation / model_selection / final_test):
    1. load_split(split) -> extract large_image_url per row (already done by load_split).
    2. Dedupe URLs (many rows can share a URL -- no need to hit the same URL twice).
    3. Drop URLs already resolvable via cached_image_path (idempotent/resumable: a
       previously-completed or partially-completed run is skipped near-instantly).
    4. Download the rest via image_cache.ensure_image_downloaded, using a bounded
       ThreadPoolExecutor (network-bound I/O -- this deliberately does NOT reimplement the
       hashing/validation/retry logic already in image_cache.py).
    5. Log every failure (URL + reason) to a JSONL file so a bulk run never silently drops
       failures.
    6. Print per-split and overall summaries: attempted / already-cached / newly-downloaded /
       failed.

Intentionally NOT provided: any helper that concatenates all 4 splits into one frame. The
4 splits differ in role (train is the only split model weights may ever be trained -- i.e.
backward/optimizer.step -- on; the other 3 are for early stopping / model selection / final
one-time evaluation only) and this module only ever needs each split's URL set independently
for cache-population purposes, never a merged training set.

Run with (from the <project>/ directory, matching smoke_test.py's convention):
    /opt/anaconda3/bin/python3 -m training.prefetch_images --dry-run
    /opt/anaconda3/bin/python3 -m training.prefetch_images --splits train --limit 20 --workers 8
    /opt/anaconda3/bin/python3 -m training.prefetch_images   # full run, all 4 splits, no cap
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Optional

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # allow `python prefetch_images.py`

from training.config import SPLIT_FILES, SplitName
from training.datasets import load_split
from training.image_cache import cached_image_path, ensure_image_downloaded

ALL_SPLITS: tuple[SplitName, ...] = ("train", "tuning_validation", "model_selection", "final_test")

DEFAULT_FAILURE_LOG = Path(__file__).resolve().parent.parent / "experiments" / "prefetch_failures.jsonl"


def _collect_missing_urls(split: SplitName) -> tuple[int, list[str]]:
    """Returns (total_unique_urls, missing_urls) for `split`. Never downloads."""
    df = load_split(split)
    urls = df["large_image_url"].dropna().unique().tolist()
    missing = [u for u in urls if cached_image_path(u) is None]
    return len(urls), missing


def _download_one(url: str, timeout, retries: int) -> tuple[str, Optional[str], Optional[str]]:
    """Returns (url, resulting_path_str_or_None, error_reason_or_None)."""
    try:
        path = ensure_image_downloaded(url, timeout=timeout, retries=retries)
        if path is None:
            return url, None, "download_failed_or_invalid_image (see image_cache.ensure_image_downloaded; e.g. HTTP 4xx/timeouts exhausted retries)"
        return url, str(path), None
    except Exception as exc:  # noqa: BLE001 - must not let one bad URL kill the pool run
        return url, None, f"{type(exc).__name__}: {exc}"


def prefetch_split(
    split: SplitName,
    limit: Optional[int],
    workers: int,
    dry_run: bool,
    failure_log_fh,
    timeout=(10, 30),
    retries: int = 3,
) -> dict:
    total_unique, missing = _collect_missing_urls(split)
    already_cached = total_unique - len(missing)

    attempt_urls = missing if limit is None else missing[:limit]
    summary = {
        "split": split,
        "total_unique_urls": total_unique,
        "already_cached": already_cached,
        "missing_before_run": len(missing),
        "attempted_this_run": len(attempt_urls) if not dry_run else 0,
        "newly_downloaded": 0,
        "failed": 0,
    }

    if dry_run or not attempt_urls:
        return summary

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {
            pool.submit(_download_one, url, timeout, retries): url for url in attempt_urls
        }
        done = 0
        for fut in as_completed(futures):
            url, path, error = fut.result()
            done += 1
            if path is not None:
                summary["newly_downloaded"] += 1
            else:
                summary["failed"] += 1
                failure_log_fh.write(
                    json.dumps({"split": split, "url": url, "error": error, "ts": time.time()})
                    + "\n"
                )
                failure_log_fh.flush()
            if done % 50 == 0 or done == len(attempt_urls):
                print(
                    f"  [{split}] {done}/{len(attempt_urls)} attempted "
                    f"(ok={summary['newly_downloaded']}, failed={summary['failed']})"
                )

    return summary


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument(
        "--splits",
        nargs="+",
        choices=ALL_SPLITS,
        default=list(ALL_SPLITS),
        help="Which splits to process (default: all 4).",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Cap the number of missing URLs actually attempted PER SPLIT this run (for testing).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Only report missing-URL counts per split; download nothing.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=12,
        help="Thread pool size for concurrent downloads (default: 12).",
    )
    parser.add_argument(
        "--failure-log",
        type=Path,
        default=DEFAULT_FAILURE_LOG,
        help=f"JSONL path to append failures to (default: {DEFAULT_FAILURE_LOG}).",
    )
    args = parser.parse_args(argv)

    args.failure_log.parent.mkdir(parents=True, exist_ok=True)

    print(f"Splits: {args.splits} | dry_run={args.dry_run} | limit={args.limit} | workers={args.workers}")
    print(f"Failure log: {args.failure_log}")

    all_summaries = []
    with open(args.failure_log, "a") as failure_fh:
        for split in args.splits:
            t0 = time.time()
            print(f"\n=== {split} ===")
            summary = prefetch_split(
                split=split,
                limit=args.limit,
                workers=args.workers,
                dry_run=args.dry_run,
                failure_log_fh=failure_fh,
            )
            summary["elapsed_sec"] = round(time.time() - t0, 1)
            all_summaries.append(summary)
            print(
                f"[{split}] total_unique={summary['total_unique_urls']} "
                f"already_cached={summary['already_cached']} "
                f"missing_before_run={summary['missing_before_run']} "
                f"attempted={summary['attempted_this_run']} "
                f"newly_downloaded={summary['newly_downloaded']} "
                f"failed={summary['failed']} "
                f"elapsed={summary['elapsed_sec']}s"
            )

    print("\n=== FINAL SUMMARY ===")
    header = f"{'split':<20}{'unique':>8}{'cached':>8}{'missing':>9}{'attempted':>10}{'new_ok':>8}{'failed':>8}"
    print(header)
    for s in all_summaries:
        print(
            f"{s['split']:<20}{s['total_unique_urls']:>8}{s['already_cached']:>8}"
            f"{s['missing_before_run']:>9}{s['attempted_this_run']:>10}"
            f"{s['newly_downloaded']:>8}{s['failed']:>8}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
