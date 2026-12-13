"""G5 - reproducible processed cache.

PNG (lossless) 224x224 RGB, produced with exactly the Phase 3 transform
(convert("RGB") -> resize(224, 224, BILINEAR)) and numbered by the source
SHA-256 so every cache file stays traceable to one raw image.

Idempotent: an existing file that decodes to 224x224 RGB is reused, otherwise
it is rebuilt. Re-running never changes the bytes of a correct file.
"""

from __future__ import annotations

import argparse
import csv
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

import dataset_common as dc

WORKERS = 6


def processed_name(sha256: str) -> str:
    return f"{sha256[:16]}.png"


def build_one(row: dict) -> dict:
    source = dc.DATASET / row["local_path"]
    target = dc.PROCESSED / processed_name(row["sha256"])

    # Render the canonical image once; it is both the comparison baseline and
    # (if needed) the thing that gets encoded, so reuse costs one decode and
    # never re-encodes a correct file.
    canvas = dc.normalized_rgb(source)
    expected = canvas.tobytes()
    reused = False

    if target.exists():
        try:
            with Image.open(target) as image:
                image.load()
                reused = (
                    image.size == dc.IMAGE_SIZE
                    and image.mode == "RGB"
                    and image.tobytes() == expected
                )
        except Exception:  # noqa: BLE001 - corrupt cache entry gets rebuilt
            reused = False
        if not reused:
            target.unlink()

    if not reused:
        canvas.save(target, format="PNG", optimize=True)

    with Image.open(target) as image:
        image.load()
        if image.size != dc.IMAGE_SIZE or image.mode != "RGB":
            raise ValueError(f"{target.name}: {image.size} {image.mode}")
        if image.tobytes() != expected:
            raise ValueError(f"{target.name}: cache content does not match source")

    return {
        "sha256": row["sha256"],
        "processed_name": target.name,
        "bytes": target.stat().st_size,
        "width": dc.IMAGE_SIZE[0],
        "height": dc.IMAGE_SIZE[1],
        "mode": "RGB",
        "split": row["split"],
        "cls": row["cls"],
        "binary_label": row["binary_label"],
        "group": row["group"],
        "repo_path": row["repo_path"],
        "reused": reused,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build the processed PNG cache (G5)")
    parser.add_argument("--workers", type=int, default=WORKERS)
    args = parser.parse_args()

    dc.ensure_disk_space()
    rows: list[dict] = []
    for split in ("train", "val", "test"):
        with (dc.SPLITS / f"{split}.csv").open(newline="", encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                row["split"] = split
                rows.append(row)

    print(f"processed cache: {len(rows)} images, workers={min(args.workers, WORKERS)}")
    results = []
    failures = []
    with ThreadPoolExecutor(max_workers=min(args.workers, WORKERS)) as pool:
        futures = {pool.submit(build_one, row): row for row in rows}
        for index, future in enumerate(futures, 1):
            row = futures[future]
            try:
                results.append(future.result())
            except Exception as exc:  # noqa: BLE001
                failures.append({"repo_path": row["repo_path"], "error": f"{type(exc).__name__}: {exc}"})
            if index % 250 == 0:
                print(f"  {index}/{len(rows)} done, failures={len(failures)}")

    results.sort(key=lambda r: r["repo_path"])

    # A 64-bit prefix collision would silently overwrite a cache file.
    by_name: dict[str, set[str]] = {}
    for row in results:
        by_name.setdefault(row["processed_name"], set()).add(row["sha256"])
    collisions = {name: sorted(hashes) for name, hashes in by_name.items() if len(hashes) > 1}
    if collisions:
        print(f"REFUSING: processed-name collisions: {collisions}")
        return 1
    fields = ["sha256", "processed_name", "bytes", "width", "height", "mode",
              "split", "cls", "binary_label", "group", "repo_path"]
    with (dc.MANIFESTS / "processed.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(results)

    if failures:
        with (dc.LOGS / "processed_failures.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["repo_path", "error"])
            writer.writeheader()
            writer.writerows(failures)

    total_bytes = sum(row["bytes"] for row in results)
    print(f"built={sum(1 for r in results if not r['reused'])} reused={sum(1 for r in results if r['reused'])} "
          f"failures={len(failures)} total={total_bytes/1048576:.1f} MiB")
    print(f"per-split: {dict(Counter(r['split'] for r in results))}")
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
