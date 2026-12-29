"""Build a proposal-only evaluation audit from frozen Phase 5 artifacts.

This module is deliberately read-only with respect to accepted dataset
artifacts and the isolated B1 proposal. It computes pair exposure, priority
review records, exclusion reasons, denominators, and companion-report
requirements for the proposed evaluation policy. The policy remains
unapproved; running this tool does not select or approve an evaluation
protocol and does not authorize Phase 6 work.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from ai_training.dataset.prepare import (
    validate_near_duplicate_pairs_artifact,
    validate_near_duplicate_report,
)
from ai_training.proposals.leaf_aware_split.propose_leaf_aware_split import (
    CANONICAL_CLASSES,
    derive_image_identifier,
)

REPO_ROOT = Path(__file__).resolve().parents[2]
ACCEPTED_DIR = REPO_ROOT / "ai_training" / "dataset"
PROPOSAL_DIR = REPO_ROOT / "ai_training" / "proposals" / "leaf_aware_split"
EVALUATION_DIR = REPO_ROOT / "ai_training" / "evaluation"
DEFAULT_POLICY_PATH = EVALUATION_DIR / "proposed_evaluation_policy.json"
DEFAULT_OUTPUT_PATH = EVALUATION_DIR / "proposed_evaluation_audit.json"

SPLITS = ("train", "validation", "test")
EVAL_SPLITS = ("validation", "test")

EXPECTED_SOURCE_HASHES = {
    "ai_training/dataset/manifest.json": (
        "76c4ff28f243296f518e84c19114658f8863ff8a2de618f70263f1a0e4b5be94"
    ),
    "ai_training/dataset/split_manifest.json": (
        "8271a17418134b8575d033f20b3be8017130f582b23f959dbcdaf3075a3c775e"
    ),
    "ai_training/dataset/near_duplicate_pairs.json": (
        "e5d7083a08ed9293e0c36d0af166200d3562d2464a30277096f94fecc16bdff7"
    ),
    "ai_training/dataset/near_duplicate_report.json": (
        "deea5700b1bcf4860c105be57deec10db20671010390b2cc001096cb847b4a09"
    ),
    "ai_training/dataset/duplicate_report.json": (
        "7bab25caf2fce715c011f4c4388ddbcc472f7bd17b77ef293e4a2a8726cbd19b"
    ),
    "ai_training/proposals/leaf_aware_split/proposed_split_manifest.json": (
        "bc950e7f6c58b155b6b0f3087fe3aafcc0478d6dcd7444c41e7e72ed280bd9d8"
    ),
    "ai_training/proposals/leaf_aware_split/leaf_groups.json": (
        "4f158bb7a8301b81b27c5b5f1c196b6afeafdd2895006b5acf34cf87b551ef0c"
    ),
    "ai_training/proposals/leaf_aware_split/cross_split_verified_leaf_groups.json": (
        "1fb1d23366c1e9c0907d974c6b4a71e715f79422f51c4aba60d7debb215d401d"
    ),
    "ai_training/proposals/leaf_aware_split/leaf_map_snapshot.json": (
        "3b4b253683c6911744959a3870a92509b1faa1ee34e9f8585e21d0fe6337a25b"
    ),
    "ai_training/proposals/leaf_aware_split/comparison_report.json": (
        "f3af1e0fec73fd4cffb0e1da39b839d98be82ce847c5258a80d607a0b0a999a0"
    ),
    "ai_training/proposals/leaf_aware_split/B1_report.md": (
        "60da3c04508ec9928d4f82d191a2eb230a5144363aa1f01a167e41b98461601a"
    ),
}

PROTECTED_OUTPUT_ROOTS = (ACCEPTED_DIR, PROPOSAL_DIR, REPO_ROOT / "data")


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json_atomic(path: Path, data: Any) -> None:
    directory = path.parent
    directory.mkdir(parents=True, exist_ok=True)
    fd, temporary_path = tempfile.mkstemp(
        prefix=".tmp-", suffix=".json", dir=str(directory)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(data, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        with Path(temporary_path).open("r", encoding="utf-8") as handle:
            json.load(handle)
        os.replace(temporary_path, path)
    except Exception:
        try:
            if os.path.exists(temporary_path):
                os.unlink(temporary_path)
        except OSError:
            pass
        raise


def _ensure(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def _refuse_protected_output(output_path: Path) -> None:
    resolved = output_path.resolve()
    for protected in PROTECTED_OUTPUT_ROOTS:
        protected_resolved = protected.resolve()
        if resolved == protected_resolved or protected_resolved in resolved.parents:
            raise ValueError(
                f"Refusing to write evaluation audit into protected path: {output_path}"
            )


def _split_of(split_document: dict[str, Any]) -> dict[str, str]:
    result: dict[str, str] = {}
    splits = split_document.get("splits")
    _ensure(isinstance(splits, dict), "Split manifest must contain a splits object")
    for split_name in SPLITS:
        _ensure(split_name in splits, f"Split manifest missing split: {split_name}")
        files = splits[split_name].get("files")
        _ensure(isinstance(files, list), f"Split {split_name!r} missing files list")
        _ensure(
            splits[split_name].get("image_count") == len(files),
            f"Split {split_name!r} image_count does not match files length",
        )
        for filepath in files:
            _ensure(
                filepath not in result,
                f"Image assigned to multiple splits: {filepath!r}",
            )
            result[filepath] = split_name
    return result


def _normalized_filename_base(filepath: str) -> str:
    name = filepath.split("___")[-1]
    stem = Path(name).stem
    return re.sub(r"\.\d+$", "", stem).strip().lower()


def _pair_record(
    pair: dict[str, Any],
    split_of: dict[str, str],
    manifest_by_path: dict[str, dict[str, Any]],
    identity_by_path: dict[str, str],
    leaf_id_by_path: dict[str, str | None],
) -> dict[str, Any]:
    file1 = pair["file1"]
    file2 = pair["file2"]
    leaf1 = leaf_id_by_path.get(file1)
    leaf2 = leaf_id_by_path.get(file2)
    return {
        "file1": file1,
        "file2": file2,
        "class1": pair["class1"],
        "class2": pair["class2"],
        "split1": split_of[file1],
        "split2": split_of[file2],
        "distance": pair["distance"],
        "same_class": pair["class1"] == pair["class2"],
        "same_split": split_of[file1] == split_of[file2],
        "cross_split": split_of[file1] != split_of[file2],
        "biological_identity_status1": identity_by_path[file1],
        "biological_identity_status2": identity_by_path[file2],
        "resolved_leaf_id1": leaf1,
        "resolved_leaf_id2": leaf2,
        "same_verified_leaf_id": bool(
            leaf1 is not None and leaf2 is not None and leaf1 == leaf2
        ),
        "class1_matches_manifest": (
            manifest_by_path[file1]["class"] == pair["class1"]
        ),
        "class2_matches_manifest": (
            manifest_by_path[file2]["class"] == pair["class2"]
        ),
    }


def _pair_summary(pairs: list[dict[str, Any]], split_of: dict[str, str]) -> dict[str, Any]:
    summary: dict[str, Any] = {
        "total_pairs": len(pairs),
        "unique_unordered_pairs": len(
            {tuple(sorted((p["file1"], p["file2"]))) for p in pairs}
        ),
        "self_pairs": sum(1 for p in pairs if p["file1"] == p["file2"]),
        "same_split_pairs": 0,
        "cross_split_pairs": 0,
        "same_class_pairs": 0,
        "cross_class_pairs": 0,
        "same_class_cross_split": 0,
        "cross_class_cross_split": 0,
        "cross_split_by_split_pair": {},
        "hamming_distance_distribution": {},
        "cross_split_by_distance_and_class_relation": {
            "same_class": {},
            "cross_class": {},
        },
        "same_split_by_distance_and_class_relation": {
            "same_class": {},
            "cross_class": {},
        },
    }
    orientation = Counter()
    distance_counts = Counter()
    cross_distance = {"same_class": Counter(), "cross_class": Counter()}
    same_distance = {"same_class": Counter(), "cross_class": Counter()}
    for pair in pairs:
        relation = "same_class" if pair["class1"] == pair["class2"] else "cross_class"
        if relation == "same_class":
            summary["same_class_pairs"] += 1
        else:
            summary["cross_class_pairs"] += 1
        distance_counts[str(pair["distance"])] += 1
        s1 = split_of[pair["file1"]]
        s2 = split_of[pair["file2"]]
        if s1 == s2:
            summary["same_split_pairs"] += 1
            same_distance[relation][str(pair["distance"])] += 1
            continue
        summary["cross_split_pairs"] += 1
        if relation == "same_class":
            summary["same_class_cross_split"] += 1
        else:
            summary["cross_class_cross_split"] += 1
        orientation["+".join(sorted((s1, s2)))] += 1
        cross_distance[relation][str(pair["distance"])] += 1
    summary["cross_split_by_split_pair"] = {
        key: orientation[key] for key in sorted(orientation)
    }
    summary["hamming_distance_distribution"] = {
        key: distance_counts[key] for key in sorted(distance_counts, key=int)
    }
    for relation in ("same_class", "cross_class"):
        summary["cross_split_by_distance_and_class_relation"][relation] = {
            key: cross_distance[relation][key]
            for key in sorted(cross_distance[relation], key=int)
        }
        summary["same_split_by_distance_and_class_relation"][relation] = {
            key: same_distance[relation][key]
            for key in sorted(same_distance[relation], key=int)
        }
    return summary


def _validate_and_index_inputs(
    repo_root: Path,
) -> tuple[
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, Any],
    dict[str, dict[str, Any]],
    dict[str, str],
    dict[str, str],
    dict[str, str],
    dict[str, str | None],
]:
    for relative_path, expected_hash in EXPECTED_SOURCE_HASHES.items():
        path = repo_root / relative_path
        _ensure(path.exists(), f"Required source artifact missing: {relative_path}")
        actual_hash = _sha256_file(path)
        _ensure(
            actual_hash == expected_hash,
            f"Source artifact hash mismatch for {relative_path}: "
            f"expected {expected_hash}, got {actual_hash}",
        )

    accepted_dir = repo_root / "ai_training" / "dataset"
    proposal_dir = repo_root / "ai_training" / "proposals" / "leaf_aware_split"

    manifest = _read_json(accepted_dir / "manifest.json")
    accepted_split = _read_json(accepted_dir / "split_manifest.json")
    pairs_artifact = _read_json(accepted_dir / "near_duplicate_pairs.json")
    near_duplicate_report = _read_json(accepted_dir / "near_duplicate_report.json")
    proposed_split = _read_json(proposal_dir / "proposed_split_manifest.json")
    leaf_groups = _read_json(proposal_dir / "leaf_groups.json")
    cross_split_groups = _read_json(
        proposal_dir / "cross_split_verified_leaf_groups.json"
    )

    _ensure(manifest.get("total_images") == 9350, "Unexpected manifest total_images")
    images = manifest.get("images")
    _ensure(isinstance(images, list), "Manifest missing images list")
    manifest_by_path = {record["filepath"]: record for record in images}
    _ensure(
        len(manifest_by_path) == len(images) == 9350,
        "Manifest filepaths are not unique or count is not 9350",
    )
    _ensure(
        set(record["class"] for record in images) == set(CANONICAL_CLASSES),
        "Manifest class set differs from canonical six classes",
    )

    accepted_split_of = _split_of(accepted_split)
    proposed_split_of = _split_of(proposed_split)
    _ensure(
        set(accepted_split_of) == set(manifest_by_path),
        "Accepted split does not cover manifest exactly",
    )
    _ensure(
        set(proposed_split_of) == set(manifest_by_path),
        "B1 proposed split does not cover manifest exactly",
    )
    _ensure(
        Counter(accepted_split_of.values())
        == Counter({"train": 6546, "validation": 1401, "test": 1403}),
        "Accepted seed-42 split sizes changed",
    )
    _ensure(
        Counter(proposed_split_of.values())
        == Counter({"train": 6545, "validation": 1407, "test": 1398}),
        "B1 proposed split sizes changed",
    )

    accepted_summary = validate_near_duplicate_pairs_artifact(
        pairs_artifact, manifest_by_path, accepted_split_of
    )
    validate_near_duplicate_report(
        near_duplicate_report,
        pairs_artifact,
        manifest_by_path,
        accepted_split_of,
    )
    _ensure(
        accepted_summary["total_pairs"] == 8922,
        "Unexpected near-duplicate pair total",
    )

    _ensure(
        proposed_split.get("proposal_only") is True,
        "B1 proposed split must remain proposal_only",
    )
    _ensure(
        proposed_split.get("status") == "proposed_pending_owner_approval",
        "B1 proposed split status must remain proposed_pending_owner_approval",
    )

    groups = leaf_groups.get("groups")
    _ensure(isinstance(groups, list), "leaf_groups.json missing groups list")
    _ensure(len(groups) == 4089, "Unexpected leaf group count")
    _ensure(
        Counter(group["group_basis"] for group in groups)
        == Counter(
            {
                "verified_leaf": 1750,
                "unresolved_exact_hash": 14,
                "unresolved_singleton": 2325,
            }
        ),
        "Unexpected leaf group basis distribution",
    )
    identity_by_path: dict[str, str] = {}
    leaf_id_by_path: dict[str, str | None] = {}
    group_by_path: dict[str, dict[str, Any]] = {}
    for group in groups:
        for filepath in group["filepaths"]:
            _ensure(
                filepath not in identity_by_path,
                f"Image appears in multiple leaf groups: {filepath!r}",
            )
            _ensure(
                filepath in manifest_by_path,
                f"Leaf group references unknown image: {filepath!r}",
            )
            _ensure(
                manifest_by_path[filepath]["class"] == group["class"],
                f"Leaf group class mismatch for {filepath!r}",
            )
            _ensure(
                proposed_split_of[filepath] == group["proposed_split"],
                f"Leaf group proposed split mismatch for {filepath!r}",
            )
            identity_by_path[filepath] = group["biological_identity_status"]
            leaf_id_by_path[filepath] = group["resolved_leaf_id"]
            group_by_path[filepath] = group
    _ensure(
        set(identity_by_path) == set(manifest_by_path),
        "Leaf groups do not cover manifest exactly",
    )
    _ensure(
        Counter(identity_by_path.values())
        == Counter({"source_map_mapped": 6997, "unresolved": 2353}),
        "Unexpected biological identity status counts",
    )

    for group in groups:
        member_splits = {proposed_split_of[filepath] for filepath in group["filepaths"]}
        _ensure(
            len(member_splits) == 1,
            f"Atomic group crosses B1 proposed splits: {group['group_id']}",
        )
        if group["group_basis"] == "verified_leaf":
            _ensure(
                group["biological_identity_status"] == "source_map_mapped"
                and group["resolved_leaf_id"] is not None,
                f"Verified group missing mapped identity: {group['group_id']}",
            )
        else:
            _ensure(
                group["biological_identity_status"] == "unresolved"
                and group["resolved_leaf_id"] is None,
                f"Unresolved group improperly claims leaf identity: {group['group_id']}",
            )

    # Exact SHA-256 hashes must not cross B1 splits.
    hash_splits: dict[str, set[str]] = defaultdict(set)
    for filepath, record in manifest_by_path.items():
        hash_splits[record["sha256"]].add(proposed_split_of[filepath])
    _ensure(
        all(len(splits) == 1 for splits in hash_splits.values()),
        "Exact SHA-256 hash crosses B1 proposed splits",
    )

    crossing_summary = cross_split_groups.get("summary", {})
    _ensure(
        crossing_summary.get("verified_leaf_groups_total") == 1750
        and crossing_summary.get("crossing_groups") == 1320
        and crossing_summary.get("crossing_images") == 5278,
        "Persisted cross-split verified group summary is inconsistent",
    )

    return (
        manifest,
        accepted_split,
        pairs_artifact,
        near_duplicate_report,
        proposed_split,
        leaf_groups,
        cross_split_groups,
        manifest_by_path,
        accepted_split_of,
        proposed_split_of,
        identity_by_path,
        leaf_id_by_path,
    )


def _validation_test_summary(
    pairs: list[dict[str, Any]],
    proposed_split_of: dict[str, str],
    manifest_by_path: dict[str, dict[str, Any]],
    identity_by_path: dict[str, str],
) -> dict[str, Any]:
    vt_pairs = [
        pair
        for pair in pairs
        if {proposed_split_of[pair["file1"]], proposed_split_of[pair["file2"]]}
        == {"validation", "test"}
    ]
    same_class_pairs = [p for p in vt_pairs if p["class1"] == p["class2"]]
    cross_class_pairs = [p for p in vt_pairs if p["class1"] != p["class2"]]
    d_le_1_same = [p for p in same_class_pairs if p["distance"] <= 1]
    same_class_images = {
        filepath for pair in same_class_pairs for filepath in (pair["file1"], pair["file2"])
    }
    d_le_1_images = {
        filepath for pair in d_le_1_same for filepath in (pair["file1"], pair["file2"])
    }
    return {
        "total_pairs": len(vt_pairs),
        "same_class_pairs": len(same_class_pairs),
        "cross_class_pairs": len(cross_class_pairs),
        "by_distance_and_class_relation": {
            relation: dict(
                sorted(
                    Counter(
                        str(pair["distance"])
                        for pair in vt_pairs
                        if ("same_class" if pair["class1"] == pair["class2"] else "cross_class")
                        == relation
                    ).items(),
                    key=lambda item: int(item[0]),
                )
            )
            for relation in ("same_class", "cross_class")
        },
        "same_class_unique_images": len(same_class_images),
        "same_class_images_by_split": dict(
            Counter(proposed_split_of[filepath] for filepath in same_class_images)
        ),
        "same_class_images_mapped_unresolved": dict(
            Counter(identity_by_path[filepath] for filepath in same_class_images)
        ),
        "same_class_d_le_1_pairs": len(d_le_1_same),
        "same_class_d_le_1_unique_images": len(d_le_1_images),
        "same_class_d_le_1_images_by_split": dict(
            Counter(proposed_split_of[filepath] for filepath in d_le_1_images)
        ),
        "same_class_d_le_1_images_mapped_unresolved": dict(
            Counter(identity_by_path[filepath] for filepath in d_le_1_images)
        ),
    }


def _priority_and_conflict_sections(
    pairs: list[dict[str, Any]],
    proposed_split_of: dict[str, str],
    manifest_by_path: dict[str, dict[str, Any]],
    identity_by_path: dict[str, str],
    leaf_id_by_path: dict[str, str | None],
    leaf_map: dict[str, list[str]],
) -> dict[str, Any]:
    def slim(pair: dict[str, Any]) -> dict[str, Any]:
        return _pair_record(
            pair,
            proposed_split_of,
            manifest_by_path,
            identity_by_path,
            leaf_id_by_path,
        )

    same_class_cross_d0 = [
        p
        for p in pairs
        if p["class1"] == p["class2"]
        and p["distance"] == 0
        and proposed_split_of[p["file1"]] != proposed_split_of[p["file2"]]
    ]
    same_class_cross_d1 = [
        p
        for p in pairs
        if p["class1"] == p["class2"]
        and p["distance"] == 1
        and proposed_split_of[p["file1"]] != proposed_split_of[p["file2"]]
    ]
    cross_class_d0 = [
        p for p in pairs if p["class1"] != p["class2"] and p["distance"] == 0
    ]
    cross_class_d1 = [
        p for p in pairs if p["class1"] != p["class2"] and p["distance"] == 1
    ]

    def split_combo_counts(records: list[dict[str, Any]]) -> dict[str, int]:
        counts = Counter(
            "+".join(sorted((record["split1"], record["split2"])))
            for record in records
        )
        return {key: counts[key] for key in sorted(counts)}

    def eval_image_stats(records: list[dict[str, Any]]) -> dict[str, Any]:
        eval_images = {
            filepath
            for record in records
            for filepath in (record["file1"], record["file2"])
            if proposed_split_of[filepath] in EVAL_SPLITS
        }
        return {
            "distinct_eval_images": len(eval_images),
            "eval_images_by_split": dict(
                Counter(proposed_split_of[filepath] for filepath in eval_images)
            ),
            "eval_images_mapped_unresolved": dict(
                Counter(identity_by_path[filepath] for filepath in eval_images)
            ),
        }

    same_d0_records = [slim(p) for p in same_class_cross_d0]
    same_d1_records = [slim(p) for p in same_class_cross_d1]
    cross_d0_records = [slim(p) for p in cross_class_d0]
    cross_d1_records = [slim(p) for p in cross_class_d1]

    # Normalized filename-base collisions across classes (hypothesis only).
    base_to_files: dict[str, list[str]] = defaultdict(list)
    for filepath in sorted(manifest_by_path):
        base_to_files[_normalized_filename_base(filepath)].append(filepath)
    collisions = []
    pair_distances = {
        tuple(sorted((p["file1"], p["file2"]))): p["distance"]
        for p in pairs
        if p["class1"] != p["class2"]
    }
    for base in sorted(base_to_files):
        files = base_to_files[base]
        classes = {manifest_by_path[filepath]["class"] for filepath in files}
        if len(classes) <= 1:
            continue
        distances = []
        for index, file1 in enumerate(files):
            for file2 in files[index + 1 :]:
                if manifest_by_path[file1]["class"] == manifest_by_path[file2]["class"]:
                    continue
                key = tuple(sorted((file1, file2)))
                if key in pair_distances:
                    distances.append(pair_distances[key])
        collisions.append(
            {
                "normalized_filename_base": base,
                "classes": sorted(classes),
                "files": [
                    {
                        "filepath": filepath,
                        "class": manifest_by_path[filepath]["class"],
                        "proposed_split": proposed_split_of[filepath],
                        "biological_identity_status": identity_by_path[filepath],
                        "resolved_leaf_id": leaf_id_by_path[filepath],
                    }
                    for filepath in files
                ],
                "near_duplicate_pair_distances_between_collision_files": sorted(
                    distances
                ),
                "disposition": (
                    "Requires curator/source-owner label and provenance review; "
                    "not merged, relabeled, or deleted."
                ),
            }
        )

    # RS_Erly.B 6341 source-map discrepancy evidence.
    rs_erly_key = derive_image_identifier("RS_Erly.B 6341.JPG")
    rs_erly_records = [
        filepath
        for filepath, record in manifest_by_path.items()
        if record["class"] == "Early_blight"
        and filepath.endswith("___RS_Erly.B 6341.JPG")
    ]
    _ensure(
        len(rs_erly_records) == 1,
        "Expected exactly one Early_blight RS_Erly.B 6341 image",
    )
    rs_erly_path = rs_erly_records[0]
    matching_keys = sorted(
        key for key in leaf_map if rs_erly_key in key.lower()
    )
    conflict_keys = [
        key for key in matching_keys if key != rs_erly_key and "conflicted copy" in key
    ]
    rs_erly = {
        "filepath": rs_erly_path,
        "class": manifest_by_path[rs_erly_path]["class"],
        "proposed_split": proposed_split_of[rs_erly_path],
        "biological_identity_status": identity_by_path[rs_erly_path],
        "resolved_leaf_id": leaf_id_by_path[rs_erly_path],
        "filename_identifier_key": rs_erly_key,
        "exact_key_present": rs_erly_key in leaf_map,
        "matching_keys": matching_keys,
        "conflict_copy_keys": conflict_keys,
        "conflict_copy_values": {key: leaf_map[key] for key in conflict_keys},
        "auto_mapping_performed": False,
        "disposition": (
            "Retain unresolved until source-map owner/curator confirms whether the "
            "conflicted-copy entry is authoritative."
        ),
    }

    return {
        "same_class_cross_split_d0": {
            "pair_count": len(same_d0_records),
            "split_combinations": split_combo_counts(same_d0_records),
            "endpoint_identity_status_combinations": dict(
                Counter(
                    "+".join(
                        sorted(
                            (
                                record["biological_identity_status1"],
                                record["biological_identity_status2"],
                            )
                        )
                    )
                    for record in same_d0_records
                )
            ),
            "mapped_pairs_with_different_leaf_ids": sum(
                1
                for record in same_d0_records
                if record["biological_identity_status1"] == "source_map_mapped"
                and record["biological_identity_status2"] == "source_map_mapped"
                and not record["same_verified_leaf_id"]
            ),
            "pairs_with_same_verified_leaf_id": sum(
                1 for record in same_d0_records if record["same_verified_leaf_id"]
            ),
            **eval_image_stats(same_d0_records),
            "records": same_d0_records,
        },
        "same_class_cross_split_d1": {
            "pair_count": len(same_d1_records),
            "split_combinations": split_combo_counts(same_d1_records),
            "endpoint_identity_status_combinations": dict(
                Counter(
                    "+".join(
                        sorted(
                            (
                                record["biological_identity_status1"],
                                record["biological_identity_status2"],
                            )
                        )
                    )
                    for record in same_d1_records
                )
            ),
            "mapped_pairs_with_different_leaf_ids": sum(
                1
                for record in same_d1_records
                if record["biological_identity_status1"] == "source_map_mapped"
                and record["biological_identity_status2"] == "source_map_mapped"
                and not record["same_verified_leaf_id"]
            ),
            "pairs_with_same_verified_leaf_id": sum(
                1 for record in same_d1_records if record["same_verified_leaf_id"]
            ),
            **eval_image_stats(same_d1_records),
            "records": same_d1_records,
        },
        "cross_class_d0": {
            "pair_count": len(cross_d0_records),
            "cross_split_pair_count": sum(
                1 for record in cross_d0_records if record["cross_split"]
            ),
            "split_combinations": split_combo_counts(cross_d0_records),
            "records": cross_d0_records,
        },
        "cross_class_d1": {
            "pair_count": len(cross_d1_records),
            "cross_split_pair_count": sum(
                1 for record in cross_d1_records if record["cross_split"]
            ),
            "cross_split_split_combinations": split_combo_counts(
                [record for record in cross_d1_records if record["cross_split"]]
            ),
            "same_split_pair_count": sum(
                1 for record in cross_d1_records if record["same_split"]
            ),
            "records": cross_d1_records,
        },
        "cross_class_normalized_filename_base_collisions": collisions,
        "source_map_discrepancy_rs_erly_b_6341": rs_erly,
    }


def _build_held_out_and_strategies(
    policy: dict[str, Any],
    manifest_by_path: dict[str, dict[str, Any]],
    proposed_split_of: dict[str, str],
    identity_by_path: dict[str, str],
    leaf_id_by_path: dict[str, str | None],
    pairs: list[dict[str, Any]],
) -> tuple[
    dict[str, dict[str, Any]],
    list[dict[str, Any]],
    dict[str, Any],
    dict[str, dict[str, Any]],
]:
    held_out = sorted(
        filepath
        for filepath in manifest_by_path
        if proposed_split_of[filepath] in EVAL_SPLITS
    )
    _ensure(len(held_out) == 2805, "Unexpected B1 held-out image count")

    same_train_links: dict[str, list[dict[str, Any]]] = defaultdict(list)
    any_train_links: dict[str, list[dict[str, Any]]] = defaultdict(list)
    vt_neighbors: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for pair in pairs:
        file1, file2 = pair["file1"], pair["file2"]
        split1, split2 = proposed_split_of[file1], proposed_split_of[file2]
        if split1 == "train" and split2 in EVAL_SPLITS:
            eval_file = file2
        elif split2 == "train" and split1 in EVAL_SPLITS:
            eval_file = file1
        else:
            eval_file = None
        if eval_file is not None:
            any_train_links[eval_file].append(pair)
            if pair["class1"] == pair["class2"]:
                same_train_links[eval_file].append(pair)
        if {split1, split2} == {"validation", "test"} and pair["class1"] == pair["class2"]:
            vt_neighbors[file1].append(pair)
            vt_neighbors[file2].append(pair)

    priority_pair_flags: dict[str, set[str]] = defaultdict(set)
    for pair in pairs:
        file1, file2 = pair["file1"], pair["file2"]
        cross_split = proposed_split_of[file1] != proposed_split_of[file2]
        if cross_split and pair["class1"] == pair["class2"] and pair["distance"] <= 1:
            flag = f"same_class_cross_split_d{pair['distance']}"
            priority_pair_flags[file1].add(flag)
            priority_pair_flags[file2].add(flag)
        if pair["class1"] != pair["class2"] and pair["distance"] <= 1:
            flag = f"cross_class_near_duplicate_d{pair['distance']}"
            priority_pair_flags[file1].add(flag)
            priority_pair_flags[file2].add(flag)

    gh_hl_files = {
        filepath
        for filepath in manifest_by_path
        if _normalized_filename_base(filepath) in {"gh_hl leaf 170", "gh_hl leaf 173"}
    }
    for filepath in gh_hl_files:
        priority_pair_flags[filepath].add("gh_hl_leaf_170_or_173_conflict_candidate")
    for filepath, record in manifest_by_path.items():
        if record["class"] == "Early_blight" and filepath.endswith(
            "___RS_Erly.B 6341.JPG"
        ):
            priority_pair_flags[filepath].add("rs_erly_b_6341_source_map_discrepancy")

    strategy_sets: dict[str, set[str]] = {}
    strategy_outputs: dict[str, dict[str, Any]] = {}
    for strategy_name, definition in policy["strategies"].items():
        identity_statuses = set(definition["identity_statuses"])
        exclusion = definition["exclude_if_train_near_duplicate"]
        included: list[str] = []
        for filepath in held_out:
            if identity_by_path[filepath] not in identity_statuses:
                continue
            if exclusion is not None:
                relation = exclusion["class_relation"]
                max_distance = exclusion["max_distance"]
                links = (
                    same_train_links[filepath]
                    if relation == "same_class"
                    else any_train_links[filepath]
                )
                if any(pair["distance"] <= max_distance for pair in links):
                    continue
            included.append(filepath)
        included_set = set(included)
        strategy_sets[strategy_name] = included_set

        kept = included_set
        retained_train_eval_pairs = [
            pair
            for pair in pairs
            if (proposed_split_of[pair["file1"]] == "train" and pair["file2"] in kept)
            or (
                proposed_split_of[pair["file2"]] == "train"
                and pair["file1"] in kept
            )
        ]
        same_linked_images = set()
        cross_linked_images = set()
        for pair in retained_train_eval_pairs:
            eval_file = (
                pair["file2"]
                if proposed_split_of[pair["file1"]] == "train"
                else pair["file1"]
            )
            if pair["class1"] == pair["class2"]:
                same_linked_images.add(eval_file)
            else:
                cross_linked_images.add(eval_file)
        retained_vt_pairs = [
            pair
            for pair in pairs
            if {proposed_split_of[pair["file1"]], proposed_split_of[pair["file2"]]}
            == {"validation", "test"}
            and pair["file1"] in kept
            and pair["file2"] in kept
        ]
        per_class = {
            class_name: {
                "total": sum(
                    1 for filepath in kept if manifest_by_path[filepath]["class"] == class_name
                ),
                "validation": sum(
                    1
                    for filepath in kept
                    if manifest_by_path[filepath]["class"] == class_name
                    and proposed_split_of[filepath] == "validation"
                ),
                "test": sum(
                    1
                    for filepath in kept
                    if manifest_by_path[filepath]["class"] == class_name
                    and proposed_split_of[filepath] == "test"
                ),
            }
            for class_name in CANONICAL_CLASSES
        }
        strategy_outputs[strategy_name] = {
            "description": definition["description"],
            "definition": definition,
            "eval_total": len(kept),
            "validation_total": sum(
                1 for filepath in kept if proposed_split_of[filepath] == "validation"
            ),
            "test_total": sum(
                1 for filepath in kept if proposed_split_of[filepath] == "test"
            ),
            "mapped_images": sum(
                1 for filepath in kept if identity_by_path[filepath] == "source_map_mapped"
            ),
            "unresolved_images": sum(
                1 for filepath in kept if identity_by_path[filepath] == "unresolved"
            ),
            "per_class": per_class,
            "retained_pair_exposure": {
                "train_eval_same_class_images": len(same_linked_images),
                "train_eval_cross_class_images": len(cross_linked_images),
                "train_eval_any_class_images": len(
                    same_linked_images | cross_linked_images
                ),
                "train_eval_same_class_pairs": sum(
                    1
                    for pair in retained_train_eval_pairs
                    if pair["class1"] == pair["class2"]
                ),
                "train_eval_cross_class_pairs": sum(
                    1
                    for pair in retained_train_eval_pairs
                    if pair["class1"] != pair["class2"]
                ),
                "validation_test_same_class_pairs": sum(
                    1
                    for pair in retained_vt_pairs
                    if pair["class1"] == pair["class2"]
                ),
                "validation_test_cross_class_pairs": sum(
                    1
                    for pair in retained_vt_pairs
                    if pair["class1"] != pair["class2"]
                ),
                "validation_test_same_class_images": len(
                    {
                        filepath
                        for pair in retained_vt_pairs
                        if pair["class1"] == pair["class2"]
                        for filepath in (pair["file1"], pair["file2"])
                    }
                ),
                "validation_test_any_class_pairs": len(retained_vt_pairs),
            },
            "mapped_leaf_groups_crossing_splits": 0,
            "exact_sha256_hashes_crossing_splits": 0,
        }

    primary_name = policy["primary_strategy"]
    primary_set = strategy_sets[primary_name]

    held_out_records: list[dict[str, Any]] = []
    for filepath in held_out:
        same_links = same_train_links[filepath]
        any_links = any_train_links[filepath]
        same_distances = sorted({p["distance"] for p in same_links})
        same_le_3 = [p for p in same_links if p["distance"] <= 3]
        primary_reasons: list[str] = []
        if identity_by_path[filepath] == "unresolved":
            primary_reasons.append("unresolved_identity")
        for distance in sorted({p["distance"] for p in same_le_3}):
            primary_reasons.append(f"same_class_train_near_duplicate_d{distance}")
        held_out_records.append(
            {
                "filepath": filepath,
                "class": manifest_by_path[filepath]["class"],
                "proposed_split": proposed_split_of[filepath],
                "biological_identity_status": identity_by_path[filepath],
                "resolved_leaf_id": leaf_id_by_path[filepath],
                "included_in_strategies": [
                    strategy_name
                    for strategy_name in policy["strategies"]
                    if filepath in strategy_sets[strategy_name]
                ],
                "in_primary_proposal": filepath in primary_set,
                "primary_exclusion_reasons": (
                    [] if filepath in primary_set else primary_reasons
                ),
                "train_same_class_near_duplicate_distances": same_distances,
                "train_same_class_near_duplicate_pair_count": len(same_links),
                "train_any_class_near_duplicate_distances": sorted(
                    {p["distance"] for p in any_links}
                ),
                "train_any_class_near_duplicate_pair_count": len(any_links),
                "validation_test_same_class_neighbor_count": len(
                    vt_neighbors[filepath]
                ),
                "priority_review_flags": sorted(priority_pair_flags[filepath]),
            }
        )

    primary_records = [r for r in held_out_records if r["in_primary_proposal"]]
    excluded_records = [r for r in held_out_records if not r["in_primary_proposal"]]
    excluded_mapped = [
        r for r in excluded_records if r["biological_identity_status"] == "source_map_mapped"
    ]
    excluded_unresolved = [
        r for r in excluded_records if r["biological_identity_status"] == "unresolved"
    ]
    reason_image_counts = Counter()
    for record in excluded_records:
        for reason in record["primary_exclusion_reasons"]:
            reason_image_counts[reason] += 1
    min_distance_counts = Counter()
    for record in excluded_mapped:
        distances = [
            distance
            for distance in record["train_same_class_near_duplicate_distances"]
            if distance <= 3
        ]
        if not distances:
            raise ValueError(
                f"Mapped primary-excluded image has no same-class d<=3 link: "
                f"{record['filepath']}"
            )
        min_distance_counts[str(min(distances))] += 1
    class_order = list(CANONICAL_CLASSES)
    exclusion_summary = {
        "held_out_total": len(held_out_records),
        "primary_included": len(primary_records),
        "primary_excluded": len(excluded_records),
        "cascade": {
            "full_b1_held_out": len(held_out_records),
            "excluded_unresolved_identity": len(excluded_unresolved),
            "after_mapped_identity_filter": len(held_out_records)
            - len(excluded_unresolved),
            "excluded_mapped_same_class_train_near_duplicate_le_3": len(
                excluded_mapped
            ),
            "primary_retained": len(primary_records),
        },
        "primary_excluded_by_identity_status": {
            "unresolved": len(excluded_unresolved),
            "source_map_mapped": len(excluded_mapped),
        },
        "primary_exclusion_reason_image_counts": {
            key: reason_image_counts[key] for key in sorted(reason_image_counts)
        },
        "primary_excluded_mapped_by_minimum_same_class_train_distance": {
            key: min_distance_counts[key]
            for key in sorted(min_distance_counts, key=int)
        },
        "primary_excluded_by_class": {
            class_name: sum(
                1 for record in excluded_records if record["class"] == class_name
            )
            for class_name in class_order
        },
        "primary_excluded_unresolved_by_class": {
            class_name: sum(
                1 for record in excluded_unresolved if record["class"] == class_name
            )
            for class_name in class_order
        },
        "primary_excluded_mapped_by_class": {
            class_name: sum(
                1 for record in excluded_mapped if record["class"] == class_name
            )
            for class_name in class_order
        },
    }

    return strategy_outputs, held_out_records, exclusion_summary, strategy_sets


def validate_audit_artifact(artifact: dict[str, Any]) -> bool:
    """Validate internal reconciliation and anti-hidden-exclusion properties."""
    _ensure(
        artifact.get("proposal_only") is True
        and artifact.get("approved") is False
        and artifact.get("status") == "proposed_pending_owner_approval",
        "Evaluation audit must remain proposal-only and unapproved",
    )
    strategies = artifact.get("strategies")
    _ensure(isinstance(strategies, dict) and strategies, "Missing strategies")
    primary_name = artifact.get("primary_strategy")
    _ensure(primary_name in strategies, "Primary strategy missing from strategies")
    for name, strategy in strategies.items():
        total = strategy["eval_total"]
        val = strategy["validation_total"]
        test = strategy["test_total"]
        _ensure(total == val + test, f"{name}: val/test do not sum to total")
        _ensure(
            total == strategy["mapped_images"] + strategy["unresolved_images"],
            f"{name}: mapped/unresolved do not sum to total",
        )
        per_class = strategy["per_class"]
        _ensure(
            sum(row["total"] for row in per_class.values()) == total,
            f"{name}: per-class totals do not reconcile",
        )
        _ensure(
            sum(row["validation"] for row in per_class.values()) == val,
            f"{name}: per-class validation totals do not reconcile",
        )
        _ensure(
            sum(row["test"] for row in per_class.values()) == test,
            f"{name}: per-class test totals do not reconcile",
        )
        for class_name, row in per_class.items():
            _ensure(
                row["total"] == row["validation"] + row["test"],
                f"{name}/{class_name}: per-class val/test do not sum",
            )

    primary = strategies[primary_name]["retained_pair_exposure"]
    _ensure(
        primary["train_eval_same_class_images"] == 0
        and primary["train_eval_same_class_pairs"] == 0,
        "Primary strategy retains same-class train-eval near-duplicate exposure",
    )
    _ensure(
        strategies[primary_name]["unresolved_images"] == 0,
        "Primary strategy retains unresolved identities",
    )

    records = artifact.get("held_out_records")
    _ensure(isinstance(records, list), "Missing held_out_records")
    _ensure(
        len(records) == strategies["full_b1"]["eval_total"] == 2805,
        "Held-out image record count does not match full B1 total",
    )
    _ensure(
        len({record["filepath"] for record in records}) == len(records),
        "Held-out image records contain duplicate filepaths",
    )
    for strategy_name, strategy in strategies.items():
        included_count = sum(
            1
            for record in records
            if strategy_name in record["included_in_strategies"]
        )
        _ensure(
            included_count == strategy["eval_total"],
            f"{strategy_name}: held-out membership count does not reconcile",
        )
    for record in records:
        if record["in_primary_proposal"]:
            _ensure(
                not record["primary_exclusion_reasons"],
                "Primary-included image carries exclusion reasons",
            )
        else:
            _ensure(
                bool(record["primary_exclusion_reasons"]),
                "Primary-excluded image lacks exclusion reasons",
            )

    summary = artifact.get("exclusion_summary")
    _ensure(
        summary["held_out_total"] == 2805
        and summary["primary_included"]
        == strategies[primary_name]["eval_total"],
        "Exclusion summary primary count does not reconcile",
    )
    _ensure(
        summary["primary_included"] + summary["primary_excluded"]
        == summary["held_out_total"],
        "Exclusion summary included/excluded do not sum to held-out total",
    )
    _ensure(
        summary["cascade"]["excluded_unresolved_identity"]
        + summary["cascade"]["excluded_mapped_same_class_train_near_duplicate_le_3"]
        == summary["primary_excluded"],
        "Primary exclusion cascade does not reconcile",
    )
    _ensure(
        summary["cascade"]["after_mapped_identity_filter"]
        - summary["cascade"][
            "excluded_mapped_same_class_train_near_duplicate_le_3"
        ]
        == summary["cascade"]["primary_retained"],
        "Primary cascade mapped-filter subtraction does not reconcile",
    )
    return True


def assert_required_companion_metric_sets(
    present_metric_sets: list[str] | set[str],
    audit_artifact: dict[str, Any],
) -> bool:
    """Raise if a report omits any mandatory companion metric set."""
    required = set(
        audit_artifact["companion_report_requirements"]["required_metric_sets"]
    )
    present = set(present_metric_sets)
    missing = sorted(required - present)
    if missing:
        raise ValueError(
            "Required companion metric sets missing (anti-hidden-exclusion check): "
            + ", ".join(missing)
        )
    return True


def generate_evaluation_audit(
    output_path: Path | None = None,
    repo_root: Path = REPO_ROOT,
    policy_path: Path | None = None,
) -> dict[str, Any]:
    """Generate the proposal-only evaluation audit artifact."""
    repo_root = Path(repo_root).resolve()
    if output_path is not None:
        output_path = Path(output_path)
        if not output_path.is_absolute():
            output_path = repo_root / output_path
    else:
        output_path = repo_root / "ai_training" / "evaluation" / "proposed_evaluation_audit.json"
    if policy_path is not None:
        policy_path = Path(policy_path)
        if not policy_path.is_absolute():
            policy_path = repo_root / policy_path
    else:
        policy_path = repo_root / "ai_training" / "evaluation" / "proposed_evaluation_policy.json"
    _refuse_protected_output(output_path)

    policy = _read_json(policy_path)
    _ensure(
        policy.get("proposal_only") is True and policy.get("approved") is False,
        "Proposed evaluation policy must remain unapproved",
    )
    _ensure(
        policy.get("status") == "proposed_pending_owner_approval",
        "Proposed evaluation policy status must remain proposed_pending_owner_approval",
    )
    _ensure(
        policy.get("primary_strategy") in policy.get("strategies", {}),
        "Policy primary_strategy is missing from strategies",
    )

    (
        manifest,
        accepted_split,
        pairs_artifact,
        near_duplicate_report,
        proposed_split,
        leaf_groups,
        cross_split_groups,
        manifest_by_path,
        accepted_split_of,
        proposed_split_of,
        identity_by_path,
        leaf_id_by_path,
    ) = _validate_and_index_inputs(repo_root)
    pairs = pairs_artifact["pairs"]
    leaf_map = _read_json(
        repo_root
        / "ai_training"
        / "proposals"
        / "leaf_aware_split"
        / "leaf_map_snapshot.json"
    )

    accepted_summary = _pair_summary(pairs, accepted_split_of)
    proposed_summary = _pair_summary(pairs, proposed_split_of)
    priority_sections = _priority_and_conflict_sections(
        pairs,
        proposed_split_of,
        manifest_by_path,
        identity_by_path,
        leaf_id_by_path,
        leaf_map,
    )
    validation_test = _validation_test_summary(
        pairs,
        proposed_split_of,
        manifest_by_path,
        identity_by_path,
    )
    (
        strategy_outputs,
        held_out_records,
        exclusion_summary,
        _,
    ) = _build_held_out_and_strategies(
        policy,
        manifest_by_path,
        proposed_split_of,
        identity_by_path,
        leaf_id_by_path,
        pairs,
    )

    artifact = {
        "schema_version": 1,
        "policy_id": policy["policy_id"],
        "policy_name": policy["policy_name"],
        "status": policy["status"],
        "proposal_only": True,
        "approved": False,
        "authorized_for_training_or_model_selection": False,
        "note": policy["note"],
        "source_artifacts": {
            relative_path: {
                "bytes": (repo_root / relative_path).stat().st_size,
                "sha256": _sha256_file(repo_root / relative_path),
            }
            for relative_path in sorted(EXPECTED_SOURCE_HASHES)
        },
        "policy_artifact": {
            "path": str(policy_path.relative_to(repo_root)).replace("\\", "/"),
            "sha256": _sha256_file(policy_path),
        },
        "source_split": {
            "name": policy["source_split"]["name"],
            "manifest_path": policy["source_split"]["manifest"],
            "status": policy["source_split"]["status"],
            "applied": policy["source_split"]["applied"],
        },
        "baseline_integrity": {
            "accepted_seed_42_split_sizes": {
                split_name: sum(
                    1 for split in accepted_split_of.values() if split == split_name
                )
                for split_name in SPLITS
            },
            "accepted_seed_42_cross_split_near_duplicate_pairs": accepted_summary[
                "cross_split_pairs"
            ],
            "accepted_seed_42_same_class_cross_split_pairs": accepted_summary[
                "same_class_cross_split"
            ],
            "accepted_seed_42_cross_class_cross_split_pairs": accepted_summary[
                "cross_class_cross_split"
            ],
            "accepted_seed_42_exact_sha256_cross_split_hashes": 0,
            "accepted_seed_42_verified_mapped_leaf_groups_crossing_splits": 1320,
            "accepted_seed_42_verified_mapped_leaf_group_crossing_images": 5278,
            "accepted_seed_42_cross_split_near_duplicate_summary": accepted_summary,
            "b1_proposed_split_sizes": {
                split_name: sum(
                    1 for split in proposed_split_of.values() if split == split_name
                )
                for split_name in SPLITS
            },
            "b1_proposed_split_manifest_status": proposed_split["status"],
            "b1_proposal_only": True,
            "b1_exact_sha256_cross_split_hashes": 0,
            "b1_verified_mapped_leaf_groups_crossing_splits": 0,
            "b1_total_leaf_groups": len(leaf_groups["groups"]),
            "b1_mapped_images": sum(
                1
                for value in identity_by_path.values()
                if value == "source_map_mapped"
            ),
            "b1_unresolved_images": sum(
                1 for value in identity_by_path.values() if value == "unresolved"
            ),
            "b1_cross_split_near_duplicate_pairs": proposed_summary[
                "cross_split_pairs"
            ],
            "b1_persisted_accepted_hash_and_unresolved_summary_consistent": True,
            "accepted_cross_split_verified_groups_summary": (
                cross_split_groups["summary"]
            ),
            "manifest_total_images": manifest["total_images"],
            "manifest_class_counts": dict(
                Counter(record["class"] for record in manifest["images"])
            ),
            "near_duplicate_report_total_pairs": near_duplicate_report[
                "total_pairs"
            ],
        },
        "b1_pair_audit": proposed_summary,
        "priority_pair_review": priority_sections,
        "validation_test_exposure": validation_test,
        "strategies": strategy_outputs,
        "primary_strategy": policy["primary_strategy"],
        "primary_selection_rule": policy["strategies"][policy["primary_strategy"]],
        "exclusion_summary": exclusion_summary,
        "held_out_records": held_out_records,
        "companion_report_requirements": policy[
            "companion_report_requirements"
        ],
        "decision_gates": policy["decision_gates"],
        "limitations": [
            "The B1 split is an unapproved isolated proposal; all B1-derived counts are proposal-only.",
            "Average-hash near-duplicate distance is a visual similarity proxy, not proof of biological leaf identity or label correctness.",
            "2,353 images remain biologically unresolved; the primary proposal excludes them from the mapped-only metric set.",
            "Cross-class near-duplicates are flagged for review, not merged or relabeled.",
            "The proposed primary subset is not approved and exhibits selection bias relative to the full held-out split.",
            "No training or model evaluation is authorized by this artifact.",
        ],
    }
    validate_audit_artifact(artifact)
    _write_json_atomic(output_path, artifact)
    return artifact


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Build the proposal-only Phase 5 evaluation audit artifact. "
            "This does not approve or apply B1 or any evaluation policy."
        )
    )
    parser.add_argument(
        "--output",
        default=str(DEFAULT_OUTPUT_PATH),
        help="Output path for the audit JSON (default: isolated evaluation path)",
    )
    parser.add_argument(
        "--policy",
        default=str(DEFAULT_POLICY_PATH),
        help="Path to the proposal-only evaluation policy JSON",
    )
    args = parser.parse_args(argv)
    output_path = Path(args.output)
    policy_path = Path(args.policy)
    _refuse_protected_output(output_path)
    artifact = generate_evaluation_audit(
        output_path=output_path, policy_path=policy_path
    )
    primary_name = artifact["primary_strategy"]
    primary = artifact["strategies"][primary_name]
    summary = artifact["exclusion_summary"]
    print("Proposal-only evaluation audit written to " + str(output_path))
    print(f"  status: {artifact['status']} (approved={artifact['approved']})")
    print(
        "  full B1 held-out: "
        f"{artifact['strategies']['full_b1']['eval_total']} "
        f"({artifact['strategies']['full_b1']['validation_total']} val / "
        f"{artifact['strategies']['full_b1']['test_total']} test)"
    )
    print(
        f"  proposed primary ({primary_name}): {primary['eval_total']} "
        f"({primary['validation_total']} val / {primary['test_total']} test)"
    )
    print(
        "  primary exclusions: "
        f"{summary['primary_excluded']} "
        f"(unresolved={summary['cascade']['excluded_unresolved_identity']}, "
        "mapped same-class train near-dup="
        f"{summary['cascade']['excluded_mapped_same_class_train_near_duplicate_le_3']})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
