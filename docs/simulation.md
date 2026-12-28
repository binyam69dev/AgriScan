# AgriScan Phase 7 — Digital Simulation

**Phase:** 7 — Simulation & Integration  
**Project:** AgriScan  
**Branch:** `backup/pre-flutter-development`  
**HEAD:** `0485734c9dc0de9dacc76d2be80b4d002cff41ea`  
**Document status:** Production-quality technical documentation  
**Review type:** Documentation-only (read-only)  
**Scope:** Phase 7 digital simulation — model integration, end-to-end testing, and software simulation  

---

## Table of Contents

- [1. Purpose](#1-purpose)
- [2. Scope and Non-Goals](#2-scope-and-non-goals)
- [3. Component Architecture](#3-component-architecture)
- [4. Repository Structure](#4-repository-structure)
- [5. Prerequisites](#5-prerequisites)
- [6. Environment Setup](#6-environment-setup)
- [7. Configuration and Environment Variables](#7-configuration-and-environment-variables)
- [8. Running the Simulation](#8-running-the-simulation)
- [9. Mock Provider Usage](#9-mock-provider-usage)
- [10. Keras Provider Usage](#10-keras-provider-usage)
- [11. Camera, Robot, Navigation, and Controller](#11-camera-robot-navigation-and-controller)
- [12. Input Image and Dataset Requirements](#12-input-image-and-dataset-requirements)
- [13. Run Results and JSON Output](#13-run-results-and-json-output)
- [14. Error Handling and Troubleshooting](#14-error-handling-and-troubleshooting)
- [15. Running Tests](#15-running-tests)
- [16. Verified Test Counts and Acceptance Criteria](#16-verified-test-counts-and-acceptance-criteria)
- [17. Known Limitations and Deferred Work](#17-known-limitations-and-deferred-work)
- [18. Team Workflow and Contribution Guidance](#18-team-workflow-and-contribution-guidance)
- [19. Safety Boundaries](#19-safety-boundaries)
- [20. Phase 7 Completion Status](#20-phase-7-completion-status)

---

## 1. Purpose

AgriScan Phase 7 provides a **software-only digital simulation** that exercises the accepted Phase 6 model checkpoint through the existing backend prediction endpoint (`POST /api/predict`). The simulation is a virtual inspection pipeline: it loads images from the accepted test-partition manifest, submits each image to the backend API, records the prediction result, and persists run-level and per-inspection results as JSON.

Phase 7 does not involve physical robot hardware, actuator commands, real-world camera integration, model training, or dataset modification.

---

## 2. Scope and Non-Goals

### In Scope

| Component | File | Responsibility |
|---|---|---|
| Camera | `simulation/camera/camera.py` | Loads the first five images from the test partition of `ai_training/dataset/split_manifest.json` in manifest order |
| Navigation | `simulation/navigation/navigation.py` | Defines five fixed virtual inspection locations (Location_1 … Location_5) |
| Robot | `simulation/robot/robot.py` | Virtual robot state machine governing the inspection lifecycle |
| Controller | `simulation/controller.py` | Drives one inspection cycle per location: camera → `POST /api/predict` → record result |
| Results | `simulation/results.py` | Persists run-level and per-inspection results as JSON |
| CLI | `simulation/run.py` | Entry point: `python -m simulation.run` |

### Out of Scope

| Excluded Item | Reason |
|---|---|
| Physical robot hardware | Phase 7 is software-only simulation |
| Direct model inference inside `simulation/` | All AI inference remains exclusively in `ai_services/` |
| Training, retraining, or fine-tuning | D-09 authorized only the first controlled MobileNetV2 training run |
| New dependencies | No new dependencies may be installed or added to requirements files |
| Dataset or model redistribution | No redistribution without separate legal review (D-07) |
| Modification of dataset splits, manifests, labels, or image membership | All accepted dataset artifacts are preserved unchanged |
| Modification of `development-roadmap.md` or `gitlog.txt` | These files remain untouched |

---

## 3. Component Architecture

`simulation/` is a separate top-level package at the repository root, separate from `ai_services/` and `backend/`. All AI inference and preprocessing remains exclusively in `ai_services/`. The simulation package communicates exclusively through `POST /api/predict` using Flask's test client.

### Component Diagram

```
simulation/
├── __init__.py
├── camera/
│   ├── __init__.py
│   └── camera.py            # Simulated camera: loads images from test manifest
├── robot/
│   ├── __init__.py
│   └── robot.py             # Virtual robot state machine
├── navigation/
│   ├── __init__.py
│   └── navigation.py        # Five fixed virtual inspection locations
├── controller.py            # Inspection controller: camera → API → record
├── results.py               # Results persistence to JSON
├── run.py                   # CLI entry point: python -m simulation.run
└── tests/
    ├── __init__.py
    ├── test_camera.py       # Camera manifest/partition tests
    ├── test_robot.py        # Robot state machine tests
    ├── test_navigation.py   # Navigation location tests
    ├── test_controller.py   # Controller retry/error tests (mocked API)
    └── test_integration.py  # Integration test using Flask test client
```

### Data Flow

```
Camera loads image bytes from disk
        │
        ▼
Controller sends multipart/form-data POST to /api/predict
        │
        ▼
Backend route validates, decodes, preprocesses image
        │
        ▼
ai_services preprocessing transforms (RGB, 224×224, float32, /255.0)
        │
        ▼
Provider selection: KerasProvider (explicitly selected)
        │
        ▼
Model inference: MobileNetV2 checkpoint (models/best_model.keras)
        │
        ▼
D2 confidence rule applied
        │
        ▼
Four-field result: {label, confidence, provider, is_uncertain}
        │
        ▼
Controller records inspection result
        │
        ▼
Results persisted as JSON to simulation/results/
```

### Data Flow Details

| Step | Component | Action |
|---|---|---|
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

---

## 4. Repository Structure

| Path | Description |
|---|---|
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

---

## 5. Prerequisites

| Component | Requirement |
|---|---|
| Python | 3.11 or later |
| Flask | 3.1.3 (declared in `backend/requirements.txt`) |
| Werkzeug | 3.1.9 (declared in `backend/requirements.txt`) |
| Pillow | 10.4.0 (declared in `backend/requirements.txt`) |
| TensorFlow | 2.15.1 (required for Keras inference only; not required for mock provider) |
| NumPy | Used by preprocessing; not declared in any requirements file (known gap) |
| Model artifact | `models/best_model.keras` (untracked, must be present locally for Keras inference) |
| Split manifest | `ai_training/dataset/split_manifest.json` (test partition: 1,403 images) |

**Important:** TensorFlow is **not** a backend runtime dependency. It is required only for Keras inference. The mock provider works without TensorFlow.

---

## 6. Environment Setup

### Repository Setup

Clone or ensure you have the AgriScan repository at `D:\PROJECTS\AgriScan` (or any directory). The simulation runs from the repository root.

### Backend Environment

The Flask backend requires:
```
Flask==3.1.3
Werkzeug==3.1.9
```

These are declared in `backend/requirements.txt`.

### TensorFlow (Keras Inference Only)

TensorFlow 2.15.1 is required **only** for Keras inference (`KerasProvider`). It is **not** required for mock provider operation. TensorFlow is not declared in `backend/requirements.txt`.

### Model Artifact

The trained model `models/best_model.keras` (9,662,605 bytes, SHA-256 `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a`) must be present locally for Keras inference. It is **untracked** (not in Git) and must be provisioned separately.

### NumPy

NumPy is used by `ai_services/preprocessing/transforms.py` but is not declared in any requirements file. This is a known dependency declaration gap.

---

## 7. Configuration and Environment Variables

| Variable | Purpose | Required | Default |
|---|---|---|---|
| `AGRISCAN_PROVIDER` | AI provider selection (`mock` or `keras`) | No | `mock` |

**Important:** The controller (`simulation/controller.py`) unconditionally sets `AGRISCAN_PROVIDER=keras` internally in `_make_api_call()` before each API call. Environment variable overrides are therefore **not** effective for the simulation's prediction calls.

### Environment Tiers

| Tier | Purpose | Dependencies |
|---|---|---|
| Backend installation | Flask API server | Flask, Werkzeug, Pillow |
| Mock-only development/testing | AI service without model | ai_services (no TensorFlow) |
| Keras inference environment | Real model inference | ai_services + TensorFlow + model artifact |
| AI training environment | Model training | TensorFlow, NumPy, Pillow |

---

## 8. Running the Simulation

### CLI Command

```powershell
python -m simulation.run
```

Run from the repository root. The simulation:
1. Loads the first five images from the test partition manifest
2. Submits each image to `POST /api/predict` via Flask's test client
3. Records one result per location
4. Persists run-level and per-inspection results as JSON to `simulation/results/`

### Expected Output

```
Phase 7 simulation run completed: phase7_20261227_012935_128ed266
  Total inspections: 5
  Successful: 5
  Failed: 0
  Robot state: COMPLETED
  Results saved to: simulation/results/phase7_20261227_012935_128ed266.json
```

### Exit Codes

| Exit Code | Meaning |
|---|---|
| 0 | Simulation completed successfully |
| 1 | Simulation failed (check stderr for details) |

---

## 9. Mock Provider Usage

The mock provider (`MockProvider`) works **without TensorFlow** and without a model artifact. It returns deterministic six-class probabilities based on `MOCK_P_HEALTHY=0.95`.

To use the mock provider instead of Keras:

```python
from ai_services.main import select_provider

provider = select_provider("mock")
```

The mock provider is used when `AGRISCAN_PROVIDER=mock` is set **before** importing `ai_services.main`. However, note that the simulation controller (`simulation/controller.py`) unconditionally sets `AGRISCAN_PROVIDER=keras` internally in `_make_api_call()`, so the simulation's prediction calls always use the Keras provider regardless of the environment variable.

---

## 10. Keras Provider Usage

The Keras provider (`KerasProvider`) loads the trained MobileNetV2 checkpoint `models/best_model.keras` and performs real inference. It requires:

- TensorFlow 2.15.1 installed
- `models/best_model.keras` present locally (9,662,605 bytes, SHA-256 `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a`)

The model is loaded lazily when `KerasProvider()` is first instantiated:

```python
from ai_services.providers.keras_provider import KerasProvider

provider = KerasProvider()
```

The model is loaded once during provider initialization and reused for every prediction call.

---

## 11. Camera, Robot, Navigation, and Controller

### Camera

Loads the first five images from the test partition of `ai_training/dataset/split_manifest.json` in manifest order. Records each image identifier and `source_partition: "test"`.

### Navigation

Defines five fixed virtual inspection locations (Location_1 … Location_5). Movement is instantaneous and deterministic.

### Robot

Virtual state machine governing the inspection lifecycle:

| State | Meaning |
|---|---|
| `IDLE` | Robot at HOME, ready to begin next inspection |
| `MOVING` | Robot transiting to next inspection location (simulated, instantaneous) |
| `CAPTURING` | Camera has captured image, ready to submit to API |
| `PROCESSING` | API call in progress, awaiting response |
| `RETURNING_HOME` | After fifth inspection, robot returns to HOME |
| `COMPLETED` | All five inspections completed, robot at HOME, results persisted |
| `ERROR` | Terminal fatal error state |

### Controller

Drives one inspection cycle per location: camera → `POST /api/predict` → record result. Applies retry policy (HTTP 503 only, max 4 attempts).

---

## 12. Input Image and Dataset Requirements

| Attribute | Value |
|---|---|
| Manifest file | `ai_training/dataset/split_manifest.json` |
| Partition | test only (`splits.test`) |
| Count | 1,403 images (accepted seed-42 split) |
| Format | JSON object with `splits.test.files` array of file paths |

### Selection Rule

1. Read `splits.test.files` from `split_manifest.json`
2. Select the first 5 entries in manifest order
3. Assign entry 1 → Location_1, entry 2 → Location_2, …, entry 5 → Location_5
4. Record each image identifier (`filepath`) and `source_partition: "test"`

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

---

## 13. Run Results and JSON Output

### Output Location

| Attribute | Value |
|---|---|
| Directory | `simulation/results/` |
| Format | JSON |
| Overwrite policy | Never overwrite — each run generates a unique run identifier and a new output file |
| Failure reporting | Report-writing failures are simulation-level failures |

### Run-Level Record

| Field | Type | Description | Required |
|---|---|---|---|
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
|---|---|---|---|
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

---

## 14. Error Handling and Troubleshooting

### HTTP Status Codes

| HTTP Status | Error Code | Condition | Retry? |
|---|---|---|---|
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
- Missing image file: Record failure, robot returns to IDLE, no API call made
- HTTP 503 provider unavailable: Retry up to 3 times (4 attempts total), then record failure
- Other HTTP errors: Record failure, continue to next location
- Persistence failure: Transition to `ERROR` state, raise `ControllerError`

---

## 15. Running Tests

### Run All Simulation Tests

```powershell
pytest simulation/tests -q
```

**Expected:** 36 passed, 0 failed, 0 skipped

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

**Expected:** 77 passed

### Run AI Services Regression Tests

```powershell
pytest ai_services/tests/ --ignore=ai_services/tests/test_keras_provider.py -q
```

**Expected:** 62 passed

**Note:** `test_keras_provider.py` is excluded because it requires the untracked model artifact `models/best_model.keras`.

### Run Combined Verification

```powershell
pytest simulation/tests/ backend/tests/ ai_services/tests/ --ignore=ai_services/tests/test_keras_provider.py -q
```

**Expected:** 175 passed (36 simulation + 77 backend + 62 AI Services)

**Note:** The combined command uses `ai_services/tests/` which already includes `test_import_isolation.py`. Do not list `test_import_isolation.py` separately — that would run it twice.

---

## 16. Verified Test Counts and Acceptance Criteria

### Test Counts

| Test Category | Count | Files | Notes |
|---|---|---|---|
| Phase 7 simulation tests (baseline) | 28 | 5 files in `simulation/tests/` | Camera, robot, navigation, controller, integration |
| Phase 7 simulation tests (after Step 7) | **36** | 5 existing + 3 new files, 3 existing modified | 28 + 8 new test functions |
| Step 4 import-isolation tests | 6 | 1 file (`ai_services/tests/test_import_isolation.py`) | Verify TensorFlow isolation |
| Backend regression tests | 77 | All files in `backend/tests/` (Phase 2: 50; Phase 4 prediction tests: 27) | Verify no regression after Step 4 dependency changes |
| AI Services regression tests | 62 | All files in `ai_services/tests/` (excluding keras_provider) | Verify no regression after Step 4 dependency changes |
| Combined Step 4 total | **145** | 3 test suites | 6 + 77 + 62 = 145; **this is not the Phase 7 simulation test count** |

**Important:** The combined Step 4 total of 145 represents the aggregate of three separate test categories verified during Step 4. It should **not** be confused with the Phase 7 simulation test count of 36.

### Acceptance Criteria

| # | Criterion | Verification Method | Status |
|---|---|---|---|
| AC-P7-001 | `simulation/` package is a top-level package separate from `ai_services/` and `backend/` | File system inspection; import test from repository root | Implemented |
| AC-P7-002 | CLI command `python -m simulation.run` executes from repository root | Execute command; verify successful run | Implemented (no dedicated test) |
| AC-P7-003 | Exactly five fixed locations defined (Location_1 … Location_5) | Code inspection; navigation test | Implemented |
| AC-P7-004 | First five test-partition images selected in manifest order; image N → Location N | Camera test against `split_manifest.json` | Implemented |
| AC-P7-005 | `POST /api/predict` called with `multipart/form-data`, file field `image` | Controller test; integration test | Implemented |
| AC-P7-006 | `keras` provider explicitly selected (not default `mock`) | Controller test; verify `provider_id="keras"` | Implemented |
| AC-P7-007 | HTTP 503 retried max 3 times after initial (4 total); no other error retried | Controller test; mock 503/timeout/invalid responses | Implemented |
| AC-P7-008 | Timeout causes zero retries | Controller test; mock timeout | Implemented |
| AC-P7-009 | Recoverable failures return to `IDLE` and continue | Robot test; controller test | Implemented |
| AC-P7-010 | Fatal errors enter terminal `ERROR`; no further inspections | Robot test; manifest corruption scenario | Implemented |
| AC-P7-011 | `COMPLETED` requires both HOME return and successful persistence | Robot test; results test | Implemented |
| AC-P7-012 | Persistence failure → `RETURNING_HOME → ERROR`; no `COMPLETED` | Results test; simulate write failure | Implemented |
| AC-P7-013 | Exactly five inspection records per run, including failures | Results test; count records | Implemented |
| AC-P7-014 | Failed records retain location + image identifier; null prediction fields | Results test; inspect failed record fields | Implemented |
| AC-P7-015 | No probability vectors or image bytes persisted | Results test; inspect output JSON | Implemented |
| AC-P7-016 | Unique run ID per run; no overwrite of existing results | Results test; run twice, verify two files | Implemented |
| AC-P7-017 | Invalid transitions rejected | Robot test; attempt invalid transitions | Implemented |
| AC-P7-018 | Full test suite passes with zero failures | Execute `pytest simulation/tests -q` | Implemented (model-dependent tests excluded) |
| AC-P7-019 | No new dependencies added | Requirements files unchanged | Implemented |
| AC-P7-020 | `development-roadmap.md` and `gitlog.txt` untouched | Git diff verification | Implemented |

---

## 17. Known Limitations and Deferred Work

| Limitation | Detail |
|---|---|
| Model artifact not version-controlled | `models/best_model.keras` is untracked. Cannot be recovered from Git if the working tree is lost. |
| No real-world performance claims | Evaluation uses PlantVillage data; does not establish outdoor/field performance. |
| Unresolved biological identities | 2,353 images (25.2% of dataset) have unresolved leaf identity; may introduce label noise. |
| Licensing restrictions | Dataset: CC BY-SA 3.0 ShareAlike (attribution required). Pretrained weights license unverified. No redistribution without legal review (D-07). |
| No retraining | D-09 authorized only the first controlled training run; no further training without owner approval. |
| Internal use only | Simulation results must not be redistributed without legal review. |
| NumPy dependency undeclared | NumPy is used by `ai_services/preprocessing/transforms.py` and `ai_training/training/train_phase6.py` but is not declared in any requirements file. |
| CLI test not covered | `python -m simulation.run` has no dedicated test. The CLI requires the model artifact and TensorFlow, and writes to `simulation/results/` (no supported redirect). |

---

## 18. Team Workflow and Contribution Guidance

1. Clone or ensure you have the AgriScan repository at the desired location.
2. Ensure Python 3.11+ is installed.
3. Install backend dependencies: `Flask==3.1.3`, `Werkzeug==3.1.9`.
4. Optionally install TensorFlow 2.15.1 for Keras inference (not required for mock provider).
5. Obtain `models/best_model.keras` separately if Keras inference is needed.
6. Run from repository root: `python -m simulation.run`.
7. Run tests: `pytest simulation/tests -q`.
8. Do not modify dataset splits, manifests, labels, or image membership.
9. Do not modify `development-roadmap.md` or `gitlog.txt`.
10. Simulation results are internal use only; do not redistribute without legal review.

---

## 19. Safety Boundaries

- **No physical robot hardware**: The robot is software-only and virtual.
- **No direct model inference inside `simulation/`**: All AI inference remains exclusively in `ai_services/` and is reachable only through `POST /api/predict`.
- **No training, retraining, or fine-tuning**: D-09 authorized only the first controlled MobileNetV2 training run.
- **No new dependencies**: No new dependencies may be installed or added to requirements files.
- **No dataset or model redistribution**: No redistribution without separate legal review (D-07). Internal use only.
- **Dataset splits, manifests, labels, and image membership remain unchanged**.
- **`development-roadmap.md` and `gitlog.txt` remain untouched**.

---

## 20. Phase 7 Completion Status

Phase 7 — Digital Simulation is **complete**:

| Component | Status |
|---|---|
| `simulation/` package | Implemented and tracked in Git |
| Camera, robot, navigation, controller, results | Implemented |
| CLI entry point (`python -m simulation.run`) | Implemented |
| `POST /api/predict` integration | Implemented |
| Mock provider (TensorFlow-free) | Implemented |
| Keras provider (TensorFlow-dependent) | Implemented |
| Results persistence (JSON) | Implemented |
| Simulation tests (36 tests, 5 files) | All passing |
| Backend regression tests (77 tests) | All passing |
| AI Services regression tests (62 tests) | All passing |
| Combined test suite (175 tests) | All passing |

---

## Cross-References

| Document | Purpose |
|---|---|
| `docs/phase-7-functional-and-nonfunctional-requirements.md` | Functional and non-functional requirements |
| `docs/phase-7-data-and-results-specification.md` | JSON schema, manifest selection, persistence rules |
| `docs/phase-7-risk-and-decision-register.md` | Risks, limitations, decisions |
| `docs/phase-7-implementation-plan.md` | Implementation progress and remaining work |
| `FINAL_PHASE_6_DECISION_PACKAGE.md` | Owner decisions D-05 through D-09, M-1 through M-5 |
| `development-roadmap.md` | Phase 7 position, dependencies, exit gate |

---

**End of document.**