"""G3 - deterministic, leakage-audited split generation.

Assignment is a pure function of the leaf-group key:

    bucket = int.from_bytes(sha256(group)[:4], "little") % 100
    train if bucket < 70, val if bucket < 85, else test

No RNG, no timestamps, no dependence on file order. Running it twice produces
byte-identical CSVs. The tool refuses to write splits that violate any
integrity assertion. A group carrying two disease classes is additionally
required to fall in train, so a known label conflict can never become
evaluation evidence.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dataset_common as dc

SPLIT_NAMES = ("train", "val", "test")
FIELDS = ["repo_path", "local_path", "cls", "binary_label", "group", "sha256", "bytes", "width", "height"]


def split_for(group: str) -> str:
    bucket = int.from_bytes(hashlib.sha256(group.encode("utf-8")).digest()[:4], "little") % 100
    return "train" if bucket < 70 else "val" if bucket < 85 else "test"


def cross_class_groups(rows: list[dict]) -> dict[str, list[str]]:
    """Groups that hold more than one disease class, with their class labels.

    A base-grouped leaf can carry two labels across captures. Such a group is
    kept as data — never relabelled or removed — but it must not become
    evaluation evidence, so the split build asserts it lands in train only
    (see ``dataset/README.md`` §4).
    """
    classes: dict[str, set[str]] = defaultdict(set)
    for row in rows:
        classes[row["group"]].add(row["cls"])
    return {group: sorted(values) for group, values in sorted(classes.items()) if len(values) > 1}


def cross_class_violations(rows: list[dict]) -> dict[str, str]:
    """Cross-class groups that would land outside train, with their split."""
    return {
        group: name
        for group in cross_class_groups(rows)
        if (name := split_for(group)) != "train"
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build deterministic splits (G4)")
    parser.add_argument("--dry-run", action="store_true",
                        help="compute and print every assertion, write nothing")
    args = parser.parse_args()

    dc.ensure_disk_space()
    raw_rows = list(csv.DictReader((dc.MANIFESTS / "raw.csv").open(newline="", encoding="utf-8")))
    retained = [row for row in raw_rows if row["status"] == "retained"]

    excluded = Counter(row["status"] for row in raw_rows if row["status"] != "retained")

    splits: dict[str, list[dict]] = {name: [] for name in SPLIT_NAMES}
    for row in retained:
        splits[split_for(row["group"])].append(row)
    for name in SPLIT_NAMES:
        splits[name].sort(key=lambda r: r["repo_path"])

    groups = {name: {row["group"] for row in splits[name]} for name in SPLIT_NAMES}
    overlap = {
        "train-val": len(groups["train"] & groups["val"]),
        "train-test": len(groups["train"] & groups["test"]),
        "val-test": len(groups["val"] & groups["test"]),
    }
    shas = {name: {row["sha256"] for row in splits[name]} for name in SPLIT_NAMES}
    sha_overlap = {
        "train-val": len(shas["train"] & shas["val"]),
        "train-test": len(shas["train"] & shas["test"]),
        "val-test": len(shas["val"] & shas["test"]),
    }
    missing = {name: [cls for cls in dc.CLASSES if not any(r["cls"] == cls for r in splits[name])]
               for name in SPLIT_NAMES}
    total = sum(len(rows) for rows in splits.values())

    cross_class = cross_class_groups(retained)
    cross_class_splits = {group: split_for(group) for group in cross_class}
    cross_class_outside_train = cross_class_violations(retained)

    assertions = {
        "total_equals_retained": total == len(retained),
        "no_group_overlap": all(value == 0 for value in overlap.values()),
        "no_sha_overlap": all(value == 0 for value in sha_overlap.values()),
        "all_classes_in_all_splits": all(not value for value in missing.values()),
        "no_empty_split": all(splits[name] for name in SPLIT_NAMES),
        "cross_class_groups_train_only": not cross_class_outside_train,
    }
    if not all(assertions.values()):
        print("REFUSING TO WRITE: integrity assertions failed")
        print(json.dumps({"assertions": assertions, "missing": missing,
                          "cross_class_outside_train": cross_class_outside_train}, indent=2))
        return 1

    if not args.dry_run:
        for name in SPLIT_NAMES:
            with (dc.SPLITS / f"{name}.csv").open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(splits[name])

    per_class = {name: Counter(row["cls"] for row in splits[name]) for name in SPLIT_NAMES}
    binary = {
        name: {
            "healthy": sum(1 for row in splits[name] if row["binary_label"] == "healthy"),
            "diseased": sum(1 for row in splits[name] if row["binary_label"] == "diseased"),
        }
        for name in SPLIT_NAMES
    }
    mapped = {name: sum(1 for row in splits[name] if "|MAP|" in row["group"]) for name in SPLIT_NAMES}

    summary = {
        "dry_run": args.dry_run,
        "retained_images": len(retained),
        "excluded": dict(excluded),
        "splits": {name: len(splits[name]) for name in SPLIT_NAMES},
        "share_pct": {name: round(100 * len(splits[name]) / total, 1) for name in SPLIT_NAMES},
        "groups": {name: len(groups[name]) for name in SPLIT_NAMES},
        "group_overlap": overlap,
        "sha_overlap": sha_overlap,
        "missing_classes": missing,
        "assertions": assertions,
        "per_class": {name: {cls: per_class[name].get(cls, 0) for cls in dc.CLASSES} for name in SPLIT_NAMES},
        "binary": binary,
        "mapped": mapped,
        "fallback": {name: len(splits[name]) - mapped[name] for name in SPLIT_NAMES},
        "cross_class_groups": cross_class,
        "cross_class_group_splits": cross_class_splits,
    }
    if not args.dry_run:
        (dc.MANIFESTS / "split_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    lines = [
        "# Split report",
        "",
        f"Generated from `manifests/raw.csv` (deterministic group hashing, no RNG).",
        "",
        f"- retained images: **{len(retained)}**",
        f"- excluded before splitting: {dict(excluded) or 'none'}",
        f"- train / val / test: **{len(splits['train'])} / {len(splits['val'])} / {len(splits['test'])}**"
        f" ({summary['share_pct']['train']}% / {summary['share_pct']['val']}% / {summary['share_pct']['test']}%)",
        f"- unique groups: {len(groups['train'])} / {len(groups['val'])} / {len(groups['test'])}",
        "",
        "## Leakage checks",
        "",
        f"- group overlap: {overlap}",
        f"- exact-image (SHA-256) overlap: {sha_overlap}",
        f"- all six classes present in every split: {not any(missing.values())}",
        f"- cross-class groups confined to train: {not cross_class_outside_train}",
        "",
        "## Class coverage",
        "",
        "| class | train | val | test |",
        "|---|---:|---:|---:|",
    ]
    for cls in dc.CLASSES:
        lines.append(f"| {cls.replace('Tomato___', '')} | {per_class['train'].get(cls, 0)} | "
                     f"{per_class['val'].get(cls, 0)} | {per_class['test'].get(cls, 0)} |")
    lines.append(f"| **healthy (binary)** | {binary['train']['healthy']} | {binary['val']['healthy']} | {binary['test']['healthy']} |")
    lines.append(f"| **diseased (binary)** | {binary['train']['diseased']} | {binary['val']['diseased']} | {binary['test']['diseased']} |")
    lines += [
        "",
        "## Leaf-group provenance",
        "",
        "| split | reliable leaf-map | filename fallback |",
        "|---|---:|---:|",
    ]
    for name in SPLIT_NAMES:
        lines.append(f"| {name} | {mapped[name]} | {summary['fallback'][name]} |")
    lines += [
        "",
        "Fallback images are separated at filename-group level only. Physical-leaf",
        "separation is **not** guaranteed for them.",
        "",
        "## Cross-class groups",
        "",
        "A group holding two disease classes is a label conflict on one physical leaf.",
        "It is kept, never relabelled or removed, and must stay in train so it cannot",
        "become evaluation evidence.",
        "",
        "| group | classes | split |",
        "|---|---|---|",
    ]
    for group, classes in cross_class.items():
        lines.append(f"| `{group}` | {', '.join(c.replace('Tomato___', '') for c in classes)} | "
                     f"{cross_class_splits[group]} |")
    if not cross_class:
        lines.append("| none | - | - |")
    lines += [
        "",
        "## Assertions",
        "",
    ]
    for key, value in assertions.items():
        lines.append(f"- {key}: **{value}**")
    if not args.dry_run:
        (dc.SPLITS / "split_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
