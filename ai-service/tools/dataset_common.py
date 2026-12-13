"""Shared helpers for the AgriScan dataset tooling.

This module is import-only for the five preparation scripts. It never touches
the runtime package (app, config, image_processing, prediction, routes).
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import time
from pathlib import Path

from PIL import Image

# --------------------------------------------------------------------------- #
# Layout
# --------------------------------------------------------------------------- #
ROOT = Path(__file__).resolve().parents[1]            # ai-service/
# Tests and dry runs can point the whole pipeline at a throwaway root, so the
# real dataset directory is untouched until the production run.
DATASET = Path(os.environ.get("AGRISCAN_DATASET_ROOT", ROOT / "dataset")).resolve()
RAW = DATASET / "raw" / "plantvillage_color"
MANIFESTS = DATASET / "manifests"
SOURCE_FILES = MANIFESTS / "source_files"
DECISIONS = MANIFESTS / "decisions"
PROCESSED = DATASET / "processed" / "tomato_224"
SPLITS = DATASET / "splits"
LOGS = DATASET / "logs"

SOURCE_REPO = "spMohanty/PlantVillage-Dataset"
SOURCE_MIRROR = "mohanty/PlantVillage"
SOURCE_REVISION = "9e97599868962bd0079b8db4b7f1efa9185fa1e7"
RAW_URL = f"https://raw.githubusercontent.com/{SOURCE_REPO}/master/"

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png"}

# Only these six source classes enter the prototype. Anything else in the
# metadata is ignored on purpose (see dataset/README.md).
CLASSES = (
    "Tomato___Bacterial_spot",
    "Tomato___Early_blight",
    "Tomato___Late_blight",
    "Tomato___Leaf_Mold",
    "Tomato___Septoria_leaf_spot",
    "Tomato___healthy",
)
BINARY_LABEL = {cls: ("healthy" if cls.endswith("___healthy") else "diseased") for cls in CLASSES}

IMAGE_SIZE = (224, 224)
MIN_SOURCE_SIDE = 224
DISK_REQUIRED_BYTES = 2 * 1024**3

# Duplicate policy
DHASH_MAX_DISTANCE = 6


# --------------------------------------------------------------------------- #
# Metadata
# --------------------------------------------------------------------------- #
def load_source_lines() -> list[str]:
    """All image paths listed by the source split files (deduplicated, sorted)."""
    seen: dict[str, None] = {}
    for name in ("color_train.txt", "color_test.txt"):
        path = SOURCE_FILES / name
        if not path.exists():
            raise FileNotFoundError(f"missing source metadata: {path}")
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                seen.setdefault(line, None)
    return list(seen)


def load_leaf_map() -> dict[str, str]:
    path = SOURCE_FILES / "leaf-map.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {key.lower(): (value[0] if isinstance(value, list) else value) for key, value in raw.items()}


def trackable_line(line: str) -> tuple[str, str] | None:
    """Return (class, repo_path) for the six selected classes, else None."""
    parts = line.split("/")
    if len(parts) < 4:
        return None
    cls = parts[2]
    if cls not in CLASSES:
        return None
    return cls, line


# --------------------------------------------------------------------------- #
# Fallback leaf identity
# --------------------------------------------------------------------------- #
# Families whose ``<base>[.<sub>][ Day <n>]`` suffix is a repeat capture of one
# physical leaf, so the base number is the leaf identity. Verified visually:
# ``504.1``/``504.2`` share silhouette, notches, venation and lesion geometry.
#
# ``GHLB`` and ``GHLB_PS`` are deliberately excluded. Their largest merged groups
# (17 and 15 images) contain visibly *different* leaf outlines across subs/days,
# so there ``<n>.<sub>`` indexes a leaf rather than a capture, and merging would
# join different leaves. See ``dataset/README.md`` §4.
LEAF_BASE_FAMILIES = ("GH_HL", "GHLB2", "GHLB2ES")

_LEAF_BASE_PATTERN = re.compile(
    r"^(?P<family>.+?)\s+leaf\s+(?P<base>\d+)"
    r"(?:\.(?P<sub>\d+))?"
    r"(?:\s+day\s*(?P<day>\d+))?"
    r"\s*$",
    re.IGNORECASE,
)


def leaf_base_key(key: str) -> str | None:
    """``FAMILY|KEY|<base>`` for an eligible fallback family, else ``None``.

    ``key`` is the lowercased filename suffix (the text after ``___``). The
    disease class is deliberately **not** part of the key: one physical leaf may
    carry different labels across captures, and the pair must not be split.
    ``sub`` and ``day`` are discarded; the family is whitespace-collapsed and
    upper-cased, so ``GHLB2`` never collides with ``GHLB``.
    """
    match = _LEAF_BASE_PATTERN.match(key)
    if match is None:
        return None
    family = re.sub(r"\s+", " ", match.group("family")).strip().upper()
    if family not in LEAF_BASE_FAMILIES:
        return None
    return f"{family}|KEY|{int(match.group('base'))}"


def group_key(cls: str, repo_path: str, leaf_map: dict[str, str]) -> str:
    """Stable leaf-group key.

    Resolution order:

    1. a trustworthy leaf-map entry -> ``class|MAP|<leaf>`` (unchanged);
    2. an eligible fallback family -> ``FAMILY|KEY|<base>``, where the base
       number is the leaf identity and ``.<sub>``/``Day <n>`` are discarded;
    3. anything else -> ``class|KEY|<suffix>`` (unchanged).

    The leaf map is trusted only when its value belongs to the same class:
    the source map has cross-class key collisions (a tomato filename resolving
    to a blueberry leaf), so an unqualified lookup would merge two crops.
    """
    filename = repo_path.rsplit("/", 1)[-1]
    stem = filename.rsplit(".", 1)[0]
    key = stem.split("___")[-1].lower()
    mapped = leaf_map.get(key)
    if mapped and mapped.startswith(cls + ":::"):
        return f"{cls}|MAP|{mapped}"
    base = leaf_base_key(key)
    if base:
        return base
    return f"{cls}|KEY|{key}"


# --------------------------------------------------------------------------- #
# Hashing / IO
# --------------------------------------------------------------------------- #
def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path, chunk: int = 1 << 20) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def atomic_write(path: Path, data: bytes) -> None:
    """Write to a sibling .part file, then rename. Never leaves a partial file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    with tmp.open("wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(tmp, path)


def append_jsonl(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    records = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                records.append(json.loads(line))
    return records


def ensure_disk_space(required: int = DISK_REQUIRED_BYTES) -> None:
    target = DATASET if DATASET.exists() else ROOT
    free = shutil.disk_usage(target).free
    if free < required:
        raise SystemExit(
            f"Refusing to continue: {free / 1024**3:.2f} GiB free, "
            f"{required / 1024**3:.2f} GiB required."
        )
    print(f"disk space: {free / 1024**3:.2f} GiB free (>= {required / 1024**3:.2f} GiB required)")


# --------------------------------------------------------------------------- #
# Image checks
# --------------------------------------------------------------------------- #
def inspect_image_bytes(data: bytes) -> dict:
    """Fully decode bytes and return verified image facts. Raises on damage."""
    with Image.open(io.BytesIO(data)) as image:
        image.load()
        fmt = image.format
        mode = image.mode
        width, height = image.size
        if fmt not in {"JPEG", "PNG"}:
            raise ValueError(f"unsupported format: {fmt}")
        if mode not in {"RGB", "RGBA"} and fmt == "JPEG":
            raise ValueError(f"unexpected JPEG mode: {mode}")
        return {"format": fmt, "mode": mode, "width": width, "height": height}


def dhash(image: Image.Image, size: int = 8) -> int:
    """64-bit difference hash."""
    grey = image.convert("L").resize((size + 1, size), Image.Resampling.LANCZOS)
    pixels = list(grey.getdata())
    value = 0
    for row in range(size):
        base = row * (size + 1)
        for col in range(size):
            value = (value << 1) | (1 if pixels[base + col] > pixels[base + col + 1] else 0)
    return value


def load_dhash(path: Path) -> int:
    with Image.open(path) as image:
        image.load()
        return dhash(image)


def normalized_rgb(path: Path) -> Image.Image:
    """The canonical 224x224 RGB image, matching the Phase 3 pipeline exactly.

    No EXIF transposition: ``image_processing.py`` does not apply it either, so
    adding it here would make the cache disagree with inference.
    """
    with Image.open(path) as image:
        image.load()
        return image.convert("RGB").resize(IMAGE_SIZE, Image.Resampling.BILINEAR)


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
