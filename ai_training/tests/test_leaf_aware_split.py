"""Focused tests for the Phase 5 Issue B1 leaf-aware split proposal."""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from functools import lru_cache
from pathlib import Path

import pytest

from ai_training.proposals.leaf_aware_split import propose_leaf_aware_split as proposal


REPO_ROOT = Path(__file__).resolve().parents[2]
PROPOSAL_DIR = REPO_ROOT / "ai_training" / "proposals" / "leaf_aware_split"
ACCEPTED_DIR = REPO_ROOT / "ai_training" / "dataset"

SPLITS = ("train", "validation", "test")
CLASSES = proposal.CANONICAL_CLASSES
SPLIT_NAME_SET = set(SPLITS)
CLASS_NAME_SET = set(CLASSES)

ACCEPTED_HASHES = {
    "manifest.json": "76c4ff28f243296f518e84c19114658f8863ff8a2de618f70263f1a0e4b5be94",
    "split_manifest.json": "8271a17418134b8575d033f20b3be8017130f582b23f959dbcdaf3075a3c775e",
    "near_duplicate_pairs.json": "e5d7083a08ed9293e0c36d0af166200d3562d2464a30277096f94fecc16bdff7",
    "leaf_map_snapshot.json": "3b4b253683c6911744959a3870a92509b1faa1ee34e9f8585e21d0fe6337a25b",
}

DETERMINISTIC_PROPOSAL_FILES = (
    "proposed_split_manifest.json",
    "leaf_groups.json",
    "cross_split_verified_leaf_groups.json",
    "comparison_report.json",
    "comparison_report.md",
)


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _load_bundle() -> dict:
    manifest = _read_json(ACCEPTED_DIR / "manifest.json")
    split_manifest = _read_json(ACCEPTED_DIR / "split_manifest.json")
    pairs = _read_json(ACCEPTED_DIR / "near_duplicate_pairs.json")
    report = _read_json(PROPOSAL_DIR / "comparison_report.json")
    proposed = _read_json(PROPOSAL_DIR / "proposed_split_manifest.json")
    leaf_groups = _read_json(PROPOSAL_DIR / "leaf_groups.json")
    crossing = _read_json(PROPOSAL_DIR / "cross_split_verified_leaf_groups.json")

    manifest_by_path = {record["filepath"]: record for record in manifest["images"]}
    current_split_of = {
        filepath: split_name
        for split_name in SPLITS
        for filepath in split_manifest["splits"][split_name]["files"]
    }
    return {
        "manifest": manifest,
        "split_manifest": split_manifest,
        "pairs": pairs,
        "report": report,
        "proposed": proposed,
        "leaf_groups": leaf_groups,
        "crossing": crossing,
        "manifest_by_path": manifest_by_path,
        "current_split_of": current_split_of,
    }


def _split_of(split_manifest: dict) -> dict[str, str]:
    return {
        filepath: split_name
        for split_name in SPLITS
        for filepath in split_manifest["splits"][split_name]["files"]
    }


def _near_duplicate_counts(pair_records: list[dict], split_of: dict[str, str]) -> dict:
    counts = Counter()
    for pair in pair_records:
        split1 = split_of[pair["file1"]]
        split2 = split_of[pair["file2"]]
        counts["total_pairs"] += 1
        same_class = pair["class1"] == pair["class2"]
        if same_class:
            counts["same_class_pairs"] += 1
        else:
            counts["cross_class_pairs"] += 1
        if split1 == split2:
            counts["same_split_pairs"] += 1
            continue
        counts["cross_split_pairs"] += 1
        split_key = tuple(sorted((split1, split2)))
        counts[
            {
                frozenset(("train", "validation")): "train_validation_pairs",
                frozenset(("train", "test")): "train_test_pairs",
                frozenset(("validation", "test")): "validation_test_pairs",
            }[frozenset(split_key)]
        ] += 1
        if same_class:
            counts["same_class_cross_split"] += 1
        else:
            counts["cross_class_cross_split"] += 1
    return dict(counts)


# ---------------------------------------------------------------------------
# Source mapping and accepted input validation
# ---------------------------------------------------------------------------


def test_pinned_snapshot_and_accepted_inputs_are_unchanged():
    for name, expected_hash in ACCEPTED_HASHES.items():
        if name == "leaf_map_snapshot.json":
            path = PROPOSAL_DIR / name
        else:
            path = ACCEPTED_DIR / name
        assert _sha256_file(path) == expected_hash

    report = _load_bundle()["report"]
    assert report["proposal_only"] is True
    assert report["status"] == "proposed_pending_owner_approval"
    assert report["source"]["source_hashes"] == {
        "manifest.json": ACCEPTED_HASHES["manifest.json"],
        "split_manifest.json": ACCEPTED_HASHES["split_manifest.json"],
        "near_duplicate_pairs.json": ACCEPTED_HASHES["near_duplicate_pairs.json"],
        "leaf_map_snapshot.json": ACCEPTED_HASHES["leaf_map_snapshot.json"],
    }

    manifest_validation = report["manifest_validation"]
    assert manifest_validation["total_images"] == 9350
    assert manifest_validation["unique_filepaths"] == 9350
    assert manifest_validation["all_files_exist"] is True
    assert manifest_validation["all_class_directories_match"] is True
    assert manifest_validation["all_filenames_match_basename"] is True
    assert manifest_validation["decodable_images"] == 9350
    assert manifest_validation["corrupt_images"] == 0
    assert manifest_validation["metadata_summary"] == {
        "dimensions": {"256x256": 9350},
        "formats": {"JPEG": 9350},
        "modes": {"RGB": 9350},
    }
    assert manifest_validation["classes"] == {
        "Bacterial_spot": 2127,
        "Early_blight": 1000,
        "Late_blight": 1909,
        "Leaf_Mold": 952,
        "Septoria_leaf_spot": 1771,
        "healthy": 1591,
    }
    assert manifest_validation["unique_sha256"] == 9336
    assert manifest_validation["exact_duplicate_groups"] == 14
    assert manifest_validation["exact_duplicate_files"] == 28
    assert manifest_validation["exact_duplicate_groups_all_same_class"] is True


def test_leaf_map_mapping_validation_counts_and_modes():
    validation = _load_bundle()["report"]["mapping_validation"]
    assert validation["source_revision"] == (
        "9e97599868962bd0079b8db4b7f1efa9185fa1e7"
    )
    assert validation["source_path"] == "leaf_grouping/leaf-map.json"
    assert validation["snapshot_bytes"] == 2429879
    assert validation["snapshot_sha256"] == ACCEPTED_HASHES["leaf_map_snapshot.json"]
    assert validation["entries"] == 40328
    assert validation["all_keys_lowercase_trimmed"] is True
    assert validation["all_values_nonempty_string_lists"] is True
    assert validation["suggestion_length_distribution"] == {
        "1": 38156,
        "2": 2152,
        "3": 20,
    }

    assert validation["mapping_modes"] == {
        "single": 6676,
        "multi_class_match": 321,
        "multi_no_class_match": 0,
        "missing": 2353,
    }
    assert validation["mapped_images"] == 6997
    assert validation["unresolved_images"] == 2353
    assert validation["mapped_percent"] == 74.83
    assert validation["unresolved_percent"] == 25.17
    assert validation["mapped_by_class"] == {
        "Bacterial_spot": 2127,
        "Early_blight": 999,
        "Late_blight": 920,
        "Leaf_Mold": 952,
        "Septoria_leaf_spot": 1000,
        "healthy": 999,
    }
    assert validation["unresolved_by_class"] == {
        "Bacterial_spot": 0,
        "Early_blight": 1,
        "Late_blight": 989,
        "Leaf_Mold": 0,
        "Septoria_leaf_spot": 771,
        "healthy": 592,
    }
    assert validation["multi_suggestion_list_lengths_encountered"] == {"2": 321}
    assert validation["multi_suggestion_class_match_counts"] == {"1": 321}
    assert validation["class_prefix_mismatches"] == 0
    assert validation["empty_image_identifiers"] == 0
    assert validation["distinct_mapped_leaf_ids"] == 1750
    assert validation["mapped_leaf_groups_size_distribution"] == {
        "3": 3,
        "4": 1747,
    }
    assert validation["mapped_leaf_ids_multi_class"] == 0
    assert validation["fallback_distinct_ids"] == 2339
    assert validation["fallback_shared_ids"] == 14
    assert validation["fallback_shared_ids_all_same_class"] is True
    assert validation["fallback_shared_ids_all_within_one_current_split"] is True
    assert validation["exact_duplicate_groups_among_unresolved"] == 14
    assert validation["exact_duplicate_groups_share_fallback_id"] is True
    assert validation["exact_duplicate_groups_share_single_fallback_group"] is True
    assert len(validation["fallback_shared_id_details"]) == 14
    for detail in validation["fallback_shared_id_details"]:
        assert detail["image_count"] == 2
        assert len(detail["classes"]) == 1
        assert len(detail["current_splits"]) == 1


def test_leaf_resolution_rules_match_pinned_loader():
    leaf_map = {
        "leaf a": ["Tomato___healthy:::1"],
        "shared leaf": [
            "Tomato___Early_blight:::2",
            "Tomato___Late_blight:::3",
        ],
        "ambiguous leaf": [
            "Potato___healthy:::9",
            "Pepper___healthy:::10",
        ],
    }

    single = proposal.resolve_leaf_identity(
        "uuid___Leaf A_final_masked.JPG", "healthy", leaf_map
    )
    assert single["mapping_mode"] == "single"
    assert single["resolved_leaf_id"] == "Tomato___healthy:::1"
    assert single["fallback_id"] is None

    matched = proposal.resolve_leaf_identity(
        "uuid___Shared Leaf copy.jpg", "Late_blight", leaf_map
    )
    assert matched["mapping_mode"] == "multi_class_match"
    assert matched["resolved_leaf_id"] == "Tomato___Late_blight:::3"
    assert matched["suggestion_count"] == 2
    assert matched["matching_suggestions"] == 1

    missing = proposal.resolve_leaf_identity(
        "uuid___Mystery Leaf.JPG", "Early_blight", leaf_map
    )
    assert missing["mapping_mode"] == "missing"
    assert missing["resolved_leaf_id"] is None
    assert missing["fallback_id"] == "fallback_Mystery Leaf"

    no_match = proposal.resolve_leaf_identity(
        "uuid___Ambiguous Leaf.png", "healthy", leaf_map
    )
    assert no_match["mapping_mode"] == "multi_no_class_match"
    assert no_match["resolved_leaf_id"] is None
    assert no_match["fallback_id"] == "fallback_Ambiguous Leaf"

    assert proposal.derive_image_identifier(
        "uuid___Leaf A_final_masked.JPG"
    ) == "Leaf A"


# ---------------------------------------------------------------------------
# Verified cross-split groups, group integrity, and unresolved handling
# ---------------------------------------------------------------------------


def test_verified_leaf_groups_crossing_current_splits():
    bundle = _load_bundle()
    crossing = bundle["crossing"]
    summary = crossing["summary"]
    assert summary == {
        "verified_leaf_groups_total": 1750,
        "verified_leaf_images_total": 6997,
        "crossing_groups": 1320,
        "crossing_images": 5278,
        "within_one_split_groups": 430,
        "split_combination_counts": {
            "train+test": 480,
            "train+validation": 504,
            "train+validation+test": 323,
            "validation+test": 13,
        },
    }
    assert len(crossing["groups"]) == 1320
    assert sum(group["image_count"] for group in crossing["groups"]) == 5278
    assert len({group["group_id"] for group in crossing["groups"]}) == 1320

    verified_groups = [
        group
        for group in bundle["leaf_groups"]["groups"]
        if group["group_basis"] == "verified_leaf"
    ]
    assert len(verified_groups) == 1750
    crossing_ids = {group["group_id"] for group in crossing["groups"]}
    recomputed_crossing = {
        group["group_id"]
        for group in verified_groups
        if len(group["current_splits"]) > 1
    }
    assert crossing_ids == recomputed_crossing

    for group in crossing["groups"]:
        assert group["group_id"] == f"leaf::{group['leaf_id']}"
        assert group["class"] in CLASS_NAME_SET
        assert group["leaf_id"].startswith(
            proposal.ARCHIVE_CLASS_BY_CANONICAL[group["class"]] + ":::"
        )
        assert len(group["current_splits"]) >= 2
        assert set(group["current_splits"]) <= SPLIT_NAME_SET
        assert set(group["current_splits"]) == set(group["current_files_by_split"])
        assert sum(group["current_split_counts"].values()) == group["image_count"]
        assert sum(
            len(files) for files in group["current_files_by_split"].values()
        ) == group["image_count"]
        assert group["proposed_split"] in SPLIT_NAME_SET

    combo_counts = Counter(
        "+".join(
            split_name
            for split_name in SPLITS
            if split_name in group["current_splits"]
        )
        for group in crossing["groups"]
    )
    assert dict(combo_counts) == summary["split_combination_counts"]


def test_proposed_split_keeps_all_atomic_groups_intact():
    bundle = _load_bundle()
    groups = bundle["leaf_groups"]["groups"]
    proposed_split_of = _split_of(bundle["proposed"])

    assert len(groups) == 4089
    assert Counter(group["group_basis"] for group in groups) == {
        "verified_leaf": 1750,
        "unresolved_exact_hash": 14,
        "unresolved_singleton": 2325,
    }
    assert sum(group["image_count"] for group in groups) == 9350
    assert len({group["group_id"] for group in groups}) == len(groups)

    member_paths = []
    for group in groups:
        assert group["class"] in CLASS_NAME_SET
        assert group["proposed_split"] in SPLIT_NAME_SET
        assert group["image_count"] == len(group["filepaths"])
        assert group["filepaths"] == sorted(group["filepaths"])
        member_splits = {
            proposed_split_of[filepath] for filepath in group["filepaths"]
        }
        assert len(member_splits) == 1
        assert member_splits == {group["proposed_split"]}
        if group["group_basis"] == "verified_leaf":
            assert group["biological_identity_status"] == "source_map_mapped"
            assert group["resolved_leaf_id"] is not None
            assert group["group_id"] == f"leaf::{group['resolved_leaf_id']}"
            assert group["fallback_ids"] == []
        else:
            assert group["biological_identity_status"] == "unresolved"
            assert group["resolved_leaf_id"] is None
            assert group["fallback_ids"]
            assert all(
                fallback_id.startswith("fallback_")
                for fallback_id in group["fallback_ids"]
            )
            assert len(group["fallback_ids"]) == 1
        member_paths.extend(group["filepaths"])

    assert len(member_paths) == len(set(member_paths)) == 9350
    assert set(member_paths) == set(bundle["manifest_by_path"])

    current_integrity = bundle["report"]["comparison"]["current_seed_42_split"][
        "group_integrity"
    ]
    proposed_integrity = bundle["report"]["comparison"][
        "proposed_leaf_aware_split"
    ]["group_integrity"]
    assert current_integrity["verified_leaf"]["groups_crossing_splits"] == 1320
    assert current_integrity["all_atomic_groups_crossing_splits"] == 1320
    assert proposed_integrity["verified_leaf"]["groups_crossing_splits"] == 0
    assert proposed_integrity["unresolved_exact_hash"]["groups_crossing_splits"] == 0
    assert proposed_integrity["all_atomic_groups_crossing_splits"] == 0
    assert proposed_integrity["all_atomic_groups_total"] == 4089
    assert proposed_integrity["verified_leaf_groups_intact"] is True
    assert proposed_integrity["all_groups_intact"] is True


def test_unresolved_images_remain_explicit_and_exact_hash_grouped():
    bundle = _load_bundle()
    groups = bundle["leaf_groups"]["groups"]
    manifest_by_path = bundle["manifest_by_path"]

    unresolved_groups = [
        group
        for group in groups
        if group["biological_identity_status"] == "unresolved"
    ]
    unresolved_images = [
        filepath
        for group in unresolved_groups
        for filepath in group["filepaths"]
    ]
    assert len(unresolved_images) == len(set(unresolved_images)) == 2353

    unresolved_exact = [
        group
        for group in unresolved_groups
        if group["group_basis"] == "unresolved_exact_hash"
    ]
    unresolved_singletons = [
        group
        for group in unresolved_groups
        if group["group_basis"] == "unresolved_singleton"
    ]
    assert len(unresolved_exact) == 14
    assert len(unresolved_singletons) == 2325
    for group in unresolved_exact:
        assert group["image_count"] == 2
        hashes = {
            manifest_by_path[filepath]["sha256"]
            for filepath in group["filepaths"]
        }
        assert len(hashes) == 1
        assert group["group_id"] == f"unresolved_exact_hash::{next(iter(hashes))}"
    for group in unresolved_singletons:
        assert group["image_count"] == 1
    for group in unresolved_groups:
        assert len({manifest_by_path[path]["class"] for path in group["filepaths"]}) == 1
        assert len({manifest_by_path[path]["sha256"] for path in group["filepaths"]}) == (
            1 if group["group_basis"] == "unresolved_exact_hash" else len(group["filepaths"])
        )

    summary = bundle["report"]["unresolved_images"]
    assert summary["total"] == 2353
    assert summary["percent"] == 25.17
    assert summary["by_class"] == {
        "Bacterial_spot": 0,
        "Early_blight": 1,
        "Late_blight": 989,
        "Leaf_Mold": 0,
        "Septoria_leaf_spot": 771,
        "healthy": 592,
    }
    assert summary["fallback_distinct_ids"] == 2339
    assert summary["fallback_shared_ids"] == 14
    assert summary["fallback_shared_ids_all_same_class"] is True
    assert summary["fallback_shared_ids_all_within_one_current_split"] is True
    assert summary["exact_hash_groups_among_unresolved"] == 14
    assert summary["singleton_groups"] == 2325
    assert summary["multi_suggestion_images_mapped_by_class_match"] == 321
    assert summary["multi_suggestion_images_unresolved_no_class_match"] == 0
    assert "unresolved" in summary["note"].lower()
    assert "fallback" in summary["note"].lower()
    assert bundle["report"]["strategy"]["fallback_ids_used_as_biological_identity"] is False


# ---------------------------------------------------------------------------
# Split coverage, class preservation, and balance
# ---------------------------------------------------------------------------


def test_proposed_split_coverage_and_manifest_schema():
    bundle = _load_bundle()
    proposed = bundle["proposed"]
    manifest_paths = set(bundle["manifest_by_path"])
    accepted_split_manifest = bundle["split_manifest"]

    assert proposed["schema_version"] == 1
    assert proposed["proposal_only"] is True
    assert proposed["status"] == "proposed_pending_owner_approval"
    assert proposed["random_seed"] == 42
    assert proposed["train_ratio"] == 0.70
    assert proposed["val_ratio"] == 0.15
    assert proposed["test_ratio"] == 0.15
    assert proposed["group_based"] is True
    assert proposed["source_revision"] == (
        "9e97599868962bd0079b8db4b7f1efa9185fa1e7"
    )
    assert proposed["source_manifest_sha256"] == ACCEPTED_HASHES["manifest.json"]
    assert proposed["source_split_manifest_sha256"] == ACCEPTED_HASHES[
        "split_manifest.json"
    ]
    assert proposed["source_near_duplicate_pairs_sha256"] == ACCEPTED_HASHES[
        "near_duplicate_pairs.json"
    ]
    assert proposed["leaf_map_snapshot_sha256"] == ACCEPTED_HASHES[
        "leaf_map_snapshot.json"
    ]
    assert set(proposed["splits"]) == SPLIT_NAME_SET
    assert set(proposed["class_distribution"]) == SPLIT_NAME_SET

    all_proposed_paths = []
    split_sets = {}
    for split_name in SPLITS:
        files = proposed["splits"][split_name]["files"]
        assert proposed["splits"][split_name]["image_count"] == len(files)
        assert files == sorted(files)
        split_sets[split_name] = set(files)
        assert len(split_sets[split_name]) == len(files)
        all_proposed_paths.extend(files)
    assert len(all_proposed_paths) == len(set(all_proposed_paths)) == 9350
    assert set(all_proposed_paths) == manifest_paths
    assert split_sets["train"].isdisjoint(split_sets["validation"])
    assert split_sets["train"].isdisjoint(split_sets["test"])
    assert split_sets["validation"].isdisjoint(split_sets["test"])

    # Backslash filepath strings from the accepted manifest are preserved.
    assert all("\\" in path for path in all_proposed_paths)
    assert all(path in manifest_paths for path in all_proposed_paths)

    # Accepted split manifest is still the unchanged seed-42 baseline.
    assert accepted_split_manifest["random_seed"] == 42
    assert accepted_split_manifest["splits"]["train"]["image_count"] == 6546
    assert accepted_split_manifest["splits"]["validation"]["image_count"] == 1401
    assert accepted_split_manifest["splits"]["test"]["image_count"] == 1403

    report = bundle["report"]
    proposed_coverage = report["comparison"]["proposed_leaf_aware_split"][
        "image_coverage"
    ]
    assert proposed_coverage == {
        "manifest_images": 9350,
        "assigned_images": 9350,
        "missing_images": 0,
        "extra_images": 0,
        "duplicate_assignments": 0,
        "pairwise_split_overlaps": {
            "train_validation": 0,
            "train_test": 0,
            "validation_test": 0,
        },
        "all_images_assigned_exactly_once": True,
    }
    assert report["comparison"]["current_seed_42_split"]["image_coverage"][
        "all_images_assigned_exactly_once"
    ] is True


def test_proposed_split_preserves_classes_and_balance():
    bundle = _load_bundle()
    proposed = bundle["proposed"]
    manifest_by_path = bundle["manifest_by_path"]
    report = bundle["report"]
    comparison = report["comparison"]
    class_totals = Counter(
        record["class"] for record in bundle["manifest"]["images"]
    )

    recomputed_distribution = {
        split_name: Counter(
            manifest_by_path[filepath]["class"]
            for filepath in proposed["splits"][split_name]["files"]
        )
        for split_name in SPLITS
    }
    for split_name in SPLITS:
        assert proposed["class_distribution"][split_name] == {
            class_name: recomputed_distribution[split_name][class_name]
            for class_name in CLASSES
        }
        assert set(proposed["class_distribution"][split_name]) == CLASS_NAME_SET
        assert all(
            proposed["class_distribution"][split_name][class_name] > 0
            for class_name in CLASSES
        )
        assert comparison["proposed_leaf_aware_split"]["class_distribution"][
            split_name
        ] == proposed["class_distribution"][split_name]
    for class_name in CLASSES:
        assert (
            sum(
                proposed["class_distribution"][split_name][class_name]
                for split_name in SPLITS
            )
            == class_totals[class_name]
        )

    assert comparison["class_targets"] == proposed["class_split_targets"]
    assert comparison["class_targets"] == {
        "Bacterial_spot": {"train": 1489, "validation": 319, "test": 319},
        "Early_blight": {"train": 700, "validation": 150, "test": 150},
        "Late_blight": {"train": 1336, "validation": 287, "test": 286},
        "Leaf_Mold": {"train": 666, "validation": 143, "test": 143},
        "Septoria_leaf_spot": {"train": 1240, "validation": 266, "test": 265},
        "healthy": {"train": 1114, "validation": 239, "test": 238},
    }
    deviations = []
    for class_name in CLASSES:
        for split_name in SPLITS:
            actual = comparison["proposed_leaf_aware_split"]["class_distribution"][
                split_name
            ][class_name]
            deviation = actual - comparison["class_targets"][class_name][split_name]
            assert (
                comparison["class_target_deviations"][class_name][split_name]
                == deviation
            )
            deviations.append(deviation)
    assert max(abs(value) for value in deviations) == 2
    assert comparison["class_balance"] == {
        "max_abs_deviation": 2,
        "min_deviation": -2,
        "max_deviation": 2,
        "sum_abs_deviation": 20,
    }
    assert comparison["proposed_leaf_aware_split"]["sizes"] == {
        "train": 6545,
        "validation": 1407,
        "test": 1398,
    }
    assert comparison["proposed_leaf_aware_split"]["percentages"] == {
        "train": 70.0,
        "validation": 15.05,
        "test": 14.95,
    }
    for class_name in CLASSES:
        class_row = comparison["per_class_counts"][class_name]
        assert set(class_row["current"]) == SPLIT_NAME_SET
        assert set(class_row["proposed"]) == SPLIT_NAME_SET
        assert class_row["proposed"] == {
            split_name: proposed["class_distribution"][split_name][class_name]
            for split_name in SPLITS
        }
        assert class_row["target"] == comparison["class_targets"][class_name]
    for split_name in SPLITS:
        split_row = comparison["per_split_counts"][split_name]
        assert split_row["current"] == len(
            bundle["split_manifest"]["splits"][split_name]["files"]
        )
        assert split_row["proposed"] == len(
            proposed["splits"][split_name]["files"]
        )
        assert split_row["delta_proposed_minus_current"] == (
            split_row["proposed"] - split_row["current"]
        )


# ---------------------------------------------------------------------------
# Exact-hash and near-duplicate leakage comparison
# ---------------------------------------------------------------------------


def test_exact_hash_and_near_duplicate_leakage_comparison():
    bundle = _load_bundle()
    manifest_by_path = bundle["manifest_by_path"]
    pair_records = bundle["pairs"]["pairs"]
    current_split_of = bundle["current_split_of"]
    proposed_split_of = _split_of(bundle["proposed"])
    comparison = bundle["report"]["comparison"]

    assert len(pair_records) == bundle["pairs"]["total_pairs"] == 8922
    assert bundle["pairs"]["schema_version"] == 1
    assert bundle["pairs"]["method"] == "average_hash"
    assert bundle["pairs"]["hash_size"] == 8
    assert bundle["pairs"]["threshold"] == 3
    assert bundle["report"]["strategy"]["near_duplicates_used_for_grouping"] is False

    for split_of, key in (
        (current_split_of, "current_seed_42_split"),
        (proposed_split_of, "proposed_leaf_aware_split"),
    ):
        hash_splits: dict[str, set[str]] = {}
        for filepath, split_name in split_of.items():
            sha = manifest_by_path[filepath]["sha256"]
            hash_splits.setdefault(sha, set()).add(split_name)
        crossing_hashes = [sha for sha, splits in hash_splits.items() if len(splits) > 1]
        exact = comparison["exact_hash_leakage"][
            "current" if key == "current_seed_42_split" else "proposed"
        ]
        assert crossing_hashes == []
        assert exact["cross_split_hashes"] == 0
        assert exact["cross_split_hash_details"] == {}
        assert exact["split_hash_overlaps"] == {
            "train_validation": 0,
            "train_test": 0,
            "validation_test": 0,
        }
        assert exact["zero_hash_leakage"] is True

        recomputed = _near_duplicate_counts(pair_records, split_of)
        reported = comparison[key]["near_duplicate_leakage"]
        for metric in (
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
        ):
            assert reported[metric] == recomputed.get(metric, 0), metric

    current_near = comparison["current_seed_42_split"]["near_duplicate_leakage"]
    proposed_near = comparison["proposed_leaf_aware_split"]["near_duplicate_leakage"]
    assert {
        key: current_near[key]
        for key in (
            "total_pairs",
            "same_split_pairs",
            "cross_split_pairs",
            "train_validation_pairs",
            "train_test_pairs",
            "validation_test_pairs",
            "same_class_cross_split",
            "cross_class_cross_split",
        )
    } == {
        "total_pairs": 8922,
        "same_split_pairs": 4670,
        "cross_split_pairs": 4252,
        "train_validation_pairs": 1913,
        "train_test_pairs": 1898,
        "validation_test_pairs": 441,
        "same_class_cross_split": 3038,
        "cross_class_cross_split": 1214,
    }
    assert {
        key: proposed_near[key]
        for key in (
            "total_pairs",
            "same_split_pairs",
            "cross_split_pairs",
            "train_validation_pairs",
            "train_test_pairs",
            "validation_test_pairs",
            "same_class_cross_split",
            "cross_class_cross_split",
        )
    } == {
        "total_pairs": 8922,
        "same_split_pairs": 4801,
        "cross_split_pairs": 4121,
        "train_validation_pairs": 1883,
        "train_test_pairs": 1866,
        "validation_test_pairs": 372,
        "same_class_cross_split": 2943,
        "cross_class_cross_split": 1178,
    }
    assert comparison["near_duplicate_leakage"][
        "delta_proposed_minus_current"
    ] == {
        "total_pairs": 0,
        "same_split_pairs": 131,
        "cross_split_pairs": -131,
        "train_validation_pairs": -30,
        "train_test_pairs": -32,
        "validation_test_pairs": -69,
        "same_class_pairs": 0,
        "cross_class_pairs": 0,
        "same_class_cross_split": -95,
        "cross_class_cross_split": -36,
    }
    assert comparison["near_duplicate_leakage"][
        "persisted_summary_matches_current_recomputation"
    ] is True
    assert current_near["total_pairs"] == proposed_near["total_pairs"] == 8922

    # Every exact-duplicate group stays inside one proposed split.
    by_sha: dict[str, set[str]] = {}
    for filepath, record in manifest_by_path.items():
        by_sha.setdefault(record["sha256"], set()).add(proposed_split_of[filepath])
    assert all(len(splits) == 1 for splits in by_sha.values())


# ---------------------------------------------------------------------------
# Proposal reproducibility and isolation
# ---------------------------------------------------------------------------


def test_proposal_regeneration_is_deterministic_and_isolated(tmp_path):
    regenerated_dir = tmp_path / "regenerated"
    regenerated_report = proposal.generate_proposal(regenerated_dir)

    stored_report = _load_bundle()["report"]
    assert regenerated_report == stored_report
    for name in DETERMINISTIC_PROPOSAL_FILES:
        assert (regenerated_dir / name).read_bytes() == (
            PROPOSAL_DIR / name
        ).read_bytes()
    assert not list(regenerated_dir.glob(".tmp-*"))

    refused_dir = ACCEPTED_DIR / "_proposal_refusal_test"
    assert not refused_dir.exists()
    with pytest.raises(ValueError, match="Refusing to write a proposal"):
        proposal.generate_proposal(refused_dir)
    assert not refused_dir.exists()

    markdown = (PROPOSAL_DIR / "comparison_report.md").read_text(encoding="utf-8")
    for heading in (
        "## 1. Mapping Validation",
        "## 2. Verified Leaf Groups Crossing Current Splits",
        "## 3. Proposed Group-Aware Strategy",
        "## 4. Actual Counts: Current vs Proposed",
        "## 5. Group Integrity, Coverage, and Leakage Comparison",
        "## 6. Unresolved and Ambiguous Images",
        "## 7. Artifact Hashes",
        "## 8. Owner Decision Required",
    ):
        assert heading in markdown
    assert "Proposed only; pending owner approval" in markdown
    assert "Biological leakage is not fully eliminated" in markdown
