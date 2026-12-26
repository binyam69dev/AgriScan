"""Focused tests for Phase 5 dataset preparation and near-duplicate evidence."""

from __future__ import annotations

import copy
import json
import os
import random
from pathlib import Path

import pytest
from PIL import Image

from ai_training.dataset.prepare import (
    ArtifactLock,
    DatasetPreparator,
    PreparationConfig,
    atomic_write_json,
    build_near_duplicate_pairs_artifact,
    build_near_duplicate_report,
    build_pair_records,
    derive_near_duplicate_summary,
    find_near_duplicate_pairs_from_hashes,
    generate_near_duplicate_artifacts_from_saved_metadata,
    load_dataset_maps,
    validate_near_duplicate_pairs_artifact,
    validate_near_duplicate_report,
    write_near_duplicate_artifacts,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_maps():
    assignments = {
        "data/raw/extracted/ClassA/a1.jpg": ("ClassA", "train"),
        "data/raw/extracted/ClassA/a2.jpg": ("ClassA", "validation"),
        "data/raw/extracted/ClassA/a3.jpg": ("ClassA", "test"),
        "data/raw/extracted/ClassB/b1.jpg": ("ClassB", "train"),
        "data/raw/extracted/ClassB/b2.jpg": ("ClassB", "validation"),
        "data/raw/extracted/ClassB/b3.jpg": ("ClassB", "test"),
    }
    manifest_by_path = {
        path: {"filepath": path, "class": class_name}
        for path, (class_name, _) in assignments.items()
    }
    split_by_path = {
        path: split_name for path, (_, split_name) in assignments.items()
    }
    return manifest_by_path, split_by_path


def _pair(file1, file2, class1, class2, split1, split2, distance):
    return {
        "file1": file1,
        "file2": file2,
        "class1": class1,
        "class2": class2,
        "split1": split1,
        "split2": split2,
        "distance": distance,
        "same_class": class1 == class2,
        "same_split": split1 == split2,
        "cross_split": split1 != split2,
    }


def _valid_pairs():
    a1 = "data/raw/extracted/ClassA/a1.jpg"
    a2 = "data/raw/extracted/ClassA/a2.jpg"
    a3 = "data/raw/extracted/ClassA/a3.jpg"
    b1 = "data/raw/extracted/ClassB/b1.jpg"
    b2 = "data/raw/extracted/ClassB/b2.jpg"
    pairs = [
        _pair(a1, a2, "ClassA", "ClassA", "train", "validation", 1),
        _pair(a1, a3, "ClassA", "ClassA", "train", "test", 2),
        _pair(a2, a3, "ClassA", "ClassA", "validation", "test", 3),
        _pair(b1, a1, "ClassB", "ClassA", "train", "train", 2),
        _pair(b1, b2, "ClassB", "ClassB", "train", "validation", 0),
        _pair(a1, b2, "ClassA", "ClassB", "train", "validation", 3),
    ]
    return sorted(pairs, key=lambda p: (p["file1"], p["file2"]))


def _brute_force_pairs(hashes, threshold):
    items = sorted(hashes.items())
    result = []
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            distance = (int(items[i][1], 2) ^ int(items[j][1], 2)).bit_count()
            if distance <= threshold:
                result.append(
                    {
                        "file1": items[i][0],
                        "file2": items[j][0],
                        "distance": distance,
                    }
                )
    return result


def _average_hash_of_image(image, hash_size):
    pixels = list(
        image.convert("L").resize((hash_size, hash_size), Image.LANCZOS).getdata()
    )
    average = sum(pixels) / len(pixels)
    return "".join("1" if p >= average else "0" for p in pixels)


def _average_hash_of_file(path, hash_size):
    with Image.open(path) as image:
        image.load()
        return _average_hash_of_image(image, hash_size)


def _write_random_image(path, seed, size=16):
    rng = random.Random(seed)
    data = bytes(rng.randrange(256) for _ in range(size * size))
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.frombytes("L", (size, size), data).save(path)
    return path


# ---------------------------------------------------------------------------
# Persistence, uniqueness, ordering, and detection
# ---------------------------------------------------------------------------


def test_pair_artifact_persistence_round_trip(tmp_path):
    manifest_by_path, split_by_path = _make_maps()
    pairs = _valid_pairs()
    artifact, report = write_near_duplicate_artifacts(
        pairs,
        hash_size=8,
        threshold=3,
        output_dir=str(tmp_path),
        manifest_by_path=manifest_by_path,
        split_by_path=split_by_path,
    )
    pairs_file = tmp_path / "near_duplicate_pairs.json"
    report_file = tmp_path / "near_duplicate_report.json"
    assert pairs_file.exists() and report_file.exists()
    assert not list(tmp_path.glob(".tmp-*"))

    saved_pairs = json.loads(pairs_file.read_text(encoding="utf-8"))
    saved_report = json.loads(report_file.read_text(encoding="utf-8"))
    assert saved_pairs == artifact
    assert saved_report == report
    assert saved_pairs["total_pairs"] == len(saved_pairs["pairs"]) == 6
    assert saved_report["total_pairs"] == saved_pairs["total_pairs"]
    assert len(saved_pairs["pairs"]) == len(pairs)
    for pair in saved_pairs["pairs"]:
        assert not os.path.isabs(pair["file1"])
        assert not os.path.isabs(pair["file2"])
    validate_near_duplicate_pairs_artifact(
        saved_pairs, manifest_by_path, split_by_path
    )
    validate_near_duplicate_report(
        saved_report, saved_pairs, manifest_by_path, split_by_path
    )


def test_detection_output_is_sorted_unique_and_deterministic():
    base = 0
    hashes = {
        "img_09": format(base, "064b"),
        "img_02": format(base ^ 0b1, "064b"),
        "img_07": format(base ^ 0b111, "064b"),
        "img_01": format(base ^ 0b1111, "064b"),
        "img_05": format((base ^ 0b111) ^ 0b1000, "064b"),
        "img_03": format(0x123456789ABCDEF0, "064b"),
    }
    first = find_near_duplicate_pairs_from_hashes(hashes, 8, 3)
    reversed_hashes = dict(reversed(list(hashes.items())))
    second = find_near_duplicate_pairs_from_hashes(reversed_hashes, 8, 3)
    assert first == second
    assert first == _brute_force_pairs(hashes, 3)
    keys = [(p["file1"], p["file2"]) for p in first]
    assert keys == sorted(keys)
    assert len(keys) == len(set(keys))
    assert all(p["file1"] < p["file2"] for p in first)
    assert all(p["distance"] <= 3 for p in first)


def test_pigeonhole_detection_matches_brute_force_exactly():
    rng = random.Random(20261225)
    hashes = {}
    for index in range(120):
        hashes[f"data/img_{index:03d}.jpg"] = format(
            rng.getrandbits(64), "064b"
        )
    base = rng.getrandbits(64)
    hashes["data/cluster_1.jpg"] = format(base, "064b")
    hashes["data/cluster_2.jpg"] = format(base ^ 0b1, "064b")
    hashes["data/cluster_3.jpg"] = format(base ^ 0b1000001, "064b")
    hashes["data/cluster_4.jpg"] = format(base ^ 0b111, "064b")
    for threshold in (0, 1, 2, 3):
        assert find_near_duplicate_pairs_from_hashes(
            hashes, 8, threshold
        ) == _brute_force_pairs(hashes, threshold)


def test_hash_configuration_and_threshold_semantics(tmp_path):
    assert PreparationConfig().near_duplicate_hash_size == 8
    assert PreparationConfig().near_duplicate_threshold == 3

    path = _write_random_image(tmp_path / "sample.png", 7)
    hash8 = _average_hash_of_file(path, 8)
    hash3 = _average_hash_of_file(path, 3)
    assert len(hash8) == 64
    assert len(hash3) == 9
    assert DatasetPreparator._compute_average_hash(str(path), 8) == hash8
    assert DatasetPreparator._compute_average_hash(str(path), 3) == hash3

    hashes = {
        "a": format(0, "064b"),
        "b": format(0b111, "064b"),  # distance exactly 3
        "c": format(0b1111, "064b"),  # distance 4 from a
    }
    assert find_near_duplicate_pairs_from_hashes(hashes, 8, 2) == [
        {"file1": "b", "file2": "c", "distance": 1}
    ]
    pairs3 = find_near_duplicate_pairs_from_hashes(hashes, 8, 3)
    assert {(p["file1"], p["file2"], p["distance"]) for p in pairs3} == {
        ("a", "b", 3),
        ("b", "c", 1),
    }


def test_preparator_run_uses_configured_hash_size(tmp_path):
    # Build synthetic images whose 8-bit near-duplicate set differs from the
    # 9-bit (hash_size=3) set that the previous buggy run() wiring produced.
    extracted = tmp_path / "extracted"
    rng = random.Random(4242)
    specs = []
    for index in range(16):
        data = bytes(rng.randrange(256) for _ in range(16 * 16))
        image = Image.frombytes("L", (16, 16), data)
        specs.append((f"ClassA" if index % 2 == 0 else "ClassB", f"img_{index:02d}.png", image))
    # Add an identical copy to guarantee a near-duplicate pair.
    specs.append((specs[0][0], "copy_00.png", specs[0][2]))

    expected8 = {}
    expected3 = {}
    paths = {}
    for class_name, filename, image in specs:
        class_dir = extracted / class_name
        class_dir.mkdir(parents=True, exist_ok=True)
        path = class_dir / filename
        image.save(path)
        key = str(path)
        paths[key] = path
        expected8[key] = _average_hash_of_file(path, 8)
        expected3[key] = _average_hash_of_file(path, 3)

    brute8 = _brute_force_pairs(expected8, 3)
    brute3 = _brute_force_pairs(expected3, 3)
    assert brute8 != brute3

    config = PreparationConfig()
    preparator = DatasetPreparator(config)
    result = preparator.run(str(extracted))

    actual_keys = {
        (p["file1"], p["file2"]) for p in result.near_duplicate_report
    }
    expected_keys = {(p["file1"], p["file2"]) for p in brute8}
    assert actual_keys == expected_keys
    assert actual_keys != {(p["file1"], p["file2"]) for p in brute3}
    expected_distances = {
        (p["file1"], p["file2"]): p["distance"] for p in brute8
    }
    for record in result.near_duplicate_report:
        assert (
            record["distance"]
            == expected_distances[(record["file1"], record["file2"])]
        )
    assert len(result.near_duplicate_report) == result.near_duplicate_pairs


# ---------------------------------------------------------------------------
# Summary reconciliation and validation failure coverage
# ---------------------------------------------------------------------------


def test_summary_reconciliation_and_class_pairs():
    manifest_by_path, split_by_path = _make_maps()
    pairs = _valid_pairs()
    artifact = build_near_duplicate_pairs_artifact(
        pairs, hash_size=8, threshold=3
    )
    summary = derive_near_duplicate_summary(pairs)
    validated = validate_near_duplicate_pairs_artifact(
        artifact, manifest_by_path, split_by_path
    )
    assert summary == validated
    assert summary["total_pairs"] == 6
    assert summary["same_split_pairs"] == 1
    assert summary["cross_split_pairs"] == 5
    assert summary["train_validation_pairs"] == 3
    assert summary["train_test_pairs"] == 1
    assert summary["validation_test_pairs"] == 1
    assert summary["same_class_pairs"] == 4
    assert summary["cross_class_pairs"] == 2
    assert summary["same_class_cross_split"] == 4
    assert summary["cross_class_cross_split"] == 1
    assert summary["hamming_distance_distribution"] == {
        "0": 1,
        "1": 1,
        "2": 2,
        "3": 2,
    }
    assert summary["cross_split_hamming_distance_distribution"] == {
        "0": 1,
        "1": 1,
        "2": 1,
        "3": 2,
    }
    assert summary["class_pair_breakdown"] == {
        "ClassA <-> ClassA": 3,
        "ClassA <-> ClassB": 2,
        "ClassB <-> ClassB": 1,
    }
    assert summary["cross_split_class_pair_breakdown"] == {
        "ClassA <-> ClassA": 3,
        "ClassA <-> ClassB": 1,
        "ClassB <-> ClassB": 1,
    }
    assert (
        summary["same_split_pairs"] + summary["cross_split_pairs"]
        == summary["total_pairs"]
    )
    assert (
        summary["train_validation_pairs"]
        + summary["train_test_pairs"]
        + summary["validation_test_pairs"]
        == summary["cross_split_pairs"]
    )
    assert (
        summary["same_class_pairs"] + summary["cross_class_pairs"]
        == summary["total_pairs"]
    )
    assert (
        summary["same_class_cross_split"]
        + summary["cross_class_cross_split"]
        == summary["cross_split_pairs"]
    )
    assert sum(summary["hamming_distance_distribution"].values()) == 6
    assert sum(summary["cross_split_hamming_distance_distribution"].values()) == 5
    assert sum(summary["class_pair_breakdown"].values()) == 6
    assert sum(summary["cross_split_class_pair_breakdown"].values()) == 5
    assert list(summary["class_pair_breakdown"]) == sorted(
        summary["class_pair_breakdown"]
    )


def test_empty_pairs_with_nonzero_total_fails_validation():
    manifest_by_path, split_by_path = _make_maps()
    artifact = build_near_duplicate_pairs_artifact(
        [], hash_size=8, threshold=3
    )
    assert artifact["total_pairs"] == 0
    assert artifact["pairs"] == []
    validate_near_duplicate_pairs_artifact(
        artifact, manifest_by_path, split_by_path
    )

    stale = copy.deepcopy(artifact)
    stale["total_pairs"] = 5
    with pytest.raises(ValueError, match="nonzero total_pairs"):
        validate_near_duplicate_pairs_artifact(
            stale, manifest_by_path, split_by_path
        )

    stale_report = build_near_duplicate_report(artifact)
    stale_report["total_pairs"] = 5
    with pytest.raises(ValueError):
        validate_near_duplicate_report(
            stale_report, artifact, manifest_by_path, split_by_path
        )


def test_validation_rejects_manifest_schema_and_classification_errors():
    manifest_by_path, split_by_path = _make_maps()
    artifact = build_near_duplicate_pairs_artifact(
        _valid_pairs(), hash_size=8, threshold=3
    )
    validate_near_duplicate_pairs_artifact(
        artifact, manifest_by_path, split_by_path
    )

    mutations = []

    missing = copy.deepcopy(artifact)
    del missing["pairs"][0]["split1"]
    mutations.append(missing)

    unknown = copy.deepcopy(artifact)
    unknown["pairs"][0]["file2"] = "data/raw/extracted/ClassA/nope.jpg"
    mutations.append(unknown)

    wrong_class = copy.deepcopy(artifact)
    wrong_class["pairs"][0]["class1"] = "OtherClass"
    mutations.append(wrong_class)

    wrong_split = copy.deepcopy(artifact)
    wrong_split["pairs"][0]["split1"] = "test"
    mutations.append(wrong_split)

    duplicate = copy.deepcopy(artifact)
    duplicate["pairs"].append(copy.deepcopy(duplicate["pairs"][0]))
    duplicate["total_pairs"] = len(duplicate["pairs"])
    mutations.append(duplicate)

    unsorted = copy.deepcopy(artifact)
    unsorted["pairs"] = list(reversed(unsorted["pairs"]))
    mutations.append(unsorted)

    bad_distance = copy.deepcopy(artifact)
    bad_distance["pairs"][0]["distance"] = 99
    mutations.append(bad_distance)

    bad_bool = copy.deepcopy(artifact)
    bad_bool["pairs"][0]["same_class"] = not bad_bool["pairs"][0]["same_class"]
    mutations.append(bad_bool)

    absolute = copy.deepcopy(artifact)
    absolute["pairs"][0]["file1"] = "C:/absolute/path.jpg"
    mutations.append(absolute)

    for mutated in mutations:
        with pytest.raises(ValueError):
            validate_near_duplicate_pairs_artifact(
                mutated, manifest_by_path, split_by_path
            )


def test_report_configuration_mismatch_is_rejected():
    manifest_by_path, split_by_path = _make_maps()
    artifact = build_near_duplicate_pairs_artifact(
        _valid_pairs(), hash_size=8, threshold=3
    )
    report = build_near_duplicate_report(artifact)
    validate_near_duplicate_report(
        report, artifact, manifest_by_path, split_by_path
    )

    wrong_hash_size = copy.deepcopy(report)
    wrong_hash_size["hash_size"] = 3
    with pytest.raises(ValueError, match="hash_size"):
        validate_near_duplicate_report(
            wrong_hash_size, artifact, manifest_by_path, split_by_path
        )

    wrong_total = copy.deepcopy(report)
    wrong_total["total_pairs"] = 1
    with pytest.raises(ValueError):
        validate_near_duplicate_report(
            wrong_total, artifact, manifest_by_path, split_by_path
        )

    bad_artifact_meta = copy.deepcopy(artifact)
    bad_artifact_meta["hash_size"] = 3
    with pytest.raises(ValueError):
        validate_near_duplicate_pairs_artifact(
            bad_artifact_meta, manifest_by_path, split_by_path
        )


def test_build_pair_records_uses_manifest_class_and_split():
    manifest_by_path, split_by_path = _make_maps()
    class_by_path = {
        path: record["class"] for path, record in manifest_by_path.items()
    }
    raw = [
        {
            "file1": "data/raw/extracted/ClassB/b1.jpg",
            "file2": "data/raw/extracted/ClassA/a2.jpg",
            "distance": 2,
        }
    ]
    records = build_pair_records(raw, class_by_path, split_by_path)
    assert records == [
        {
            "file1": "data/raw/extracted/ClassB/b1.jpg",
            "file2": "data/raw/extracted/ClassA/a2.jpg",
            "class1": "ClassB",
            "class2": "ClassA",
            "split1": "train",
            "split2": "validation",
            "distance": 2,
            "same_class": False,
            "same_split": False,
            "cross_split": True,
        }
    ]


# ---------------------------------------------------------------------------
# Atomic writes, locking, and targeted saved-metadata execution
# ---------------------------------------------------------------------------


def test_atomic_write_and_artifact_lock(tmp_path):
    target = tmp_path / "data.json"
    atomic_write_json(str(target), {"ok": True})
    assert json.loads(target.read_text(encoding="utf-8")) == {"ok": True}
    assert not list(tmp_path.glob(".tmp-*"))
    assert not list(tmp_path.glob(".*.tmp"))

    lock_path = tmp_path / ".preparation.lock"
    with ArtifactLock(str(tmp_path)):
        assert lock_path.exists()
        with pytest.raises(RuntimeError, match="artifact lock"):
            with ArtifactLock(str(tmp_path)):
                pass
    assert not lock_path.exists()

    with pytest.raises(RuntimeError):
        with ArtifactLock(str(tmp_path)):
            raise RuntimeError("boom")
    assert not lock_path.exists()


def test_targeted_generation_uses_existing_metadata_without_modifying_it(tmp_path):
    base_dir = tmp_path
    output_dir = tmp_path / "out"
    image_specs = []
    for index in range(10):
        rel = f"data/raw/extracted/ClassA/img_{index:02d}.png"
        path = base_dir / rel
        _write_random_image(path, 1000 + index)
        image_specs.append((rel, "ClassA"))
    # Include a duplicate-copy image so at least one pair is deterministic.
    copy_rel = "data/raw/extracted/ClassB/copy.png"
    copy_path = base_dir / copy_rel
    copy_path.parent.mkdir(parents=True, exist_ok=True)
    copy_path.write_bytes((base_dir / image_specs[0][0]).read_bytes())
    image_specs.append((copy_rel, "ClassB"))

    manifest = {
        "total_images": len(image_specs),
        "decodable_images": len(image_specs),
        "corrupt_images": 0,
        "images": [
            {"filepath": rel, "filename": os.path.basename(rel), "class": cls}
            for rel, cls in image_specs
        ],
    }
    split_for = {}
    names = ["train", "validation", "test"]
    for index, (rel, _) in enumerate(image_specs):
        split_for[rel] = names[index % 3]
    split_manifest = {
        "random_seed": 42,
        "train_ratio": 0.7,
        "val_ratio": 0.15,
        "test_ratio": 0.15,
        "group_based": True,
        "splits": {
            name: {
                "image_count": sum(1 for v in split_for.values() if v == name),
                "files": [rel for rel, s in split_for.items() if s == name],
            }
            for name in names
        },
    }
    manifest_path = base_dir / "manifest.json"
    split_path = base_dir / "split_manifest.json"
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    split_path.write_text(json.dumps(split_manifest), encoding="utf-8")
    manifest_before = manifest_path.read_bytes()
    split_before = split_path.read_bytes()

    hashes = {
        rel: _average_hash_of_file(base_dir / rel, 8)
        for rel, _ in image_specs
    }
    expected_pairs = _brute_force_pairs(hashes, 3)

    config = PreparationConfig()
    artifact, report = generate_near_duplicate_artifacts_from_saved_metadata(
        config,
        manifest_path=str(manifest_path),
        split_manifest_path=str(split_path),
        output_dir=str(output_dir),
        base_dir=str(base_dir),
    )
    assert manifest_path.read_bytes() == manifest_before
    assert split_path.read_bytes() == split_before
    assert artifact["hash_size"] == 8
    assert artifact["threshold"] == 3
    assert artifact["total_pairs"] == len(artifact["pairs"])
    assert [
        {"file1": p["file1"], "file2": p["file2"], "distance": p["distance"]}
        for p in artifact["pairs"]
    ] == expected_pairs
    assert report["total_pairs"] == artifact["total_pairs"] == len(expected_pairs)
    saved_pairs = json.loads(
        (output_dir / "near_duplicate_pairs.json").read_text(encoding="utf-8")
    )
    saved_report = json.loads(
        (output_dir / "near_duplicate_report.json").read_text(encoding="utf-8")
    )
    _, _, manifest_by_path, split_by_path = load_dataset_maps(
        str(manifest_path), str(split_path)
    )
    validate_near_duplicate_pairs_artifact(
        saved_pairs, manifest_by_path, split_by_path
    )
    validate_near_duplicate_report(
        saved_report, saved_pairs, manifest_by_path, split_by_path
    )


def test_saved_artifacts_end_to_end():
    repo_root = Path(__file__).resolve().parents[2]
    dataset_dir = repo_root / "ai_training" / "dataset"
    manifest_path = dataset_dir / "manifest.json"
    split_path = dataset_dir / "split_manifest.json"
    pairs_path = dataset_dir / "near_duplicate_pairs.json"
    report_path = dataset_dir / "near_duplicate_report.json"
    if not all(
        p.exists() for p in (manifest_path, split_path, pairs_path, report_path)
    ):
        pytest.skip("Prepared Phase 5 artifacts are not present")

    _, _, manifest_by_path, split_by_path = load_dataset_maps(
        str(manifest_path), str(split_path)
    )
    pairs_artifact = json.loads(pairs_path.read_text(encoding="utf-8"))
    report = json.loads(report_path.read_text(encoding="utf-8"))
    summary = validate_near_duplicate_pairs_artifact(
        pairs_artifact, manifest_by_path, split_by_path
    )
    validate_near_duplicate_report(
        report, pairs_artifact, manifest_by_path, split_by_path
    )
    assert pairs_artifact["hash_size"] == 8
    assert pairs_artifact["threshold"] == 3
    assert pairs_artifact["total_pairs"] == len(pairs_artifact["pairs"])
    assert summary["total_pairs"] == pairs_artifact["total_pairs"]
    assert report["total_pairs"] == summary["total_pairs"]
