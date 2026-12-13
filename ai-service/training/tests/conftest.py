"""Shared fixtures for the Phase 5 training tests.

The mini dataset is a 27-image, self-consistent fixture that exercises every
loader rule (six classes, a cross-class train group, a GHLB same-base straddle,
cross-split near-duplicates, a removed near-duplicate endpoint). It never
touches the real dataset.
"""

from __future__ import annotations

import csv
import hashlib
import sys
from dataclasses import dataclass
from pathlib import Path

import pytest
from PIL import Image

SERVICE_ROOT = Path(__file__).resolve().parents[2]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from training.config import (  # noqa: E402
    BINARY_BY_CLASS,
    CLASS_ORDER,
    TrainingConfig,
)
from training.data import (  # noqa: E402
    DatasetPaths,
    load_index,
    strict_subsets,
)


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "realdata: requires the prepared PlantVillage dataset (and TensorFlow "
        "for pipeline tests)",
    )


# --------------------------------------------------------------------------- #
# Mini dataset
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class MiniRecord:
    key: str
    repo_path: str
    local_path: str
    cls: str
    group: str
    split: str
    suffix: str


@dataclass(frozen=True)
class MiniDataset:
    root: Path
    paths: DatasetPaths
    records: dict[str, MiniRecord]
    near_pairs: tuple[tuple[str, str, str], ...]

    def path(self, key: str) -> str:
        return self.records[key].repo_path


SHORT = {name: name.split("___")[-1] for name in CLASS_ORDER}

_EXTRA_SPECS: tuple[tuple[str, str, str, str, str], ...] = (
    # key, split, class, suffix, group
    ("conflict_healthy", "train", "Tomato___healthy", "GH_HL Leaf 170.1.JPG", "GH_HL|KEY|170"),
    ("conflict_late", "train", "Tomato___Late_blight", "GH_HL Leaf 170.JPG", "GH_HL|KEY|170"),
    ("base_train", "train", "Tomato___Late_blight", "GHLB Leaf 1.JPG", "GHLB|KEY|1"),
    ("base_val", "val", "Tomato___Late_blight", "GHLB Leaf 1.1.JPG", "GHLB|KEY|1.1"),
    ("base_test", "test", "Tomato___Late_blight", "GHLB Leaf 1.2.JPG", "GHLB|KEY|1.2"),
    ("nd_train", "train", "Tomato___Septoria_leaf_spot", "ND 1.JPG", "nd|train|1"),
    ("nd_train_same", "train", "Tomato___Septoria_leaf_spot", "ND 1b.JPG", "nd|train|2"),
    ("nd_test", "test", "Tomato___Septoria_leaf_spot", "ND 2.JPG", "nd|test|1"),
    ("nd_only_test", "test", "Tomato___Septoria_leaf_spot", "ND 3.JPG", "nd|test|2"),
)

_REMOVED_NEAR_PARTNER = "raw/color/Tomato___healthy/removed___GONE.JPG"

_PROCESSED_FIELDS = [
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
]
_SPLIT_FIELDS = [
    "repo_path",
    "local_path",
    "cls",
    "binary_label",
    "group",
    "sha256",
    "bytes",
    "width",
    "height",
]
_NEAR_FIELDS = ["cluster_id", "image_a", "image_b", "hamming", "same_class", "same_group"]


def build_mini_dataset(root: Path) -> MiniDataset:
    paths = DatasetPaths(root)
    paths.manifests.mkdir(parents=True, exist_ok=True)
    paths.splits.mkdir(parents=True, exist_ok=True)
    paths.processed.mkdir(parents=True, exist_ok=True)

    specs: list[tuple[str, str, str, str, str]] = []
    for index, cls in enumerate(CLASS_ORDER):
        for split in ("train", "val", "test"):
            specs.append(
                (
                    f"{split}_{SHORT[cls]}",
                    split,
                    cls,
                    f"IMG {index}.JPG",
                    f"{split}|{SHORT[cls]}",
                )
            )
    specs.extend(_EXTRA_SPECS)

    processed_rows: list[dict[str, str]] = []
    split_rows: dict[str, list[dict[str, str]]] = {
        "train": [],
        "val": [],
        "test": [],
    }
    records: dict[str, MiniRecord] = {}
    names: set[str] = set()

    for index, (key, split, cls, suffix, group) in enumerate(specs):
        repo_path = (
            f"raw/color/{cls}/"
            f"{index:08d}-0000-0000-0000-{index:012d}___{suffix}"
        )
        local_path = (
            f"raw/plantvillage_color/{cls}/"
            f"{index:08d}-0000-0000-0000-{index:012d}___{suffix}"
        )
        sha = hashlib.sha256(f"{key}|{repo_path}|{i_salt(index)}".encode()).hexdigest()
        processed_name = f"{sha[:16]}.png"
        if processed_name in names:
            raise AssertionError("mini fixture SHA prefix collision")
        names.add(processed_name)

        png_path = paths.processed / processed_name
        color = ((index * 37) % 256, (index * 61) % 256, (index * 97) % 256)
        Image.new("RGB", (224, 224), color).save(png_path, format="PNG")
        png_bytes = png_path.stat().st_size

        processed_rows.append(
            {
                "sha256": sha,
                "processed_name": processed_name,
                "bytes": str(png_bytes),
                "width": "224",
                "height": "224",
                "mode": "RGB",
                "split": split,
                "cls": cls,
                "binary_label": BINARY_BY_CLASS[cls],
                "group": group,
                "repo_path": repo_path,
            }
        )
        split_rows[split].append(
            {
                "repo_path": repo_path,
                "local_path": local_path,
                "cls": cls,
                "binary_label": BINARY_BY_CLASS[cls],
                "group": group,
                "sha256": sha,
                "bytes": str(1000 + index),
                "width": "256",
                "height": "256",
            }
        )
        records[key] = MiniRecord(
            key=key,
            repo_path=repo_path,
            local_path=local_path,
            cls=cls,
            group=group,
            split=split,
            suffix=suffix,
        )

    _write_csv(paths.processed_csv, _PROCESSED_FIELDS, processed_rows)
    for split, rows in split_rows.items():
        rows.sort(key=lambda row: row["repo_path"])
        _write_csv(paths.split_csv(split), _SPLIT_FIELDS, rows)

    near_pairs = (
        ("ND0", records["nd_train"].repo_path, records["nd_test"].repo_path),
        ("ND1", records["nd_train"].repo_path, records["nd_train_same"].repo_path),
        ("ND2", records["nd_only_test"].repo_path, _REMOVED_NEAR_PARTNER),
    )
    _write_csv(
        paths.near_duplicates_csv,
        _NEAR_FIELDS,
        [
            {
                "cluster_id": cluster,
                "image_a": a,
                "image_b": b,
                "hamming": "4",
                "same_class": "True",
                "same_group": "False",
            }
            for cluster, a, b in near_pairs
        ],
    )
    return MiniDataset(root=root, paths=paths, records=records, near_pairs=near_pairs)


def i_salt(index: int) -> str:
    return f"salt-{index}"


def _write_csv(path: Path, fields: list[str], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


# --------------------------------------------------------------------------- #
# Fixtures
# --------------------------------------------------------------------------- #
@pytest.fixture()
def mini_dataset(tmp_path: Path) -> MiniDataset:
    return build_mini_dataset(tmp_path / "dataset")


@pytest.fixture()
def rewrite_csv():
    """Rewrite a CSV in place, applying ``mutate`` to every row."""

    def _rewrite(path: Path, mutate) -> None:
        with path.open(encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            fields = list(reader.fieldnames or [])
            rows = list(reader)
        for row in rows:
            mutate(row)
        with path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    return _rewrite


@pytest.fixture(scope="session")
def config() -> TrainingConfig:
    return TrainingConfig.load()


@pytest.fixture(scope="session")
def real_paths() -> DatasetPaths:
    paths = DatasetPaths.default()
    if not paths.processed_csv.is_file():
        pytest.skip("prepared PlantVillage dataset is not available")
    return paths


@pytest.fixture(scope="session")
def real_index(real_paths: DatasetPaths):
    return load_index(real_paths, verify_images="sample", verify_sources="none")


@pytest.fixture(scope="session")
def real_strict(real_index, real_paths: DatasetPaths):
    return strict_subsets(real_index, real_paths)
