# Dataset tooling (Phase 4)

Offline preparation of the PlantVillage tomato subset. Nothing here is imported
by the backend at runtime; the frozen Phase 2/3 modules are untouched.

| File | Purpose |
|---|---|
| `dataset_common.py` | paths, source metadata, group keys, hashing, image checks |
| `fetch_dataset.py` | G1 — manifest-driven, resumable, verified download |
| `audit_dataset.py` | G2 — integrity QC, exact + near-duplicate detection |
| `build_splits.py` | G4 — deterministic group-hash splits with leak assertions |
| `build_processed.py` | G5 — 224×224 RGB PNG cache, idempotent |

Run from `ai-service/`:

```powershell
.\venv\Scripts\python.exe tools\fetch_dataset.py --self-test-timeout  # offline deadline proof
.\venv\Scripts\python.exe tools\fetch_dataset.py --all
.\venv\Scripts\python.exe tools\audit_dataset.py
.\venv\Scripts\python.exe tools\build_splits.py --dry-run
.\venv\Scripts\python.exe tools\build_splits.py
.\venv\Scripts\python.exe tools\build_processed.py
```

## Testing without touching the real dataset

Every script resolves its root from `AGRISCAN_DATASET_ROOT`:

```powershell
$env:AGRISCAN_DATASET_ROOT = "$env:TEMP\agriscan-smoke"
```

with these subdirectories pre-created:

```
raw\plantvillage_color
manifests\source_files        <- copy color_train.txt, color_test.txt, leaf-map.json here
manifests\decisions
processed\tomato_224
splits
logs
```

`fetch_dataset.py --per-class 2` fetches a small balanced sample, so the whole
chain can be exercised end to end. `build_splits.py --dry-run` prints every
assertion and writes nothing.

## Guarantees are asserted, not assumed

- `fetch_dataset.py` never renames a `.part` file into place until the bytes
  decode and hash correctly; resume re-verifies SHA-256 and refetches on any
  mismatch, so a truncated file cannot survive a restart.
- `build_splits.py` exits non-zero and writes nothing if any integrity assertion
  fails (count reconciliation, group overlap, SHA overlap, class coverage,
  cross-class group outside `train`).
- `build_processed.py` re-uses a cache file only if it decodes to 224×224 RGB,
  and rebuilds it otherwise.

See `../dataset/README.md` for provenance, the licensing caveat and the full
pipeline description.
