# AgriScan Phase 7 — Integration Guide

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**HEAD:** `7dda4fb3d18a4b3e55580592f7e1fddfb18daaf5`
**Date:** 2026-12-27
**Status:** Implementation guide for the verified Phase 7 digital simulation

---

## 1. Prerequisites and Environment Assumptions

- Operating system: Windows 10/11
- Python 3.11.x available as `python`
- Working directory: repository root `D:\PROJECTS\AgriScan`
- Python environment with Flask and TensorFlow installed
- Commands are run from the repository root using PowerShell

---

## 2. Dependency Installation

Use the existing requirements files. Do not install new dependencies.

```powershell
# From the repository root
.\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
```

Backend runtime dependencies: `Flask==3.1.3`, `Werkzeug==3.1.9`.
Backend development/test dependencies add: `pytest==9.2.0`.

**Note:** The installed environment reports Flask 3.0.3 while `backend/requirements.txt` declares `Flask==3.1.3`. This is a known discrepancy (R-P7-009). The simulation runs with the installed Flask version; no dependency changes were made.

---

## 3. Model File Location and Configuration

The simulation uses the Phase 6 trained checkpoint:

| Item | Value |
|---|---|
| Path | `models/best_model.keras` |
| Architecture | MobileNetV2 alpha=1.0, backbone frozen |
| Input shape | 224×224×3 RGB |
| Classes | `Bacterial_spot`, `Early_blight`, `Late_blight`, `Leaf_Mold`, `Septoria_leaf_spot`, `healthy` |

No configuration changes are needed. The `KerasProvider` loads `models/best_model.keras` automatically from its default path (`repo_root/models/best_model.keras`).

---

## 3.1. Model Setup (External Artifact)

The model checkpoint is **not** committed to Git. It must be obtained through an approved private distribution channel and placed manually.

| Item | Value |
|---|---|
| Destination | `models/best_model.keras` |
| Expected size | 9,662,605 bytes |
| Expected SHA-256 | `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a` |

### Setup Steps (PowerShell)

1. Obtain `best_model.keras` through the approved private distribution channel. Do not download from public sources.
2. Create the `models` directory if it does not exist:

   ```powershell
   New-Item -ItemType Directory -Force -Path "models"
   ```

3. Place `best_model.keras` at `models/best_model.keras`.
4. Verify the SHA-256 checksum:

   ```powershell
   Get-FileHash -Path "models\best_model.keras" -Algorithm SHA256
   ```

   Expected output hash: `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a`

5. Verify the file size:

   ```powershell
   (Get-Item "models\best_model.keras").Length
   ```

   Expected output: `9662605`

**Licensing:** The pretrained weights license is unverified (inferred CC BY-SA 3.0 ShareAlike). Internal use only — do not redistribute without separate legal review (D-07).

---


## 4. Selecting the Keras Provider

The simulation explicitly selects the `keras` provider by setting `AGRISCAN_PROVIDER=keras` before each API call. This ensures the backend route's `select_provider()` resolves to `KerasProvider` rather than the default `mock` provider.

No manual environment variable configuration is required — the controller sets this internally.

---

## 4.1. Dataset Setup (External Artifact)

The dataset images are **not** committed to Git. Only `split_manifest.json` (which lists image paths) is tracked. The actual image files must be obtained through an approved distribution channel and extracted into `data/raw/extracted/`.

### Setup Steps (PowerShell)

1. Obtain the PlantVillage tomato leaf dataset images through the approved distribution channel. Do not download from public sources.
2. Extract images into `data/raw/extracted/` preserving the class-folder structure:

   ```
   data/raw/extracted/
     Bacterial_spot/
     Early_blight/
     Late_blight/
     Leaf_Mold/
     Septoria_leaf_spot/
     healthy/
   ```

3. Place each image at the exact filepath listed in `ai_training/dataset/split_manifest.json` under `splits.test.files`.

4. Verify the five fixed simulation images exist and are readable:

   ```powershell
   $files = @(
     "data/raw/extracted\healthy\aa0058b5-2857-40fd-8b40-24d728574aec___RS_HL 0415.JPG",
     "data/raw/extracted\Late_blight\a5f089d1-5a8e-4c1f-bcc2-c1154c28e824___GHLB2 Leaf 8926.JPG",
     "data/raw/extracted\Leaf_Mold\4172a7c2-35dc-426f-9b59-c7b1908edc5a___Crnl_L.Mold 6710.JPG",
     "data/raw/extracted\Bacterial_spot\6b68592a-aa06-4fac-ac47-b6d341e6f45e___UF.GRC_BS_Lab Leaf 0343.JPG",
     "data/raw/extracted\Septoria_leaf_spot\32cd6444-8f41-47c5-9351-54eb8524abaf___Matt.S_CG 7524.JPG"
   )
   foreach ($f in $files) {
     if (!(Test-Path $f)) { Write-Error "Missing: $f" }
     else { Write-Host "OK: $f" }
   }
   ```

**Licensing:** The dataset is CC BY-SA 3.0 ShareAlike. Attribution required: Hughes, Salathé, and Mohanty, PlantVillage Dataset, Digital Epidemiology Lab, EPHF. Internal use only — do not redistribute without separate legal review (D-07).

### Level 1 vs. Level 2

| Level | Purpose | Required Artifacts |
|---|---|---|
| Level 1 — Real inference & Phase 7 simulation | Run `python -m simulation.run` with real predictions | Model checkpoint + manifest + five test images + dependencies |
| Level 2 — Full dataset preparation & training | Rebuild dataset splits, retrain model | Complete 9,350-image dataset + all preparation metadata |

The five fixed test images are sufficient for Phase 7 simulation. The complete 9,350-image dataset is only required for Level 2 dataset preparation and retraining (which is not currently authorized — D-09 covers only the first training run).

---


## 5. Running the Backend/API

The simulation uses Flask's test client (not a live server), so starting the backend via `backend/main.py` is not required for the simulation. However, if you want to run the backend independently:

```powershell
# From the repository root
.\.venv\Scripts\python.exe -m backend.main
```

Default: `http://127.0.0.1:5000`. Health check: `GET /api/health` returns `{"status":"ok"}`.

The `/api/predict` endpoint accepts `POST` with `multipart/form-data` and file field `image`.

---

## 6. Preflight Validation

Before running the simulation, verify that all required external artifacts are present and valid:

```powershell
python tools/validate_setup.py
```

The validator checks:

- **Python environment** — Python 3.11.x and required dependencies (Flask, TensorFlow, Pillow, NumPy). Each installed version is compared against `backend/requirements.txt`. Mismatches are reported (e.g., `flask 3.0.3 installed, 3.1.3 required`). Missing dependencies are reported separately from version mismatches.
- **Model** — `models/best_model.keras`: existence, size (9,662,605 bytes), SHA-256 (`d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a`)
- **Manifest** — `ai_training/dataset/split_manifest.json`: readability and test partition
- **Images** — All five test-partition images: existence and decodability (via Pillow). Each path is resolved against the repository root; absolute paths, drive-qualified paths, and paths that escape the repository root are rejected.

Exit code `0` means all real-inference prerequisites are satisfied. Exit code `1` means one or more checks failed — review the per-check output before running the simulation.

Each check is reported individually with a `[PASS]` or `[FAIL]` prefix. The total number of checks equals the number of reported results.

---


## 7. Executing the Simulation

Run the simulation from the repository root **only after** `python tools/validate_setup.py` passes:

```powershell
python -m simulation.run
```

**Prerequisites:** `models/best_model.keras` and the five test-partition images must be present (see Sections 3.1 and 4.1). Run `python tools/validate_setup.py` first to confirm.

**What happens:**
1. The `KerasProvider` loads `models/best_model.keras` (may take ~20 seconds on first run due to TensorFlow initialization)
2. The camera loads the first 5 images from the test partition of `ai_training/dataset/split_manifest.json` in manifest order
3. For each image: submit via `POST /api/predict` (multipart/form-data, `keras` provider), record result
4. After 5 inspections: persist results as JSON to `simulation/results/`
5. Print summary: run ID, inspection counts, robot state (`COMPLETED`)

**Expected output:**

```
Phase 7 simulation run completed: phase7_YYYYMMDD_HHMMSS_xxxxxxxx
  Total inspections: 5
  Successful: 5
  Failed: 0
  Robot state: COMPLETED
  Results saved to: simulation/results\phase7_YYYYMMDD_HHMMSS_xxxxxxxx.json
```

---

## 7. Understanding the Five Inspection Results

Each inspection record contains:

| Field | Meaning |
|---|---|
| `inspection_id` | `inspection_001` through `inspection_005` |
| `virtual_location` | `Location_1` through `Location_5` |
| `image_identifier` | Filepath from `split_manifest.json` test partition |
| `source_partition` | `"test"` |
| `prediction_label` | `"healthy"`, `"diseased"`, `"unknown"`, or null if failed |
| `confidence` | Model confidence (0–1), null if failed |
| `provider` | `"keras"` or null if failed |
| `is_uncertain` | D2 uncertainty flag, null if failed |
| `status` | `"completed"` or `"failed"` |
| `error` | Error reason if failed, null otherwise |

The run-level record contains `run_id`, `started_at`, `completed_at`, `total_inspections` (5), `successful_inspections`, `failed_inspections`, `model_source`, `image_source`.

---

## 8. JSON Output Location and Structure

- Directory: `simulation/results/`
- Each run generates a unique file: `phase7_<timestamp>_<8-char-hash>.json`
- Existing run results are never overwritten
- Probability vectors and image bytes are never persisted

Example output file: `simulation/results/phase7_20261227_013813_55d34a9f.json`

```json
{
  "run": {
    "run_id": "phase7_20261227_013813_55d34a9f",
    "started_at": "2026-12-27T01:36:40Z",
    "completed_at": "2026-12-27T01:38:13Z",
    "total_inspections": 5,
    "successful_inspections": 5,
    "failed_inspections": 0,
    "model_source": "models/best_model.keras",
    "image_source": "ai_training/dataset/split_manifest.json (test partition)"
  },
  "inspections": [
    {
      "inspection_id": "inspection_001",
      "virtual_location": "Location_1",
      "image_identifier": "data/raw/extracted\\healthy\\...___RS_HL 0415.JPG",
      "source_partition": "test",
      "timestamp": "2026-12-27T01:36:40Z",
      "prediction_label": "healthy",
      "confidence": 0.9978,
      "provider": "keras",
      "is_uncertain": false,
      "status": "completed",
      "error": null
    }
  ]
}
```

---

## 9. Common Errors and Troubleshooting

| Error | Cause | Resolution |
|---|---|---|
| `ProviderUnavailableError` → HTTP 503 | Model artifact missing or corrupt | Verify `models/best_model.keras` exists |
| `INVALID_IMAGE` → HTTP 400 | Corrupt or undecodable image | Recorded as failed, simulation continues |
| `UNSUPPORTED_FORMAT` → HTTP 415 | Format not JPEG/PNG | Recorded as failed, simulation continues |
| `FILE_TOO_LARGE` → HTTP 413 | Image exceeds size/pixel limit | Recorded as failed, simulation continues |
| Missing `image` field | No file uploaded | Recorded as failed, simulation continues |
| Timeout | API call exceeds time budget | No retry, recorded as failed, simulation continues |
| Manifest corruption | `split_manifest.json` unreadable | Fatal — simulation enters `ERROR`, stops |
| Persistence failure | Cannot write to `simulation/results/` | Fatal — transitions to `ERROR`, no `COMPLETED` |
| Model missing | `models/best_model.keras` absent | Obtain via approved private channel, verify SHA-256 |
| Model checksum mismatch | `models/best_model.keras` corrupt or wrong version | Re-obtain via approved private channel, verify SHA-256 |
| Test image missing | Manifest-selected image file absent | Extract dataset image to the manifest path |
| Manifest invalid | `split_manifest.json` malformed or missing test partition | Re-obtain manifest via approved channel |
| Dependency missing | Flask, TensorFlow, Pillow, or NumPy not importable | Install via `backend\requirements.txt` and `requirements-dev.txt` |
| Python version wrong | Not Python 3.11.x | Install Python 3.11.x |

**Note:** Only HTTP 503 (provider unavailable) is retried, up to 3 retries after the initial attempt (4 total attempts). All other errors are not retried.

---

## 10. Running the Tests

Run the Phase 7 test suite from the repository root:

```powershell
# Normal test run
python -m pytest simulation\tests -q

# Without creating bytecode or pytest cache
python -B -m pytest -p no:cacheprovider simulation\tests -q
```

**Expected result:** 28 tests passing (24 unit + 4 integration), covering camera manifest loading, robot state transitions, navigation, controller retry/error behavior, and end-to-end `POST /api/predict` integration with a real test image.

---

## 11. Files and Directories

| Path | Purpose |
|---|---|
| `simulation/run.py` | CLI entry point (`python -m simulation.run`) |
| `simulation/controller.py` | Inspection controller: camera → API → record |
| `simulation/camera/camera.py` | Loads first 5 test-partition images from manifest |
| `simulation/navigation/navigation.py` | Five fixed virtual locations |
| `simulation/robot/robot.py` | Virtual robot state machine |
| `simulation/results.py` | JSON persistence with unique run IDs |
| `simulation/tests/test_*.py` | 28 unit and integration tests |
| `simulation/results/*.json` | Generated run results (not committed) |
| `models/best_model.keras` | Phase 6 trained checkpoint |
| `ai_training/dataset/split_manifest.json` | Accepted seed-42 split manifest |
