"""
Shared-image-cache lookup. A cached image for URL `u` lives at

    <project>/experiments/image_cache_shared/<sha1(u).hexdigest()>.jpg

This project originally followed the sha256(u).hexdigest() convention already used by
<project>/CH_fashion_helpful_ranking_Astra_GMU.ipynb (verified earlier in this project by
hashing the `large_image_url` field of `images[0]` for sample rows in
fashion_full_v2_train.parquet and confirming the hash matched an existing file in
experiments/image_cache_shared).

Per the user's decision on 2026-09-13, the convention was switched from SHA-256 to SHA-1:
a teammate had already produced a large, independent Google Drive dump of these same review
images, but its files are named by SHA-1 of the URL rather than SHA-256 (confirmed by
hashing a known URL and matching a sample filename from that dump). Standardizing this
project's own cache on SHA-1 lets that existing dump be dropped directly into
experiments/image_cache_shared -- and distributed as-is to the ~6 machines parallelizing
training -- with no rename/conversion step. The ~106k files already sitting in the local
cache (previously sha256(u)-named) are being renamed in place to sha1(u) filenames as part
of this switch (same bytes, new filenames), handled separately from this module.

This module only *reads* the existing cache; it does not download anything by default, so
importing/using it causes no network activity. `ensure_image_downloaded` is provided for a
future prefetch step but is not invoked anywhere in this package's training/smoke-test code.
"""

from __future__ import annotations

import hashlib
import time
import uuid
from pathlib import Path
from typing import Optional

from PIL import Image, ImageOps

from .config import IMAGE_CACHE_DIR


def url_cache_key(url: str) -> str:
    return hashlib.sha1(str(url).encode()).hexdigest() + ".jpg"


def is_valid_image(path: Path) -> bool:
    try:
        with Image.open(path) as im:
            ImageOps.exif_transpose(im).convert("RGB").load()
        return True
    except (OSError, ValueError):
        return False


def cached_image_path(url: Optional[str]) -> Optional[Path]:
    """Return the local path for `url` if it is already cached and decodable, else None.
    Never downloads. Safe to call with None/empty/non-http values (returns None)."""
    if not isinstance(url, str) or not url.startswith(("http://", "https://")):
        return None
    candidate = IMAGE_CACHE_DIR / url_cache_key(url)
    if candidate.is_file() and is_valid_image(candidate):
        return candidate
    return None


def extract_large_image_url(images_field) -> Optional[str]:
    """`images_field` is the raw `images` cell from the parquet (a numpy array of dict-like
    entries with large_image_url/medium_image_url/small_image_url keys; verified to have
    exactly 1 element per row in the observed splits). Returns None if absent/empty."""
    if images_field is None:
        return None
    items = list(images_field) if not isinstance(images_field, (list, tuple)) else images_field
    if not items:
        return None
    first = items[0]
    if isinstance(first, dict):
        return first.get("large_image_url")
    return None


def ensure_image_downloaded(url: str, timeout=(10, 30), retries: int = 3) -> Optional[Path]:
    """Download `url` into the shared cache if not already present. NOT called by any
    training/smoke-test code in this package -- provided only for an explicit, separate
    prefetch step the requester can run deliberately (this task's scope excludes running a
    bulk download here). Requires the `requests` package."""
    cached = cached_image_path(url)
    if cached is not None:
        return cached
    import requests  # local import: only needed for this explicit opt-in path

    IMAGE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    dest = IMAGE_CACHE_DIR / url_cache_key(url)
    for attempt in range(1, retries + 1):
        tmp = dest.with_name(dest.name + "." + uuid.uuid4().hex + ".tmp")
        try:
            resp = requests.get(url, timeout=timeout)
            if resp.status_code in (400, 401, 403, 404, 410):
                return None
            resp.raise_for_status()
            tmp.write_bytes(resp.content)
            if is_valid_image(tmp):
                tmp.replace(dest)
                return dest
        except requests.RequestException:
            pass
        finally:
            tmp.unlink(missing_ok=True)
        if attempt < retries:
            time.sleep(1.5**attempt)
    return None
