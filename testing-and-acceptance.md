# Testing and Acceptance Plan

## 1. Purpose

This document defines AgriScan's testing strategy, phase-specific verification responsibilities, acceptance gates, and final acceptance requirements.

Testing must verify implementation against approved requirements, interfaces, architecture, and phase boundaries.

Passing tests alone does not establish model accuracy, field readiness, security, or production acceptance.

## 2. Testing Levels and Phase Ownership

| Test Level              | Coverage                                                                                                      | Owning Phase                  |
| ----------------------- | ------------------------------------------------------------------------------------------------------------- | ----------------------------- |
| Unit                    | Backend configuration, startup behavior, foundational error handling                                          | 2                             |
| AI service unit         | Provider contracts, mock behavior, confidence rules, invalid provider output                                  | 3                             |
| Preprocessing unit      | Image decoding, validation, RGB conversion, resizing, normalization, output shape                             | 4                             |
| API foundation          | Health endpoint, 404, 405, and foundational 500 behavior                                                      | 2                             |
| Prediction API          | Actual upload validation, success response, prediction coordination, and applicable error codes               | 4                             |
| Provider integration    | AI service and mock provider contract                                                                         | 3                             |
| Prediction integration  | Flask prediction route, backend service, and AI provider                                                      | 4                             |
| Real-model integration  | Keras provider, model artifact, inference, and API compatibility                                              | 7                             |
| Contract regression     | Health response, provider result contract, prediction response schema, and approved earlier interfaces        | From Phase 2 onward           |
| Dataset integrity       | Source revision, counts, decoding, hashes, duplicates, groups, split integrity, and leakage                   | 5                             |
| Model training          | Six-class training configuration, reproducibility, pilot, and approved full run                               | 6                             |
| Model evaluation        | Validation/test separation, six-class metrics, binary API aggregation, class mapping, and acceptance criteria | 6                             |
| Artifact verification   | Model file, metadata, checksum, and reloadability                                                             | 6; real provider loading in 7 |
| Simulation              | Camera submission, robot workflow, timeouts, eligible retries, and failures                                   | 7                             |
| Security and regression | Upload limits, data handling, dependency changes, and earlier-phase compatibility                             | Across applicable phases      |

A later phase may add integration or regression tests for earlier contracts, but it must not redefine or weaken those contracts.

## 3. Test Data Policy

- Generate synthetic images programmatically for software and preprocessing tests.
- Use approved sample images where real image behavior must be verified.
- Synthetic images are test fixtures only and must never be used as model accuracy evidence.
- Dataset accuracy evaluation must use the approved dataset manifests and official training, validation, and test splits.
- Test images must not be silently added to training or evaluation datasets.
- Test fixtures must cover valid and invalid image inputs without requiring physical camera hardware.

## 4. Decision Rule Boundary Tests

The approved decision rule uses a six-class model output aggregated into a binary healthy/diseased decision.

The model outputs probabilities for:

- `healthy`
- `Bacterial_spot`
- `Early_blight`
- `Late_blight`
- `Leaf_Mold`
- `Septoria_leaf_spot`

The API decision rule is:

- `p_healthy` = probability of the healthy class.
- `p_diseased` = sum of the five disease-class probabilities.
- Confidence = `max(p_healthy, p_diseased)`.
- Confidence below `0.80` returns `unknown`.
- Confidence at least `0.80` and `p_healthy` at least `0.50` returns `healthy`.
- Confidence at least `0.80` and `p_healthy` below `0.50` returns `diseased`.

The confidence threshold is inclusive at `0.80`.

| `p_healthy` | `p_diseased` | Expected Confidence | Expected Label |
| ------------: | -------------: | ------------------: | -------------- |
|          0.80 |           0.20 |                0.80 | `healthy`    |
|          0.20 |           0.80 |                0.80 | `diseased`   |
|          0.79 |           0.21 |                0.79 | `unknown`    |
|          0.21 |           0.79 |                0.79 | `unknown`    |
|          0.50 |           0.50 |                0.50 | `unknown`    |
|          0.95 |           0.05 |                0.95 | `healthy`    |
|          0.05 |           0.95 |                0.95 | `diseased`   |

Additional tests:

- `is_uncertain` is true exactly when the label is `unknown`.
- NaN, infinity, negative probabilities, probabilities above 1, malformed vectors, and invalid probability distributions are rejected as provider errors.
- Invalid provider output must not be converted into an `unknown` prediction.
- Confidence threshold configuration must be validated within the approved `[0.5, 1.0]` range.
- Six-class probability aggregation must preserve the approved class mapping.
- Disease probability must equal the sum of the five disease-class probabilities.
- Binary API output must not be confused with six-class model training or evaluation output.

These tests belong to Phase 3 for the provider result and decision rule foundations, and must be repeated through the prediction API in applicable later phases.

## 5. Image Upload and Preprocessing Tests — Phase 4

### Upload validation

Test:

- Missing `image` field
- Empty uploaded file
- Upload exactly at the approved 5 MB byte limit
- Upload one byte above the approved byte limit
- Unsupported image format
- Renamed GIF with misleading JPEG or PNG extension
- Corrupt or truncated JPEG
- Corrupt PNG
- Excessive image dimensions
- Image exceeding the approved pixel limit
- Valid JPEG and PNG images

Expected behavior must match the approved API error contract.

### Image preprocessing

Test:

- Successful decoding
- Actual image format detection
- EXIF orientation correction where included in the approved preprocessing contract
- RGB conversion
- Transparent PNG compositing onto white where included in the approved preprocessing contract
- Resize to 224 × 224
- Approved interpolation behavior
- No cropping
- `float32` output
- Normalized values within `[0,1]`
- Output shape `(1,224,224,3)`
- Empty, corrupt, and unsupported inputs rejected consistently

Training and inference preprocessing must use the same approved implementation or demonstrate verified output equivalence.

The shared preprocessing output remains float32 in the `[0,1]` range. MobileNetV2-specific rescaling to `[-1,1]` must occur inside the Keras provider/model, not in shared preprocessing.

Actual upload size, format, and image decoding validation belong to Phase 4. Pillow-based image validation must not require TensorFlow.

## 6. Backend API Tests

### Phase 2

Verify:

- Backend application starts successfully.
- Configuration validation behaves as approved, including `HOST=127.0.0.1`, `PORT=5000`, and `DEBUG=False` defaults.
- Invalid configuration is caught at startup, prints a concise safe stderr message, exits with status `1`, emits no traceback, and starts no server or listener.
- `GET /api/health` returns HTTP 200.
- Health response exactly matches `{"status":"ok"}` with no trailing newline or extra whitespace.
- Health works without AI providers, TensorFlow, or model artifacts.
- Unknown routes return the approved 404 response.
- Unsupported methods return the approved 405 response.
- Unexpected backend errors return the approved 500 response.
- Error responses use the approved JSON structure and exact Phase 2 messages.
- Logs do not expose tested secrets, request query values, exception details, or tracebacks.

Phase 2 must not require `/api/predict`, image preprocessing, AI provider logic, or TensorFlow.

### Phase 4

Verify:

- Valid image upload returns the approved prediction response contract.
- Missing image returns 400 `MISSING_IMAGE`.
- Empty file returns 400 `EMPTY_FILE`.
- Invalid image returns 400 `INVALID_IMAGE`.
- Oversized request returns 413 `FILE_TOO_LARGE`.
- Unsupported format returns 415 `UNSUPPORTED_FORMAT`.
- Provider-unavailable behavior is handled according to the approved contract.
- Prediction request processing does not permanently store uploaded images.
- Health response and behavior remain unchanged.

### Error Verification Rule

A documented error code or simulated response is not sufficient evidence that the underlying feature works.

Acceptance requires testing the actual implemented behavior through the owning module or API.

## 7. Dataset Integrity Tests — Phase 5

Verify:

- Dataset source and pinned revision
- Licensing records and attribution
- Expected class folders
- File counts and final retained counts
- Image decoding and integrity
- SHA-256 hashes
- Exact duplicate detection
- Cross-class duplicate identification
- Near-duplicate grouping
- Group manifest consistency
- Split ratios and recorded seed
- Class distribution across splits
- Group-based train/validation/test separation
- No exact hash crossing splits
- No approved group crossing splits
- Exclusion log completeness
- Dataset preparation reproducibility

Counts must be derived from actual prepared data and manifests. Historical counts in documentation must not replace verification.

## 8. Training and Evaluation Tests — Phase 6

Verify:

- Approved MobileNetV2 model architecture and six-class output mapping
- Approved training configuration and seed
- Training data used only for training
- Validation data used for model selection and permitted threshold decisions
- Test set remains untouched until final evaluation
- Training and validation metrics are recorded
- Test metrics are computed only after model selection
- Six-class evaluation metrics are reported correctly
- Six-class macro F1 is calculated correctly
- Per-class precision, recall, F1, and confusion matrix are reported
- Binary API aggregation is evaluated separately from six-class model performance
- Confusion matrix and false-healthy rate are calculated correctly
- Unknown prediction rate is reported
- Training duration and resource usage are recorded
- Model size and checksum are recorded
- Artifact and metadata export succeeds
- Model artifact can be reloaded in the approved training environment

### Phase 6 Model Acceptance Targets

The approved targets are:

- Six-class macro F1 ≥ 0.90
- Diseased-to-healthy error rate ≤ 2%
- Healthy-to-healthy accuracy ≥ 90%
- Unknown prediction rate ≤ 10%

These are evaluation targets, not guarantees of field performance.

Model acceptance requires evaluation evidence against these approved criteria. Any unmet target must be explicitly reported and reviewed; it must not be silently redefined.

## 9. Model Artifact and Integration Tests

### Phase 6

Verify:

- Expected model artifact exists.
- Artifact checksum matches recorded metadata.
- Six-class mapping and configuration are present.
- Artifact is reloadable in the approved environment.
- Evaluation results correspond to the artifact being accepted.

### Phase 7

Verify:

- Keras provider loads the approved artifact.
- Missing artifact produces the approved provider-unavailable behavior.
- Invalid or tampered artifact is rejected.
- Real inference returns the established provider result contract.
- Six-class model output is aggregated according to the approved binary decision rule.
- Prediction API integration preserves response schema.
- Mock provider remains usable.
- Health endpoint remains independent of model availability.
- Real inference and preprocessing are compatible.
- Full regression tests pass.

## 10. Simulation Tests — Phase 7

Verify software-only scenarios:

- Simulated camera produces a valid image.
- Camera submits an image using the approved HTTP contract.
- Backend processes the request.
- Simulated robot receives the result.
- Healthy result produces the approved software decision.
- Diseased result produces the approved software decision.
- Unknown result is handled safely.
- Invalid upload and provider failures are handled correctly.
- Timeout behavior is tested.
- Eligible transient errors are retried according to the approved retry policy.
- Permanent 400, 413, and 415 errors are not retried.
- Simulation never sends real actuator commands.

Simulation must not require physical robot or ESP32-CAM hardware.

## 11. Regression and Change Review

Before phase acceptance:

1. Inspect the actual implementation and changed files.
2. Run the phase-specific tests.
3. Record all test failures.
4. Verify interfaces and earlier approved contracts.
5. Check for unintended regressions in earlier phases.
6. Review dependency and configuration changes.
7. Verify tests have not been removed, weakened, or bypassed to obtain a passing result.
8. Update affected documentation.
9. Record exact test commands and output.
10. List unresolved issues and limitations.
11. Present verification evidence for review.
12. Wait for explicit user acceptance.

Failing tests must not be deleted, weakened, skipped, or hidden simply to make a phase pass.

## 12. Phase Acceptance Gates

| Phase | Required Acceptance Evidence                                                                                        |
| ----- | ------------------------------------------------------------------------------------------------------------------- |
| 1     | Approved requirements, architecture, contracts, roadmap, and design documentation                                   |
| 2     | Backend startup, configuration, health endpoint, foundational errors, and tests                                     |
| 3     | AI provider interface, mock provider, confidence rule, invalid output handling, and tests                           |
| 4     | Actual image upload, validation, preprocessing, prediction API, response/error contracts, and tests                 |
| 5     | Verified dataset source, manifests, grouping, splits, duplicate analysis, and leakage report                        |
| 6     | Approved six-class training configuration, pilot/full run evidence as authorized, evaluation, artifact, and metrics |
| 7     | Real model integration, API compatibility, simulation, end-to-end tests, and regression evidence                    |

Phase 1, Phase 2, Phase 3, and Phase 4 have been reviewed and explicitly approved by the project owner. Phase 2 verification evidence is recorded in `docs/phase-2-backend-foundation.md` and `docs/running-and-testing.md`. Phase 4 verification evidence is recorded in `backend/tests/test_predict.py` and `phase-4-prediction-api-and-image-processing.md`. Phase 5 preparation evidence is recorded in `phase-5-dataset-preparation.md` and `ai_training/dataset/` and has been accepted with documented limitations. Phases 6–7 remain planned.

No phase automatically authorizes the next phase.

## 13. Final Acceptance

AgriScan Phases 1–7 may be considered complete only when:

- Each phase has been explicitly accepted.
- Every approved requirement is traced to verification evidence.
- All applicable tests pass, or remaining failures have explicit approved dispositions.
- Approved interfaces and earlier-phase contracts are preserved.
- Dataset integrity and leakage controls are verified.
- Model evaluation follows the approved data-split procedure.
- Six-class model acceptance criteria have been approved and satisfied or have an explicitly approved disposition.
- Binary API decision behavior is verified independently of six-class model evaluation.
- Licensing, redistribution restrictions, and dataset attribution are documented.
- Security, performance, and generalization limitations are documented.
- Simulation and software setup work without physical robot hardware.
- Documentation accurately describes implemented and verified behavior.
- Final review is completed and explicit user approval is received.

Passing tests does not by itself establish field readiness or guarantee real-world disease detection performance.
