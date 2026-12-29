# AgriScan — Requirements and Design Architecture (Phase 1)

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**Head Commit:** `78a5983` — "Docs: consolidate Phase 2 backend foundation architecture"
**Phase:** 1 — Requirements, System Analysis, and Software Design
**Status:** Approved and finalized
**Canonical source:** `docs/requirements-and-design.md`

---

## 1. Purpose and Scope

Phase 1 covers requirements analysis, system design, architecture, interface contracts, technology planning, approved decisions, risks, and documentation before any implementation begins.

**Phase 1 objective:** Define and review what AgriScan will build, its software architecture, requirements, interfaces, constraints, and verification strategy before implementation begins.

**Phase 1 status:** Approved. The requirements, architecture, contracts, technology baseline, decisions D1–D7, and roadmap were reviewed and explicitly approved before Phase 2 implementation.

**Exclusions from Phase 1:**

- No source-code implementation.
- No model training.
- No dataset processing.
- No hardware integration.

Phase 2 is the first implementation phase. Phases 3–7 remain planned and are not implemented.

---

## 2. AgriScan Project Overview

AgriScan is a tomato leaf disease classification software system. The approved target architecture separates backend request handling, AI inference, model training, dataset management, software simulation, and testing into incremental phases.

**Approved target folder structure:**

```
AgriScan/
├── backend/            # Flask HTTP backend and request coordination
├── ai_services/        # Independent AI inference, preprocessing, and providers
├── ai_training/        # Dataset preparation, training, and evaluation
├── simulation/         # Hardware-free software simulation
├── data/               # Local dataset storage; images excluded from Git
├── models/             # Approved model artifacts
├── tests/              # Cross-component integration and regression tests
├── docs/               # Project and phase documentation
├── .gitignore          # Excludes datasets, artifacts, environments, secrets, and runtime files
└── README.md           # Project overview, setup, execution, and development guidance
```

The target structure is the source of truth. Each phase creates only the folders and files required for its authorized responsibilities. All folders and files do not need to exist during Phase 1.

---

## 3. Phase 1 Objectives

Phase 1 establishes the following, all of which must be reviewed and explicitly approved before Phase 2 implementation:

- Requirements analysis for AgriScan Phases 1–7.
- System architecture and module boundary definitions.
- Interface contracts between backend, AI services, training, and simulation.
- Technology baseline and dependency policy.
- Approved design decisions D1–D7.
- Development roadmap with phase boundaries and exit gates.
- Testing strategy and acceptance criteria.

Phase 1 produces documentation only. No source code, model training, dataset processing, or hardware integration is performed in Phase 1.

---

## 4. Functional Requirements

The complete cross-phase requirement registry is maintained in `requirements.md`. It contains uniquely identified requirements, owning modules, verification criteria, and status for Phases 1–7.

### Phase 1 Requirements

| ID | Requirement | Owning Module | Verification | Status |
|----|-------------|---------------|--------------|--------|
| `FR-P1-001` | Define project scope, requirements, architecture, interfaces, and phase boundaries | Repository documentation (`docs/` and root Markdown) | User review and approval | Approved |
| `NFR-P1-001` | Requirements must have unique IDs, clear ownership, testable criteria, and phase traceability | `requirements.md` | ID uniqueness check and review | Approved |

### Backend Foundation Requirements Defined in Phase 1

These requirements were established by Phase 1 and assigned to Phase 2. Their implementation and verification are recorded in Phase 2 documentation.

| ID | Requirement | Owning Module | Verification | Status |
|----|-------------|---------------|--------------|--------|
| `FR-P2-001` | Start the Flask application through an application factory | `backend/app/` | Unit test builds a test application | Approved (verified) |
| `FR-P2-002` | `GET /api/health` returns HTTP 200 with the exact JSON response `{"status":"ok"}` | `backend/app/routes/health.py` | API test verifies status and exact response | Approved (verified) |
| `FR-P2-003` | Load and validate application environment configuration | `backend/app/config.py` | Tests for valid and invalid configuration | Approved (verified) |
| `FR-P2-004` | Return application errors using a consistent JSON error structure | `backend/app/` | Tests for 404, 405, and 500 responses | Approved (verified) |
| `NFR-P2-001` | Backend startup and health checks must work without an AI model or TensorFlow | `backend/` | Startup and health tests in the backend runtime environment | Approved (verified) |
| `NFR-P2-002` | Log startup and application errors without exposing sensitive data | `backend/` | Log capture and sensitive-data review | Approved (verified) |
| `NFR-P2-003` | The health endpoint must remain independent of AI providers, model artifacts, prediction logic, and confidence thresholds | `backend/app/routes/health.py` | Health tests with AI unavailable and without model artifacts | Approved (verified) |

### Later-Phase Requirement Ownership

| Phase | Requirement IDs | Scope Summary |
|-------|-----------------|---------------|
| 3 | `FR-P3-001`–`FR-P3-004`, `NFR-P3-001`–`NFR-P3-003` | Independent AI service, provider interface, mock provider, confidence rule, and provider-unavailability handling |
| 4 | `FR-P4-001`–`FR-P4-004`, `NFR-P4-001`–`NFR-P4-003` | Prediction API, image upload validation, decoding, preprocessing integration, and prediction coordination |
| 5 | `FR-P5-001`–`FR-P5-003`, `NFR-P5-001`–`NFR-P5-003` | Dataset preparation, manifests, duplicate detection, group-based splitting, and reproducibility |
| 6 | `FR-P6-001`–`FR-P6-003`, `NFR-P6-001`–`NFR-P6-003` | Six-class MobileNetV2 training, evaluation, acceptance criteria, and artifact export |
| 7 | `FR-P7-001`–`FR-P7-004`, `NFR-P7-001`–`NFR-P7-004` | Real model integration, end-to-end testing, simulation, retry behavior, and documentation/setup validation |

---

## 5. Non-Functional Requirements

Phase 1 establishes the following non-functional constraints that apply across all phases:

- **Backend runtime independence:** Phase 2 must not depend on AI providers, model artifacts, training code, or TensorFlow.
- **AI service independence:** `ai_services/` must never import or depend on Flask or backend application modules.
- **Dependency separation:** Backend runtime, AI inference, training, and development dependencies must remain separated.
- **Mock-based development:** Must remain supported without a trained model artifact.
- **Software simulation:** Must remain available without physical robot hardware.
- **Phase boundaries:** A later phase may add integration or regression tests for earlier contracts but must not silently redefine or weaken those contracts.

---

## 6. Approved System Architecture

### Module Responsibilities

| Component | Location | Approved Responsibility |
|-----------|----------|-------------------------|
| Backend | `backend/` | Flask application factory, HTTP routes, configuration, centralized error handling, safe logging, health endpoint, and later Phase 4 prediction coordination |
| Backend Routes | `backend/app/routes/` | `health.py` (`GET /api/health`, Phase 2) and future `predict.py` (`POST /api/predict`, Phase 4) |
| Backend Services | `backend/app/services/` | Backend business logic and future prediction coordination; no service exists in Phase 2 beyond a package marker |
| AI Services | `ai_services/` | Independent preprocessing, provider interface, mock and Keras providers, confidence rules, and AI utilities; must never import Flask or backend modules |
| AI Training | `ai_training/` | Dataset manifests and splitting (Phase 5), training (Phase 6), and evaluation (Phase 6) |
| Dataset Storage | `data/` | Local `raw/` and `processed/` dataset storage; excluded from Git and redistribution without approval |
| Model Artifacts | `models/` | Exported trained `.keras` artifacts, mappings, metadata, and checksums |
| Simulation | `simulation/` | Camera and robot workflow simulation without physical hardware or real actuator commands |
| Cross-Component Tests | `tests/` | Integration, end-to-end, and regression tests preserving earlier contracts |

### Approved Dependency Direction

```text
API Client -> Backend Routes -> Backend Services -> AI Service Interface -> AI Provider -> Model Artifact
```

### Dependency Rules

1. Backend routes may depend on backend services.
2. Backend services may call the established AI service interface when prediction is implemented.
3. AI services must not import Flask or backend application modules.
4. AI providers must conform to the approved replaceable provider interface.
5. Shared preprocessing must not contain backend-specific HTTP handling.
6. Training code must remain separate from runtime backend and AI inference code.
7. Dataset preparation must remain separate from prediction upload validation.
8. Model artifacts must remain separate from dataset storage and source code.
9. Simulation must use approved software interfaces and must not control real hardware.
10. Cross-component tests may exercise multiple components but must not redefine their ownership.

Phase 2 implements only the approved backend subset. All other target folders and modules remain planned for Phases 3–7.

---

## 7. Technology Stack and Dependency Policy

### Approved Baseline

| Component | Baseline Version | Ownership / Rationale |
|-----------|-----------------|----------------------|
| Python | `3.11.x` | Common backend, AI service, training, and simulation runtime baseline |
| Flask | `3.1.3` | Lightweight HTTP backend foundation |
| Werkzeug | `3.1.9` | Backend WSGI/runtime dependency |
| Pillow | `10.4.0` baseline; `13.0.0` proposed | Image processing; upgrade subject to D1 compatibility verification and approval |
| NumPy | `1.26.4` | AI preprocessing and training array handling |
| TensorFlow / Keras | `2.15.1` | Isolated training and real-model inference provider |
| scikit-learn | `1.3.2` | Training and evaluation metrics |
| pytest | `9.2.0` | Development and testing |
| requests | `2.34.2` | Simulation and HTTP client development |
| ruff | `0.17.8` | Development linting |

Exact versions are a development baseline. Changes require a stated need, compatibility review, testing, and approval.

Pillow 10.4.0 remains the baseline unless the proposed Pillow 13.0.0 upgrade completes D1 compatibility verification and receives explicit approval.

### Dependency Ownership

- **Backend (`backend/`):** Flask and Werkzeug are runtime dependencies. Backend startup, configuration, and `GET /api/health` must work without TensorFlow or a trained model. Phase 2 must not import AI services or model-training modules. Image upload validation and prediction API integration are introduced in Phase 4.
- **AI Services (`ai_services/`):** Pillow and NumPy support image decoding, preprocessing, and array handling where required. Declared in `ai_services/requirements.txt`. Phase 3 establishes the AI service, provider interface, mock provider, and confidence decision rule without requiring TensorFlow. TensorFlow/Keras is required only by the real model provider. Model loading and inference must remain behind the approved provider interface. Shared preprocessing must output float32 values in the `[0,1]` range. MobileNetV2-specific rescaling to `[-1,1]` must occur inside the Keras provider/model, not in shared preprocessing.
- **Training and Evaluation (`ai_training/`):** TensorFlow/Keras supports six-class model training and evaluation. NumPy supports dataset and model input processing where required. scikit-learn supports approved evaluation metrics. Training dependencies must not become mandatory backend runtime dependencies. Training must use its approved isolated environment.
- **Simulation (`simulation/`):** `requests` supports HTTP client and camera-submission simulation. Simulation must work with the mock provider and sample images. Physical camera or robot hardware is not required for software simulation.

### Dependency Compatibility Evidence

**Evidence recorded: 2026-12-22**

A `pip install --dry-run` dependency resolution check for Windows amd64 and CPython 3.11 wheels resolved both:

- The baseline dependency set using Pillow 10.4.0
- The proposed dependency set using Pillow 13.0.0

This demonstrates dependency resolution only. It does not establish successful package installation on Windows, runtime compatibility, successful image decoding and preprocessing, identical preprocessing output between Pillow versions, TensorFlow inference correctness, or model accuracy or production readiness.

Phase 2 backend dependency verification on 2026-12-23 installed the exact pins `Flask==3.1.3`, `Werkzeug==3.1.9`, and `pytest==9.2.0` in a newly created clean Python 3.11.9 virtual environment outside the repository and passed the backend test suite. This verifies the Phase 2 dependency baseline only; it does not establish compatibility for later-phase dependencies.

### Configuration Baseline

| Variable | Default | Ownership / Phase |
|----------|---------|-------------------|
| `AGRISCAN_PROVIDER` | `mock` | AI provider selection; Phase 3 |
| `IMAGE_WIDTH` | `224` | AI preprocessing; Phase 3 foundation, Phase 4 integration |
| `IMAGE_HEIGHT` | `224` | AI preprocessing; Phase 3 foundation, Phase 4 integration |
| `ALLOWED_IMAGE_FORMATS` | `JPEG,PNG` | Actual image validation; Phase 4 |
| `CONFIDENCE_THRESHOLD` | `0.80` | AI confidence rule; Phase 3 |
| `MAX_UPLOAD_BYTES` | `5242880` | Backend upload validation; Phase 4 |
| `MAX_IMAGE_PIXELS` | `25000000` | Image decoding safety; Phase 4 |
| `MOCK_P_HEALTHY` | `0.95` | Mock provider configuration; Phase 3 |
| `MODEL_PATH` | Unset | Real model provider; Phase 7 |
| `MODEL_SHA256` | Unset | Real model artifact verification; Phase 7 |
| `HOST` | `127.0.0.1` | Backend configuration; Phase 2 |
| `PORT` | `5000` | Backend configuration; Phase 2 |

Configuration values must be validated by their owning module. Invalid values must prevent the relevant application or service from starting with a clear error message. Phase 2 must validate only the configuration required by the backend foundation. AI, upload, and real-model settings must not become Phase 2 startup requirements.

The approved backend default bind address is `127.0.0.1`. LAN access is opt-in and requires security review; unauthenticated LAN exposure is not enabled by default.

Environment variables provide runtime configuration. `.env.example` is a template and must not contain secrets.

---

## 8. AI and Image-Processing Design Constraints

### Approved Class Mapping

The initial model is a six-class tomato leaf classifier with the following canonical class order:

1. `Bacterial_spot`
2. `Early_blight`
3. `Late_blight`
4. `Leaf_Mold`
5. `Septoria_leaf_spot`
6. `healthy`

### Approved Preprocessing Contract

The approved image workflow is:

1. Receive the uploaded image through the `image` multipart field.
2. Check the approved upload byte limit.
3. Detect the actual image format from content; accept JPEG and PNG only.
4. Reject images exceeding the approved 25-megapixel limit before full decoding where technically possible.
5. Decode fully and validate image integrity.
6. Apply EXIF orientation where applicable.
7. Convert to RGB.
8. Composite transparency onto a white background where applicable.
9. Resize to 224 × 224 using bilinear interpolation without cropping.
10. Convert to `float32`.
11. Normalize by dividing pixel values by `255.0`.
12. Produce a single-image batched tensor with shape `(1, 224, 224, 3)` and values in `[0,1]`.

The shared preprocessing output is float32 in `[0,1]`. MobileNetV2-specific rescaling to `[-1,1]` must occur inside the Keras provider/model, not in shared preprocessing. Training and inference must use the same approved preprocessing behavior or demonstrate verified equivalence. The implementation belongs to Phase 3 foundations and Phase 4 upload integration; Phase 1 records the contract only.

### Model Design

- Architecture: MobileNetV2 with ImageNet pretrained initial weights.
- Per-image model input shape: `(224, 224, 3)`; shared preprocessing supplies the batched `(1, 224, 224, 3)` input.
- Initial model: six-class tomato leaf classifier.
- Internal classes: `Bacterial_spot`, `Early_blight`, `Late_blight`, `Leaf_Mold`, `Septoria_leaf_spot`, and `healthy`.
- The API aggregates the five disease classes into `diseased` and exposes `healthy`, `diseased`, or `unknown`.
- Invalid or out-of-range provider probabilities (NaN, infinity, negative values, values above 1, malformed vectors, or invalid distributions) must be treated as provider errors, not converted to `unknown`.
- The confidence value is a model score, not a calibrated probability of correctness.

### Evaluation Targets (Phase 6)

| Measure | Approved Target |
|---------|-----------------|
| Six-class macro F1 | ≥ 0.90 |
| Diseased images returned as `healthy` | ≤ 2% |
| Healthy images returned as `healthy` | ≥ 90% |
| Images returned as `unknown` | ≤ 10% |

These are evaluation targets, not guarantees of field performance. Production acceptance requires evaluation evidence and explicit approval.

---

## 9. Prediction Contract and Data Flow

### Health Endpoint (Phase 2)

`GET /api/health` belongs to Phase 2 and was implemented and verified there:

- HTTP status: `200`
- Content type: `application/json`
- Exact response body bytes: `{"status":"ok"}` with no trailing newline or extra whitespace
- Independent of AI providers, model artifacts, TensorFlow/Keras, preprocessing, prediction logic, confidence thresholds, datasets, and training status

### Prediction Endpoint (Planned for Phase 4)

`POST /api/predict` accepts a multipart upload in the `image` field. JPEG and PNG are the approved formats; validation must inspect actual content rather than trusting filename extensions or MIME types. The planned success response is:

```json
{
  "label": "healthy",
  "confidence": 0.95,
  "provider": "mock",
  "is_uncertain": false
}
```

`label` is one of `healthy`, `diseased`, or `unknown`; `confidence` is `max(p_healthy, p_diseased)`; `provider` identifies `mock` or `keras`; `is_uncertain` is true exactly when the label is `unknown`.

### Error Convention

All API errors use the JSON envelope:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description."
  }
}
```

Phase 2 implements these foundational errors:

| HTTP | Code | Message |
|------|------|---------|
| `404` | `NOT_FOUND` | The requested resource was not found. |
| `405` | `METHOD_NOT_ALLOWED` | The requested method is not allowed for this resource. |
| `500` | `INTERNAL_ERROR` | An unexpected internal error occurred. |

Later phases own the remaining documented error codes:

- Phase 3: `PROVIDER_UNAVAILABLE` mechanism and provider error behavior.
- Phase 4: `MISSING_IMAGE`, `EMPTY_FILE`, `INVALID_IMAGE`, `FILE_TOO_LARGE`, and `UNSUPPORTED_FORMAT`.

A documented error code does not mean the corresponding feature has already been implemented or tested.

### Upload Limits and Client Behavior

- Maximum image upload: 5 MB (`5242880` bytes).
- Supported formats: JPEG and PNG.
- Image dimension safety limit: 25 megapixels.
- HTTP client timeout: 5 seconds.
- Eligible transient failures: retry up to two times.
- Permanent client errors such as HTTP 400, 413, and 415 must not be retried.
- Retry behavior belongs to the client/simulation integration; the backend must not implement retries.

### Approved Decision Rule

The six-class model output is aggregated into the API-level healthy/diseased decision:

- `p_healthy` is the probability of the healthy class.
- `p_diseased` is the sum of the five disease-class probabilities.
- `confidence = max(p_healthy, p_diseased)`.
- Confidence below `0.80` returns `unknown`.
- Confidence at least `0.80` with `p_healthy` at least `0.50` returns `healthy`.
- Confidence at least `0.80` with `p_healthy` below `0.50` returns `diseased`.

The confidence threshold is inclusive at `0.80`. The API exposes `healthy`, `diseased`, or `unknown`; the model retains its six-class probabilities. The rule belongs to the AI service and must not affect the independent health endpoint.

---

## 10. Error Handling, Configuration, and API Design Principles

- All API errors use the `{"error": {"code": "ERROR_CODE", "message": "Human-readable description."}}` JSON envelope.
- The 500 response is generic and does not include exception messages, class names, tracebacks, or request secrets.
- Configuration is validated before the application can start serving requests. Invalid values raise `ConfigurationError` during application creation.
- When launched through `backend/main.py`, `ConfigurationError` is caught at the startup boundary: a concise safe message prefixed `ConfigurationError:` is written to stderr, the process exits with status `1`, no traceback is printed, and no server or listener is created. The message covers the invalid setting and does not expose unrelated environment values.
- Backend runtime dependencies must remain separate from AI training dependencies. TensorFlow must not be a Phase 2 backend dependency.
- Invalid startup configuration must prevent the relevant application or service from starting with a clear error message.
- Phase 2 must validate only the configuration required by the backend foundation. AI, upload, and real-model settings must not become Phase 2 startup requirements.

---

## 11. Security, Privacy, Data Management, and Licensing Constraints

### Dataset Licensing

- Approved dataset source: PlantVillage tomato leaf images from `mohanty/PlantVillage` at approved revision `9e975...fa1e7`.
- Initial scope: six tomato classes; excluded classes (`Target_Spot`, `Tomato_Yellow_Leaf_Curl_Virus`, `Tomato_mosaic_virus`, `Spider_mites`) must not be treated as supported diagnoses.
- Phase 5 verifies existence, decoding, class membership, counts, hashes, exact duplicates, near-duplicates, leaf-group construction, and group-based 70/15/15 splits with no group or hash crossing splits.
- Phase 5 must produce manifests, exclusion reports, and leakage verification evidence using actual prepared data.
- **Licensing remains unresolved; raw/processed images and trained model weights must not be publicly redistributed without appropriate approval.**

### Data Management

- Dataset preparation belongs to Phase 5. Model training and evaluation belong to Phase 6. Real-model integration belongs to Phase 7.
- Phase 6 trains the approved six-class MobileNetV2 model, evaluates it on validation and untouched test data, records measured metrics, and exports the model artifact, mappings, metadata, and SHA-256 checksum.
- Phase 1 records dataset/model strategy only; no dataset processing, training, or artifacts are produced in Phase 1.
- Model artifacts must remain separate from dataset storage and source code.

### Security

- Authentication is outside the Phase 2 API scope.
- LAN access is opt-in and requires security review before network or hardware exposure.
- The approved backend default bind address is `127.0.0.1`. LAN access is opt-in and requires security review; unauthenticated LAN exposure is not enabled by default.
- Security findings must be supported by authoritative evidence before being treated as confirmed.

---

## 12. Development Workflow and Repository Organization

### Repository Organization

The repository root (`D:\PROJECTS\AgriScan`) contains:

- `backend/` — Flask HTTP backend and request coordination
- `ai_services/` — Independent AI inference and provider system
- `ai_training/` — Dataset preparation, training, and evaluation pipeline
- `simulation/` — Hardware-free software simulation
- `data/` — Local dataset storage (excluded from Git)
- `models/` — Approved model artifacts
- `tests/` — Cross-component integration and regression tests
- `docs/` — Project and phase documentation
- `.gitignore` — Excludes datasets, artifacts, environments, secrets, and runtime files
- `README.md` — Project overview, setup, execution, and development guidance

Protected files (do not modify):

- `development-roadmap.md` — pre-existing working-tree modification; preserved unstaged and uncommitted.
- `gitlog.txt` — zero-byte untracked file; never touched, staged, or committed.
- `.gitignore` — excluded from Git; never touched, staged, or committed.

### Development Workflow

1. Clone the repository from `https://github.com/binyam69dev/AgriScan.git`.
2. Checkout branch `backup/pre-flutter-development`.
3. Create a Python 3.11.x virtual environment.
4. Install backend runtime dependencies (`Flask==3.1.3`, `Werkzeug==3.1.9`) and test dependencies (`pytest==9.2.0`).
5. Run the backend and verify `GET /api/health` returns HTTP `200` with exact body `{"status":"ok"}`.
6. Run the Phase 2 test suite.
7. Request explicit owner approval before beginning Phase 3.

No phase may begin without explicit user approval. Phase completion does not automatically authorize the next phase.

---

## 13. Testing Strategy and Acceptance Criteria

### Testing Approach

Phase 1 verification includes:

- Document structure and consistency review.
- Requirement ID uniqueness checks.
- Local link and anchor checks where applicable.
- Mermaid syntax validation.
- Architecture and interface consistency review.
- Verification that planned responsibilities and phase boundaries are clearly defined.

These checks validate the planning documents. They do not constitute implementation, API, AI, dataset, or model testing.

Later-phase verification levels include unit tests, AI service unit tests, preprocessing tests, API foundation tests, prediction API tests, provider integration tests, prediction integration tests, real-model integration tests, contract regression tests, dataset integrity tests, model training/evaluation tests, artifact tests, simulation tests, and security/regression checks.

### Phase Acceptance Gates

| Phase | Required Acceptance Evidence |
|-------|------------------------------|
| 1 | Approved requirements, architecture, contracts, roadmap, and design documentation |
| 2 | Backend startup, configuration, health endpoint, foundational errors, and tests |
| 3 | AI provider interface, mock provider, confidence rule, invalid output handling, and tests |
| 4 | Actual image upload, validation, preprocessing, prediction API, response/error contracts, and tests |
| 5 | Verified dataset source, manifests, grouping, splits, duplicate analysis, and leakage report |
| 6 | Approved six-class training configuration, pilot/full run evidence as authorized, evaluation, artifact, and metrics |
| 7 | Real model integration, API compatibility, simulation, end-to-end tests, and regression evidence |

A later phase may add integration or regression tests for earlier contracts, but it must not redefine or weaken those contracts.

### Phase 1 Acceptance Criteria

- [x] Phase 1 scope and requirements documented and reviewed.
- [x] Architecture and planned interface contracts documented and reviewed.
- [x] Decisions D1–D7 recorded with their selected outcomes and remaining validation requirements.
- [x] Target repository structure documented and checked for consistency with the approved architecture.
- [x] Phase 1 documentation validation evidence recorded.
- [x] Implementation and verification responsibilities assigned to later phases.
- [x] Phase 1 explicitly approved before Phase 2 implementation began.

---

## 14. Approved Design Decisions and Decision Register

### Approved Design Decisions D1–D7

| ID | Decision | Approved Direction / Status |
|----|----------|-----------------------------|
| D1 | Pillow runtime version | Pillow 10.4.0 remains the baseline. Pillow 13.0.0 is proposed as a replacement. Runtime compatibility and preprocessing output parity must be verified before approval. |
| D2 | Confidence and uncertainty rule | `p_diseased` is the sum of the five disease-class probabilities. `confidence = max(p_healthy, p_diseased)`. Confidence below 0.80 returns `unknown`. Confidence at least 0.80 and `p_healthy` at least 0.50 returns `healthy`; otherwise `diseased`. Both boundaries must be tested. |
| D3 | Model input range | Shared preprocessing produces float32 values in `[0,1]`. MobileNetV2 rescaling to `[-1,1]` is performed inside the Keras provider/model. |
| D4 | Model acceptance criteria | Phase 6 evaluation targets are six-class macro F1 ≥ 0.90, diseased-to-healthy error ≤ 2%, healthy-to-healthy accuracy ≥ 90%, and unknown rate ≤ 10%. These are evaluation targets, not guaranteed field-performance results. Production acceptance requires evaluation evidence and explicit approval. |
| D5 | Upload limit, retries, and timeout | Upload limit is 5 MB. Eligible transient HTTP client failures may be retried up to twice. Request timeout is 5 seconds. Permanent client errors such as 400, 413, and 415 must not be retried. Actual upload validation belongs to Phase 4 and is performed by the backend. |
| D6 | LAN access and security | Default bind address is `127.0.0.1`. LAN access is opt-in. Authentication and network security must be reviewed before ESP32-CAM integration. |
| D7 | Development dependencies | `requests` is for simulation/client use and `ruff` is for linting. Both are development dependencies, not production environment configuration requirements. |

---

## 15. Verification Evidence and Results

### Phase 1 Documentation Verification (2026-12-23 Finalization)

| Check | Result |
|-------|--------|
| Local Markdown links across all 14 repository Markdown documents | 56 checked, 0 broken |
| Requirement IDs in `requirements.md` | 43, all unique |
| Required Phase 1 and Phase 2 documents | All present at the repository root and under `docs/` |
| Preprocessing output contract | Consistent single-image batched `(1, 224, 224, 3)` output with per-image model input `(224, 224, 3)` |
| Dataset phase ownership | Dataset preparation consistently assigned to Phase 5; Phase 4 remains prediction/image processing |
| Phase 2 scope boundary | Backend foundation only; no `ai_services/`, `ai_training/`, `simulation/`, `models/`, `data/`, or `backend/app/routes/predict.py` |
| Mermaid diagram review | One Mermaid block exists in the protected `development-roadmap.md`; syntax validated successfully with the `mermaid` npm package; visual rendering not tested |
| Windows/Python 3.11 dependency installation | Verified in a fresh temporary Python 3.11.9 environment using the documented requirements commands; exact pins installed and reported |

### Phase 2 Implementation Continuity

Phase 2 implemented and verified the approved backend foundation subset without altering the Phase 1 contracts:

- Flask application factory and centralized configuration.
- `GET /api/health` with HTTP 200 and byte-exact body `{"status":"ok"}`.
- Foundational 404, 405, and 500 JSON error envelope and messages.
- Safe logging and controlled invalid-configuration startup behavior.
- Backend runtime dependency separation (`Flask==3.1.3`, `Werkzeug==3.1.9`) and test dependency (`pytest==9.2.0`).
- No AI services, prediction endpoint, datasets, training code, models, simulation, or Flutter work.
- Phase 2 backend test suite: `50 passed` in normal, isolated exact-pin, and fresh clean-install environments; both documented startup modes returned the exact health contract, and invalid configuration exited with status `1` without traceback or server start.

**Historical test count note:** Historical documentation previously recorded `55 passed`. Direct count of the Phase 2 test suite yields 50 tests. The historical count may have inadvertently included Phase 4 test files (`backend/tests/test_predict.py` and `backend/tests/test_keras_inference.py`), which exist under `backend/tests/` but are separate from the original Phase 2 test suite.

### Pillow 13.0.0 Compatibility Verification

Pillow 13.0.0 runtime compatibility and preprocessing output parity were verified under decision D1 across 19 test cases with exact pixel parity for tested inputs. Compatibility is confirmed for tested inputs only, not all possible image modes or inputs. Pillow 10.4.0 remains the approved dependency baseline unless explicit owner approval for an upgrade is obtained.

---

## 16. Known Limitations and Unresolved Issues

### Unresolved Limitations

1. **Dataset licensing and redistribution restrictions:** Remain unresolved; raw/processed images and trained model weights must not be publicly redistributed without appropriate approval.
2. **Pillow 13.0.0 compatibility:** Verified across 19 test cases with exact pixel parity for tested inputs under D1; compatibility confirmed for tested inputs only, not all possible image modes or inputs.
3. **Mermaid visual rendering:** One Mermaid block exists in the protected `development-roadmap.md`; syntax validated successfully with the `mermaid` npm package; visual rendering not tested.
4. **Historical test count discrepancy:** Historical documentation recorded `55 passed` for Phase 2; direct count of the Phase 2 test suite yields 50 tests. The historical count may have inadvertently included Phase 4 test files.
5. **Decisions requiring implementation evidence:** Decisions D1–D7 have documented outcomes, but decisions requiring implementation evidence or compatibility testing are not considered technically verified until those checks are completed.

### Phases Not Implemented

- AI service, prediction API, dataset preparation, model training, model artifact integration, and simulation remain planned for Phases 3–7; none is implemented in Phases 1–2.

---

## 17. Phase 1 Completion Criteria and Closure Status

### Phase 1 Acceptance Criteria

- [x] Phase 1 scope and requirements documented and reviewed.
- [x] Architecture and planned interface contracts documented and reviewed.
- [x] Decisions D1–D7 recorded with their selected outcomes and remaining validation requirements.
- [x] Target repository structure documented and checked for consistency with the approved architecture.
- [x] Phase 1 documentation validation evidence recorded.
- [x] Implementation and verification responsibilities assigned to later phases.
- [x] Phase 1 explicitly approved before Phase 2 implementation began.

### Current Development Status

**Phase 1 — Requirements, System Analysis, and Software Design: Approved.**

**Phase 2 — Backend Foundation: Approved; implementation and documentation finalized.**

**Phase 3 — AI Service and Providers: Not started.** Requires explicit user authorization; Phase 1 and Phase 2 approval does not automatically authorize Phase 3.

---

## 18. Phase Boundaries and Future-Phase Restrictions

Phase 1 establishes the requirements, architecture, contracts, decisions, and boundaries that guide Phases 2–7.

Phase 2 preserves those foundations for its approved backend subset: centralized configuration defaults (`HOST=127.0.0.1`, `PORT=5000`), debug disabled, exact health contract, JSON error envelope and codes, safe logging, and no AI or later-phase dependencies.

Later phases must preserve these approved foundations and verify compatibility with earlier work. Any change to approved requirements, architecture, or contracts requires review and explicit approval before implementation. Phase 3 has not started and may begin only after explicit user authorization.

**No phase may begin without explicit user approval.** Phase completion does not automatically authorize the next phase.

---

## 19. Supporting Documentation and Reference Map

| Document | Path | Relationship |
|----------|------|--------------|
| Phase 2 — Backend Foundation Architecture | `docs/backend-foundation-architecture.md` | Phase 2 implementation and verification evidence |
| Backend Installation and Setup — Phase 2 | `docs/installation-and-setup.md` | Windows PowerShell installation, test, and startup instructions |
| Running and Testing the Backend — Phase 2 | `docs/running-and-testing.md` | Runtime behavior, health checks, test results, and troubleshooting |
| Backend Configuration — Phase 2 | `docs/configuration.md` | `HOST` and `PORT` configuration, validation, and startup failure behavior |
| Technology Stack and Dependency Policy | `technology-stack.md` | Technology baseline, dependency ownership, and version pins |
| Team Development Guide | `team-development-guide.md` | Team setup, workflow, environment setup, test commands |
| Requirements Registry | `requirements.md` | Cross-phase requirement registry with unique IDs, modules, verification criteria, and status |
| API and Interface Contracts | `api-reference.md` | HTTP API, exact health response, Phase 2 ownership of 404/405/500 |
| System Architecture | `architecture.md` | Approved target architecture, module boundaries, dependency rules |
| Development Roadmap | `development-roadmap.md` (protected) | Development phases 1–7 and phase boundaries |
| Dataset and Model Strategy | `data-and-model.md` | Dataset and model strategy |
| Testing and Acceptance Plan | `testing-and-acceptance.md` | Multi-phase testing strategy and acceptance gates |

---

**End of document.**
