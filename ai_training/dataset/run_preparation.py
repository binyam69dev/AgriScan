"""Run the full Phase 5 dataset preparation pipeline.

This script instantiates DatasetPreparator, runs the complete
preparation pipeline, and generates all required artifacts.

A targeted ``--near-duplicates-only`` mode recomputes near-duplicate
evidence against the existing saved manifest and split manifest without
re-extracting images or regenerating splits.
"""

from __future__ import annotations

import argparse
import os

from .prepare import (
    ArtifactLock,
    DatasetPreparator,
    PreparationConfig,
    atomic_write_json,
    generate_near_duplicate_artifacts_from_saved_metadata,
    write_near_duplicate_artifacts,
)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description="AgriScan Phase 5 dataset preparation"
    )
    parser.add_argument(
        "--near-duplicates-only",
        action="store_true",
        help=(
            "Recompute and persist near-duplicate artifacts from the existing "
            "prepared dataset manifest and split manifest only."
        ),
    )
    args = parser.parse_args(argv)

    if args.near_duplicates_only:
        run_near_duplicates_only()
    else:
        run_full_preparation()


def run_full_preparation() -> None:
    config = PreparationConfig()
    extracted_dir = "data/raw/extracted"
    output_dir = config.output_dir

    os.makedirs(output_dir, exist_ok=True)

    preparator = DatasetPreparator(config)

    print("=" * 60)
    print("AgriScan Phase 5 - Dataset Preparation Pipeline")
    print("=" * 60)
    print()

    with ArtifactLock(output_dir):
        # Run the full pipeline
        result = preparator.run(extracted_dir)

        print("Pipeline complete.")
        print(f"  Total images: {result.total_images}")
        print(f"  Decodable: {result.decodable_images}")
        print(f"  Corrupt: {result.corrupt_images}")
        print(f"  Unique hashes: {result.unique_hashes}")
        print(f"  Duplicate groups: {result.duplicate_groups}")
        print(f"  Extra duplicate copies: {result.extra_duplicate_copies}")
        print(f"  Near-duplicate pairs: {len(result.near_duplicate_report)}")
        print(f"  Near-duplicate hash size: {config.near_duplicate_hash_size}")
        print(f"  Near-duplicate threshold: {config.near_duplicate_threshold}")
        print(f"  Total groups: {len(result.groups)}")
        print(
            f"  Split sizes: train={len(result.split['train'])}, "
            f"validation={len(result.split['validation'])}, "
            f"test={len(result.split['test'])}"
        )
        print(f"  Leakage free: {result.leakage_report['leakage_free']}")
        print(f"  Reproducible: {result.reproducibility_report['reproducible']}")
        print()

        # Generate all artifact files
        _write_manifest(result, output_dir)
        _write_class_counts(result, output_dir)
        _write_group_counts(result, output_dir)
        _write_integrity_report(result, output_dir)
        _write_sha256_manifest(result, output_dir)
        _write_duplicate_report(result, output_dir)
        _write_near_duplicate_artifacts(result, output_dir)
        _write_exclusion_report(result, output_dir)
        _write_split_manifest(result, output_dir)
        _write_leakage_report(result, output_dir)
        _write_reproducibility_report(result, output_dir)
        _write_provenance(result, output_dir)

    print()
    print("All artifacts written to " + output_dir)
    print()

    # Print summary
    _print_summary(result)


def run_near_duplicates_only() -> None:
    """Recompute near-duplicate evidence against existing saved metadata."""
    config = PreparationConfig()
    output_dir = config.output_dir
    manifest_path = os.path.join(output_dir, "manifest.json")
    split_manifest_path = os.path.join(output_dir, "split_manifest.json")

    with ArtifactLock(output_dir):
        artifact, report = generate_near_duplicate_artifacts_from_saved_metadata(
            config,
            manifest_path=manifest_path,
            split_manifest_path=split_manifest_path,
            output_dir=output_dir,
        )

    pairs_path = os.path.join(output_dir, "near_duplicate_pairs.json")
    report_path = os.path.join(output_dir, "near_duplicate_report.json")
    print("Near-duplicate detection complete.")
    print(f"  method: {artifact['method']}")
    print(f"  hash_size: {artifact['hash_size']}")
    print(f"  threshold: {artifact['threshold']}")
    print(f"  total_pairs: {artifact['total_pairs']}")
    print(f"  same_split_pairs: {artifact['same_split_pairs']}")
    print(f"  cross_split_pairs: {artifact['cross_split_pairs']}")
    print(f"  train_validation_pairs: {artifact['train_validation_pairs']}")
    print(f"  train_test_pairs: {artifact['train_test_pairs']}")
    print(f"  validation_test_pairs: {artifact['validation_test_pairs']}")
    print(f"  same_class_pairs: {artifact['same_class_pairs']}")
    print(f"  cross_class_pairs: {artifact['cross_class_pairs']}")
    print(f"  same_class_cross_split: {artifact['same_class_cross_split']}")
    print(f"  cross_class_cross_split: {artifact['cross_class_cross_split']}")
    print(f"  hamming_distance_distribution: {artifact['hamming_distance_distribution']}")
    print(f"  persisted pair records: {len(artifact['pairs'])}")
    print(f"  pairs artifact: {pairs_path}")
    print(f"  report artifact: {report_path} ({report['total_pairs']} total pairs)")


def _write_manifest(result, output_dir: str) -> None:
    """Write full dataset manifest."""
    manifest = {
        "total_images": result.total_images,
        "decodable_images": result.decodable_images,
        "corrupt_images": result.corrupt_images,
        "images": result.integrity_report,
    }
    path = os.path.join(output_dir, "manifest.json")
    atomic_write_json(path, manifest)
    print("  Wrote " + path)


def _write_class_counts(result, output_dir: str) -> None:
    """Write class count report."""
    report = {
        "total_images": result.total_images,
        "class_counts": result.class_counts,
    }
    path = os.path.join(output_dir, "class_counts.json")
    atomic_write_json(path, report)
    print("  Wrote " + path)


def _write_group_counts(result, output_dir: str) -> None:
    """Write group count report."""
    group_sizes = {}
    for gid, members in result.groups.items():
        group_sizes[gid] = len(members)

    sizes_counter = {}
    for size in group_sizes.values():
        sizes_counter[str(size)] = sizes_counter.get(str(size), 0) + 1

    report = {
        "total_groups": len(result.groups),
        "single_member_groups": sum(1 for s in group_sizes.values() if s == 1),
        "multi_member_groups": sum(1 for s in group_sizes.values() if s > 1),
        "max_group_size": max(group_sizes.values()) if group_sizes else 0,
        "group_size_distribution": sizes_counter,
        "groups": group_sizes,
    }
    path = os.path.join(output_dir, "group_counts.json")
    atomic_write_json(path, report)
    print("  Wrote " + path)


def _write_integrity_report(result, output_dir: str) -> None:
    """Write integrity and decoding report."""
    report = {
        "total_checked": result.total_images,
        "decodable": result.decodable_images,
        "corrupt": result.corrupt_images,
        "corrupt_files": [
            r for r in result.integrity_report if not r["decodable"]
        ],
    }
    path = os.path.join(output_dir, "integrity_report.json")
    atomic_write_json(path, report)
    print("  Wrote " + path)


def _write_sha256_manifest(result, output_dir: str) -> None:
    """Write SHA-256 hash manifest."""
    manifest = {
        "total_images": result.total_images,
        "unique_hashes": result.unique_hashes,
        "hashes": {
            r["filepath"]: r["sha256"]
            for r in result.integrity_report
            if r["sha256"]
        },
    }
    path = os.path.join(output_dir, "sha256_manifest.json")
    atomic_write_json(path, manifest)
    print("  Wrote " + path)


def _write_duplicate_report(result, output_dir: str) -> None:
    """Write exact duplicate report."""
    report = {
        "duplicate_groups": result.duplicate_groups,
        "extra_duplicate_copies": result.extra_duplicate_copies,
        "groups": result.duplicate_report,
    }
    path = os.path.join(output_dir, "duplicate_report.json")
    atomic_write_json(path, report)
    print("  Wrote " + path)


def _write_near_duplicate_artifacts(result, output_dir: str) -> None:
    """Write near-duplicate pair and report artifacts from pair records."""
    manifest_by_path = {
        record["filepath"]: {"class": record["class"]}
        for record in result.integrity_report
    }
    split_by_path = {}
    for split_name, filepaths in result.split.items():
        for filepath in filepaths:
            split_by_path[filepath] = split_name
    write_near_duplicate_artifacts(
        result.near_duplicate_report,
        hash_size=result.config.near_duplicate_hash_size,
        threshold=result.config.near_duplicate_threshold,
        output_dir=output_dir,
        manifest_by_path=manifest_by_path,
        split_by_path=split_by_path,
    )
    print("  Wrote " + os.path.join(output_dir, "near_duplicate_pairs.json"))
    print("  Wrote " + os.path.join(output_dir, "near_duplicate_report.json"))


def _write_exclusion_report(result, output_dir: str) -> None:
    """Write exclusion report."""
    report = {
        "excluded_classes": [
            "Tomato___Target_Spot",
            "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
            "Tomato___Tomato_mosaic_virus",
            "Tomato___Spider_mites Two-spotted_spider_mite",
        ],
        "excluded_non_tomato_classes": 28,
        "excluded_reason": "Outside approved six-class tomato dataset scope",
        "corrupt_files_excluded": result.corrupt_images,
        "duplicate_copies_excluded_from_splits": result.extra_duplicate_copies,
    }
    path = os.path.join(output_dir, "exclusion_report.json")
    atomic_write_json(path, report)
    print("  Wrote " + path)


def _write_split_manifest(result, output_dir: str) -> None:
    """Write train/validation/test split manifest."""
    report = {
        "random_seed": result.config.random_seed,
        "train_ratio": result.config.train_ratio,
        "val_ratio": result.config.val_ratio,
        "test_ratio": result.config.test_ratio,
        "group_based": True,
        "splits": {
            "train": {
                "image_count": len(result.split["train"]),
                "files": result.split["train"],
            },
            "validation": {
                "image_count": len(result.split["validation"]),
                "files": result.split["validation"],
            },
            "test": {
                "image_count": len(result.split["test"]),
                "files": result.split["test"],
            },
        },
        "class_distribution": result.split_class_counts,
    }
    path = os.path.join(output_dir, "split_manifest.json")
    atomic_write_json(path, report)
    print("  Wrote " + path)


def _write_leakage_report(result, output_dir: str) -> None:
    """Write leakage verification report."""
    path = os.path.join(output_dir, "leakage_report.json")
    atomic_write_json(path, result.leakage_report)
    print("  Wrote " + path)


def _write_reproducibility_report(result, output_dir: str) -> None:
    """Write reproducibility report."""
    path = os.path.join(output_dir, "reproducibility_report.json")
    atomic_write_json(path, result.reproducibility_report)
    print("  Wrote " + path)


def _write_provenance(result, output_dir: str) -> None:
    """Write provenance, revision, license, and attribution record."""
    path = os.path.join(output_dir, "provenance.json")
    atomic_write_json(path, result.provenance)
    print("  Wrote " + path)


def _print_summary(result) -> None:
    """Print a summary of the preparation results."""
    print()
    print("=" * 60)
    print("Phase 5 Dataset Preparation - Summary")
    print("=" * 60)
    print()
    print("Dataset: PlantVillage tomato leaf images")
    print("Source: " + result.config.archive_source)
    print("Revision: " + result.config.archive_revision)
    print("License: " + result.config.license)
    print()
    print("Classes retained: " + str(len(result.class_counts)))
    for cls, count in sorted(result.class_counts.items()):
        print(f"  {cls}: {count}")
    print()
    print(
        "Splits (group-based, seed=" + str(result.config.random_seed) + "):"
    )
    for split_name in ["train", "validation", "test"]:
        count = len(result.split[split_name])
        pct = count / result.total_images * 100 if result.total_images > 0 else 0
        print(f"  {split_name}: {count} images ({pct:.1f}%)")
    print()
    print(
        "Integrity: "
        + str(result.decodable_images)
        + " decodable, "
        + str(result.corrupt_images)
        + " corrupt"
    )
    print(
        "Duplicates: "
        + str(result.duplicate_groups)
        + " groups, "
        + str(result.extra_duplicate_copies)
        + " extra copies"
    )
    print("Near-duplicates: " + str(result.near_duplicate_pairs) + " pairs")
    print("Leakage-free: " + str(result.leakage_report["leakage_free"]))
    print("Reproducible: " + str(result.reproducibility_report["reproducible"]))


if __name__ == "__main__":
    main()
