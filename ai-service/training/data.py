"""Verified dataset index, strict evaluation subsets and tf.data pipelines.

Phase 5.2: this module reads the approved Phase 4 artifacts and proves they are
internally consistent before any training starts. It never writes to the
dataset, never rebuilds the cache and never edits a split.

TensorFlow is imported lazily, so the integrity checks and the strict-subset
rules can be tested without loading the training framework.
"""

from __future__ import annotations

import csv
import hashlib
import math
import re
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

from .config import (
    BINARY_BY_CLASS,
    CLASS_INDEX,
    CLASS_ORDER,
    TrainingConfig,
)
from .system import format_bytes, peak_rss_bytes

SERVICE_ROOT = Path(__file__).resolve().parents[1]
SPLIT_NAMES: tuple[str, ...] = ("train", "val", "test")
IMAGE_SIZE: tuple[int, int] = (224, 224)

REQUIRED_PROCESSED_COLUMNS = {
    "sha256",
    "processed_name",
    "bytes",
    "width",
    "height",
    "mode",
    "split",
    "cls",
    "binary_label",
    "group",
    "repo_path",
}
REQUIRED_SPLIT_COLUMNS = {
    "repo_path",
    "local_path",
    "cls",
    "binary_label",
    "group",
    "sha256",
    "bytes",
    "width",
    "height",
}
REQUIRED_NEAR_DUPLICATE_COLUMNS = {"cluster_id", "image_a", "image_b", "hamming"}

# Only these two families are used for the strict same-base exclusion. Their
# base number is *not* a proven physical-leaf identity (dataset README §4), so
# a base appearing in two splits is a possible leak and is excluded from strict
# evaluation. GH_HL/GHLB2/GHLB2ES are already split by base, so a straddle
# there would be a split bug, not a strict-subset case.
STRICT_SAME_BASE_FAMILIES: tuple[str, ...] = ("GHLB", "GHLB_PS")
_SAME_BASE_PATTERN = re.compile(
    r"^(GHLB_PS|GHLB)\s+leaf\s+(\d+)", re.IGNORECASE
)
_SHA256_PATTERN = re.compile(r"^[0-9a-f]{64}$")

VERIFY_MODES = ("none", "sample", "full")


class DatasetError(RuntimeError):
    """Raised when the prepared dataset does not match its manifest."""


# --------------------------------------------------------------------------- #
# Paths and records
# --------------------------------------------------------------------------- #
def default_dataset_root() -> Path:
    import os

    configured = os.environ.get("AGRISCAN_DATASET_ROOT")
    root = Path(configured) if configured else SERVICE_ROOT / "dataset"
    return root.expanduser().resolve()


@dataclass(frozen=True)
class DatasetPaths:
    root: Path

    @classmethod
    def default(cls) -> "DatasetPaths":
        return cls(default_dataset_root())

    @property
    def manifests(self) -> Path:
        return self.root / "manifests"

    @property
    def splits(self) -> Path:
        return self.root / "splits"

    @property
    def processed(self) -> Path:
        return self.root / "processed" / "tomato_224"

    @property
    def processed_csv(self) -> Path:
        return self.manifests / "processed.csv"

    @property
    def near_duplicates_csv(self) -> Path:
        return self.manifests / "near_duplicates.csv"

    def split_csv(self, split: str) -> Path:
        return self.splits / f"{split}.csv"

    def source_path(self, local_path: str) -> Path:
        return self.root / local_path


@dataclass(frozen=True)
class ImageRecord:
    repo_path: str
    local_path: str
    processed_name: str
    processed_path: Path
    cls: str
    class_index: int
    binary_label: str
    group: str
    sha256: str
    split: str
    source_bytes: int
    source_width: int
    source_height: int
    processed_bytes: int
    is_ambiguous: bool = False


@dataclass(frozen=True)
class DatasetIndex:
    root: Path
    splits: Mapping[str, tuple[ImageRecord, ...]]
    ambiguous_groups: Mapping[str, tuple[str, ...]]
    stats: Mapping[str, Any]

    def records(self, split: str) -> tuple[ImageRecord, ...]:
        try:
            return self.splits[split]
        except KeyError as exc:
            raise DatasetError(
                f"Unknown split {split!r}; expected one of {SPLIT_NAMES}."
            ) from exc

    def counts(self) -> dict[str, int]:
        return {name: len(self.splits[name]) for name in SPLIT_NAMES}

    def class_counts(self, split: str) -> dict[str, int]:
        counts = {name: 0 for name in CLASS_ORDER}
        for record in self.records(split):
            counts[record.cls] += 1
        return counts

    def binary_counts(self, split: str) -> dict[str, int]:
        counts = {"healthy": 0, "diseased": 0}
        for record in self.records(split):
            counts[record.binary_label] += 1
        return counts

    def groups(self, split: str) -> set[str]:
        return {record.group for record in self.records(split)}

    def balanced_class_weights(self, split: str = "train") -> dict[str, float]:
        counts = self.class_counts(split)
        total = sum(counts.values())
        if total == 0:
            raise DatasetError(f"Split {split!r} is empty.")
        missing = [name for name, value in counts.items() if value == 0]
        if missing:
            raise DatasetError(
                f"Split {split!r} has no images for: {', '.join(missing)}."
            )
        k = len(CLASS_ORDER)
        return {name: round(total / (k * counts[name]), 6) for name in CLASS_ORDER}


@dataclass(frozen=True)
class StrictSubset:
    """Evaluation records that have no *known* cross-split look-alike."""

    split: str
    records: tuple[ImageRecord, ...]
    excluded: tuple[ImageRecord, ...]
    near_duplicate_excluded: tuple[str, ...]
    same_base_excluded: tuple[str, ...]

    @property
    def images(self) -> int:
        return len(self.records)

    @property
    def excluded_count(self) -> int:
        return len(self.excluded)

    @property
    def overlap_count(self) -> int:
        return len(set(self.near_duplicate_excluded) & set(self.same_base_excluded))

    def summary(self) -> dict[str, Any]:
        return {
            "images": self.images,
            "excluded": self.excluded_count,
            "near_duplicate_excluded": len(self.near_duplicate_excluded),
            "same_base_excluded": len(self.same_base_excluded),
            "exclusion_overlap": self.overlap_count,
        }


@dataclass(frozen=True)
class StrictSubsets:
    val: StrictSubset
    test: StrictSubset
    retained_pairs: tuple[tuple[str, str], ...]
    straddling_pairs: tuple[tuple[str, str], ...]
    same_base_counts: Mapping[str, Mapping[str, int]]

    def summary(self) -> dict[str, Any]:
        return {
            "val": self.val.summary(),
            "test": self.test.summary(),
            "retained_near_duplicate_pairs": len(self.retained_pairs),
            "straddling_near_duplicate_pairs": len(self.straddling_pairs),
            "straddling_same_base_keys": len(self.same_base_counts),
        }


# --------------------------------------------------------------------------- #
# CSV helpers
# --------------------------------------------------------------------------- #
def _read_csv(path: Path, required: set[str], label: str) -> list[dict[str, str]]:
    if not path.is_file():
        raise DatasetError(f"{label} not found: {path}")
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise DatasetError(f"{label} is empty: {path}")
        missing = sorted(required - set(reader.fieldnames))
        if missing:
            raise DatasetError(
                f"{label} is missing column(s): {', '.join(missing)} ({path})"
            )
        rows = list(reader)
    if not rows:
        raise DatasetError(f"{label} has no data rows: {path}")
    return rows


def _parse_int(value: str, where: str) -> int:
    try:
        return int(value)
    except (TypeError, ValueError) as exc:
        raise DatasetError(f"{where} is not an integer: {value!r}") from exc


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _sample(records: Sequence[Any], size: int) -> list[Any]:
    """Deterministic, evenly spaced sample that always includes both ends."""
    if size <= 0 or not records:
        return []
    if len(records) <= size:
        return list(records)
    if size == 1:
        return [records[0]]
    indices = {
        round(index * (len(records) - 1) / (size - 1)) for index in range(size)
    }
    return [records[index] for index in sorted(indices)]


# --------------------------------------------------------------------------- #
# Index construction
# --------------------------------------------------------------------------- #
def load_index(
    paths: DatasetPaths | None = None,
    *,
    verify_images: str = "sample",
    verify_sources: str = "none",
    sample_size: int = 256,
) -> DatasetIndex:
    """Read ``processed.csv`` + the three split CSVs and verify their agreement.

    Raises:
        DatasetError: a missing column/file, a manifest disagreement, a
            duplicate, a split overlap or a corrupt cache image.
    """
    paths = paths or DatasetPaths.default()
    if verify_images not in VERIFY_MODES:
        raise DatasetError(f"verify_images must be one of {VERIFY_MODES}.")
    if verify_sources not in VERIFY_MODES:
        raise DatasetError(f"verify_sources must be one of {VERIFY_MODES}.")
    if sample_size < 1:
        raise DatasetError("sample_size must be positive.")

    processed_rows = _read_csv(
        paths.processed_csv, REQUIRED_PROCESSED_COLUMNS, "processed.csv"
    )
    by_repo: dict[str, dict[str, str]] = {}
    for row in processed_rows:
        repo = (row["repo_path"] or "").strip()
        if not repo:
            raise DatasetError("processed.csv contains a blank repo_path.")
        if repo in by_repo:
            raise DatasetError(f"processed.csv repeats repo_path: {repo}")
        by_repo[repo] = row

    records: list[ImageRecord] = []
    seen_repos: set[str] = set()
    for split in SPLIT_NAMES:
        rows = _read_csv(
            paths.split_csv(split), REQUIRED_SPLIT_COLUMNS, f"splits/{split}.csv"
        )
        for row in rows:
            record = _build_record(paths, split, row, by_repo)
            if record.repo_path in seen_repos:
                raise DatasetError(
                    "repo_path appears more than once across the split CSVs: "
                    f"{record.repo_path}"
                )
            seen_repos.add(record.repo_path)
            records.append(record)

    split_repos = {record.repo_path for record in records}
    processed_repos = set(by_repo)
    if split_repos != processed_repos:
        missing = sorted(processed_repos - split_repos)
        extra = sorted(split_repos - processed_repos)
        raise DatasetError(
            "split CSVs and processed.csv disagree: "
            f"{len(missing)} retained row(s) missing from splits, "
            f"{len(extra)} split row(s) absent from processed.csv"
            + (f" (first missing: {missing[0]})" if missing else "")
            + (f" (first extra: {extra[0]})" if extra else "")
        )

    _check_split_integrity(records)

    ambiguous = _cross_class_groups(records)
    if ambiguous:
        records = [
            replace(record, is_ambiguous=True)
            if record.group in ambiguous
            else record
            for record in records
        ]

    splits: dict[str, tuple[ImageRecord, ...]] = {}
    for split in SPLIT_NAMES:
        splits[split] = tuple(
            sorted(
                (record for record in records if record.split == split),
                key=lambda record: record.repo_path,
            )
        )

    _verify_records(paths, records, verify_images, verify_sources, sample_size)

    index = DatasetIndex(
        root=paths.root,
        splits=splits,
        ambiguous_groups=ambiguous,
        stats={},
    )
    stats = _build_stats(paths, index, verify_images, verify_sources, sample_size)
    return replace(index, stats=stats)


def _build_record(
    paths: DatasetPaths,
    split: str,
    row: Mapping[str, str],
    by_repo: Mapping[str, Mapping[str, str]],
) -> ImageRecord:
    repo = (row["repo_path"] or "").strip()
    if not repo:
        raise DatasetError(f"splits/{split}.csv contains a blank repo_path.")
    processed = by_repo.get(repo)
    if processed is None:
        raise DatasetError(
            f"splits/{split}.csv references an image absent from processed.csv: {repo}"
        )

    cls = row["cls"]
    if cls not in CLASS_INDEX:
        raise DatasetError(f"Unknown class in splits/{split}.csv: {cls!r} ({repo})")
    binary = row["binary_label"]
    expected_binary = BINARY_BY_CLASS[cls]
    if binary != expected_binary:
        raise DatasetError(
            f"Binary label mismatch for {repo}: {binary!r} != {expected_binary!r}."
        )
    if processed["cls"] != cls:
        raise DatasetError(
            f"Class mismatch between split and processed manifest for {repo}: "
            f"{cls!r} != {processed['cls']!r}."
        )
    if processed["binary_label"] != binary:
        raise DatasetError(
            f"Binary label mismatch between manifests for {repo}."
        )
    if processed["group"] != row["group"]:
        raise DatasetError(f"Group mismatch between manifests for {repo}.")
    if processed["sha256"] != row["sha256"]:
        raise DatasetError(f"SHA-256 mismatch between manifests for {repo}.")
    if processed["split"] != split:
        raise DatasetError(
            f"{repo} is listed in splits/{split}.csv but processed.csv says "
            f"{processed['split']!r}."
        )

    sha = row["sha256"].strip().lower()
    if not _SHA256_PATTERN.match(sha):
        raise DatasetError(f"Invalid source SHA-256 for {repo}: {row['sha256']!r}.")
    expected_name = f"{sha[:16]}.png"
    if processed["processed_name"] != expected_name:
        raise DatasetError(
            f"Processed name for {repo} must be {expected_name!r} "
            f"(sha256[:16]), got {processed['processed_name']!r}."
        )

    processed_path = paths.processed / expected_name
    if not processed_path.is_file():
        raise DatasetError(f"Processed cache image missing: {processed_path}")
    processed_bytes = _parse_int(processed["bytes"], f"processed.csv bytes for {repo}")
    actual_size = processed_path.stat().st_size
    if actual_size != processed_bytes:
        raise DatasetError(
            f"Processed cache size mismatch for {processed_path}: "
            f"{actual_size} bytes on disk, {processed_bytes} in processed.csv."
        )
    width = _parse_int(processed["width"], f"processed.csv width for {repo}")
    height = _parse_int(processed["height"], f"processed.csv height for {repo}")
    if (width, height) != IMAGE_SIZE:
        raise DatasetError(
            f"Processed image {processed_path.name} is {width}x{height}, "
            f"expected {IMAGE_SIZE}."
        )
    if processed["mode"] != "RGB":
        raise DatasetError(
            f"Processed image {processed_path.name} has mode "
            f"{processed['mode']!r}, expected 'RGB'."
        )

    source_bytes = _parse_int(row["bytes"], f"splits/{split}.csv bytes for {repo}")
    source_width = _parse_int(row["width"], f"splits/{split}.csv width for {repo}")
    source_height = _parse_int(row["height"], f"splits/{split}.csv height for {repo}")

    return ImageRecord(
        repo_path=repo,
        local_path=row["local_path"],
        processed_name=expected_name,
        processed_path=processed_path,
        cls=cls,
        class_index=CLASS_INDEX[cls],
        binary_label=binary,
        group=row["group"],
        sha256=sha,
        split=split,
        source_bytes=source_bytes,
        source_width=source_width,
        source_height=source_height,
        processed_bytes=processed_bytes,
    )


def _check_split_integrity(records: Sequence[ImageRecord]) -> None:
    for split in SPLIT_NAMES:
        split_records = [record for record in records if record.split == split]
        present = {record.cls for record in split_records}
        missing = sorted(set(CLASS_ORDER) - present)
        if missing:
            raise DatasetError(
                f"Split {split!r} is missing class(es): {', '.join(missing)}."
            )
        if not split_records:
            raise DatasetError(f"Split {split!r} is empty.")

    for left_index, left in enumerate(SPLIT_NAMES):
        for right in SPLIT_NAMES[left_index + 1 :]:
            left_groups = {record.group for record in records if record.split == left}
            right_groups = {record.group for record in records if record.split == right}
            shared = left_groups & right_groups
            if shared:
                example = sorted(shared)[0]
                raise DatasetError(
                    f"Group leakage between {left} and {right}: "
                    f"{len(shared)} shared group(s), e.g. {example!r}."
                )
            left_sha = {record.sha256 for record in records if record.split == left}
            right_sha = {record.sha256 for record in records if record.split == right}
            shared_sha = left_sha & right_sha
            if shared_sha:
                raise DatasetError(
                    f"SHA-256 overlap between {left} and {right}: "
                    f"{len(shared_sha)} image(s)."
                )


def _cross_class_groups(
    records: Sequence[ImageRecord],
) -> dict[str, tuple[str, ...]]:
    classes: dict[str, set[str]] = {}
    for record in records:
        classes.setdefault(record.group, set()).add(record.cls)
    ambiguous = {
        group: tuple(sorted(values))
        for group, values in sorted(classes.items())
        if len(values) > 1
    }
    for group in ambiguous:
        splits = {record.split for record in records if record.group == group}
        if splits != {"train"}:
            raise DatasetError(
                f"Cross-class group {group!r} must be train-only, found {sorted(splits)}."
            )
    return ambiguous


def _verify_records(
    paths: DatasetPaths,
    records: Sequence[ImageRecord],
    verify_images: str,
    verify_sources: str,
    sample_size: int,
) -> None:
    if verify_images != "none":
        selected = records if verify_images == "full" else _sample(records, sample_size)
        for record in selected:
            _verify_cached_image(record)
    if verify_sources != "none":
        selected = records if verify_sources == "full" else _sample(records, sample_size)
        for record in selected:
            _verify_source(paths, record)


def _verify_cached_image(record: ImageRecord) -> None:
    try:
        from PIL import Image

        with Image.open(record.processed_path) as image:
            image.load()
            if image.size != IMAGE_SIZE:
                raise DatasetError(
                    f"Cached image {record.processed_path.name} decodes to "
                    f"{image.size}, expected {IMAGE_SIZE}."
                )
            if image.mode != "RGB":
                raise DatasetError(
                    f"Cached image {record.processed_path.name} decodes to mode "
                    f"{image.mode!r}, expected 'RGB'."
                )
    except DatasetError:
        raise
    except Exception as exc:  # noqa: BLE001 - report the offending file
        raise DatasetError(
            f"Cached image cannot be decoded: {record.processed_path}: {exc}"
        ) from exc


def _verify_source(paths: DatasetPaths, record: ImageRecord) -> None:
    source = paths.source_path(record.local_path)
    if not source.is_file():
        raise DatasetError(f"Raw source image missing for {record.repo_path}: {source}")
    if source.stat().st_size != record.source_bytes:
        raise DatasetError(
            f"Raw source size mismatch for {record.repo_path}: "
            f"{source.stat().st_size} != {record.source_bytes}."
        )
    actual = _sha256_file(source)
    if actual != record.sha256:
        raise DatasetError(
            f"Raw source SHA-256 mismatch for {record.repo_path}: "
            f"{actual[:16]}… != {record.sha256[:16]}…."
        )
    try:
        from PIL import Image

        with Image.open(source) as image:
            if image.size != (record.source_width, record.source_height):
                raise DatasetError(
                    f"Raw source dimensions for {record.repo_path} changed: "
                    f"{image.size} != "
                    f"{(record.source_width, record.source_height)}."
                )
    except DatasetError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise DatasetError(
            f"Raw source cannot be decoded for {record.repo_path}: {exc}"
        ) from exc


def _manifest_hashes(paths: DatasetPaths) -> dict[str, str]:
    hashes: dict[str, str] = {}
    candidates = [
        paths.processed_csv,
        paths.near_duplicates_csv,
        *(paths.split_csv(split) for split in SPLIT_NAMES),
    ]
    for path in candidates:
        if path.is_file():
            hashes[path.name] = _sha256_file(path)
    return hashes


def _build_stats(
    paths: DatasetPaths,
    index: DatasetIndex,
    verify_images: str,
    verify_sources: str,
    sample_size: int,
) -> dict[str, Any]:
    splits: dict[str, Any] = {}
    for split in SPLIT_NAMES:
        class_counts = index.class_counts(split)
        splits[split] = {
            "images": len(index.splits[split]),
            "groups": len(index.groups(split)),
            "classes": class_counts,
            "binary": index.binary_counts(split),
        }
    return {
        "dataset_root": str(paths.root),
        "retained_images": sum(len(index.splits[split]) for split in SPLIT_NAMES),
        "splits": splits,
        "total_groups": sum(len(index.groups(split)) for split in SPLIT_NAMES),
        "class_order": list(CLASS_ORDER),
        "ambiguous_groups": {
            group: list(classes) for group, classes in index.ambiguous_groups.items()
        },
        "computed_class_weight": index.balanced_class_weights("train"),
        "verification": {
            "images": verify_images,
            "sources": verify_sources,
            "sample_size": sample_size,
        },
        "manifest_sha256": _manifest_hashes(paths),
    }


# --------------------------------------------------------------------------- #
# Strict evaluation subsets
# --------------------------------------------------------------------------- #
def _same_base_key(repo_path: str) -> str | None:
    """``GHLB|base`` / ``GHLB_PS|base`` for the two unverified families."""
    filename = repo_path.rsplit("/", 1)[-1]
    stem = filename.rsplit(".", 1)[0]
    suffix = stem.split("___")[-1]
    match = _SAME_BASE_PATTERN.match(suffix)
    if match is None:
        return None
    family = match.group(1).upper()
    if family not in STRICT_SAME_BASE_FAMILIES:
        return None
    return f"{family}|{int(match.group(2))}"


def strict_subsets(
    index: DatasetIndex, paths: DatasetPaths | None = None
) -> StrictSubsets:
    """Build the reporting-only strict val/test subsets.

    Deterministic rules, computed from manifests only (no labels or model
    outputs are involved):

    1. **Cross-split near-duplicate links.** Read ``near_duplicates.csv``; keep
       pairs whose *both* endpoints are retained (present in the index) and
       whose splits differ. A removed image cannot leak. For strict split S,
       exclude the S-side endpoint of every such pair.
    2. **Cross-split same-base links.** Parse ``GHLB``/``GHLB_PS`` filenames
       with ``^(GHLB_PS|GHLB)\\s+Leaf\\s+(\\d+)`` (case-insensitive) from the
       suffix after ``___``. A ``FAMILY|base`` key present in more than one
       split excludes its val/test members. These families are excluded because
       their base number is *not* a proven leaf identity; ``GH_HL``/``GHLB2``/
       ``GHLB2ES`` are already split by base and cannot straddle.
    3. The union of both exclusion sets is removed. An image caught by both is
       removed once; the overlap is reported, not asserted to be zero.

    The result is sorted by ``repo_path`` and is identical on every run. It is
    never used for training or tuning.
    """
    paths = paths or DatasetPaths(index.root)
    by_path = {
        record.repo_path: record
        for split in SPLIT_NAMES
        for record in index.splits[split]
    }
    split_of = {path: record.split for path, record in by_path.items()}

    near_rows = _read_csv(
        paths.near_duplicates_csv,
        REQUIRED_NEAR_DUPLICATE_COLUMNS,
        "near_duplicates.csv",
    )
    retained_pairs: set[tuple[str, str]] = set()
    straddling_pairs: set[tuple[str, str]] = set()
    near_excluded: dict[str, set[str]] = {split: set() for split in SPLIT_NAMES}
    for row in near_rows:
        a = (row["image_a"] or "").strip()
        b = (row["image_b"] or "").strip()
        if a not in by_path or b not in by_path or a == b:
            continue  # endpoint removed by dedupe: cannot leak
        pair = (a, b) if a < b else (b, a)
        retained_pairs.add(pair)
        if split_of[a] == split_of[b]:
            continue
        straddling_pairs.add(pair)
        near_excluded[split_of[a]].add(a)
        near_excluded[split_of[b]].add(b)

    same_base_members: dict[str, list[ImageRecord]] = {}
    for record in by_path.values():
        key = _same_base_key(record.repo_path)
        if key is not None:
            same_base_members.setdefault(key, []).append(record)

    same_base_counts: dict[str, dict[str, int]] = {}
    same_base_excluded: dict[str, set[str]] = {split: set() for split in SPLIT_NAMES}
    for key, members in sorted(same_base_members.items()):
        splits = {member.split for member in members}
        if len(splits) <= 1:
            continue
        same_base_counts[key] = {
            split: sum(1 for member in members if member.split == split)
            for split in SPLIT_NAMES
            if any(member.split == split for member in members)
        }
        for member in members:
            if member.split in ("val", "test"):
                same_base_excluded[member.split].add(member.repo_path)

    subsets: dict[str, StrictSubset] = {}
    for split in ("val", "test"):
        excluded_paths = near_excluded[split] | same_base_excluded[split]
        excluded = tuple(
            sorted(
                (by_path[path] for path in excluded_paths),
                key=lambda record: record.repo_path,
            )
        )
        kept = tuple(
            record
            for record in index.splits[split]
            if record.repo_path not in excluded_paths
        )
        subsets[split] = StrictSubset(
            split=split,
            records=kept,
            excluded=excluded,
            near_duplicate_excluded=tuple(sorted(near_excluded[split])),
            same_base_excluded=tuple(sorted(same_base_excluded[split])),
        )

    return StrictSubsets(
        val=subsets["val"],
        test=subsets["test"],
        retained_pairs=tuple(sorted(retained_pairs)),
        straddling_pairs=tuple(sorted(straddling_pairs)),
        same_base_counts=same_base_counts,
    )


def dataset_report(index: DatasetIndex, strict: StrictSubsets | None = None) -> dict[str, Any]:
    report = dict(index.stats)
    if strict is not None:
        report["strict"] = strict.summary()
        report["ambiguous_images"] = sorted(
            record.repo_path
            for record in index.splits["train"]
            if record.is_ambiguous
        )
    return report


# --------------------------------------------------------------------------- #
# tf.data
# --------------------------------------------------------------------------- #
def steps_per_epoch(index: DatasetIndex, split: str, batch_size: int) -> int:
    if batch_size < 1:
        raise DatasetError("batch_size must be positive.")
    return math.ceil(len(index.records(split)) / batch_size)


def make_dataset(
    index: DatasetIndex,
    split: str,
    config: TrainingConfig,
    *,
    training: bool = False,
    batch_size: int | None = None,
) -> Any:
    """Build a ``tf.data.Dataset`` over the processed PNG cache.

    ``training=True`` enables shuffling and the train-only augmentation stack.
    Validation/test must be built with ``training=False`` (no shuffle, no
    augmentation). The decoded pixel contract is Phase 3: float32, 224×224×3,
    [0, 1].
    """
    records = index.records(split)
    if not records:
        raise DatasetError(f"Split {split!r} is empty.")
    if config.input.size != IMAGE_SIZE:
        raise DatasetError(
            f"Config input size {config.input.size} does not match the cache {IMAGE_SIZE}."
        )
    import tensorflow as tf

    from .runtime import augmentation_layers

    size = batch_size or config.stage_a.batch_size
    if size < 1:
        raise DatasetError("batch_size must be positive.")

    paths = [str(record.processed_path) for record in records]
    labels = [record.class_index for record in records]
    dataset = tf.data.Dataset.from_tensor_slices((paths, labels))

    if training:
        dataset = dataset.shuffle(
            buffer_size=len(records),
            seed=config.determinism.shuffle_seed,
            reshuffle_each_iteration=True,
        )

    dataset = dataset.map(
        _decode_and_one_hot,
        num_parallel_calls=tf.data.AUTOTUNE,
        deterministic=True,
    )

    if training:
        augmenter = augmentation_layers(config)
        dataset = dataset.map(
            lambda image, label: (
                tf.clip_by_value(augmenter(image, training=True), 0.0, 1.0),
                label,
            ),
            num_parallel_calls=tf.data.AUTOTUNE,
            deterministic=True,
        )

    return dataset.batch(size).prefetch(tf.data.AUTOTUNE)


def _decode_and_one_hot(path: Any, label: Any) -> tuple[Any, Any]:
    import tensorflow as tf

    payload = tf.io.read_file(path)
    image = tf.io.decode_png(payload, channels=3)
    image = tf.cast(image, tf.float32) / 255.0
    image.set_shape((IMAGE_SIZE[0], IMAGE_SIZE[1], 3))
    return image, tf.one_hot(label, len(CLASS_ORDER))


def benchmark_pipeline(
    index: DatasetIndex,
    config: TrainingConfig,
    *,
    split: str = "train",
    batches: int = 30,
    augment: bool = True,
    batch_size: int | None = None,
) -> dict[str, Any]:
    """Measure decode (+ optional augmentation) throughput and peak RSS.

    This is the data-side pilot. The full model pilot (which adds forward and
    backward passes) runs at the start of Phase 5.3 and uses this throughput as
    its input-pipeline budget.
    """
    if batches < 1:
        raise DatasetError("batches must be positive.")
    import time

    dataset = make_dataset(
        index, split, config, training=augment, batch_size=batch_size
    )
    iterator = iter(dataset)
    first = next(iterator)  # warm-up includes graph tracing / thread startup
    size = int(first[0].shape[0])

    images = 0
    start = time.perf_counter()
    measured = 0
    for _ in range(batches):
        try:
            batch = next(iterator)
        except StopIteration:
            iterator = iter(dataset)
            batch = next(iterator)
        images += int(batch[0].shape[0])
        measured += 1
    elapsed = time.perf_counter() - start
    peak = peak_rss_bytes()
    ips = images / elapsed if elapsed > 0 else 0.0
    total = len(index.records(split))

    result = {
        "split": split,
        "augmentation": augment,
        "batch_size": size,
        "batches_measured": measured,
        "images": images,
        "seconds": round(elapsed, 3),
        "images_per_second": round(ips, 1),
        "projected_epoch_seconds": round(total / ips, 1) if ips else None,
        "projected_epoch_minutes": round(total / ips / 60.0, 1) if ips else None,
        "peak_rss_bytes": peak,
        "peak_rss_human": format_bytes(peak),
        "batch_shape": list(batch[0].shape),
        "batch_dtype": batch[0].dtype.name,
    }
    return result
