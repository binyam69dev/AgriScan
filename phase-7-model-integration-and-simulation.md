# AgriScan Phase 7 — Model Integration and Simulation

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**HEAD:** `8b61d3dc273778569b9e7ffab3ee8e9b2f26a0ca`
**Date:** 2026-12-27
**Status:** Implemented and verified

---

## 1. Overview

Phase 7 implements a software-only digital simulation pipeline that exercises the approved Phase 6 MobileNetV2 model through the existing `POST /api/predict` endpoint. The simulation provides a virtual robot inspection workflow across five fixed virtual locations, using images exclusively from the accepted seed-42 test partition. No physical robot hardware, GUI, actuators, or new dependencies are required.

---

## 2. Model Integration

### 2.1 Model Artifact

The simulation uses the Phase 6 trained checkpoint:

| Item | Value |
|---|---|
| Path | `models/best_model.keras` |
| Architecture | MobileNetV2 alpha=1.0, backbone frozen |
| Input shape | 224×224×3 RGB |
| Head | GlobalAveragePooling2D → Dropout(0.2) → Dense(6, softmax) |
| Total parameters | 2,265,670 |
| Trainable parameters | 7,686 |
| Non-trainable parameters | 2,257,984 |

### 2.2 Model Output Classes

The model produces six-class probabilities in canonical order:

1. `Bacterial_spot`
2. `Early_blight`
3. `Late_blight`
4. `Leaf_Mold`
4. `Septoria_leaf_spot`
5. `healthy`

### 2.3 Public Binary Prediction Behavior

The AI service applies the approved D2 confidence and uncertainty decision rule:

- `p_healthy` = probability of the `healthy` class
- `p_diseased` = sum of the five disease-class probabilities
- `confidence` = max(`p_healthy`, `p_diseased`)
- Confidence below 0.80 → label `"unknown"`, `is_uncertain: true`
- Confidence at least 0.80 and `p_healthy` at least 0.50 → label `"healthy"`, `is_uncertain: false`
- Confidence at least 0.80 and `p_healthy` below 0.50 → label `"diseased"`, `is_uncertain: false`
- Threshold is inclusive at 0.80

The public prediction result contains exactly four fields: `label`, `confidence`, `provider`, `is_uncertain`.

---

## 3. AI Service and Flask API Architecture

### 3.1 Separation of Concerns

| Component | Responsibility | Location |
|---|---|---|
| Model loading and inference | Loads `models/best_model.keras` once at init, reuses across calls | `ai_services/providers/keras_provider.py` |
| Preprocessing | RGB conversion, 224×224 resize, /255.0 normalization, batch dimension | `ai_services/preprocessing/transforms.py` |
| Confidence/uncertainty | D2 decision rule | `ai_services/utils/confidence.py` |
| Prediction endpoint | `POST /api/predict`, multipart/form-data image upload | `backend/app/routes/predict.py` |
| Simulation | Virtual robot, camera, navigation, controller, results | `simulation/` (top-level package) |

**Constraint:** The `simulation/` package never imports model inference or preprocessing logic directly. All AI inference remains exclusively in `ai_services/` and is reachable only through `POST /api/predict` using Flask's test client.

### 3.2 Endpoint Contract

| Item | Value |
|---|---|
| Endpoint | `POST /api/predict` |
| Content type | `multipart/form-data` |
| File field | `image` |
| Provider | `keras` (explicitly selected, not default `mock`) |
| Success response | Four-field JSON: `label`, `confidence`, `provider`, `is_uncertain` |
| Error responses | 400 (invalid image), 413 (oversized), 415 (unsupported format), 503 (provider unavailable), 500 (internal error) |

---

## 4. Virtual Robot and Navigation

### 4.1 Five Fixed Inspection Locations

| Location | Name |
|---|---|
| 1 | `Location_1` |
| 2 | `Location_2` |
| 3 | `Location_3` |
| 4 | `Location_4` |
| 5 | `Location_5` |

Movement is instantaneous and deterministic. The navigation module defines five fixed locations with no physical movement simulation.

### 4.2 Robot State Machine

| State | Meaning |
|---|---|
| `IDLE` | Robot at HOME, ready to begin next inspection |
| `MOVING` | Robot transiting to next inspection location (instantaneous) |
| `CAPTURING` | Camera has captured image, ready to submit to API |
| `PROCESSING` | API call in progress, awaiting response |
| `RETURNING_HOME` | After fifth inspection, robot returns to HOME |
| `COMPLETED` | All five inspections completed, robot at HOME, results persisted |
| `ERROR` | Terminal fatal error state |

### 4.3 Valid State Transitions

| From | To | Condition |
|---|---|---|
| `IDLE` | `MOVING` | Begin next inspection |
| `MOVING` | `CAPTURING` | Arrive at inspection location |
| `CAPTURING` | `PROCESSING` | Submit captured image to API |
| `PROCESSING` | `CAPTURING` | HTTP 503 retry, within retry limit |
| `PROCESSING` | `IDLE` | Successful prediction |
| `PROCESSING` | `IDLE` | Recoverable inspection failure |
| `PROCESSING` | `ERROR` | Fatal simulation failure |
| `IDLE` | `RETURNING_HOME` | All five inspections processed |
| `RETURNING_HOME` | `COMPLETED` | Robot returned HOME and results persisted |
| `RETURNING_HOME` | `ERROR` | Final persistence failed |

`ERROR` is terminal — no outgoing transitions. Invalid transitions (e.g., `CAPTURING → MOVING` without API call, `COMPLETED → MOVING` without new run, `ERROR → any state`) are rejected.

---

## 5. Image Selection

- **Source:** `ai_training/dataset/split_manifest.json` — test partition only (1,403 images in accepted seed-42 split)
- **Selection rule:** First five images from the test partition in manifest order
- **Assignment:** Image N → Location N (first → Location_1, …, fifth → Location_5)
- **Missing/invalid image:** Recorded as failed, no substitution, no reordering, no skipping; continue to next location when safe
- **No test images are created, copied, or distributed** — existing manifest entries are referenced by path only

---

## 6. Retry and Failure Policy

### 6.1 Retry Policy

Only HTTP 503 (provider unavailable) errors are retried:

| Error Type | Max Retries | Total Attempts | Behavior on Exhaustion |
|---|---|---|---|
| Provider unavailable (503) | 3 retries after initial | 4 | Record failure, continue to next location |
| Invalid image (400) | None | 1 | Record failure, continue |
| Unsupported format (415) | None | 1 | Record failure, continue |
| Oversized image (413) | None | 1 | Record failure, continue |
| Other 4xx/5xx | None | 1 | Record failure, continue |
| Timeout | None | 1 | Record failure, continue |

### 6.2 Recoverable vs. Fatal Failures

**Recoverable failures** return to `IDLE` and the next inspection proceeds:
- Invalid image, unsupported format, oversized image, provider unavailable (retries exhausted), other HTTP errors, timeout

**Fatal failures** enter terminal `ERROR`:
- Invalid internal state transition, corrupted/unusable manifest, component initialization failure, persistence failure

---

## 7. Result Persistence

### 7.1 Output Location

- Directory: `simulation/results/`
- Each run generates a unique run identifier and a new output file
- Existing run results are never overwritten
- Probability vectors and image bytes are never persisted

### 7.2 Run-Level Record

| Field | Type | Description |
|---|---|---|
| `run_id` | string | Unique run identifier |
| `started_at` | string | ISO 8601 timestamp |
| `completed_at` | string or null | ISO 8601 timestamp, null if failed before completion |
| `total_inspections` | integer | Always 5 |
| `successful_inspections` | integer | Count of completed inspections |
| `failed_inspections` | integer | Count of failed inspections |
| `model_source` | string | `models/best_model.keras` |
| `image_source` | string | `ai_training/dataset/split_manifest.json (test partition)` |

### 7.3 Per-Inspection Record

| Field | Type | Description |
|---|---|---|
| `inspection_id` | string | Unique inspection identifier |
| `virtual_location` | string | Location name (e.g., `Location_1`) |
| `image_identifier` | string | Image filepath from split manifest |
| `source_partition` | string | `"test"` |
| `timestamp` | string | ISO 8601 timestamp |
| `prediction_label` | string or null | `"healthy"`, `"diseased"`, `"unknown"`, or null |
| `confidence` | float or null | Model confidence score, null if failed |
| `provider` | string or null | `"keras"` or null if failed |
| `is_uncertain` | boolean or null | D2 uncertainty flag, null if failed |
| `status` | string | `"completed"` or `"failed"` |
| `error` | string or null | Error reason if failed, null otherwise |

Exactly five inspection records exist per run, one per location, including any failed inspections.

### 7.4 Completion Criteria

`COMPLETED` requires **both**:
1. The virtual robot has successfully returned HOME.
2. Final JSON results have been successfully persisted.

If final persistence fails, the robot transitions `RETURNING_HOME → ERROR` (terminal), does not report successful completion, and stops all further simulation activity.

---

## 8. CLI Execution

**Command:**

```powershell
python -m simulation.run
```

- `simulation/run.py` is the module entry point
- Run from the repository root
- Orchestrates a single simulation run: 5 inspections → persist results → report summary
- Exits with status 0 on success, non-zero on failure

---

## 9. Verification Evidence

| Item | Value |
|---|---|
| Unit + integration tests | 28 tests passing |
| Final CLI run | 5 inspections, 5 successful, 0 failed |
| Robot final state | `COMPLETED` |
| Results persisted | Yes, to `simulation/results/phase7_<timestamp>_<hash>.json` |
| Run-ID consistency | CLI message, JSON metadata, and filename all match |
| No result overwrite | Confirmed — duplicate run IDs raise `ResultsError` |

---

## 10. What Is Not Included

- Physical robot hardware, GUI, actuators, or hardware control
- Direct model inference inside `simulation/`
- Training, retraining, or fine-tuning
- New dependencies
- Dataset or model redistribution
- Flutter/mobile application
- Real-world field deployment
