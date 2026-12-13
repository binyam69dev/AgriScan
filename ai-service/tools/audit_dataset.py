"""G2 - integrity audit and duplicate policy.

Two deliberately different tiers:

* SHA-256 exact duplicates
    - same class  -> automatically rejected, one representative kept
    - different classes -> NOT auto-resolved; recorded for manual review and
      excluded from splits until a decision exists
* dHash near-duplicates (Hamming <= 6)
    - never removed automatically
    - grouped into connected components so one decision covers one cluster
    - pending clusters are fully retained

Writes manifests/raw.csv, duplicates_exact.csv, conflicting_duplicates.csv,
near_duplicates.csv, decisions/near_duplicate_decisions.csv, audit.json.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dataset_common as dc

POPCOUNT = np.array([bin(i).count("1") for i in range(1 << 16)], dtype=np.uint8)


def popcount64(values: np.ndarray) -> np.ndarray:
    values = values.astype(np.uint64, copy=False)
    return (
        POPCOUNT[(values & np.uint64(0xFFFF)).astype(np.intp)]
        + POPCOUNT[((values >> np.uint64(16)) & np.uint64(0xFFFF)).astype(np.intp)]
        + POPCOUNT[((values >> np.uint64(32)) & np.uint64(0xFFFF)).astype(np.intp)]
        + POPCOUNT[((values >> np.uint64(48)) & np.uint64(0xFFFF)).astype(np.intp)]
    )


class UnionFind:
    def __init__(self) -> None:
        self.parent: dict[str, str] = {}

    def find(self, item: str) -> str:
        self.parent.setdefault(item, item)
        root = item
        while self.parent[root] != root:
            root = self.parent[root]
        while self.parent[item] != root:
            self.parent[item], item = root, self.parent[item]
        return root

    def union(self, a: str, b: str) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


def scan() -> list[dict]:
    rows: list[dict] = []
    files = sorted(p for p in dc.RAW.rglob("*") if p.is_file() and p.suffix.lower() in dc.IMAGE_SUFFIXES)
    for path in files:
        relative = path.relative_to(dc.RAW)
        cls = relative.parts[0]
        if cls not in dc.CLASSES:
            continue
        repo_path = f"raw/color/{relative.as_posix()}"
        row = {
            "repo_path": repo_path,
            "local_path": str(path.relative_to(dc.DATASET).as_posix()),
            "cls": cls,
            "binary_label": dc.BINARY_LABEL[cls],
            "group": "",
            "bytes": path.stat().st_size,
            "sha256": "",
            "width": 0,
            "height": 0,
            "format": "",
            "mode": "",
            "dhash": "",
            "status": "retained",
            "representative": "",
        }
        try:
            with path.open("rb") as handle:
                data = handle.read()
            row["sha256"] = dc.sha256_bytes(data)
            row["bytes"] = len(data)
            facts = dc.inspect_image_bytes(data)
            row.update(width=facts["width"], height=facts["height"],
                       format=facts["format"], mode=facts["mode"])
            from PIL import Image

            with Image.open(path) as image:
                image.load()
                row["dhash"] = f"{dc.dhash(image):016x}"
        except Exception as exc:  # noqa: BLE001
            row["status"] = "decode_failed"
            row["error"] = f"{type(exc).__name__}: {exc}"
        rows.append(row)
    return rows


def exact_duplicates(rows: list[dict]) -> tuple[list[dict], list[dict], int]:
    by_hash: dict[str, list[dict]] = defaultdict(list)
    for row in rows:
        if row["status"] == "retained" and row["sha256"]:
            by_hash[row["sha256"]].append(row)

    duplicate_rows: list[dict] = []
    conflict_rows: list[dict] = []
    removed = 0

    for digest, group in sorted(by_hash.items()):
        if len(group) < 2:
            continue
        classes = {row["cls"] for row in group}
        group.sort(key=lambda r: r["repo_path"])
        if len(classes) == 1:
            representative = group[0]
            representative["representative"] = representative["repo_path"]
            for other in group[1:]:
                other["status"] = "exact_duplicate"
                removed += 1
                duplicate_rows.append({
                    "sha256": digest,
                    "kept": representative["repo_path"],
                    "rejected": other["repo_path"],
                    "class": other["cls"],
                    "reason": "same_class_exact_duplicate",
                })
        else:
            for row in group:
                row["status"] = "conflicting_label"
                conflict_rows.append({
                    "sha256": digest,
                    "repo_path": row["repo_path"],
                    "class": row["cls"],
                    "resolution": "pending_manual_review",
                })
    return duplicate_rows, conflict_rows, removed


def near_duplicates(rows: list[dict]) -> tuple[list[dict], dict[str, list[str]]]:
    candidates = [row for row in rows if row["status"] == "retained" and row["dhash"]]
    hashes = np.array([int(row["dhash"], 16) for row in candidates], dtype=np.uint64)
    uf = UnionFind()
    pairs: list[dict] = []
    for index in range(len(candidates)):
        if index + 1 >= len(candidates):
            break
        distances = popcount64(hashes[index + 1:] ^ hashes[index])
        for offset in np.nonzero(distances <= dc.DHASH_MAX_DISTANCE)[0]:
            other = candidates[index + 1 + int(offset)]
            first = candidates[index]
            uf.union(first["repo_path"], other["repo_path"])
            pairs.append({
                "image_a": first["repo_path"],
                "image_b": other["repo_path"],
                "hamming": int(distances[offset]),
                "same_class": first["cls"] == other["cls"],
                "same_group": first["group"] == other["group"],
            })
    clusters: dict[str, list[str]] = defaultdict(list)
    for row in candidates:
        if row["repo_path"] in uf.parent:
            clusters[uf.find(row["repo_path"])].append(row["repo_path"])
    return pairs, clusters


def apply_decisions(clusters: dict[str, list[str]], path: Path) -> tuple[set[str], list[dict]]:
    """Only explicit, complete, non-contradictory cluster decisions remove files."""
    if not path.exists():
        return set(), []
    decisions: dict[str, str] = {}
    with path.open(newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            decisions[row["image_path"]] = (row.get("decision") or "pending").strip().lower()

    removed: set[str] = set()
    invalid: list[dict] = []
    for cluster_id, members in clusters.items():
        values = [decisions.get(member, "pending") for member in members]
        if any(value not in {"keep", "remove", "pending"} for value in values):
            invalid.append({"cluster": cluster_id, "reason": "unknown decision value", "members": members})
            continue
        if "pending" in values:
            continue  # pending clusters are fully retained
        if "keep" not in values:
            invalid.append({"cluster": cluster_id, "reason": "would remove every member", "members": members})
            continue
        removed.update(member for member, value in zip(members, values) if value == "remove")
    return removed, invalid


def main() -> int:
    parser = argparse.ArgumentParser(description="AgriScan dataset audit (G2)")
    parser.add_argument("--skip-near", action="store_true", help="skip the O(n^2) near-duplicate pass")
    args = parser.parse_args()

    dc.ensure_disk_space()
    leaf_map = dc.load_leaf_map()
    rows = scan()
    for row in rows:
        row["group"] = dc.group_key(row["cls"], row["repo_path"], leaf_map)

    duplicate_rows, conflict_rows, exact_removed = exact_duplicates(rows)

    pairs: list[dict] = []
    clusters: dict[str, list[str]] = {}
    if not args.skip_near:
        pairs, clusters = near_duplicates(rows)

    cluster_ids = {root: f"ND{index:04d}" for index, root in enumerate(sorted(clusters))}
    root_of = {}
    for root, members in clusters.items():
        for member in members:
            root_of[member] = root
    for pair in pairs:
        pair["cluster_id"] = cluster_ids[root_of[pair["image_a"]]]

    decisions_path = dc.DECISIONS / "near_duplicate_decisions.csv"
    removed_near, invalid_clusters = apply_decisions(clusters, decisions_path)

    for row in rows:
        if row["repo_path"] in removed_near:
            row["status"] = "near_duplicate_removed"

    if not decisions_path.exists() and clusters:
        with decisions_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(["cluster_id", "image_path", "class", "leaf_group", "decision", "reviewer", "note"])
            for root, members in sorted(clusters.items()):
                for member in sorted(members):
                    row = next(r for r in rows if r["repo_path"] == member)
                    writer.writerow([cluster_ids[root], member, row["cls"], row["group"], "pending", "", ""])

    fields = ["repo_path", "local_path", "cls", "binary_label", "group", "bytes", "sha256",
              "width", "height", "format", "mode", "dhash", "status", "representative", "error"]
    with (dc.MANIFESTS / "raw.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(sorted(rows, key=lambda r: r["repo_path"]))

    with (dc.MANIFESTS / "duplicates_exact.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["sha256", "kept", "rejected", "class", "reason"])
        writer.writeheader()
        writer.writerows(duplicate_rows)

    with (dc.MANIFESTS / "conflicting_duplicates.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["sha256", "repo_path", "class", "resolution"])
        writer.writeheader()
        writer.writerows(conflict_rows)

    with (dc.MANIFESTS / "near_duplicates.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=["cluster_id", "image_a", "image_b", "hamming", "same_class", "same_group"])
        writer.writeheader()
        writer.writerows(sorted(pairs, key=lambda p: (p["cluster_id"], p["image_a"])))

    retained = [row for row in rows if row["status"] == "retained"]
    status_counts = Counter(row["status"] for row in rows)
    per_class = Counter(row["cls"] for row in retained)
    mapped = sum(1 for row in retained if "|MAP|" in row["group"])
    report = {
        "images_found": len(rows),
        "decode_failures": status_counts.get("decode_failed", 0),
        "exact_duplicate_groups": len({row["sha256"] for row in duplicate_rows}),
        "exact_duplicates_removed": exact_removed,
        "conflicting_label_groups": len({row["sha256"] for row in conflict_rows}),
        "conflicting_label_images": len(conflict_rows),
        "near_duplicate_pairs": len(pairs),
        "near_duplicate_clusters": len(clusters),
        "near_duplicate_largest_cluster": max((len(m) for m in clusters.values()), default=0),
        "near_duplicate_removed_by_decision": len(removed_near),
        "near_duplicate_invalid_clusters": invalid_clusters,
        "retained_images": len(retained),
        "retained_groups": len({row["group"] for row in retained}),
        "retained_mapped": mapped,
        "retained_fallback": len(retained) - mapped,
        "status_counts": dict(status_counts),
        "per_class_retained": {cls: per_class.get(cls, 0) for cls in dc.CLASSES},
        "raw_bytes": sum(row["bytes"] for row in rows),
        "retained_bytes": sum(row["bytes"] for row in retained),
    }
    (dc.MANIFESTS / "audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
