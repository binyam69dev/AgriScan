# AgriScan Phase 7 — Digital Simulation Architecture

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**HEAD:** `1687cffdada914406961c3125f354b3428b83687`
**Date:** 2026-12-27
**Review type:** Documentation-only (read-only architecture record)
**Status:** Documented — awaiting owner approval for implementation
**Source of truth:** `development-roadmap.md` Phase 7 row — "Integration and Simulation"

---

## 1. Overview, Scope, and Explicit Exclusions

### 1.1 Purpose

This document records the Phase 7 digital simulation architecture and the owner decisions that govern it. Per `development-roadmap.md`, Phase 7 is **model integration, end-to-end testing, and software simulation**. It provides a software-only virtual inspection pipeline that exercises the approved Phase 6 model through the existing `POST /api/predict` endpoint, without physical robot hardware.

Phase 7 depends on Phases 4 and 6 (per the roadmap dependency diagram) and its exit gate is end-to-end, integration, and regression tests passing.

### 1.2 Scope

- A top-level `simulation/` Python package, separate from `ai_services/` and `backend/`.
- A virtual robot state machine that inspects five fixed virtual locations.
- A simulated camera that loads images exclusively from the accepted seed-42 test partition of `ai_training/dataset/split_manifest.json`.
- An inspection controller that submits each captured image to the backend via `POST /api/predict` (Flask test client) and records one result per location.
- JSON persistence of run-level and per-inspection results to `simulation/results/`, with a unique run identifier per run.
- A CLI entry point: `python -m simulation.run`.
- Automated tests covering the state machine, retry policy, completion/persistence behavior, and end-to-end prediction integration.

### 1.3 Explicit Exclusions

The following are **out of scope** for Phase 7 and must not be introduced by this documentation or any implementation derived from it:

- **Physical robot hardware.** Not required for software development, AI training, or simulation. The robot is software-only and virtual.
- **Direct model inference inside `simulation/`.** The simulation package must never import or call model inference/preprocessing logic directly. All AI inference remains exclusively in `ai_services/` and is reachable only through `POST /api/predict`.
- **Training, retraining, or fine-tuning.** D-09 authorized only the first controlled MobileNetV2 training run, which has completed. No additional training runs are authorized without a separate explicit owner decision.
- **New dependencies.** No new dependencies may be installed or added to requirements files.
- **Dataset or model redistribution.** No redistribution of datasets, pretrained weights, or trained model artifacts without separate legal review (D-07). Internal use only.
- **Modification of dataset splits, manifests, labels, or image membership.** All accepted dataset artifacts are preserved unchanged.
- **Modification of `development-roadmap.md` or `gitlog.txt`.** These files remain untouched.

---

## 2. Top-Level `simulation/` Package Structure

`simulation/` is a separate top-level package at the repository root, separate from `ai_services/` and `backend/`, per `development-roadmap.md` Section 3 ("Simulation belongs in `simulation/`").

```
simulation/
├── __init__.py
├── camera/
│   ├── __init__.py
│   └── camera.py            # Simulated camera: loads images from accepted test-partition manifest
├── robot/
│   ├── __init__.py
│   └── robot.py             # Virtual robot state machine
├── navigation/
│   ├── __init__.py
│   └── navigation.py        # Five fixed virtual inspection locations
├── controller.py            # Inspection controller: camera → API → record per location
├── results.py               # Results persistence to JSON
├── run.py                   # CLI entry point
└── tests/
    ├── __init__.py
    ├── test_camera.py
    ├── test_robot.py
    ├── test_navigation.py
    ├── test_controller.py
    └── test_integration.py  # Integration test using Flask test client against POST /api/predict
```

### Package-ownership constraint

All AI inference and preprocessing remains exclusively in `ai_services/`. The simulation package communicates exclusively through the existing `POST /api/predict` endpoint using Flask's test client for automated tests. `simulation/` must not import model-loading, preprocessing, or confidence-aggregation logic from `ai_services/`.

---

## 3. Component Responsibilities and `POST /api/predict` Integration

| Component | Responsibility |
|---|---|
| `camera.py` | Loads the first five images from the test partition of `ai_training/dataset/split_manifest.json` in manifest order. Rejects out-of-partition selections. Records each image identifier and `test` partition. |
| `navigation.py` | Defines five fixed virtual inspection locations (Location_1 … Location_5). Deterministic, instantaneous movement. |
| `robot.py` | Virtual robot state machine governing the inspection lifecycle and valid/invalid transitions. |
| `controller.py` | Drives one full inspection cycle per location: camera → `POST /api/predict` → record result. Applies retry and error policy. |
| `results.py` | Persists run-level and per-inspection results as JSON to `simulation/results/` with a unique run identifier. Never overwrites an existing run result. |
| `run.py` | CLI entry point (`python -m simulation.run`). Orchestrates a single simulation run. |

### 3.1 Integration Path

- **Endpoint:** `POST /api/predict` (implemented in `backend/app/routes/predict.py`, registered via `backend/app/__init__.py`).
- **Transport:** `multipart/form-data` with the file field named `image`. This matches the actual route implementation, which reads `request.files.get("image")`.
- **Provider selection:** The controller must explicitly select the `keras` provider (`provider_id="keras"`). `ai_services/main.py::select_provider()` defaults to the `AGRISCAN_PROVIDER` environment variable or `"mock"` when `provider_id` is `None`. The simulation must not silently rely on the default `mock` provider.
- **No second pipeline:** The simulation reuses the existing API and AI service. It does not create a second preprocessing or inference pipeline.
- **Input:** Image bytes read from disk, sent as multipart/form-data.
- **Preprocessing:** Performed server-side by `ai_services/preprocessing/transforms.py` (RGB conversion, 224×224 resize, /255.0 normalization, batch dimension → `(1, 224, 224, 3)` float32).
- **Output contract:** Exactly four fields — `label` (`"healthy"` / `"diseased"` / `"unknown"`), `confidence`, `provider`, `is_uncertain` (D2 decision rule, confidence threshold 0.80, healthy boundary 0.50).
- **The simulation never persists probability vectors or image bytes.**

### 3.2 Backend error mapping (as implemented)

| HTTP status | Error code | Condition | Retry? |
|---|---|---|---|
| 200 | — | Success, record prediction result | N/A |
| 400 | `MISSING_IMAGE` / `EMPTY_FILE` / `INVALID_IMAGE` | Invalid image | No |
| 413 | `FILE_TOO_LARGE` | Oversized image | No |
| 415 | `UNSUPPORTED_FORMAT` | Unsupported format | No |
| 503 | `PROVIDER_UNAVAILABLE` | Provider unavailable | Yes, max 3 retries after initial (4 total) |
| 500 | `INTERNAL_ERROR` | Unexpected internal error | No |

---

## 4. Five Fixed Inspection Locations and Test-Partition Image Selection

### 4.1 Image Source

- Source: accepted seed-42 split from `ai_training/dataset/split_manifest.json` — **test partition only** (1,403 images).
- Test images are **not** created, copied, or distributed. Existing manifest entries are referenced by path only.

### 4.2 Selection Rule

- Select the **first five images from the test partition in manifest order**.
- Assignment: first selected image → Location 1, second → Location 2, …, fifth → Location 5.
- Record each image identifier and `source_partition: "test"` in the result record.

### 4.3 Missing / Invalid Image Handling

- If a selected image file is missing, inaccessible, or invalid: record that location's inspection as failed.
- Do **not** substitute a different image.
- Do **not** reorder or silently skip the selected entry.
- Continue to the next location when safe.

---

## 5. Virtual Robot State Machine — Valid and Invalid Transitions

### 5.1 States

| State | Meaning |
|---|---|
| `IDLE` | Robot at HOME, ready to begin next inspection |
| `MOVING` | Robot transiting to next inspection location (instantaneous, deterministic) |
| `CAPTURING` | Camera has captured image, ready to submit to API |
| `PROCESSING` | API call in progress, awaiting response |
| `RETURNING_HOME` | After fifth inspection, robot returns to HOME |
| `COMPLETED` | All five inspections completed, robot at HOME, results persisted |
| `ERROR` | Terminal fatal error state |

### 5.2 Valid State-Transition Table

| From | To | Condition |
|---|---|---|
| `IDLE` | `MOVING` | Begin next inspection |
| `MOVING` | `CAPTURING` | Arrive at inspection location |
| `CAPTURING` | `PROCESSING` | Submit captured image to API |
| `PROCESSING` | `CAPTURING` | HTTP 503 provider-unavailable retry, within retry limit |
| `PROCESSING` | `IDLE` | Successful prediction |
| `PROCESSING` | `IDLE` | Recoverable inspection failure; record failure |
| `PROCESSING` | `ERROR` | Fatal simulation failure |
| `IDLE` | `RETURNING_HOME` | All five inspections processed |
| `RETURNING_HOME` | `COMPLETED` | Robot has returned to HOME **and** final JSON results persisted successfully |
| `RETURNING_HOME` | `ERROR` | Final JSON persistence failed |
| `ERROR` | — | Terminal state (no outgoing transitions) |

### 5.3 Invalid Transitions (Rejected)

- `CAPTURING` → `MOVING` without an API call first
- `PROCESSING` → `MOVING` without completing the inspection
- `COMPLETED` → `MOVING` without a new run
- `ERROR` → any state (terminal)

### 5.4 After the Fifth Inspection

The robot transitions `IDLE → RETURNING_HOME → COMPLETED`. `COMPLETED` is valid **only** after the robot returns to HOME **and** final JSON persistence has succeeded.

---

## 6. Retry Policy — HTTP 503 Only

| Error Type | HTTP Status | Max Retries | Behavior on Exhaustion |
|---|---|---|---|
| Provider unavailable | 503 | Max 3 retries **after** initial attempt (4 attempts total) | Record failure, continue to next location |
| Invalid image | 400 | No retry | Record failure, continue to next location |
| Unsupported format | 415 | No retry | Record failure, continue to next location |
| Oversized image | 413 | No retry | Record failure, continue to next location |
| Other non-retryable responses | Any other 4xx/5xx | No retry | Record failure, continue to next location |
| Timeout | — | No retry | Record failure, continue to next location |

- **Only** HTTP 503 provider-unavailable errors are retried, up to 3 retries after the initial attempt (4 attempts total).
- **Do not** retry all exceptions indiscriminately.
- **No** timeout retry transition is permitted.
- Recoverable failures return to `IDLE` and the next inspection proceeds when safe.

---

## 7. Recoverable versus Fatal Failures

### 7.1 Recoverable Failures (Return to `IDLE`, Continue to Next Location)

| Error Type | Consequence |
|---|---|
| Invalid image (HTTP 400) | Record failure, continue |
| Unsupported format (HTTP 415) | Record failure, continue to next location |
| Oversized image (HTTP 413) | Record failure, continue to next location |
| Provider unavailable (HTTP 503), retries exhausted | Record failure, continue to next location |
| Other non-retryable errors (any other 4xx/5xx) | Record failure, continue to next location |
| Timeout | No retry; record failure, continue to next location |

### 7.2 Fatal Failures (Enter Terminal `ERROR`)

| Condition | Consequence |
|---|---|
| Invalid internal state transition | Stop all inspections, enter `ERROR` |
| Corrupted or unusable manifest | Stop all inspections, enter `ERROR` |
| Failure to initialize required simulation components | Stop all inspections, enter `ERROR` |
| Failure to persist final run results | Stop all inspections, enter `ERROR` |

**`ERROR` is terminal.** No further inspections occur after entering `ERROR`.

---

## 8. JSON Result Schema, Persistence Requirements, and Unique Run IDs

### 8.1 Output Location

- Directory: `simulation/results/`
- Never overwrite an existing run result — each run generates a unique run identifier and a new output file.
- Report-writing failures are reported as simulation-level failures.

### 8.2 Never Persist

- Probability vectors
- Image bytes

### 8.3 Run-Level Record

```json
{
  "run_id": "phase6_20261227_030214",
  "started_at": "2026-12-27T03:02:14Z",
  "completed_at": "2026-12-27T03:02:45Z",
  "total_inspections": 5,
  "successful_inspections": 5,
  "failed_inspections": 0,
  "model_source": "models/best_model.keras",
  "image_source": "ai_training/dataset/split_manifest.json (test partition)"
}
```

### 8.4 Per-Inspection Record

| Field | Type | Description |
|---|---|---|
| `inspection_id` | string | Unique inspection identifier |
| `virtual_location` | string | Virtual location name (e.g., "Location_1") |
| `image_identifier` | string | Image filepath from split manifest |
| `source_partition` | string | `"test"` |
| `timestamp` | string | ISO 8601 timestamp |
| `prediction_label` | string or null | Predicted class label, null if failed |
| `confidence` | float or null | Model confidence score, null if failed |
| `provider` | string or null | `"keras"` or null if failed |
| `is_uncertain` | boolean or null | D2 uncertainty flag, null if failed |
| `status` | string | `"completed"` or `"failed"` |
| `error` | string or null | Error reason if status is `"failed"`, null otherwise |

Exactly five inspection records exist per run, one per location, including any failed inspections. Failed records retain the location and image identifier, with null prediction fields.

---

## 9. Completion Criteria and Terminal Error Behavior

**`COMPLETED` requires BOTH:**
1. The virtual robot has successfully returned HOME (`RETURNING_HOME` completed successfully).
2. Final JSON results have been successfully persisted.

**If final persistence fails:**
- Transition `RETURNING_HOME → ERROR` (terminal).
- **Do not** report successful completion.
- Stop all further simulation activity.

This condition is stated consistently across:
- Section 5 (state-transition table)
- Section 9 (this section)
- `docs/phase-7-testing-and-acceptance.md` (test: persistence failure prevents `COMPLETED`)

---

## 10. CLI Command

**Authorized command:**

```powershell
python -m simulation.run
```

- `simulation/run.py` is the module entry point.
- It is run via `python -m simulation.run` from the repository root.
- **Do not** replace `simulation/run.py` with a script path, a different module, or a new CLI framework.
- Consistent with the top-level `simulation/` package structure.

---

## 11. Cross-References to Related Documents

| Document | Purpose |
|---|---|
| `docs/phase-7-functional-and-nonfunctional-requirements.md` | Functional and non-functional requirements |
| `docs/phase-7-implementation-plan.md` | Ordered implementation tasks and verification checkpoints |
| `docs/phase-7-testing-and-acceptance.md` | Test scenarios, expected results, acceptance criteria |
| `docs/phase-7-data-and-results-specification.md` | Manifest selection, image identity, JSON schema, persistence rules |
| `docs/phase-7-risk-and-decision-register.md` | Risks, limitations, decisions, unresolved questions, mitigations |
| `phase-6-model-training-and-evaluation.md` | Phase 6 training results, model limitations, licensing |
| `FINAL_PHASE_6_DECISION_PACKAGE.md` | Owner decisions D-05 through D-09, M-1 through M-5 |
| `development-roadmap.md` | Phase 7 position, dependencies, exit gate |
| `README.md` | Project status and planned documentation reference |

---

**Stop after reporting. Await explicit owner approval for any next action.**
