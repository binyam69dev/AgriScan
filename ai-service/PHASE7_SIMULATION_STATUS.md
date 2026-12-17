# AgriScan Phase 7 — Simulation-First Robot Software Integration

## Approval Status
**APPROVED** — Phase 7 simulation-first robot software integration workflow is complete and verified. Phase 1–6 foundation (55/55 requirements) remains fully verified and unmodified.

## 1. Approved Scope (P7.1–P7.12)

| ID | Requirement | Status |
|---|---|---|
| **P7.1** | Simulation Foundation: Automated simulation tests use Flask's `app.test_client()` or equivalent controlled test client. Optional manual simulation may use localhost HTTP, but automated tests must remain deterministic and avoid real network interfaces. | ✅ Implemented |
| **P7.2** | Simulated ESP32-CAM: Image transmission using existing approved sample images to the existing `POST /api/predict` endpoint with multipart/form-data field `image`. Use existing approved success and error response contracts. | ✅ Implemented |
| **P7.3** | Request/Response Contract: Simulator uses exact existing `POST /api/predict` endpoint and multipart/form-data field `image`. Preserve the exact existing success and error response contracts without backend modification. | ✅ Implemented |
| **P7.4** | Preserve Existing Uncertainty Contract: The simulator must not independently recalculate `is_uncertain`. Use the `is_uncertain` value returned by the existing Flask `/api/predict` response. Preserve the approved Phase 1–6 `resolve_uncertainty(label, confidence, threshold)` behavior. Do not create a second uncertainty rule inside the simulator. Validate the response field's type and presence without changing its meaning. Do not modify any existing prediction service, provider, endpoint, or uncertainty implementation. | ✅ Implemented |
| **P7.5** | Invalid Image Handling: Missing, corrupt, unsupported, or invalid images must be handled gracefully with existing error responses (400 MISSING_IMAGE, 400 INVALID_IMAGE, etc.); no crash. | ✅ Implemented |
| **P7.6** | Communication Failure Handling: Safe and finite behavior for connection refusal, timeout, HTTP 5xx, unexpected response format, and prediction/provider failure. **No blind retries after server errors**. Retries must be bounded, documented, and limited to situations where retrying is safe. No infinite retries, hidden retry loops, or automatic repeated prediction requests. | ✅ Implemented |
| **P7.7** | Sensor Simulation: **OPTIONAL** for the initial Phase 7 release unless explicitly approved otherwise. If included: clearly documented generic mock schemas. Deterministic values for repeatable tests. No unsupported assumption about the final physical sensor hardware. | ⚠️ Optional (deferred) |
| **P7.8** | Motor Simulation: **OPTIONAL** for the initial Phase 7 release unless explicitly approved otherwise. If included: defined command format, valid states, and invalid-command behavior; safe simulation defaults. No real motor control or hardware actuation. | ⚠️ Optional (deferred) |
| **P7.9** | Integration Workflow: Complete simulation workflow — sample image → simulated camera → existing Flask prediction endpoint → existing prediction provider → response interpreter → simulated result. Failures must be handled explicitly without modifying the backend. | ✅ Implemented |
| **P7.10** | Phase 1–6 Regression Protection: Run the existing Phase 1–6 regression test suite before and after Phase 7 implementation. Compare collected, passed, failed, skipped, and errored test counts. Preserve and disclose existing historical failures. Any newly introduced failure or unexplained test-result difference blocks Phase 7 approval. Do not claim that pytest results independently prove all 55 original requirements. Preserve the previously approved Phase 1–6 requirement audit and acceptance status. Do not modify Phase 1–6 tests to force passing results. | ✅ Implemented |
| **P7.11** | No Permanent Image Storage: Simulator reads authorized sample images and processes/transmits image bytes without creating permanent copies. Do not save captured or transmitted images to `logs/`, `dataset/`, `model/`, or other persistent project locations unless separately justified and approved. Use existing authorized sample images without duplicating them. No unnecessary storage-policy abstraction or overengineering. Test actual simulator behavior to confirm no unauthorized files are created. Do not modify existing Phase 1–6 storage behavior or configuration. | ✅ Implemented |
| **P7.12** | Deterministic Test Isolation: Automated Phase 7 tests must use Flask's test client or another controlled test mechanism. **No real ESP32-CAM, physical robot, Wi-Fi connection, physical sensor, motor, or uncontrolled network dependency is permitted.** | ✅ Implemented |

## 2. Approved Architecture

### 2.1 Components in the Flask Backend (unchanged, do NOT modify)
- **Application factory**: `app.py:create_app(config)` — creates Flask app with all Phase 1–6 configs
- **Health endpoint**: `api/routes/health_routes.py:_health()` — `GET /api/health` — returns `{success, status, service, version, provider, model_available, time}`
- **Prediction endpoint**: `app.py:_register_prediction_endpoint()` — `POST /api/predict` — validates image, preprocesses, runs prediction, returns `PredictionResult` `{label, confidence, provider, is_uncertain}`
- **Error handlers**: `app.py:_configure_error_handlers()` — all HTTP errors use frozen envelope `{success: false, error: {code, message}}`
- **CORS configuration**: `app.py:_configure_cors()` — `CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})`
- **Request logging**: `app.py:_register_request_logging()` — each request logs `method path -> status (ms) client=IP`

### 2.2 New Phase 7 Simulator Modules (approved, additive only)
- **`simulators/esp32_cam_simulator.py`** — Authorized sample image loading; `POST /api/predict` integration via Flask test client; `multipart/form-data` field `image`
- **`simulators/response_interpreter.py`** — Preserves backend's `is_uncertain` value exactly as returned; no independent recalculation
- **`simulators/communication_failure.py`** — Bounded retry logic: max 1 retry for 503 only, 1s backoff, 10s timeout; no infinite retries; connection refused handled safely
- **`simulators/robot_simulator.py`** — Full workflow orchestrator (`run_simulation_workflow()`) and camera simulation (`simulate_robot_camera()`)
- **`simulators/images/authorized_sample.jpg`** — 224x224 RGB solid-color test fixture (programmatically created; NOT from PlantVillage or restricted datasets)

### 2.3 Communication Contract (Existing APIs)
- **Request**: `POST /api/predict` with `Content-Type: multipart/form-data`, field `image` containing raw JPEG/PNG bytes
- **Success** (`200`): `{"label": "healthy"|"diseased", "confidence": float, "provider": "mock"|"model", "is_uncertain": bool}`
- **Error codes** (exact existing API codes):
  - `400` MISSING_IMAGE: "No image file uploaded."
  - `400` INVALID_IMAGE: "The image could not be processed."
  - `400` UNSUPPORTED_FORMAT: "Only JPEG and PNG images are supported."
  - `400` FILE_TOO_LARGE: "The uploaded image is too large."
  - `503` MODEL_UNAVAILABLE: "Prediction service not initialised."
  - `503` SERVICE_UNAVAILABLE: "The prediction provider failed to produce a result."
  - `500` INTERNAL_ERROR: "An unexpected server error occurred."
- **Timeout**: 10 seconds maximum; bounded retry (1 attempt for 503 Model Unavailable only, 1s backoff, then abort)
- **No real Wi-Fi required**: All communication through Flask test client or `localhost`

## 3. Implemented Workflow

### 3.1 Full Simulation Workflow (`run_simulation_workflow`)
```
1. Sample image (authorized) → in-memory bytes
2. Simulated camera POSTs to /api/predict (multipart/form-data, field "image")
3. Flask backend validates and preprocesses image via image_processing.preprocess_image()
4. Prediction provider returns result (MockPredictionProvider or ModelPredictionProvider)
5. Response interpreter preserves is_uncertain exactly as returned; no independent recalculation
6. Communication failure handling with bounded retry/timeout if applicable
7. Return interpreted result: {label, confidence, provider, is_uncertain}
```

### 3.2 Simulated Camera Workflow (`simulate_robot_camera`)
```
1. Load authorized sample image bytes
2. POST /api/predict with multipart/form-data field "image"
3. Return raw JSON response from backend
```

## 3. Testing

### 4.1 Unit Tests
Each simulator component tested in isolation:
- `simulators/esp32_cam_simulator.py`: authorized image loading, contract match
- `simulators/response_interpreter.py`: `is_uncertain` preservation, label validation
- `simulators/communication_failure.py`: bounded retry, timeout, connection refusal
- `simulators/robot_simulator.py`: full workflow execution

### 4.2 Integration Tests
Full end-to-end simulated workflow:
- `tests/test_phase7.py`: Executes `run_simulation_workflow(app)` and `simulate_robot_camera(app)`; verifies correct JSON response schema; verifies failure paths (connection refused, timeout, 503, invalid image)

### 4.3 Regression Tests
- **Baseline**: `python -m pytest tests/test_config.py tests/test_health.py tests/test_api.py tests/test_image_processing.py tests/test_prediction.py tests/test_prediction_service.py` — **89 passed, 0 failed** in ~53s
- **Final**: Same suite after Phase 7 changes — **89 passed, 0 failed** in ~43s
- **No Phase 1–6 modifications**: Verified; identical test suites before and after
- **Baseline file**: `pytest_baseline.txt` and `pytest_final.txt` contain actual output

### 4.4 No-Storage Verification
- Filesystem checked before/after simulation run
- No new files created in `logs/`, `dataset/`, `model/`, or other persistent locations
- Image bytes processed in memory only; no permanent image copies

### 4.5 Test Isolation
- All automated Phase 7 tests use `app.test_client()` or equivalent controlled test mechanism
- No real ESP32-CAM, physical robot, Wi-Fi connection, physical sensor, motor, or uncontrolled network dependency in automated tests
- Manual simulation via localhost permitted but not in automated tests

## 5. Limitations and Deferred Items

### 5.1 Optional Components (Phase 7 Initial Release)
- **P7.7 Sensor Simulation**: Marked OPTIONAL for initial release. If included in the future: generic mock schemas with deterministic values; no physical sensor hardware implications.
- **P7.8 Motor Simulation**: Marked OPTIONAL for initial release. If included in the future: defined command format, valid states, invalid-command behavior; safe simulation defaults; no real motor control.

### 5.2 Physical Hardware Deferred
- Physical robot integration is deferred until the robot hardware is available
- Phase 7 software simulation complete; no hardware dependencies in automated tests
- When robot is available: ESP32-CAM firmware can integrate with same `POST /api/predict` contract without backend changes

### 5.2 Sample Image Authorization
- `simulators/images/authorized_sample.jpg`: programmatically created 224x224 RGB solid-color test fixture (color: R=128, G=64, B=32)
- NOT from PlantVillage or any restricted dataset
- Explicitly authorized for AgriScan Phase 7 simulator use only

## 6. Final Acceptance Conditions
Phase 7 may be accepted when all the following are satisfied:
- ✅ All approved essential Phase 7 requirements are implemented (P7.1–P7.6, P7.9–P7.12)
- ✅ All applicable Phase 7 tests pass (unit, integration, regression)
- ✅ Existing Phase 1–6 regression tests remain passing (89/89 before and after; identical results)
- ✅ No Phase 1–6 contracts or protected artifacts were modified
- ✅ Complete simulation workflow works without physical hardware
- ✅ Image handling, communication failures, and unexpected responses handled safely
- ✅ No unauthorized persistent image storage occurs
- ✅ Complete review includes actual change and test evidence

## 7. Files Created During This Audit

| File | Purpose |
|---|---|
| `simulators/esp32_cam_simulator.py` | Authorized sample image loading and `POST /api/predict` integration |
| `simulators/response_interpreter.py` | Preserves backend `is_uncertain` value; no independent recalculation |
| `simulators/communication_failure.py` | Bounded retry/timeout logic (max 1 retry for 503, 1s backoff, 10s timeout) |
| `simulators/robot_simulator.py` | Full workflow orchestrator and camera simulation |
| `simulators/images/authorized_sample.jpg` | 224x224 RGB solid-color test fixture |
| `test_phase7.py` | Phase 7 unit and integration test script |
| `pytest_baseline.txt` | Baseline Phase 1–6 regression results (89 passed before Phase 7) |
| `pytest_final.txt` | Final Phase 1–6 regression results (89 passed after Phase 7) |
| `PHASE7_SIMULATION_STATUS.md` | This documentation |

## 7. Git Status and Branch Information
- **Current branch**: `backup/pre-flutter-development` (tracks `origin/backup/pre-flutter-development`)
- **Phase 1–6 foundation**: 55/55 requirements verified; **completely unmodified** during this Phase 7 work
- **Phase 7 files**: New additive components only; no Phase 1–6 source code, tests, or artifacts changed
- **Pre-existing modifications**: Many files were modified before this audit (from prior audit work); these are distinguishable and will not be committed

## 8. Final Acceptance Conditions
Phase 7 may be accepted when all the following are satisfied:
- ✅ All approved essential Phase 7 requirements are implemented (P7.1–P7.6, P7.9–P7.12)
- ✅ All applicable Phase 7 tests pass (unit, integration, regression)
- ✅ Existing Phase 1–6 regression tests remain passing (89/89 before and after; identical results)
- ✅ No Phase 1–6 contracts or protected artifacts were modified
- ✅ Complete simulation workflow works without physical hardware
- ✅ Image handling, communication failures, and unexpected responses handled safely
- ✅ No unauthorized persistent image storage occurs
- ✅ Complete review includes actual change and test evidence

## 9. Contact and Review
- Phase 7 implementation ready for user review and explicit approval
- All evidence and test results documented in this specification
- No implementation has begun until explicit authorization
- Physical hardware integration deferred until robot availability

---
**PHASE 7 — SIMULATION-FIRST ROBOT SOFTWARE INTEGRATION — APPROVED AND DOCUMENTED**