# AgriScan — Digital Simulation

## 1. Purpose

AgriScan Phase 7 provides a **software-only digital simulation** that exercises the accepted Phase 6 model checkpoint through the existing backend prediction endpoint (`POST /api/predict`). The simulation is a virtual inspection pipeline: it loads images from the accepted test-partition manifest, submits each image to the backend API, records the prediction result, and persists run-level and per-inspection results as JSON.

Phase 7 does not involve physical robot hardware, actuator commands, real-world camera integration, model training, or dataset modification.

## 2. Scope and Non-Goals

### In Scope

| Component | File | Responsibility |
|-----------|------|----------------|
| Camera | `simulation/camera/camera.py` | Loads the first five images from the test partition of `ai_training/dataset/split_manifest.json` in manifest order |
| Navigation | `simulation/navigation/navigation.py` | Defines five fixed virtual inspection locations (Location_1 … Location_5) |
| Robot | `simulation/robot/robot.py` | Virtual robot state machine governing the inspection lifecycle |
| Controller | `simulation/controller.py` | Drives one inspection cycle per location: camera → `POST /api/predict` → record result |
| Results | `simulation/results.py` | Persists run-level and per-inspection results as JSON |
| CLI | `simulation/run.py` | Entry point: `python -m simulation.run` |

### Out of Scope

| Excluded Item | Reason |
|---------------|--------|
| Physical robot hardware | Phase 7 is software-only simulation |
| Direct model inference inside `simulation/` | All AI inference remains exclusively in `ai_services/` |
| Training, retraining, or fine-tuning | Authorized training runs are limited and require separate owner approval |
| New dependencies | No new dependencies may be installed or added to requirements files |
| Dataset or model redistribution | No redistribution without separate legal review |
| Modification of dataset splits, manifests, labels, or image membership | All accepted dataset artifacts are preserved unchanged |

## 3. Component Architecture

`simulation/` is a separate top-level package at the repository root, separate from `ai_services/` and `backend/`. All AI inference and preprocessing remains exclusively in `ai_services/`. The simulation package communicates exclusively through `POST /api/predict` using Flask's test client.

### Data Flow

```
Camera loads image bytes from disk
        |
        v
Controller sends multipart/form-data POST to /api/predict
        |
        v
Backend route validates, decodes, preprocesses image
        |
        v
ai_services preprocessing transforms (RGB, 224×224, float32, /255.0)
        |
        v
Provider selection: KerasProvider (explicitly selected)
        |
        v
Model inference: MobileNetV2 checkpoint (models/best_model.keras)
        |
        v
D2 confidence rule applied
        |
        v
Four-field result: {label, confidence, provider, is_uncertain}
        |
        v
Controller records inspection result
        |
        v
Results persisted as JSON to simulation/results/
```

### Data Flow Details

| Step | Component | Action |
|------|-----------|--------|
| 1 | Camera | Loads first five images from `splits.test.files` in manifest order |
| 2 | Navigation | Assigns image N → Location N |
| 3 | Robot | Transitions IDLE → MOVING → CAPTURING → PROCESSING |
| 4 | Controller | Submits image via `POST /api/predict` (multipart/form-data) |
| 5 | Backend | Validates, decodes, preprocesses image (RGB, 224×224, float32, /255.0, batch dim) |
| 6 | Provider | KerasProvider runs MobileNetV2 inference |
| 7 | Confidence | D2 rule applied (threshold 0.80, healthy boundary 0.50) |
| 8 | Controller | Records prediction result |
| 9 | Robot | Transitions PROCESSING → IDLE (success/failure) or ERROR (fatal) |
| 10 | Results | Persists run-level and per-inspection results as JSON |

## 4. Repository Structure

| Path | Description |
|------|-------------|
| `simulation/` | Top-level simulation package |
| `simulation/__init__.py` | Package marker |
| `simulation/camera/camera.py` | Simulated camera: loads images from accepted test-partition manifest |
| `simulation/robot/robot.py` | Virtual robot state machine |
| `simulation/navigation/navigation.py` | Five fixed virtual inspection locations |
| `simulation/controller.py` | Inspection controller: camera → API → record |
| `simulation/results.py` | Results persistence to JSON |
| `simulation/run.py` | CLI entry point (`python -m simulation.run`) |
| `simulation/tests/test_camera.py` | Camera manifest/partition tests |
| `simulation/tests/test_robot.py` | Robot state machine tests |
| `simulation/tests/test_navigation.py` | Navigation location tests |
| `simulation/tests/test_controller.py` | Controller retry/error tests (mocked API) |
| `simulation/tests/test_integration.py` | Integration test using Flask test client |
| `simulation/results/` | Output directory for JSON run results |
| `backend/app/routes/predict.py` | Prediction endpoint implementation |
| `ai_services/preprocessing/transforms.py` | Image preprocessing (RGB, resize, normalize) |
| `ai_services/providers/keras_provider.py` | Keras model inference |
| `ai_services/providers/mock_provider.py` | Mock provider (no TensorFlow required) |
| `models/best_model.keras` | Trained MobileNetV2 checkpoint (untracked, local only) |
| `ai_training/dataset/split_manifest.json` | Accepted seed-42 split manifest (test partition: 1,403 images) |

## 5. Prerequisites

| Component | Requirement |
|-----------|-------------|
| Python | 3.11 or later |
| Flask | 3.1.3 (declared in `backend/requirements.txt`) |
| Werkzeug | 3.1.9 (declared in `backend/requirements.txt`) |
| Pillow | 10.4.0 (declared in `backend/requirements.txt` and `ai_services/requirements.txt`) |
| TensorFlow | 2.15.1 (required for Keras inference only; not required for mock provider) |
| NumPy | Used by preprocessing; declared in `ai_services/requirements.txt` |
| Model artifact | `models/best_model.keras` (untracked, must be present locally for Keras inference) |
| Split manifest | `ai_training/dataset/split_manifest.json` (test partition: 1,403 images) |

**Important:** TensorFlow is **not** a backend runtime dependency. It is required only for Keras inference. The mock provider works without TensorFlow.

### Environment Setup

Clone or ensure you have the AgriScan repository. The simulation runs from the repository root.

#### Backend Environment

The Flask backend requires:

```
Flask==3.1.3
Werkzeug==3.1.9
```

These are declared in `backend/requirements.txt`.

#### AI Service Dependencies

```
NumPy==1.26.4
Pillow==10.4.0
tensorflow==2.15.1
```

These are declared in `ai_services/requirements.txt`.

#### Model Artifact

The trained model `models/best_model.keras` (9,662,605 bytes, SHA-256 `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a`) must be present locally for Keras inference. It is **untracked** (not in Git) and must be provisioned separately through an approved distribution channel.

## 6. Configuration and Environment Variables

| Variable | Purpose | Required | Default |
|----------|---------|----------|---------|
| `AGRISCAN_PROVIDER` | AI provider selection (`mock` or `keras`) | No | `mock` |

**Important:** The controller (`simulation/controller.py`) unconditionally sets `AGRISCAN_PROVIDER=keras` internally in `_make_api_call()` before each API call. Environment variable overrides are therefore **not** effective for the simulation's prediction calls.

### Environment Tiers

| Tier | Purpose | Dependencies |
|------|---------|--------------|
| Backend installation | Flask API server | Flask, Werkzeug, Pillow |
| Mock-only development/testing | AI service without model | `ai_services/` (no TensorFlow) |
| Keras inference environment | Real model inference | `ai_services/` + TensorFlow + model artifact |
| AI training environment | Model training | TensorFlow, NumPy, Pillow |

## 7. Running the Simulation

### CLI Command

Run from the repository root:

```powershell
python -m simulation.run
```

The simulation:

1. Loads the first five images from the test partition manifest.
2. Submits each image to `POST /api/predict` via Flask's test client.
3. Records one result per location.
4. Persists run-level and per-inspection results as JSON to `simulation/results/`.

### Expected Output

```
Phase 7 simulation run completed: phase7_YYYYMMDD_HHMMSS_xxxxxxxx
  Total inspections: 5
  Successful: 5
  Failed: 0
  Robot state: COMPLETED
  Results saved to: simulation/results/phase7_YYYYMMDD_HHMMSS_xxxxxxxx.json
```

### Exit Codes

| Exit Code | Meaning |
|-----------|---------|
| 0 | Simulation completed successfully |
| 1 | Simulation failed (check stderr for details) |

## 8. Mock Provider Usage

The mock provider (`MockProvider`) works **without TensorFlow** and without a model artifact. It returns deterministic six-class probabilities based on `MOCK_P_HEALTHY=0.95`.

To use the mock provider instead of Keras:

```python
from ai_services.main import select_provider

provider = select_provider("mock")
```

The mock provider is used when `AGRISCAN_PROVIDER=mock` is set **before** importing `ai_services.main`. However, note that the simulation controller unconditionally sets `AGRISCAN_PROVIDER=keras` internally before each API call, so the simulation's prediction calls always use the Keras provider regardless of the environment variable.

## 9. Keras Provider Usage

The Keras provider (`KerasProvider`) loads the trained MobileNetV2 checkpoint `models/best_model.keras` and performs real inference. It requires:

- TensorFlow 2.15.1 installed.
- `models/best_model.keras` present locally (9,662,605 bytes, SHA-256 `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a`).

The model is loaded lazily when `KerasProvider()` is first instantiated:

```python
from ai_services.providers.keras_provider import KerasProvider

provider = KerasProvider()
```

The model is loaded once during provider initialization and reused for every prediction call.

## 10. Camera, Robot, Navigation, and Controller

### Camera

Loads the first five images from the test partition of `ai_training/dataset/split_manifest.json` in manifest order. Records each image identifier and `source_partition: "test"`.

### Navigation

Defines five fixed virtual inspection locations (Location_1 … Location_5). Movement is instantaneous and deterministic.

### Robot

Virtual state machine governing the inspection lifecycle:

| State | Meaning |
|-------|---------|
| `IDLE` | Robot at HOME, ready to begin next inspection |
| `MOVING` | Robot transiting to next inspection location (simulated, instantaneous) |
| `CAPTURING` | Camera has captured image, ready to submit to API |
| `PROCESSING` | API call in progress, awaiting response |
| `RETURNING_HOME` | After fifth inspection, robot returns to HOME |
| `COMPLETED` | All five inspections completed, robot at HOME, results persisted |
| `ERROR` | Terminal fatal error state |

### Controller

Drives one inspection cycle per location: camera → `POST /api/predict` → record result. Applies retry policy (HTTP 503 only, max 4 attempts).

## 11. Input Image and Dataset Requirements

| Attribute | Value |
|-----------|-------|
| Manifest file | `ai_training/dataset/split_manifest.json` |
| Partition | test only (`splits.test`) |
| Count | 1,403 images (accepted seed-42 split) |
| Format | JSON object with `splits.test.files` array of file paths |

### Selection Rule

1. Read `splits.test.files` from `split_manifest.json`.
2. Select the first 5 entries in manifest order.
3. Assign entry 1 → Location_1, entry 2 → Location_2, …, entry 5 → Location_5.
4. Record each image identifier (`filepath`) and `source_partition: "test"`.

Selection is deterministic: same manifest → same first 5 images → same location assignment.

### Image Integrity

- Test images are **not** created, copied, or distributed.
- Existing manifest entries are referenced by path only.
- Dataset splits, manifests, labels, and image membership remain unchanged.

### Missing/Invalid Image Handling

If a selected image file is missing, inaccessible, or invalid:

- Record that location's inspection as failed.
- Do **not** substitute a different image.
- Do **not** reorder or silently skip the selected entry.
- Continue to the next location when safe.

## 12. Run Results and JSON Output

### Output Location

| Attribute | Value |
|-----------|-------|
| Directory | `simulation/results/` |
| Format | JSON |
| Overwrite policy | Never overwrite — each run generates a unique run identifier and a new output file |
| Failure reporting | Report-writing failures are simulation-level failures |

### Run-Level Record

| Field | Type | Description | Required |
|-------|------|-------------|----------|
| `run_id` | string | Unique run identifier (timestamp + 8-char UUID hex) | Yes |
| `started_at` | string | ISO 8601 timestamp when run started | Yes |
| `completed_at` | string or null | ISO 8601 timestamp when run completed; null if failed before completion | Yes |
| `total_inspections` | integer | Total number of inspections (always 5) | Yes |
| `successful_inspections` | integer | Count of inspections with `status: "completed"` | Yes |
| `failed_inspections` | integer | Count of inspections with `status: "failed"` | Yes |
| `model_source` | string | Path to model artifact (e.g., `models/best_model.keras`) | Yes |
| `image_source` | string | Description of image source | Yes |

### Per-Inspection Record

| Field | Type | Description | Required |
|-------|------|-------------|----------|
| `inspection_id` | string | Unique inspection identifier (e.g., `inspection_001`) | Yes |
| `virtual_location` | string | Virtual location name (e.g., `"Location_1"`) | Yes |
| `image_identifier` | string | Image filepath from split manifest | Yes |
| `source_partition` | string | `"test"` | Yes |
| `timestamp` | string | ISO 8601 timestamp | Yes |
| `prediction_label` | string or null | Predicted class label (`"healthy"`, `"diseased"`, `"unknown"`); null if failed | Yes |
| `confidence` | float or null | Model confidence score; null if failed | Yes |
| `provider` | string or null | Provider identifier (`"keras"`); null if failed | Yes |
| `is_uncertain` | boolean or null | D2 uncertainty flag; null if failed | Yes |
| `status` | string | `"completed"` or `"failed"` | Yes |
| `error` | string or null | Error reason if `status: "failed"`; null otherwise | Yes |

### Never Persist

- Probability vectors
- Image bytes

### Duplicate Run-ID Protection

`save_run_results()` raises `ResultsError` if a file with the same `run_id` already exists, preventing accidental overwrite.

## 13. Error Handling and Troubleshooting

### HTTP Status Codes

| HTTP Status | Error Code | Condition | Retry? |
|-------------|------------|-----------|--------|
| 200 | — | Success | N/A |
| 400 | `MISSING_IMAGE` / `EMPTY_FILE` / `INVALID_IMAGE` | Invalid image | No |
| 413 | `FILE_TOO_LARGE` | Oversized image | No |
| 415 | `UNSUPPORTED_FORMAT` | Unsupported format | No |
| 503 | `PROVIDER_UNAVAILABLE` | Provider unavailable | Yes (max 4 attempts) |
| 500 | `INTERNAL_ERROR` | Unexpected internal error | No |

### Retry Policy

Only HTTP 503 provider-unavailable errors are retried, up to 3 retries after the initial attempt (4 attempts total). Timeouts are never retried.

### Error Handling in Controller

The `Controller` class handles errors as follows:

- Missing image file: Record failure, robot returns to IDLE, no API call made.
- HTTP 503 provider unavailable: Retry up to 3 times (4 attempts total), then record failure.
- Other HTTP errors: Record failure, continue to next location.
- Persistence failure: Transition to `ERROR` state, raise `ControllerError`.

## 14. Running Tests

### Run All Simulation Tests

Run from the repository root:

```powershell
pytest simulation/tests -q
```

**Expected:** 36 passed, 0 failed, 0 skipped.

### Run Specific Test Files

```powershell
pytest simulation/tests/test_controller.py -q
pytest simulation/tests/test_robot.py -q
pytest simulation/tests/test_navigation.py -q
pytest simulation/tests/test_camera.py -q
pytest simulation/tests/test_integration.py -q
```

### Run Import Isolation Tests (No TensorFlow Required)

```powershell
pytest ai_services/tests/test_import_isolation.py -q
```

### Run Backend Regression Tests

```powershell
pytest backend/tests/ -q
```

**Expected:** 77 passed.

### Run AI Services Regression Tests

```powershell
pytest ai_services/tests/ --ignore=ai_services/tests/test_keras_provider.py -q
```

**Expected:** 62 passed.

**Note:** `test_keras_provider.py` is excluded because it requires the untracked model artifact `models/best_model.keras`.

## 15. Known Limitations and Deferred Work

| Limitation | Detail |
|------------|--------|
| Model artifact not version-controlled | `models/best_model.keras` is untracked. Cannot be recovered from Git if the working tree is lost. |
| No real-world performance claims | Evaluation uses PlantVillage data; does not establish outdoor/field performance. |
| Unresolved biological identities | 2,353 images (25.2% of dataset) have unresolved leaf identity; may introduce label noise. |
| Licensing restrictions | Dataset: CC BY-SA 3.0 ShareAlike (attribution required). Pretrained weights license unverified. No redistribution without legal review. |
| No retraining | Authorized training runs are limited; no further training without owner approval. |
| Internal use only | Simulation results must not be redistributed without legal review. |
| CLI test not covered | `python -m simulation.run` has no dedicated test. The CLI requires the model artifact and TensorFlow, and writes to `simulation/results/` (no supported redirect). |

## 16. Safety Boundaries

- **No physical robot hardware:** The robot is software-only and virtual.
- **No direct model inference inside `simulation/`:** All AI inference remains exclusively in `ai_services/` and is reachable only through `POST /api/predict`.
- **No training, retraining, or fine-tuning:** Authorized training runs are limited and require separate owner approval.
- **No new dependencies:** No new dependencies may be installed or added to requirements files.
- **No dataset or model redistribution:** No redistribution without separate legal review. Internal use only.
- **Dataset splits, manifests, labels, and image membership remain unchanged.**
- **`development-roadmap.md` and `gitlog.txt` remain untouched.**

## 17. Related Documents

| Document | Path | Relationship |
|----------|------|--------------|
| System Architecture | `architecture.md` | Approved target architecture, module boundaries |
| AI Service Architecture | `docs/ai-service-architecture.md` | AI service provider interface, preprocessing, confidence rule |
| Dataset Preparation | `docs/dataset.md` | Dataset provenance, preparation, training, evaluation |
| Backend Installation and Setup | `docs/installation-and-setup.md` | Windows PowerShell installation, test, startup |
| Backend Configuration | `docs/configuration.md` | `HOST` and `PORT` configuration, validation |
| API Reference | `api-reference.md` | HTTP API contract, prediction response format |
| GitHub and Data Management | `github-and-data-management.md` | Git workflow, artifact management, provenance, limitations |
