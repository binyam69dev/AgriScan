"""Dataset preparation for AgriScan Phase 5.

Coordinates extraction verification, integrity validation,
SHA-256 hashing, exact duplicate detection, group-based splitting,
and artifact generation for the PlantVillage tomato leaf dataset.

The archive does not contain leaf-map.json, so biological leaf identity
cannot be verified. Grouping is based on exact SHA-256 duplicate
relationships only. Near-duplicate candidates are reported but not
automatically merged into groups, since cross-class near-duplicates
may represent genuinely different leaves that happen to look similar.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import tempfile
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from PIL import Image


NEAR_DUPLICATE_METHOD = "average_hash"
NEAR_DUPLICATE_ARTIFACT_SCHEMA_VERSION = 1
INTENDED_NEAR_DUPLICATE_HASH_SIZE = 8
INTENDED_NEAR_DUPLICATE_THRESHOLD = 3
PAIR_REQUIRED_FIELDS = (
    "file1",
    "file2",
    "class1",
    "class2",
    "split1",
    "split2",
    "distance",
    "same_class",
    "same_split",
    "cross_split",
)

SUMMARY_FIELDS = (
    "total_pairs",
    "same_split_pairs",
    "cross_split_pairs",
    "train_validation_pairs",
    "train_test_pairs",
    "validation_test_pairs",
    "same_class_pairs",
    "cross_class_pairs",
    "same_class_cross_split",
    "cross_class_cross_split",
    "hamming_distance_distribution",
    "cross_split_hamming_distance_distribution",
    "class_pair_breakdown",
    "cross_split_class_pair_breakdown",
)


@dataclass
class PreparationConfig:
    """Configuration for dataset preparation."""

    source_zip: str = "data/raw/data.zip"
    extracted_dir: str = "data/raw/extracted"
    output_dir: str = "ai_training/dataset"
    random_seed: int = 42
    train_ratio: float = 0.70
    val_ratio: float = 0.15
    test_ratio: float = 0.15
    near_duplicate_hash_size: int = INTENDED_NEAR_DUPLICATE_HASH_SIZE
    near_duplicate_threshold: int = INTENDED_NEAR_DUPLICATE_THRESHOLD  # Hamming distance threshold
    approved_classes: tuple[str, ...] = (
        "Bacterial_spot",
        "Early_blight",
        "Late_blight",
        "Leaf_Mold",
        "Septoria_leaf_spot",
        "healthy",
    )
    archive_revision: str = "9e97599868962bd0079b8db4b7f1efa9185fa1e7"
    archive_source: str = "https://huggingface.co/datasets/mohanty/PlantVillage"
    license: str = "CC BY-SA 3.0"
    attribution: str = (
        "Hughes, David P., Salathé, Marcel, and Mohanty, Sharada P. "
        "PlantVillage Dataset. Digital Epidemiology Lab, EPFL."
    )


@dataclass
class ImageRecord:
    """Record for a single image file."""

    filepath: str
    filename: str
    class_name: str
    file_size: int
    sha256: str
    decodable: bool
    width: int | None = None
    height: int | None = None
    mode: str | None = None
    format: str | None = None
    decode_error: str | None = None
    hash_error: str | None = None


@dataclass
class PreparationResult:
    """Result of dataset preparation."""

    config: PreparationConfig
    total_images: int
    decodable_images: int
    corrupt_images: int
    unique_hashes: int
    duplicate_groups: int
    extra_duplicate_copies: int
    near_duplicate_pairs: int
    groups: dict[str, list[str]]  # group_id -> list of filepaths
    split: dict[str, list[str]]   # split_name -> list of filepaths
    class_counts: dict[str, int]
    split_class_counts: dict[str, dict[str, int]]
    provenance: dict[str, Any]
    integrity_report: list[dict[str, Any]]
    duplicate_report: list[dict[str, Any]]
    near_duplicate_report: list[dict[str, Any]]
    leakage_report: dict[str, Any]
    reproducibility_report: dict[str, Any]


def _average_hash_for_file(filepath: str, hash_size: int = 8) -> str:
    """Compute an average hash for an image file.

    The image is converted to grayscale, resized to hash_size x hash_size
    with LANCZOS, and each pixel is compared to the mean pixel value to
    produce a binary hash string.
    """
    if not isinstance(hash_size, int) or isinstance(hash_size, bool) or hash_size <= 0:
        raise ValueError("hash_size must be a positive integer")
    with Image.open(filepath) as img:
        img = img.convert("L").resize((hash_size, hash_size), Image.LANCZOS)
        pixels = list(img.getdata())
        avg = sum(pixels) / len(pixels)
        return "".join("1" if p >= avg else "0" for p in pixels)


def find_near_duplicate_pairs_from_hashes(
    image_hashes: dict[str, str],
    hash_size: int = 8,
    threshold: int = 3,
) -> list[dict[str, Any]]:
    """Find all image pairs at Hamming distance <= threshold.

    Returns raw pair records ordered deterministically by (file1, file2).

    Uses exact pigeonhole block prescriptions: for threshold t, hashes are
    split into t + 1 blocks. Any pair with at most t differing bits must
    match exactly in at least one block, so only candidates sharing a block
    are compared with the full Hamming distance. No qualifying pair can be
    missed and no pair that fails the threshold is reported.
    """
    if not isinstance(hash_size, int) or isinstance(hash_size, bool) or hash_size <= 0:
        raise ValueError("hash_size must be a positive integer")
    if not isinstance(threshold, int) or isinstance(threshold, bool) or threshold < 0:
        raise ValueError("threshold must be a non-negative integer")

    bit_length = hash_size * hash_size
    items = sorted(image_hashes.items())
    for path, bits in items:
        if not isinstance(bits, str) or len(bits) != bit_length or set(bits) - {"0", "1"}:
            raise ValueError(
                f"Invalid average hash for {path!r}: expected {bit_length} binary bits"
            )

    int_hashes = [int(bits, 2) for _, bits in items]
    pairs: list[dict[str, Any]] = []

    if threshold >= bit_length:
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                distance = (int_hashes[i] ^ int_hashes[j]).bit_count()
                if distance <= threshold:
                    pairs.append(
                        {
                            "file1": items[i][0],
                            "file2": items[j][0],
                            "distance": distance,
                        }
                    )
        return pairs

    block_count = threshold + 1
    base, extra = divmod(bit_length, block_count)
    boundaries = [0]
    position = 0
    for block_index in range(block_count):
        position += base + (1 if block_index < extra else 0)
        boundaries.append(position)
    buckets: list[dict[str, list[int]]] = [
        defaultdict(list) for _ in range(block_count)
    ]
    signatures: list[tuple[str, ...]] = []
    for index, (_, bits) in enumerate(items):
        signature = tuple(
            bits[boundaries[b]:boundaries[b + 1]] for b in range(block_count)
        )
        signatures.append(signature)
        for b in range(block_count):
            buckets[b][signature[b]].append(index)

    for i in range(len(items)):
        candidates: set[int] = set()
        for b in range(block_count):
            candidates.update(buckets[b][signatures[i][b]])
        for j in sorted(candidates):
            if j <= i:
                continue
            distance = (int_hashes[i] ^ int_hashes[j]).bit_count()
            if distance <= threshold:
                pairs.append(
                    {
                        "file1": items[i][0],
                        "file2": items[j][0],
                        "distance": distance,
                    }
                )

    return pairs


def canonical_class_pair(class1: str, class2: str) -> str:
    """Return a canonical, consistently ordered class-pair label."""
    first, second = sorted((str(class1), str(class2)))
    return f"{first} <-> {second}"


def build_pair_records(
    raw_pairs: list[dict[str, Any]],
    class_by_path: dict[str, str],
    split_by_path: dict[str, str],
) -> list[dict[str, Any]]:
    """Attach class and split metadata to raw pair records.

    Records are ordered deterministically by (file1, file2).
    """
    records: list[dict[str, Any]] = []
    for raw in sorted(raw_pairs, key=lambda p: (p["file1"], p["file2"])):
        file1 = raw["file1"]
        file2 = raw["file2"]
        if file1 not in class_by_path:
            raise ValueError(f"Image not present in manifest: {file1}")
        if file2 not in class_by_path:
            raise ValueError(f"Image not present in manifest: {file2}")
        if file1 not in split_by_path:
            raise ValueError(f"Image not present in split manifest: {file1}")
        if file2 not in split_by_path:
            raise ValueError(f"Image not present in split manifest: {file2}")
        class1 = class_by_path[file1]
        class2 = class_by_path[file2]
        split1 = split_by_path[file1]
        split2 = split_by_path[file2]
        records.append(
            {
                "file1": file1,
                "file2": file2,
                "class1": class1,
                "class2": class2,
                "split1": split1,
                "split2": split2,
                "distance": raw["distance"],
                "same_class": class1 == class2,
                "same_split": split1 == split2,
                "cross_split": split1 != split2,
            }
        )
    return records


def derive_near_duplicate_summary(pairs: list[dict[str, Any]]) -> dict[str, Any]:
    """Derive every summary statistic directly from individual pair records."""
    total_pairs = len(pairs)
    same_split = 0
    cross_split = 0
    train_validation = 0
    train_test = 0
    validation_test = 0
    same_class_all = 0
    cross_class_all = 0
    same_class_cross = 0
    cross_class_cross = 0
    distance_distribution: dict[str, int] = defaultdict(int)
    cross_distance_distribution: dict[str, int] = defaultdict(int)
    class_pair_breakdown: dict[str, int] = defaultdict(int)
    cross_class_pair_breakdown: dict[str, int] = defaultdict(int)

    for pair in pairs:
        class1 = pair["class1"]
        class2 = pair["class2"]
        split1 = pair["split1"]
        split2 = pair["split2"]
        distance = pair["distance"]
        class_pair = canonical_class_pair(class1, class2)
        is_same_class = class1 == class2
        is_cross_split = split1 != split2

        distance_distribution[str(distance)] += 1
        class_pair_breakdown[class_pair] += 1
        if is_same_class:
            same_class_all += 1
        else:
            cross_class_all += 1

        if is_cross_split:
            cross_split += 1
            cross_distance_distribution[str(distance)] += 1
            cross_class_pair_breakdown[class_pair] += 1
            if is_same_class:
                same_class_cross += 1
            else:
                cross_class_cross += 1
            split_key = frozenset((split1, split2))
            if split_key == frozenset(("train", "validation")):
                train_validation += 1
            elif split_key == frozenset(("train", "test")):
                train_test += 1
            elif split_key == frozenset(("validation", "test")):
                validation_test += 1
            else:
                raise ValueError(
                    f"Unexpected cross-split combination: {split1!r} vs {split2!r}"
                )
        else:
            same_split += 1

    if cross_split != train_validation + train_test + validation_test:
        raise ValueError("Cross-split pair counts do not reconcile")

    return {
        "total_pairs": total_pairs,
        "same_split_pairs": same_split,
        "cross_split_pairs": cross_split,
        "train_validation_pairs": train_validation,
        "train_test_pairs": train_test,
        "validation_test_pairs": validation_test,
        "same_class_pairs": same_class_all,
        "cross_class_pairs": cross_class_all,
        "same_class_cross_split": same_class_cross,
        "cross_class_cross_split": cross_class_cross,
        "hamming_distance_distribution": {
            key: distance_distribution[key]
            for key in sorted(distance_distribution, key=lambda d: int(d))
        },
        "cross_split_hamming_distance_distribution": {
            key: cross_distance_distribution[key]
            for key in sorted(cross_distance_distribution, key=lambda d: int(d))
        },
        "class_pair_breakdown": {
            key: class_pair_breakdown[key] for key in sorted(class_pair_breakdown)
        },
        "cross_split_class_pair_breakdown": {
            key: cross_class_pair_breakdown[key]
            for key in sorted(cross_class_pair_breakdown)
        },
    }


def build_near_duplicate_pairs_artifact(
    pairs: list[dict[str, Any]],
    *,
    hash_size: int,
    threshold: int,
    method: str = NEAR_DUPLICATE_METHOD,
) -> dict[str, Any]:
    """Build the persisted pair artifact with summaries derived from pairs."""
    summary = derive_near_duplicate_summary(pairs)
    artifact: dict[str, Any] = {
        "schema_version": NEAR_DUPLICATE_ARTIFACT_SCHEMA_VERSION,
        "method": method,
        "hash_size": hash_size,
        "threshold": threshold,
    }
    artifact.update(summary)
    artifact["pairs"] = pairs
    return artifact


def build_near_duplicate_report(pairs_artifact: dict[str, Any]) -> dict[str, Any]:
    """Build the report artifact strictly from persisted pair records."""
    summary = derive_near_duplicate_summary(pairs_artifact["pairs"])
    report: dict[str, Any] = {
        "schema_version": pairs_artifact["schema_version"],
        "method": pairs_artifact["method"],
        "hash_size": pairs_artifact["hash_size"],
        "threshold": pairs_artifact["threshold"],
    }
    report.update(summary)
    report["note"] = (
        "Near-duplicate candidates are reported but NOT merged into groups, "
        "since cross-class and cross-split near-duplicates may represent "
        "genuinely different leaves that happen to look similar. The archive "
        "does not contain leaf-map.json, so biological leaf identity cannot "
        "be verified."
    )
    return report


def _is_relative_image_path(path: str) -> bool:
    if not isinstance(path, str) or not path:
        return False
    if os.path.isabs(path):
        return False
    if path.startswith(("/", "\\")):
        return False
    if len(path) >= 2 and path[1] == ":" and path[0].isalpha():
        return False
    return True


def validate_near_duplicate_pairs_artifact(
    artifact: dict[str, Any],
    manifest_by_path: dict[str, dict[str, Any]],
    split_by_path: dict[str, str],
    expected_hash_size: int = INTENDED_NEAR_DUPLICATE_HASH_SIZE,
    expected_threshold: int = INTENDED_NEAR_DUPLICATE_THRESHOLD,
) -> dict[str, Any]:
    """Validate pair artifact schema, records, manifest consistency, and summary.

    Returns the independently recomputed summary. Raises ValueError if any
    schema, record, metadata, uniqueness, ordering, or reconciliation check fails.
    """
    if not isinstance(artifact, dict):
        raise ValueError("Near-duplicate pairs artifact must be a JSON object")

    errors: list[str] = []
    if artifact.get("schema_version") != NEAR_DUPLICATE_ARTIFACT_SCHEMA_VERSION:
        errors.append(
            f"schema_version must be {NEAR_DUPLICATE_ARTIFACT_SCHEMA_VERSION}, "
            f"got {artifact.get('schema_version')!r}"
        )
    if artifact.get("method") != NEAR_DUPLICATE_METHOD:
        errors.append(
            f"method must be {NEAR_DUPLICATE_METHOD!r}, got {artifact.get('method')!r}"
        )
    hash_size = artifact.get("hash_size")
    threshold = artifact.get("threshold")
    if not isinstance(hash_size, int) or isinstance(hash_size, bool) or hash_size <= 0:
        errors.append(f"hash_size must be a positive integer, got {hash_size!r}")
        hash_size = None
    elif hash_size != expected_hash_size:
        errors.append(
            f"hash_size {hash_size} does not match intended configuration "
            f"({expected_hash_size})"
        )
    if not isinstance(threshold, int) or isinstance(threshold, bool) or threshold < 0:
        errors.append(f"threshold must be a non-negative integer, got {threshold!r}")
        threshold = None
    elif threshold != expected_threshold:
        errors.append(
            f"threshold {threshold} does not match intended configuration "
            f"({expected_threshold})"
        )
    if hash_size is not None and threshold is not None:
        bit_length = hash_size * hash_size
        if threshold > bit_length:
            errors.append(
                f"threshold {threshold} exceeds hash bit length {bit_length}"
            )
    else:
        bit_length = None

    pairs = artifact.get("pairs")
    if not isinstance(pairs, list):
        errors.append("pairs must be a JSON array")
        pairs = []

    total_pairs = artifact.get("total_pairs")
    if not isinstance(total_pairs, int) or isinstance(total_pairs, bool):
        errors.append(f"total_pairs must be an integer, got {total_pairs!r}")
    else:
        if total_pairs != len(pairs):
            errors.append(
                f"total_pairs ({total_pairs}) does not match persisted pair "
                f"record count ({len(pairs)})"
            )
        if total_pairs > 0 and len(pairs) == 0:
            errors.append(
                f"nonzero total_pairs ({total_pairs}) with an empty pair list"
            )

    seen_keys: set[tuple[str, str]] = set()
    previous_key: tuple[str, str] | None = None

    for index, pair in enumerate(pairs):
        prefix = f"pairs[{index}]"
        if not isinstance(pair, dict):
            errors.append(f"{prefix} must be an object")
            continue
        missing = [field for field in PAIR_REQUIRED_FIELDS if field not in pair]
        if missing:
            errors.append(f"{prefix} missing fields: {missing}")
            continue

        file1 = pair["file1"]
        file2 = pair["file2"]
        class1 = pair["class1"]
        class2 = pair["class2"]
        split1 = pair["split1"]
        split2 = pair["split2"]
        distance = pair["distance"]
        same_class = pair["same_class"]
        same_split = pair["same_split"]
        cross_split = pair["cross_split"]

        if not _is_relative_image_path(file1):
            errors.append(f"{prefix}.file1 must be a relative path, got {file1!r}")
        if not _is_relative_image_path(file2):
            errors.append(f"{prefix}.file2 must be a relative path, got {file2!r}")
        if file1 == file2:
            errors.append(f"{prefix} references the same image twice: {file1!r}")

        key = (file1, file2)
        if key in seen_keys:
            errors.append(f"{prefix} is a duplicate pair: {key!r}")
        seen_keys.add(key)
        if previous_key is not None and key < previous_key:
            errors.append(
                f"{prefix} pair ordering is not deterministic/sorted: "
                f"{key!r} follows {previous_key!r}"
            )
        previous_key = key

        record1 = manifest_by_path.get(file1)
        if record1 is None:
            errors.append(f"{prefix}.file1 not found in manifest: {file1!r}")
        else:
            if record1.get("class") != class1:
                errors.append(
                    f"{prefix}.class1 {class1!r} does not match manifest "
                    f"class {record1.get('class')!r} for {file1!r}"
                )
        record2 = manifest_by_path.get(file2)
        if record2 is None:
            errors.append(f"{prefix}.file2 not found in manifest: {file2!r}")
        else:
            if record2.get("class") != class2:
                errors.append(
                    f"{prefix}.class2 {class2!r} does not match manifest "
                    f"class {record2.get('class')!r} for {file2!r}"
                )

        assigned_split1 = split_by_path.get(file1)
        if assigned_split1 is None:
            errors.append(f"{prefix}.file1 not found in split manifest: {file1!r}")
        elif assigned_split1 != split1:
            errors.append(
                f"{prefix}.split1 {split1!r} does not match split manifest "
                f"assignment {assigned_split1!r} for {file1!r}"
            )
        assigned_split2 = split_by_path.get(file2)
        if assigned_split2 is None:
            errors.append(f"{prefix}.file2 not found in split manifest: {file2!r}")
        elif assigned_split2 != split2:
            errors.append(
                f"{prefix}.split2 {split2!r} does not match split manifest "
                f"assignment {assigned_split2!r} for {file2!r}"
            )

        if not isinstance(distance, int) or isinstance(distance, bool):
            errors.append(f"{prefix}.distance must be an integer, got {distance!r}")
        else:
            if distance < 0 or (bit_length is not None and distance > bit_length):
                errors.append(f"{prefix}.distance out of range: {distance}")
            if threshold is not None and distance > threshold:
                errors.append(
                    f"{prefix}.distance {distance} exceeds threshold {threshold}"
                )

        for field_name, value in (
            ("same_class", same_class),
            ("same_split", same_split),
            ("cross_split", cross_split),
        ):
            if not isinstance(value, bool):
                errors.append(f"{prefix}.{field_name} must be a boolean")
        if same_class is not (class1 == class2):
            errors.append(f"{prefix}.same_class disagrees with class labels")
        if same_split is not (split1 == split2):
            errors.append(f"{prefix}.same_split disagrees with split labels")
        if cross_split is not (split1 != split2):
            errors.append(f"{prefix}.cross_split disagrees with split labels")

    derived_summary: dict[str, Any] | None = None
    try:
        derived_summary = derive_near_duplicate_summary(pairs)
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Could not derive summary from pair records: {exc}")

    if derived_summary is not None:
        for field in SUMMARY_FIELDS:
            if artifact.get(field) != derived_summary[field]:
                errors.append(
                    f"Summary field {field!r} does not match recomputed value "
                    f"from pair records"
                )

    if errors:
        shown = errors[:20]
        suffix = (
            f"\n... and {len(errors) - len(shown)} more error(s)"
            if len(errors) > len(shown)
            else ""
        )
        raise ValueError(
            "Invalid near-duplicate pairs artifact:\n- "
            + "\n- ".join(shown)
            + suffix
        )

    assert derived_summary is not None
    return derived_summary


def validate_near_duplicate_report(
    report: dict[str, Any],
    pairs_artifact: dict[str, Any],
    manifest_by_path: dict[str, dict[str, Any]],
    split_by_path: dict[str, str],
    expected_hash_size: int = INTENDED_NEAR_DUPLICATE_HASH_SIZE,
    expected_threshold: int = INTENDED_NEAR_DUPLICATE_THRESHOLD,
) -> dict[str, Any]:
    """Validate report schema/configuration and exact reconciliation with pairs."""
    derived_summary = validate_near_duplicate_pairs_artifact(
        pairs_artifact,
        manifest_by_path,
        split_by_path,
        expected_hash_size=expected_hash_size,
        expected_threshold=expected_threshold,
    )
    errors: list[str] = []
    if not isinstance(report, dict):
        raise ValueError("Near-duplicate report must be a JSON object")
    for field in ("schema_version", "method", "hash_size", "threshold"):
        if report.get(field) != pairs_artifact.get(field):
            errors.append(
                f"Report metadata {field!r} ({report.get(field)!r}) does not "
                f"match pair artifact ({pairs_artifact.get(field)!r})"
            )
    for field in SUMMARY_FIELDS:
        if report.get(field) != derived_summary[field]:
            errors.append(
                f"Report field {field!r} does not match pair artifact summary"
            )
    if errors:
        raise ValueError(
            "Invalid near-duplicate report:\n- " + "\n- ".join(errors)
        )
    return derived_summary


def load_dataset_maps(
    manifest_path: str, split_manifest_path: str
) -> tuple[dict[str, Any], dict[str, Any], dict[str, dict[str, Any]], dict[str, str]]:
    """Load and cross-check saved manifest and split manifest metadata."""
    with open(manifest_path, "r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    with open(split_manifest_path, "r", encoding="utf-8") as handle:
        split_document = json.load(handle)

    images = manifest.get("images")
    if not isinstance(images, list):
        raise ValueError("Manifest must contain an images array")
    manifest_by_path: dict[str, dict[str, Any]] = {}
    for image in images:
        filepath = image.get("filepath")
        if not _is_relative_image_path(filepath):
            raise ValueError(f"Manifest contains invalid relative path: {filepath!r}")
        if filepath in manifest_by_path:
            raise ValueError(f"Manifest contains duplicate filepath: {filepath!r}")
        if not image.get("class"):
            raise ValueError(f"Manifest image missing class: {filepath!r}")
        manifest_by_path[filepath] = image
    if manifest.get("total_images") != len(manifest_by_path):
        raise ValueError(
            "Manifest total_images does not match number of image records"
        )

    splits = split_document.get("splits")
    if not isinstance(splits, dict):
        raise ValueError("Split manifest must contain a splits object")
    split_by_path: dict[str, str] = {}
    for split_name in ("train", "validation", "test"):
        if split_name not in splits:
            raise ValueError(f"Split manifest missing split: {split_name}")
    for split_name, info in splits.items():
        files = info.get("files")
        if not isinstance(files, list):
            raise ValueError(f"Split {split_name!r} missing files array")
        if info.get("image_count") != len(files):
            raise ValueError(
                f"Split {split_name!r} image_count does not match files length"
            )
        for filepath in files:
            if filepath in split_by_path:
                raise ValueError(
                    f"Image assigned to multiple splits: {filepath!r}"
                )
            split_by_path[filepath] = split_name

    if set(manifest_by_path) != set(split_by_path):
        missing_from_split = sorted(set(manifest_by_path) - set(split_by_path))
        missing_from_manifest = sorted(set(split_by_path) - set(manifest_by_path))
        raise ValueError(
            "Manifest and split manifest image sets differ: "
            f"{len(missing_from_split)} not in splits, "
            f"{len(missing_from_manifest)} not in manifest"
        )
    return manifest, split_document, manifest_by_path, split_by_path


def atomic_write_json(path: str, data: Any) -> None:
    """Write JSON atomically via a temporary file and os.replace."""
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    fd, temporary_path = tempfile.mkstemp(
        prefix=".tmp-", suffix=".json", dir=directory
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        with open(temporary_path, "r", encoding="utf-8") as handle:
            json.load(handle)
        os.replace(temporary_path, path)
    except Exception:
        try:
            if os.path.exists(temporary_path):
                os.unlink(temporary_path)
        except OSError:
            pass
        raise


class ArtifactLock:
    """Exclusive lock preventing concurrent preparation artifact writes."""

    def __init__(self, output_dir: str, lock_name: str = ".preparation.lock"):
        self.output_dir = output_dir
        self.lock_path = os.path.join(output_dir, lock_name)
        self._fd: int | None = None

    def __enter__(self) -> "ArtifactLock":
        os.makedirs(self.output_dir, exist_ok=True)
        try:
            self._fd = os.open(
                self.lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY
            )
        except FileExistsError as exc:
            raise RuntimeError(
                "Another Phase 5 preparation run holds the artifact lock: "
                f"{self.lock_path}"
            ) from exc
        try:
            os.write(self._fd, str(os.getpid()).encode("utf-8"))
        except Exception:
            os.close(self._fd)
            self._fd = None
            try:
                os.unlink(self.lock_path)
            except OSError:
                pass
            raise
        return self

    def __exit__(self, exc_type: Any, exc: Any, traceback: Any) -> bool:
        if self._fd is not None:
            os.close(self._fd)
            self._fd = None
        try:
            os.unlink(self.lock_path)
        except FileNotFoundError:
            pass
        return False


def write_near_duplicate_artifacts(
    pairs: list[dict[str, Any]],
    *,
    hash_size: int,
    threshold: int,
    output_dir: str,
    manifest_by_path: dict[str, dict[str, Any]],
    split_by_path: dict[str, str],
    method: str = NEAR_DUPLICATE_METHOD,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Build, validate, and atomically write pair and report artifacts."""
    artifact = build_near_duplicate_pairs_artifact(
        pairs, hash_size=hash_size, threshold=threshold, method=method
    )
    validate_near_duplicate_pairs_artifact(
        artifact, manifest_by_path, split_by_path
    )
    report = build_near_duplicate_report(artifact)
    validate_near_duplicate_report(
        report, artifact, manifest_by_path, split_by_path
    )
    atomic_write_json(
        os.path.join(output_dir, "near_duplicate_pairs.json"), artifact
    )
    atomic_write_json(
        os.path.join(output_dir, "near_duplicate_report.json"), report
    )
    return artifact, report


def generate_near_duplicate_artifacts_from_saved_metadata(
    config: PreparationConfig,
    *,
    manifest_path: str,
    split_manifest_path: str,
    output_dir: str,
    base_dir: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run near-duplicate detection against existing prepared dataset metadata.

    Uses the existing manifest and split manifest unchanged, computes fresh
    average hashes from the existing prepared images only, persists every
    detected pair record, and derives all summaries from those records.
    """
    _, _, manifest_by_path, split_by_path = load_dataset_maps(
        manifest_path, split_manifest_path
    )
    hash_size = config.near_duplicate_hash_size
    threshold = config.near_duplicate_threshold
    image_hashes: dict[str, str] = {}
    hash_errors: list[tuple[str, str]] = []
    for filepath in sorted(manifest_by_path):
        actual_path = (
            os.path.join(base_dir, filepath) if base_dir is not None else filepath
        )
        try:
            image_hashes[filepath] = _average_hash_for_file(actual_path, hash_size)
        except Exception as exc:  # noqa: BLE001
            hash_errors.append((filepath, str(exc)))
    if hash_errors:
        preview = hash_errors[:5]
        raise RuntimeError(
            f"Failed to compute average hashes for {len(hash_errors)} image(s): "
            f"{preview}"
        )

    raw_pairs = find_near_duplicate_pairs_from_hashes(
        image_hashes, hash_size=hash_size, threshold=threshold
    )
    class_by_path = {
        filepath: record["class"]
        for filepath, record in manifest_by_path.items()
    }
    pairs = build_pair_records(raw_pairs, class_by_path, split_by_path)
    return write_near_duplicate_artifacts(
        pairs,
        hash_size=hash_size,
        threshold=threshold,
        output_dir=output_dir,
        manifest_by_path=manifest_by_path,
        split_by_path=split_by_path,
    )


class DatasetPreparator:
    """Prepares and verifies the Phase 5 dataset."""

    def __init__(self, config: PreparationConfig | None = None):
        self.config = config or PreparationConfig()
        self.records: list[ImageRecord] = []
        self.hash_to_files: dict[str, list[ImageRecord]] = defaultdict(list)
        self.groups: dict[str, list[str]] = {}
        self.split: dict[str, list[str]] = {}
        self._record_by_path: dict[str, ImageRecord] = {}

    # ------------------------------------------------------------------
    # Step 1: Inventory and integrity
    # ------------------------------------------------------------------

    def inventory_and_verify(self, extracted_dir: str) -> None:
        """Inventory all extracted images, compute SHA-256 hashes,
        and verify image decoding."""
        self.records = []

        for class_name in sorted(os.listdir(extracted_dir)):
            class_dir = os.path.join(extracted_dir, class_name)
            if not os.path.isdir(class_dir):
                continue

            for filename in sorted(os.listdir(class_dir)):
                filepath = os.path.join(class_dir, filename)
                record = self._inventory_one(filepath, class_name, filename)
                self.records.append(record)
                self._record_by_path[record.filepath] = record
                self.hash_to_files[record.sha256].append(record)

    def _inventory_one(self, filepath: str, class_name: str, filename: str) -> ImageRecord:
        file_size = os.path.getsize(filepath)

        # SHA-256 hash
        sha256 = hashlib.sha256()
        hash_error = None
        try:
            with open(filepath, "rb") as f:
                while True:
                    chunk = f.read(65536)
                    if not chunk:
                        break
                    sha256.update(chunk)
            file_hash = sha256.hexdigest()
        except Exception as exc:  # noqa: BLE001
            file_hash = ""
            hash_error = str(exc)

        # Image decoding
        decodable = False
        width = height = None
        mode = fmt = None
        decode_error = None
        try:
            with Image.open(filepath) as img:
                img.load()
                decodable = True
                width = img.width
                height = img.height
                mode = img.mode
                fmt = img.format
        except Exception as exc:  # noqa: BLE001
            decode_error = str(exc)

        return ImageRecord(
            filepath=filepath,
            filename=filename,
            class_name=class_name,
            file_size=file_size,
            sha256=file_hash,
            decodable=decodable,
            width=width,
            height=height,
            mode=mode,
            format=fmt,
            decode_error=decode_error,
            hash_error=hash_error,
        )

    # ------------------------------------------------------------------
    # Step 2: Exact duplicate detection and grouping
    # ------------------------------------------------------------------

    def find_exact_duplicates(self) -> dict[str, list[ImageRecord]]:
        """Return hash -> list of records for hashes with duplicates."""
        return {
            h: files
            for h, files in self.hash_to_files.items()
            if len(files) > 1
        }

    # ------------------------------------------------------------------
    # Step 2b: Near-duplicate detection (average hash)
    # ------------------------------------------------------------------

    @staticmethod
    def _compute_average_hash(filepath: str, hash_size: int = 8) -> str:
        """Compute an average hash for an image file."""
        return _average_hash_for_file(filepath, hash_size)

    @staticmethod
    def _hamming_distance(h1: str, h2: str) -> int:
        """Compute the Hamming distance between two equal-length bit strings."""
        return sum(c1 != c2 for c1, c2 in zip(h1, h2))

    def compute_average_hashes(
        self, extracted_dir: str, hash_size: int = 8
    ) -> dict[str, str]:
        """Compute average hash for every image in extracted_dir.

        Returns a dict mapping filepath -> hash string.
        """
        hashes: dict[str, str] = {}
        for class_name in sorted(os.listdir(extracted_dir)):
            class_dir = os.path.join(extracted_dir, class_name)
            if not os.path.isdir(class_dir):
                continue
            for filename in sorted(os.listdir(class_dir)):
                filepath = os.path.join(class_dir, filename)
                try:
                    h = self._compute_average_hash(filepath, hash_size)
                    hashes[filepath] = h
                except Exception:
                    # Skip images that cannot be hashed
                    continue
        return hashes

    def find_near_duplicates(
        self, extracted_dir: str, hash_size: int = 8, threshold: int = 3
    ) -> list[dict[str, Any]]:
        """Find near-duplicate image pairs using average hash.

        Returns a list of dicts, each containing:
          - file1, file2: filepaths
          - class1, class2: class names
          - distance: Hamming distance
        """
        image_hashes: dict[str, str] = self.compute_average_hashes(
            extracted_dir, hash_size
        )

        # Build a lookup from filepath to record for class lookup
        record_by_path: dict[str, ImageRecord] = {
            record.filepath: record for record in self.records
        }

        raw_pairs = find_near_duplicate_pairs_from_hashes(
            image_hashes, hash_size=hash_size, threshold=threshold
        )
        pairs: list[dict[str, Any]] = []
        for raw in raw_pairs:
            f1, f2 = raw["file1"], raw["file2"]
            r1 = record_by_path.get(f1)
            r2 = record_by_path.get(f2)
            if r1 is None or r2 is None:
                continue
            pairs.append(
                {
                    "file1": f1,
                    "file2": f2,
                    "class1": r1.class_name,
                    "class2": r2.class_name,
                    "distance": raw["distance"],
                }
            )
        return pairs

    def generate_near_duplicate_pair_report(
        self, pairs: list[dict[str, Any]]
    ) -> list[dict[str, Any]]:
        """Convert raw pair data into structured records with class and
        split assignments derived from the current manifest/split state."""
        class_by_path = {
            record.filepath: record.class_name for record in self.records
        }
        split_by_path: dict[str, str] = {}
        for split_name, filepaths in self.split.items():
            for filepath in filepaths:
                split_by_path[filepath] = split_name
        return build_pair_records(pairs, class_by_path, split_by_path)

    def _split_for_path(self, filepath: str) -> str | None:
        """Return the split name for a given filepath, or None if not found."""
        for split_name, filepaths in self.split.items():
            if filepath in filepaths:
                return split_name
        return None

    def build_groups(self) -> None:
        """Build groups from exact SHA-256 duplicate relationships.

        Each unique hash that appears more than once forms a group.
        Singleton hashes (unique images) form their own single-member
        groups for splitting purposes.
        """
        duplicate_hashes = self.find_exact_duplicates()

        group_id = 0
        self.groups = {}

        # Groups for duplicates
        for hash_val, files in sorted(duplicate_hashes.items()):
            group_id_str = f"group_{group_id:05d}"
            self.groups[group_id_str] = [f.filepath for f in files]
            group_id += 1

        # Groups for unique images (single-member)
        for hash_val, files in sorted(self.hash_to_files.items()):
            if len(files) == 1:
                group_id_str = f"group_{group_id:05d}"
                self.groups[group_id_str] = [files[0].filepath]
                group_id += 1

    # ------------------------------------------------------------------
    # Step 3: Group-based split
    # ------------------------------------------------------------------

    def split_groups(self, seed: int | None = None) -> None:
        """Split groups into train/validation/test using the recorded seed.

        Groups are kept intact - no group or hash crosses split boundaries.
        """
        if seed is None:
            seed = self.config.random_seed

        rng = random.Random(seed)

        # Get all group IDs and shuffle
        group_ids = list(self.groups.keys())
        rng.shuffle(group_ids)

        total_groups = len(group_ids)
        train_count = int(total_groups * self.config.train_ratio)
        val_count = int(total_groups * self.config.val_ratio)
        # Test gets the remainder

        train_ids = group_ids[:train_count]
        val_ids = group_ids[train_count : train_count + val_count]
        test_ids = group_ids[train_count + val_count :]

        self.split = {
            "train": [],
            "validation": [],
            "test": [],
        }

        for gid in train_ids:
            self.split["train"].extend(self.groups[gid])
        for gid in val_ids:
            self.split["validation"].extend(self.groups[gid])
        for gid in test_ids:
            self.split["test"].extend(self.groups[gid])

    # ------------------------------------------------------------------
    # Step 4: Leakage verification
    # ------------------------------------------------------------------

    def verify_leakage(self) -> dict[str, Any]:
        """Verify no hash or group appears in multiple splits."""
        split_hashes: dict[str, set[str]] = {
            "train": set(),
            "validation": set(),
            "test": set(),
        }

        # Build hash -> set of splits mapping
        hash_splits: dict[str, set[str]] = defaultdict(set)
        for split_name, filepaths in self.split.items():
            for filepath in filepaths:
                record = self._find_record(filepath)
                if record:
                    hash_splits[record.sha256].add(split_name)
                    split_hashes[split_name].add(record.sha256)

        # Find hashes in multiple splits
        cross_split_hashes = {
            h: splits for h, splits in hash_splits.items() if len(splits) > 1
        }

        # Find groups in multiple splits
        group_splits: dict[str, set[str]] = defaultdict(set)
        path_to_group: dict[str, str] = {}
        for gid, members in self.groups.items():
            for filepath in members:
                path_to_group[filepath] = gid
        for split_name, filepaths in self.split.items():
            for filepath in filepaths:
                gid = path_to_group.get(filepath)
                if gid is not None:
                    group_splits[gid].add(split_name)

        cross_split_groups = {
            gid: splits for gid, splits in group_splits.items() if len(splits) > 1
        }

        # Split overlap (shared hashes between splits)
        split_overlaps = {}
        split_names = ["train", "validation", "test"]
        for i, s1 in enumerate(split_names):
            for s2 in split_names[i + 1:]:
                overlap = split_hashes[s1] & split_hashes[s2]
                if overlap:
                    split_overlaps[f"{s1}_vs_{s2}"] = len(overlap)

        return {
            "cross_split_hashes": len(cross_split_hashes),
            "cross_split_groups": len(cross_split_groups),
            "cross_split_hash_details": {
                h: sorted(splits) for h, splits in cross_split_hashes.items()
            },
            "cross_split_group_details": {
                gid: sorted(splits) for gid, splits in cross_split_groups.items()
            },
            "split_overlaps": split_overlaps,
            "leakage_free": len(cross_split_hashes) == 0 and len(cross_split_groups) == 0,
        }

    def _find_record(self, filepath: str) -> ImageRecord | None:
        record = self._record_by_path.get(filepath)
        if record is not None:
            return record
        for candidate in self.records:
            if candidate.filepath == filepath:
                return candidate
        return None

    # ------------------------------------------------------------------
    # Step 5: Class distribution
    # ------------------------------------------------------------------

    def compute_class_counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        for record in self.records:
            counts[record.class_name] = counts.get(record.class_name, 0) + 1
        return counts

    def compute_split_class_counts(self) -> dict[str, dict[str, int]]:
        result: dict[str, dict[str, int]] = {}
        for split_name, filepaths in self.split.items():
            counts: dict[str, int] = {}
            for filepath in filepaths:
                record = self._find_record(filepath)
                if record:
                    counts[record.class_name] = counts.get(record.class_name, 0) + 1
            result[split_name] = counts
        return result

    # ------------------------------------------------------------------
    # Step 6: Reproducibility verification
    # ------------------------------------------------------------------

    def verify_reproducibility(self) -> dict[str, Any]:
        """Verify that running the split again with the same seed
        produces the same result."""
        # Save current split
        original_split = {
            name: list(files) for name, files in self.split.items()
        }

        # Rebuild groups and split with same seed
        self.build_groups()
        self.split_groups(seed=self.config.random_seed)

        # Compare
        matches = True
        for name in ["train", "validation", "test"]:
            if sorted(original_split[name]) != sorted(self.split[name]):
                matches = False
                break

        return {
            "seed": self.config.random_seed,
            "reproducible": matches,
            "total_groups": len(self.groups),
            "split_sizes": {name: len(files) for name, files in self.split.items()},
        }

    # ------------------------------------------------------------------
    # Step 7: Generate reports
    # ------------------------------------------------------------------

    def generate_integrity_report(self) -> list[dict[str, Any]]:
        return [
            {
                "filepath": r.filepath,
                "filename": r.filename,
                "class": r.class_name,
                "file_size": r.file_size,
                "sha256": r.sha256,
                "decodable": r.decodable,
                "width": r.width,
                "height": r.height,
                "mode": r.mode,
                "format": r.format,
                "decode_error": r.decode_error,
                "hash_error": r.hash_error,
            }
            for r in self.records
        ]

    def generate_duplicate_report(self) -> list[dict[str, Any]]:
        duplicate_hashes = self.find_exact_duplicates()
        report = []
        for hash_val, files in sorted(duplicate_hashes.items()):
            report.append({
                "sha256": hash_val,
                "file_count": len(files),
                "classes": sorted(set(f.class_name for f in files)),
                "files": [
                    {
                        "filepath": f.filepath,
                        "filename": f.filename,
                        "class": f.class_name,
                    }
                    for f in files
                ],
            })
        return report

    def generate_provenance(self) -> dict[str, Any]:
        return {
            "dataset": "PlantVillage tomato leaf images",
            "source": self.config.archive_source,
            "revision": self.config.archive_revision,
            "license": self.config.license,
            "attribution": self.config.attribution,
            "archive_file": self.config.source_zip,
            "extracted_dir": self.config.extracted_dir,
            "preparation_date": datetime.now(timezone.utc).isoformat(),
            "classes": sorted(self.config.approved_classes),
            "excluded_classes": [
                "Tomato___Target_Spot",
                "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
                "Tomato___Tomato_mosaic_virus",
                "Tomato___Spider_mites Two-spotted_spider_mite",
            ],
            "notes": (
                "Archive does not contain leaf-map.json. Biological leaf "
                "identity cannot be verified. Grouping is based on exact "
                "SHA-256 duplicate relationships only. Near-duplicate "
                "candidates are reported but not merged into groups."
            ),
        }

    def run(
        self,
        extracted_dir: str,
        seed: int | None = None,
    ) -> PreparationResult:
        """Run the full preparation pipeline."""
        if seed is None:
            seed = self.config.random_seed

        # Step 1: Inventory and verify
        self.inventory_and_verify(extracted_dir)

        decodable = sum(1 for r in self.records if r.decodable)
        corrupt = sum(1 for r in self.records if not r.decodable)

        # Step 2: Find duplicates and build groups
        duplicate_hashes = self.find_exact_duplicates()
        extra_copies = sum(len(f) - 1 for f in duplicate_hashes.values())
        self.build_groups()

        # Step 3: Split
        self.split_groups(seed=seed)

        # Step 4: Verify leakage
        leakage_report = self.verify_leakage()

        # Step 5: Class counts
        class_counts = self.compute_class_counts()
        split_class_counts = self.compute_split_class_counts()

        # Step 6: Reproducibility
        reproducibility_report = self.verify_reproducibility()

        # Step 7: Reports
        integrity_report = self.generate_integrity_report()
        duplicate_report = self.generate_duplicate_report()
        provenance = self.generate_provenance()

        # Step 8: Near-duplicate detection
        near_duplicate_pairs_list = self.find_near_duplicates(
            extracted_dir,
            hash_size=self.config.near_duplicate_hash_size,
            threshold=self.config.near_duplicate_threshold,
        )
        near_duplicate_report = self.generate_near_duplicate_pair_report(
            near_duplicate_pairs_list
        )
        near_duplicate_pairs = len(near_duplicate_pairs_list)

        return PreparationResult(
            config=self.config,
            total_images=len(self.records),
            decodable_images=decodable,
            corrupt_images=corrupt,
            unique_hashes=len(self.hash_to_files),
            duplicate_groups=len(duplicate_hashes),
            extra_duplicate_copies=extra_copies,
            near_duplicate_pairs=near_duplicate_pairs,
            groups=self.groups,
            split=self.split,
            class_counts=class_counts,
            split_class_counts=split_class_counts,
            provenance=provenance,
            integrity_report=integrity_report,
            duplicate_report=duplicate_report,
            near_duplicate_report=near_duplicate_report,
            leakage_report=leakage_report,
            reproducibility_report=reproducibility_report,
        )
