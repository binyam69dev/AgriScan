# AgriScan — AI Service Architecture (Phase 3)

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**Phase:** 3 — AI Service Architecture
**Status:** Complete
**Canonical source:** `docs/ai-service-architecture.md`

---

## 1. Purpose and Scope

Phase 3 establishes the independent AI service foundation for AgriScan. It provides image preprocessing and prediction functionality through a replaceable provider interface, applies the approved confidence and uncertainty decision rule, supports deterministic mock predictions for development and testing, and defers real model inference to a later authorized phase.

**Phase 3 responsibilities:**

- Provide independent image preprocessing and prediction functionality.
- Define and maintain the AI provider interface and prediction result contract.
- Apply the approved D2 confidence and uncertainty decision rule.
- Support deterministic mock predictions without a trained model artifact.
- Support real model inference through the Keras provider (deferred to a future phase).
- Report provider unavailability through the approved mechanism.
- Remain independently testable without Flask.

**Mandatory constraint:** AI services must never import or depend on Flask or backend application modules (`NFR-P3-002`).

**Phase 3 does not implement:**

- `/api/predict` or any Flask route (Phase 4)
- Image upload reception or validation (Phase 4)
- Image decoding from raw bytes (Phase 4)
- Dataset preparation or splitting (Phase 5)
- Model training or evaluation (Phase 6)
- Real model loading or inference (future phase)
- Software or hardware simulation (Phase 7)

---

## 2. Approved Decisions Preserved

All Phase 1 and Phase 2 approved decisions are preserved unchanged:

| ID | Decision | Status |
|----|----------|--------|
| D1 | Pillow 10.4.0 remains the baseline. Pillow 13.0.0 is proposed, subject to compatibility verification and approval. | Approved |
| D2 | `p_diseased` is the sum of the five disease-class probabilities. `confidence = max(p_healthy, p_diseased)`. Confidence below 0.80 returns `unknown`. Confidence at least 0.80 and `p_healthy` at least 0.50 returns `healthy`; otherwise `diseased`. Both boundaries must be tested. | Approved |
| D3 | Shared preprocessing produces float32 values in `[0,1]`. MobileNetV2 rescaling to `[-1,1]` is performed inside the Keras provider/model, not in shared preprocessing. | Approved |
| D4 | Phase 6 evaluation targets: six-class macro F1 ≥ 0.90, diseased-to-healthy error ≤ 2%, healthy-to-healthy accuracy ≥ 90%, unknown rate ≤ 10%. Evaluation targets, not guaranteed field-performance results. | Approved |
| D5 | Upload limit 5 MB. Eligible transient HTTP client failures may be retried up to twice. Request timeout 5 seconds. Permanent client errors 400, 413, 415 must not be retried. Actual upload validation belongs to Phase 4. | Approved |
| D6 | Default bind address `127.0.0.1`. LAN access opt-in. Authentication and network security review before ESP32-CAM integration. | Approved |
| D7 | `requests` for simulation/client use and `ruff` for linting. Both development dependencies, not production requirements. | Approved |

---

## 3. Package Structure and Module Responsibilities

Location: `ai_services/`

```
ai_services/
├── __init__.py              # Package marker, service entry, provider selection
├── config.py                # Phase 3 configuration (AGRISCAN_PROVIDER, etc.)
├── main.py                  # AI service entry point (select_provider, predict)
├── errors.py                # Internal exception types
├── preprocessing/
│   ├── __init__.py
│   ├── transforms.py        # RGB conversion, resize 224×224 bilinear no crop, normalize /255, batch dimension
│   └── validation.py        # Preprocessed output validation (shape, dtype, range)
├── providers/
│   ├── __init__.py
│   ├── base.py              # AIProvider abstract interface
│   ├── mock_provider.py     # Deterministic mock provider (provider_id == "mock")
│   └── keras_provider.py    # Phase 3 unavailable placeholder (provider_id == "keras")
├── models/
│   ├── __init__.py          # SixClassProbabilities type, validation helpers, p_healthy, p_diseased
│   └── classes.py           # Six-class mapping constants (canonical order)
├── utils/
│   ├── __init__.py
│   └── confidence.py        # D2 aggregation and decision rule
└── tests/
    ├── __init__.py
    ├── test_provider_contract.py
    ├── test_mock_provider.py
    ├── test_confidence_rule.py
    ├── test_preprocessing.py
    ├── test_provider_selection.py
    ├── test_keras_provider.py
    └── test_import_isolation.py
```

Each phase creates only the folders and files required by its approved responsibilities. Phase 3 creates `ai_services/` and its subfolders only.

### Module responsibilities

| Module | Responsibility |
|--------|---------------|
| `ai_services/__init__.py` | Package marker; re-exports configuration, errors, providers, models, confidence utilities; lazy `KerasProvider` access via `__getattr__` |
| `ai_services/config.py` | Loads and validates `AGRISCAN_PROVIDER`, `IMAGE_WIDTH`, `IMAGE_HEIGHT`, `CONFIDENCE_THRESHOLD`, `MOCK_P_HEALTHY` from environment |
| `ai_services/main.py` | `select_provider()` and `predict()` entry points; provider selection and output aggregation |
| `ai_services/errors.py` | `AIServiceError` base and three derived exception types |
| `ai_services/preprocessing/transforms.py` | `preprocess_image()` — RGB conversion, 224×224 bilinear resize, float32 normalization, batch dimension |
| `ai_services/preprocessing/validation.py` | Re-exports `validate_preprocessed_output()` |
| `ai_services/providers/base.py` | `AIProvider` abstract interface (`provider_id`, `predict`) |
| `ai_services/providers/mock_provider.py` | Deterministic mock provider (`provider_id == "mock"`) |
| `ai_services/providers/keras_provider.py` | Phase 3 Keras provider placeholder (`provider_id == "keras"`) |
| `ai_services/models/classes.py` | Canonical six-class constants (`DISEASE_CLASSES`, `HEALTHY_CLASS`, `ALL_CLASSES`) |
| `ai_services/models/__init__.py` | `SixClassProbabilities` type, `validate_probabilities()`, `p_healthy()`, `p_diseased()` |
| `ai_services/utils/confidence.py` | `aggregate_and_decide()` — D2 decision rule; `PredictionResult` type |

---

## 4. AI Service Independence from Flask/Backend

AI services must never import or depend on Flask or backend application modules:

- `ai_services/` imports no Flask or backend modules at any level.
- TensorFlow is imported lazily only when the Keras provider is accessed; it is not a Phase 3 dependency.
- `select_provider("mock")` and mock prediction work without TensorFlow.
- Import-isolation tests verify that importing `ai_services`, importing `ai_services.main`, selecting `MockProvider`, and running mock prediction all complete with zero TensorFlow/Keras modules loaded.

The dependency direction is strictly:

```
API Client
    |
    v
Backend Routes
    |
    v
Backend Services
    |
    v
AI Service Interface
    |
    v
AI Provider
    |
    v
Model Artifact
```

Backend services may call the AI service interface, but AI services must never depend on backend modules.

---

## 5. Image Preprocessing Contract

Phase 3 receives an already-decoded `PIL.Image.Image` object and performs the approved preprocessing transformations only. Phase 4 owns HTTP upload reception, file-size checks, format validation, decoding, and all decode-error handling.

**Transformations (in order):**

1. Convert to RGB.
2. Resize to 224×224 using bilinear interpolation, without cropping.
3. Convert to `float32`.
4. Normalize by dividing pixel values by `255.0` (values in `[0,1]`).
5. Add batch dimension → shape `(1, 224, 224, 3)`.

**Output:** `numpy.ndarray` with shape `(1, 224, 224, 3)`, dtype `float32`, values in `[0,1]`.

**Contract enforcement:** `validate_preprocessed_output()` verifies type (`numpy.ndarray`), shape `(1, 224, 224, 3)`, dtype `float32`, and value range `[0,1]`. Violations raise `PreprocessingError`.

**Deferred:** EXIF orientation correction and transparent-image white-background compositing are explicitly deferred and not implemented in Phase 3.

**MobileNetV2-specific rescaling** from `[0,1]` to `[-1,1]` belongs inside the Keras provider/model, not in shared Phase 3 preprocessing (D3).

Preprocessing occurs before provider selection. Both MockProvider and KerasProvider receive this identical preprocessed tensor.

---

## 6. Provider Interface and Provider Selection

### Provider interface (`AIProvider`)

Abstract base class with two members:

- `provider_id` (property) → `str`: Returns `"mock"` or `"keras"`.
- `predict(input_tensor: numpy.ndarray) -> SixClassProbabilities`: Returns six-class probability mapping.

**Provider input contract:** Type `numpy.ndarray`; shape `(1, 224, 224, 3)`; dtype `float32`; value range `[0,1]`.

**Provider output contract:** Providers return a six-class probability mapping, not the public prediction result:

```python
SixClassProbabilities = {
    "Bacterial_spot": float,
    "Early_blight": float,
    "Late_blight": float,
    "Leaf_Mold": float,
    "Septoria_leaf_spot": float,
    "healthy": float,
}
```

**Canonical class order (insertion order):**

1. `Bacterial_spot`
2. `Early_blight`
3. `Late_blight`
4. `Leaf_Mold`
5. `Septoria_leaf_spot`
6. `healthy`

Providers must remain replaceable through the approved interface without introducing Flask dependencies into `ai_services/` (`NFR-P3-001`).

### Provider selection (`AGRISCAN_PROVIDER`)

| Setting | Value |
|---------|-------|
| Configuration variable | `AGRISCAN_PROVIDER` |
| Default | `"mock"` |
| Accepted values | `"mock"`, `"keras"` |
| Ownership | Phase 3 |

`select_provider()` returns `MockProvider` for `"mock"` or when unset, `KerasProvider` for `"keras"`, and raises `ValueError` for any other value. Selecting `"mock"` works without model artifacts or TensorFlow (`NFR-P3-003`). Selecting `"keras"` in Phase 3 returns the unavailable placeholder provider.

---

## 7. Mock Provider Behavior

Location: `ai_services/providers/mock_provider.py`

| Property | Value |
|----------|-------|
| `provider_id` | `"mock"` |
| Default healthy probability (`MOCK_P_HEALTHY`) | `0.95` |
| TensorFlow required | No |
| Model artifact required | No |

**Behavior:**

- Implements the approved `AIProvider` interface.
- Returns deterministic six-class probabilities: `healthy` = `MOCK_P_HEALTHY`; the remaining probability (`1.0 - MOCK_P_HEALTHY`) is distributed equally across the five disease classes.
- Never requires TensorFlow or a trained model artifact.
- Supports development and testing without a trained model (`NFR-P3-003`).

Example default output:
- `healthy`: 0.95
- Each disease class: 0.01 (0.05 ÷ 5)

---

## 8. Keras Provider — Phase 3 Placeholder Behavior

Location: `ai_services/providers/keras_provider.py`

In Phase 3, the Keras provider is an **unavailable placeholder**. Real TensorFlow/Keras import, model artifact loading, SHA-256 checksum verification, real six-class inference, and artifact compatibility validation are deferred to a designated future phase.

| Property | Phase 3 Value |
|----------|---------------|
| `provider_id` | `"keras"` |
| TensorFlow imported at module load | No |
| Model artifact loaded | No |
| Real inference performed | No |
| TensorFlow required as Phase 3 dependency | No |
| `predict()` behavior | Always raises `ProviderUnavailableError` |

**Approved placeholder behavior:**

- Implements the same `AIProvider` interface as `MockProvider`.
- `provider_id == "keras"`.
- Does not import TensorFlow at module import time.
- Does not load, inspect, or execute `models/best_model.keras` (or any model artifact).
- Does not perform real model inference.
- Always raises `ProviderUnavailableError` when `predict()` is requested, with message: `"Provider 'keras' is unavailable: real model loading and inference are deferred to a future phase."`
- Does not require TensorFlow as a Phase 3 dependency.
- This behavior applies even if a model artifact happens to exist.

Import-isolation tests confirm that `select_provider("keras")` imports zero TensorFlow/Keras modules in Phase 3.

---

## 9. Six-Class Canonical Label Order and Output Validation

### Canonical class order

1. `Bacterial_spot`
2. `Early_blight`
3. `Late_blight`
4. `Leaf_Mold`
5. `Septoria_leaf_spot`
6. `healthy`

`DISEASE_CLASSES = ("Bacterial_spot", "Early_blight", "Late_blight", "Leaf_Mold", "Septoria_leaf_spot")`
`HEALTHY_CLASS = "healthy"`
`ALL_CLASSES = DISEASE_CLASSES + (HEALTHY_CLASS,)`

### Runtime provider-output validation

Owner: AI service (not the provider). Validation performed before any aggregation or confidence calculation:

| Check | Failure Action |
|-------|---------------|
| Exactly six keys present | `InvalidProviderOutputError` |
| No missing keys | `InvalidProviderOutputError` |
| No extra keys | `InvalidProviderOutputError` |
| No misspelled keys | `InvalidProviderOutputError` |
| Each value numeric (int/float, not bool) | `InvalidProviderOutputError` |
| Each value finite (not NaN, not ±inf) | `InvalidProviderOutputError` |
| Each value in `[0.0, 1.0]` inclusive | `InvalidProviderOutputError` |
| Sum ≈ 1.0 within tolerance | `InvalidProviderOutputError` |

**Approved probability-sum tolerance:**

```
abs(sum(probabilities.values()) - 1.0) <= 1e-6
```

`TypedDict` does not provide runtime validation; the AI service performs explicit runtime validation of provider output before aggregation. Invalid provider output raises `InvalidProviderOutputError` — never converted to `unknown`.

---

## 10. Approved D2 Binary Decision Logic

**Calculations (AI service owns):**

- `p_healthy = probabilities["healthy"]`
- `p_diseased = sum(probabilities[c] for c in DISEASE_CLASSES)`
- `confidence = max(p_healthy, p_diseased)`

**D2 decision rule (threshold inclusive at 0.80):**

| Condition | Label | `is_uncertain` |
|-----------|-------|----------------|
| `confidence < 0.80` | `unknown` | `true` |
| `confidence >= 0.80` and `p_healthy >= 0.50` | `healthy` | `false` |
| `confidence >= 0.80` and `p_healthy < 0.50` | `diseased` | `false` |

**Boundary cases (must be tested):**

| `p_healthy` | `p_diseased` | Confidence | Label | `is_uncertain` |
|-------------|--------------|------------|-------|----------------|
| 0.80 | 0.20 | 0.80 | `healthy` | false |
| 0.20 | 0.80 | 0.80 | `diseased` | false |
| 0.79 | 0.21 | 0.79 | `unknown` | true |
| 0.21 | 0.79 | 0.79 | `unknown` | true |
| 0.50 | 0.50 | 0.50 | `unknown` | true |
| 0.95 | 0.05 | 0.95 | `healthy` | false |
| 0.05 | 0.95 | 0.95 | `diseased` | false |

---

## 11. Public Prediction Result Contract

**Exactly four fields, no additions:**

| Field | Type | Description |
|-------|------|-------------|
| `label` | `str` | `"healthy"`, `"diseased"`, or `"unknown"` |
| `confidence` | `float` | `max(p_healthy, p_diseased)` |
| `provider` | `str` | `"mock"` or `"keras"` |
| `is_uncertain` | `bool` | `true` exactly when `label == "unknown"` |

The six-class probability mapping is **not** exposed in the public result. The model retains its six-class output probabilities internally; the API exposes only the aggregated three-label result.

---

## 12. AI Service Error Hierarchy and Handling

All exceptions inherit from a common `AIServiceError` base class. These exceptions are internal to `ai_services/` and must never be exposed directly through the public HTTP API. Phase 4 is responsible for catching them and translating them into generic approved HTTP error responses.

| Error | Base Class | When Raised | Exposure |
|-------|------------|-------------|----------|
| `AIServiceError` | `Exception` | Base class for all AI service errors | Internal |
| `InvalidProviderOutputError` | `AIServiceError` | Provider output fails validation (missing/extra keys, invalid values, non-finite, out of range, distribution outside tolerance) | Internal |
| `ProviderUnavailableError` | `AIServiceError` | Keras provider `predict()` called in Phase 3; or real model artifact unavailable in a future phase | Internal |
| `PreprocessingError` | `AIServiceError` | Preprocessed output validation fails (wrong shape/dtype/range) | Internal |

**Approved message templates:**

| Error | Approved Message Template |
|-------|---------------------------|
| `InvalidProviderOutputError` | `"Invalid provider output: {specific_reason}"` |
| `ProviderUnavailableError` | `"Provider '{provider_id}' is unavailable: {reason}"` |
| `PreprocessingError` | `"Preprocessing error: {specific_reason}"` |

**Permitted content:** invalid class key, validation reason, expected vs. actual shape/dtype, offending numeric probability value.

**Forbidden content:** image data or contents, absolute filesystem paths, model artifact paths, secrets or sensitive configuration, stack traces, unnecessary provider internals.

**Phase 4 translation:** Phase 4 catches internal AI service exceptions and translates them into generic approved HTTP error responses. Internal exception messages are never exposed through the public API.

---

## 13. Backend Integration Boundaries and Prediction API Compatibility

### Phase 3 → Phase 4

Phase 4 integrates actual image reception, upload validation, decoding, and calls Phase 3 preprocessing. Phase 4 wraps the four-field public result into the HTTP `POST /api/predict` response.

**Integration contract:**

- Phase 4 passes the decoded PIL Image to `preprocess_image()` and receives back the validated tensor `(1, 224, 224, 3)` float32 `[0,1]`.
- Phase 4 calls `ai_predict(tensor)` from `ai_services.main`.
- Phase 4 catches `InvalidProviderOutputError` → HTTP 500 `INTERNAL_ERROR` (generic message, internal details not exposed).
- Phase 4 catches `ProviderUnavailableError` → HTTP 503 `PROVIDER_UNAVAILABLE` ("AI provider is unavailable.").
- Phase 4 returns exactly the four public fields: `label`, `confidence`, `provider`, `is_uncertain`.
- No internal probability vectors or provider internals are exposed through the public API.
- No permanent storage of uploaded images.

### Phase 3 → Phase 6

Phase 6 trains the six-class MobileNetV2 model; preprocessing consistency must be maintained between training and inference. Training and inference both use float32 `[0,1]` normalization via `/255.0` (D3).

### Phase 3 → Future Phase (Keras)

A future phase replaces the Keras provider placeholder with real model loading, artifact verification, and inference behind the same `AIProvider` interface.

### Phase 2 compatibility

Phase 2 (`backend/`) implements only the Flask foundation: `GET /api/health`, foundational 404/405/500 errors, configuration, logging, startup. Phase 2 contains no `ai_services/` code and imports no AI service modules. `/api/predict` is not registered in Phase 2.

---

## 14. Acceptance Criteria, Testing, and Regression Requirements

### Phase 3 acceptance gate

Per `testing-and-acceptance.md`, Phase 3 acceptance requires:

- AI provider interface implemented and tested.
- Mock provider implemented with deterministic behavior and tested.
- Confidence rule implemented with boundary tests for confidence 0.80 and healthy probability 0.50.
- Invalid provider output handling implemented and tested.
- Provider-unavailability mechanism implemented and tested.
- Independent preprocessing foundation implemented and tested.
- All Phase 3 tests pass.
- Phase 2 tests remain passing (no regression).

### Verified test results

| Suite | Result |
|-------|--------|
| Phase 3 AI service tests | **67 passed**, 0 failed, 0 skipped |
| Phase 2 backend regression tests | **77 passed**, 0 failed, 0 skipped |

### Test responsibilities by phase

| Test Level | Coverage | Owning Phase |
|------------|----------|--------------|
| AI service unit | Provider contracts, mock behavior, confidence rules, invalid provider output | 3 |
| Preprocessing unit | Image decoding, validation, RGB conversion, resizing, normalization, output shape | 4 |
| Provider integration | AI service and mock provider contract | 3 |
| Contract regression | Health response, provider result contract, prediction response schema, approved earlier interfaces | From Phase 2 onward |

Test commands (run from repository root):

```
python -B -m pytest -p no:cacheprovider ai_services/tests -q
python -B -m pytest -p no:cacheprovider backend/tests -q
```

---

## 15. Owner-Approved Decisions, Deferred Features, and Limitations

### Owner-approved decisions

- Probability-sum tolerance `abs(sum(probabilities) - 1.0) <= 1e-6` — approved Phase 3 specification decision.
- Exception message templates — approved owner decisions (see §12).
- Exception base class `AIServiceError` — all three exceptions inherit from `AIServiceError`.
- Permitted/forbidden message content — approved owner decisions.
- Phase 4 exception translation — approved owner decision: Phase 4 catches internal AI service exceptions and translates them into generic approved HTTP error responses; internal messages are never exposed through the public API.

### Deferred functionality

| Item | Status | Reason |
|------|--------|--------|
| EXIF orientation correction | Deferred | Explicitly deferred; not implemented in Phase 3; not assumed approved for future phases |
| Transparent-image compositing onto white | Deferred | Explicitly deferred; not implemented in Phase 3; not assumed approved for future phases |
| Real Keras model loading | Deferred to future phase | TensorFlow not a Phase 3 dependency |
| Real model inference | Deferred to future phase | Behind Keras provider interface |
| 5 MB upload limit enforcement | Phase 4 | Backend upload validation |
| 25-megapixel pixel limit enforcement | Phase 4 | Image decoding safety |

### Limitations

- The Keras provider in Phase 3 is unavailable; `predict()` always raises `ProviderUnavailableError`. Real model inference requires a future authorized phase.
- EXIF orientation and transparency compositing are not performed; images are processed as received.
- Phase 3 does not enforce the 5 MB upload limit or 25-megapixel pixel limit (Phase 4 responsibilities).
- The backend binds to `127.0.0.1` by default; LAN access is opt-in and requires security review.

---

## 16. Related Documents

| Document | Path | Relationship |
|----------|------|--------------|
| Phase 3 AI Service Architecture (original) | `phase-3-ai-service-architecture.md` | Primary Phase 3 specification |
| System Architecture | `architecture.md` | Approved target architecture, module boundaries, dependency rules |
| API and Interface Contracts | `api-reference.md` | HTTP API, D2 decision rule, provider contract, preprocessing contract |
| Phase 4 Prediction API | `docs/prediction-api.md` | Phase 4 integration, cross-phase compatibility |
| Phase 2 Backend Foundation | `docs/backend-foundation-architecture.md` | Phase 2 Flask backend foundation |
| Running and Testing | `docs/running-and-testing.md` | Backend startup, test commands, AI-independence verification |
| Testing and Acceptance Plan | `testing-and-acceptance.md` | Test strategy, phase ownership, acceptance gates |
| Project Overview | `project-overview.md` | Project scope, six classes, decisions D1–D7 |
| AI Model Training (Phase 6) | `docs/ai-training.md` | Preprocessing parity, training/inference consistency |
| Phase 7 Digital Simulation | `docs/simulation.md` | Simulation integration with Phase 3 providers |

---

**End of document.**
