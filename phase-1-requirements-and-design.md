# Phase 1 — Requirements, System Analysis, and Software Design

## 1. Purpose

Define and review what AgriScan will build, its software architecture, requirements, interfaces, constraints, and verification strategy before implementation begins.

## 2. Scope and Status

Phase 1 covers requirements analysis, system design, architecture, interface contracts, technology planning, approved decisions, risks, and documentation.

**No source-code implementation, model training, dataset processing, or hardware integration is performed in Phase 1.**

**Phase 1 status: Approved.** The requirements, architecture, contracts, technology baseline, decisions D1–D7, and roadmap were reviewed and explicitly approved before Phase 2 implementation.

Phase 2 is the first implementation phase and is documented separately in
[`docs/backend-foundation-architecture.md`](docs/backend-foundation-architecture.md). Phases 3–7 remain planned and are not implemented.

## 3. Dependencies

- The master development prompt and the approved Phase 1 planning documents.
- Repository inspection is performed only when actual repository content is available.
- Conclusions must be based on inspected evidence, not assumptions.

## 4. Functional and Non-Functional Requirements

The complete cross-phase requirement registry is [requirements.md](requirements.md). It contains uniquely identified requirements, owning modules, verification criteria, and status for Phases 1–7.

### Phase 1 requirements

| ID | Requirement | Owning module | Verification | Status |
|---|---|---|---|---|
| `FR-P1-001` | Define project scope, requirements, architecture, interfaces, and phase boundaries | Repository documentation (`docs/` and root Markdown) | User review and approval | Approved |
| `NFR-P1-001` | Requirements must have unique IDs, clear ownership, testable criteria, and phase traceability | `requirements.md` | ID uniqueness check and review | Approved |

### Backend foundation requirements defined in Phase 1

These requirements were established by Phase 1 and assigned to Phase 2. Their implementation and verification are recorded in the Phase 2 documentation.

| ID | Requirement | Owning module | Verification | Status |
|---|---|---|---|---|
| `FR-P2-001` | Start the Flask application through an application factory | `backend/app/` | Unit test builds a test application | Approved (verified) |
| `FR-P2-002` | `GET /api/health` returns HTTP 200 with the exact JSON response `{"status":"ok"}` | `backend/app/routes/health.py` | API test verifies status and exact response | Approved (verified) |
| `FR-P2-003` | Load and validate application environment configuration | `backend/app/config.py` | Tests for valid and invalid configuration | Approved (verified) |
| `FR-P2-004` | Return application errors using a consistent JSON error structure | `backend/app/` | Tests for 404, 405, and 500 responses | Approved (verified) |
| `NFR-P2-001` | Backend startup and health checks must work without an AI model or TensorFlow | `backend/` | Startup and health tests in the backend runtime environment | Approved (verified) |
| `NFR-P2-002` | Log startup and application errors without exposing sensitive data | `backend/` | Log capture and sensitive-data review | Approved (verified) |
| `NFR-P2-003` | The health endpoint must remain independent of AI providers, model artifacts, prediction logic, and confidence thresholds | `backend/app/routes/health.py` | Health tests with AI unavailable and without model artifacts | Approved (verified) |

### Later-phase requirement ownership

| Phase | Requirement IDs | Scope summary |
|---|---|---|
| 3 | `FR-P3-001`–`FR-P3-004`, `NFR-P3-001`–`NFR-P3-003` | Independent AI service, provider interface, mock provider, confidence rule, and provider-unavailability handling |
| 4 | `FR-P4-001`–`FR-P4-004`, `NFR-P4-001`–`NFR-P4-003` | Prediction API, image upload validation, decoding, preprocessing integration, and prediction coordination |
| 5 | `FR-P5-001`–`FR-P5-003`, `NFR-P5-001`–`NFR-P5-003` | Dataset preparation, manifests, duplicate detection, group-based splitting, and reproducibility |
| 6 | `FR-P6-001`–`FR-P6-003`, `NFR-P6-001`–`NFR-P6-003` | Six-class MobileNetV2 training, evaluation, acceptance criteria, and artifact export |
| 7 | `FR-P7-001`–`FR-P7-004`, `NFR-P7-001`–`NFR-P7-004` | Real model integration, end-to-end testing, simulation, retry behavior, and documentation/setup validation |

### Approved decision rule

The six-class model output is aggregated into the API-level healthy/diseased decision:

- `p_healthy` is the probability of the healthy class.
- `p_diseased` is the sum of the five disease-class probabilities.
- `confidence = max(p_healthy, p_diseased)`.
- Confidence below `0.80` returns `unknown`.
- Confidence at least `0.80` with `p_healthy` at least `0.50` returns `healthy`.
- Confidence at least `0.80` with `p_healthy` below `0.50` returns `diseased`.

The confidence threshold is inclusive at `0.80`. The API exposes `healthy`, `diseased`, or `unknown`; the model retains its six-class probabilities. The rule belongs to the AI service and must not affect the independent health endpoint.

### Approved phase boundaries

- **Phase 1:** Documentation and design only. No Python implementation.
- **Phase 2:** Flask foundation, configuration, health endpoint, error handling, logging, and foundational tests. No prediction API or AI dependency.
- **Phase 3:** Independent AI service contracts, confidence rules, provider selection, mock provider, preprocessing foundations, and provider-unavailability handling.
- **Phase 4:** Prediction API, real image reception, upload validation, image decoding, preprocessing integration, and prediction coordination.
- **Phase 5:** Dataset preparation, verification, duplicate detection, manifests, and group-based splitting.
- **Phase 6:** Six-class model training, evaluation, and artifact export.
- **Phase 7:** Approved real-model integration, end-to-end testing, and software simulation.

Requirements must be verified in their assigned phase. Later phases may add integration tests but must not silently redefine approved earlier contracts.

## 5. Approved System Architecture and Module Responsibilities

The approved target architecture and module boundaries are defined in [architecture.md](architecture.md). The target structure is the source of truth; each phase creates only the files required for its authorized responsibilities.

```text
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

| Component | Location | Approved responsibility |
|---|---|---|
| Backend | `backend/` | Flask application factory, HTTP routes, configuration, centralized error handling, safe logging, health endpoint, and later Phase 4 prediction coordination |
| Backend routes | `backend/app/routes/` | `health.py` (`GET /api/health`, Phase 2) and future `predict.py` (`POST /api/predict`, Phase 4) |
| Backend services | `backend/app/services/` | Backend business logic and future prediction coordination; no service exists in Phase 2 beyond a package marker |
| AI services | `ai_services/` | Independent preprocessing, provider interface, mock and Keras providers, confidence rules, and AI utilities; must never import Flask or backend modules |
| AI training | `ai_training/` | Dataset manifests and splitting (Phase 5), training (Phase 6), and evaluation (Phase 6) |
| Dataset storage | `data/` | Local `raw/` and `processed/` dataset storage; excluded from Git and redistribution without approval |
| Model artifacts | `models/` | Exported trained `.keras` artifacts, mappings, metadata, and checksums |
| Simulation | `simulation/` | Camera and robot workflow simulation without physical hardware or real actuator commands |
| Cross-component tests | `tests/` | Integration, end-to-end, and regression tests preserving earlier contracts |

### Dependency boundaries

The approved dependency direction is:

```text
API Client -> Backend Routes -> Backend Services -> AI Service Interface -> AI Provider -> Model Artifact
```

Key rules:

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

Phase 2 implements only the approved backend subset. All other target folders and modules remain planned for their owning phases.

## 6. Technology Stack and Rationale

The complete technology baseline and dependency policy are in [technology-stack.md](technology-stack.md). The approved baseline is:

| Component | Baseline | Ownership / rationale |
|---|---|---|
| Python | `3.11.x` | Common backend, AI service, training, and simulation runtime baseline |
| Flask | `3.1.3` | Lightweight HTTP backend foundation |
| Werkzeug | `3.1.9` | Backend WSGI/runtime dependency |
| Pillow | `10.4.0` baseline; `13.0.0` proposed | Image processing; upgrade remains subject to D1 compatibility verification and approval |
| NumPy | `1.26.4` | AI preprocessing and training array handling |
| TensorFlow / Keras | `2.15.1` | Isolated training and real-model inference provider |
| scikit-learn | `1.3.2` | Training and evaluation metrics |
| pytest | `9.2.0` | Development and testing |
| requests | `2.34.2` | Simulation and HTTP client development |
| ruff | `0.17.8` | Development linting |

Dependency policy:

- Pin exact versions in the appropriate environment files.
- Keep backend runtime, AI inference, training, and development dependencies separated.
- TensorFlow, Keras, Pillow, NumPy, and scikit-learn must not be Phase 2 backend runtime dependencies.
- Do not claim runtime compatibility based only on dependency resolution.
- Dependency changes require a stated need, compatibility review, testing, and approval.

## 7. API Contracts and Error Conventions

The complete planned HTTP and internal contracts are in [api-reference.md](api-reference.md).

### Health endpoint

`GET /api/health` belongs to Phase 2 and was implemented and verified there:

- HTTP status: `200`
- Content type: `application/json`
- Exact response body bytes: `{"status":"ok"}` with no trailing newline or extra whitespace
- Independent of AI providers, model artifacts, TensorFlow/Keras, preprocessing, prediction logic, confidence thresholds, datasets, and training status

### Prediction endpoint (planned for Phase 4)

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

### Error convention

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
|---|---|---|
| `404` | `NOT_FOUND` | `The requested resource was not found.` |
| `405` | `METHOD_NOT_ALLOWED` | `The requested method is not allowed for this resource.` |
| `500` | `INTERNAL_ERROR` | `An unexpected internal error occurred.` |

Later phases own the remaining documented error codes:

- Phase 3: `PROVIDER_UNAVAILABLE` mechanism and provider error behavior.
- Phase 4: `MISSING_IMAGE`, `EMPTY_FILE`, `INVALID_IMAGE`, `FILE_TOO_LARGE`, and `UNSUPPORTED_FORMAT`.

A documented error code does not mean the corresponding feature has already been implemented or tested.

### Upload limits and client behavior

- Maximum image upload: 5 MB (`5242880` bytes).
- Supported formats: JPEG and PNG.
- Image dimension safety limit: 25 megapixels.
- HTTP client timeout: 5 seconds.
- Eligible transient failures: retry up to two times.
- Permanent client errors such as HTTP 400, 413, and 415 must not be retried.
- Retry behavior belongs to the client/simulation integration; the backend must not implement retries.

## 8. Image Preprocessing and AI/Model Design

The approved preprocessing and model contracts are in [api-reference.md](api-reference.md), [data-and-model.md](data-and-model.md), and [testing-and-acceptance.md](testing-and-acceptance.md).

### Image preprocessing contract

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

### Model design

- Architecture: MobileNetV2 with ImageNet pretrained initial weights.
- Per-image model input shape: `(224, 224, 3)`; shared preprocessing supplies the batched `(1, 224, 224, 3)` input.
- Initial model: six-class tomato leaf classifier.
- Internal classes: `Bacterial_spot`, `Early_blight`, `Late_blight`, `Leaf_Mold`, `Septoria_leaf_spot`, and `healthy`.
- The API aggregates the five disease classes into `diseased` and exposes `healthy`, `diseased`, or `unknown`.
- Invalid or out-of-range provider probabilities (NaN, infinity, negative values, values above 1, malformed vectors, or invalid distributions) must be treated as provider errors, not converted to `unknown`.
- The confidence value is a model score, not a calibrated probability of correctness.

### Evaluation targets (Phase 6)

| Measure | Approved target |
|---|---|
| Six-class macro F1 | ≥ 0.90 |
| Diseased images returned as `healthy` | ≤ 2% |
| Healthy images returned as `healthy` | ≥ 90% |
| Images returned as `unknown` | ≤ 10% |

These are evaluation targets, not guarantees of field performance. Production use requires evaluation evidence and explicit approval.

## 9. Dataset and Training Phase Ownership

Dataset preparation belongs to **Phase 5**. Model training and evaluation belong to **Phase 6**. Real-model integration belongs to **Phase 7**.

- Approved dataset source: PlantVillage tomato leaf images from `mohanty/PlantVillage` at approved revision `9e975...fa1e7`.
- Initial scope: six tomato classes; excluded classes (`Target_Spot`, `Tomato_Yellow_Leaf_Curl_Virus`, `Tomato_mosaic_virus`, `Spider_mites`) must not be treated as supported diagnoses.
- Phase 5 verifies existence, decoding, class membership, counts, hashes, exact duplicates, near-duplicates, leaf-group construction, and group-based 70/15/15 splits with no group or hash crossing splits.
- Phase 5 must produce manifests, exclusion reports, and leakage verification evidence using actual prepared data.
- Licensing remains unresolved; raw/processed images and trained model weights must not be publicly redistributed without appropriate approval.
- Phase 6 trains the approved six-class MobileNetV2 model, evaluates it on validation and untouched test data, records measured metrics, and exports the model artifact, mappings, metadata, and SHA-256 checksum.
- Phase 1 records dataset/model strategy only; no dataset processing, training, or artifacts are produced in Phase 1.

See [data-and-model.md](data-and-model.md) for the full dataset and model strategy.

## 10. Approved Design Decisions D1–D7

| ID | Decision | Approved direction / status |
|---|---|---|
| D1 | Pillow runtime version | Pillow 10.4.0 remains the baseline. Pillow 13.0.0 is proposed as a replacement. Runtime compatibility and preprocessing output parity must be verified before approval. |
| D2 | Confidence and uncertainty rule | `p_diseased` is the sum of the five disease-class probabilities. `confidence = max(p_healthy, p_diseased)`. Confidence below 0.80 returns `unknown`. Confidence at least 0.80 and `p_healthy` at least 0.50 returns `healthy`; otherwise `diseased`. Both boundaries must be tested. |
| D3 | Model input range | Shared preprocessing produces float32 values in `[0,1]`. MobileNetV2 rescaling to `[-1,1]` is performed inside the Keras provider/model. |
| D4 | Model acceptance criteria | Phase 6 evaluation targets are six-class macro F1 ≥ 0.90, diseased-to-healthy error ≤ 2%, healthy-to-healthy accuracy ≥ 90%, and unknown rate ≤ 10%. These are evaluation targets, not guaranteed field-performance results. Production acceptance requires evaluation evidence and explicit approval. |
| D5 | Upload limit, retries, and timeout | Upload limit is 5 MB. Eligible transient HTTP client failures may be retried up to twice. Request timeout is 5 seconds. Permanent client errors such as 400, 413, and 415 must not be retried. Actual upload validation belongs to Phase 4 and is performed by the backend. |
| D6 | LAN access and security | Default bind address is `127.0.0.1`. LAN access is opt-in. Authentication and network security must be reviewed before ESP32-CAM integration. |
| D7 | Development dependencies | `requests` is for simulation/client use and `ruff` is for linting. Both are development dependencies, not production environment configuration requirements. |

## 11. Testing Strategy and Acceptance Criteria

The complete multi-phase testing strategy is in [testing-and-acceptance.md](testing-and-acceptance.md).

### Testing approach

Phase 1 verification includes:

- Document structure and consistency review.
- Requirement ID uniqueness checks.
- Local link and anchor checks where applicable.
- Mermaid syntax validation.
- Architecture and interface consistency review.
- Verification that planned responsibilities and phase boundaries are clearly defined.

These checks validate the planning documents. They do not constitute implementation, API, AI, dataset, or model testing.

Later-phase verification levels include unit tests, AI service unit tests, preprocessing tests, API foundation tests, prediction API tests, provider integration tests, prediction integration tests, real-model integration tests, contract regression tests, dataset integrity tests, model training/evaluation tests, artifact tests, simulation tests, and security/regression checks.

### Phase acceptance gates

| Phase | Required acceptance evidence |
|---|---|
| 1 | Approved requirements, architecture, contracts, roadmap, and design documentation |
| 2 | Backend startup, configuration, health endpoint, foundational errors, and tests |
| 3 | AI provider interface, mock provider, confidence rule, invalid output handling, and tests |
| 4 | Actual image upload, validation, preprocessing, prediction API, response/error contracts, and tests |
| 5 | Verified dataset source, manifests, grouping, splits, duplicate analysis, and leakage report |
| 6 | Approved six-class training configuration, pilot/full run evidence as authorized, evaluation, artifact, and metrics |
| 7 | Real model integration, API compatibility, simulation, end-to-end tests, and regression evidence |

A later phase may add integration or regression tests for earlier contracts, but it must not redefine or weaken those contracts.

### Phase 1 acceptance criteria

- [x] Phase 1 scope and requirements documented and reviewed.
- [x] Architecture and planned interface contracts documented and reviewed.
- [x] Decisions D1–D7 recorded with their selected outcomes and remaining validation requirements.
- [x] Target repository structure documented and checked for consistency with the approved architecture.
- [x] Phase 1 documentation validation evidence recorded.
- [x] Implementation and verification responsibilities assigned to later phases.
- [x] Phase 1 explicitly approved before Phase 2 implementation began.

## 12. Verification Evidence

### Phase 1 documentation verification (2026-12-23 finalization)

| Check | Result |
|---|---|
| Local Markdown links across all 14 repository Markdown documents | 56 checked, 0 broken |
| Requirement IDs in `requirements.md` | 43, all unique |
| Required Phase 1 and Phase 2 documents | All present at the repository root and under `docs/` |
| Preprocessing output contract | Consistent single-image batched `(1, 224, 224, 3)` output with per-image model input `(224, 224, 3)` |
| Dataset phase ownership | Dataset preparation consistently assigned to Phase 5; Phase 4 remains prediction/image processing |
| Phase 2 scope boundary | Backend foundation only; no `ai_services/`, `ai_training/`, `simulation/`, `models/`, `data/`, or `backend/app/routes/predict.py` |
| Mermaid diagram review | One Mermaid block exists in the protected `development-roadmap.md`; structure reviewed during documentation audit; no parser rerun was performed in finalization |
| Windows/Python 3.11 dependency installation | Verified in a fresh temporary Python 3.11.9 environment using the documented requirements commands; exact pins installed and reported |

These checks validate documentation consistency and recorded verification evidence. They do not establish model performance, dataset integrity, or production readiness.

### Phase 2 implementation continuity

Phase 2 implemented and verified the approved backend foundation subset without altering the Phase 1 contracts:

- Flask application factory and centralized configuration.
- `GET /api/health` with HTTP 200 and byte-exact body `{"status":"ok"}`.
- Foundational 404, 405, and 500 JSON error envelope and messages.
- Safe logging and controlled invalid-configuration startup behavior.
- Backend runtime dependency separation (`Flask==3.1.3`, `Werkzeug==3.1.9`) and test dependency (`pytest==9.2.0`).
- No AI services, prediction endpoint, datasets, training code, models, simulation, or Flutter work.
- Phase 2 backend test suite: `55 passed` in normal, isolated exact-pin, and fresh clean-install environments; both documented startup modes returned the exact health contract, and invalid configuration exited with status `1` without traceback or server start.

Detailed Phase 2 evidence is in [docs/backend-foundation-architecture.md](docs/backend-foundation-architecture.md), [docs/running-and-testing.md](docs/running-and-testing.md), and [docs/installation-and-setup.md](docs/installation-and-setup.md).

## 13. Known Issues and Pending Verification

- Dataset image integrity and final preparation remain subject to Phase 5 verification.
- Dataset licensing and redistribution restrictions remain unresolved.
- Pillow 13.0.0 runtime compatibility and preprocessing output parity remain unverified under D1.
- Decisions D1–D7 have documented outcomes, but decisions requiring implementation evidence or compatibility testing are not considered technically verified until those checks are completed.
- AI service, prediction API, dataset preparation, model training, model artifact integration, and simulation remain planned for Phases 3–7; none is implemented in Phases 1–2.

## 14. Integration with Earlier and Later Phases

Phase 1 establishes the requirements, architecture, contracts, decisions, and boundaries that guide Phases 2–7.

Phase 2 preserves those foundations for its approved backend subset: centralized configuration defaults (`HOST=127.0.0.1`, `PORT=5000`), debug disabled, exact health contract, JSON error envelope and codes, safe logging, and no AI or later-phase dependencies.

Later phases must preserve these approved foundations and verify compatibility with earlier work. Any change to approved requirements, architecture, or contracts requires review and explicit approval before implementation. Phase 3 has not started and may begin only after explicit user authorization.

## 15. Current Development Status

**Phase 1 — Requirements, System Analysis, and Software Design: Approved.**

**Phase 2 — Backend Foundation: Approved; implementation and documentation finalized.**

**Phase 3 — AI Service and Providers: Not started.** Requires explicit user authorization; Phase 1 and Phase 2 approval does not automatically authorize Phase 3.
