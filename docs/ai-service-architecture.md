# AgriScan — AI Service and Backend Foundation Architecture

## 1. Purpose

This document defines the architecture of the AgriScan backend and independent AI service layers. It covers the Flask backend foundation, the AI service provider system, image preprocessing, the confidence and uncertainty decision rule, error handling, and the dependency boundaries between these components.

AI services and backend modules are architecturally separate and must remain so across all phases.

## 2. Backend Foundation

Location: `backend/`

### 2.1 Application Factory

`backend/app/__init__.py` defines the `create_app()` application factory:

```python
create_app(
    config: Mapping[str, Any] | object | None = None,
    environ: Mapping[str, str] | None = None,
) -> Flask
```

The factory performs these steps in order:

1. Creates the Flask application using the internal `_AgriScanFlask` subclass with `static_folder=None`.
2. Sets `app.config["DEBUG"] = False`.
3. Loads and validates `HOST` and `PORT` from `environ` (or `os.environ` when no mapping is supplied) and applies them to application configuration.
4. Optionally applies an explicit programmatic configuration mapping or object when `config` is passed.
5. Calls `validate_config()` on the resulting configuration.
6. Configures the application logger.
7. Registers the `health` blueprint (`GET /api/health`).
8. Registers centralized 404, 405, and 500 JSON error handlers.
9. Logs the generic startup message `AgriScan backend application initialized`.
10. Returns the configured Flask application.

Importing `backend.app` does not start a server. `app.run()` is only invoked inside `backend/main.py` under the `if __name__ == "__main__"` guard.

### 2.2 Backend Startup Entry Point

`backend/main.py` is the startup entry point. It calls `create_app()`, catches `ConfigurationError` at the startup boundary (printing a concise safe message to stderr and exiting with status `1` without a traceback), and runs the application with `debug=False` when executed directly.

```powershell
.\.venv\Scripts\python.exe -m backend.main
```

### 2.3 Configuration

`backend/app/config.py` provides:

- `load_config(environ=None)`: Reads `HOST` and `PORT` from `os.environ` (or a supplied mapping), applies defaults when absent, validates both, and returns `{"HOST": host, "PORT": port}`.
- `validate_config(config)`: Validates `HOST` and `PORT` values already present in application configuration.
- `ConfigurationError`: A `ValueError` subclass raised for invalid configuration.

| Setting | Default | Accepted values |
|---------|---------|-----------------|
| `HOST` | `127.0.0.1` | Non-empty string; `localhost` (any case); or a valid IPv4/IPv6 address |
| `PORT` | `5000` | Integer or numeric string in range 1–65535 |

Configuration is validated in `create_app()` before application startup proceeds. Invalid values raise `ConfigurationError`, which is caught at the startup boundary in `backend/main.py` — a concise safe message is printed to stderr, the process exits with status `1`, no traceback is emitted, and no server starts.

Phase 2 does not validate AI, provider, preprocessing, confidence, upload, or model settings because those settings belong to later phases.

### 2.4 Health Endpoint

`backend/app/routes/health.py` implements `GET /api/health`.

| Item | Value |
|------|-------|
| Route | `GET /api/health` |
| HTTP status | `200` |
| Content type | `application/json` |
| Exact body | `b'{"status":"ok"}'` |

The endpoint does not import or call AI services, providers, preprocessing, confidence logic, datasets, training code, model artifacts, or TensorFlow/Keras. Unsupported methods such as `POST /api/health` return the approved 405 JSON response.

The health endpoint remains independent of AI provider availability, model artifact availability, TensorFlow/Keras installation, image preprocessing, confidence thresholds, and dataset or training status. Phase 2 health checks must pass even when AI services or model artifacts are unavailable.

### 2.5 Error Handlers and Safe JSON Responses

Phase 2 uses this JSON error envelope:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description."
  }
}
```

The implemented Phase 2 handlers:

| HTTP status | Code | Message | Condition |
|-------------|------|---------|-----------|
| `404` | `NOT_FOUND` | The requested resource was not found. | Unknown route |
| `405` | `METHOD_NOT_ALLOWED` | The requested method is not allowed for this resource. | Route exists but method is unsupported |
| `500` | `INTERNAL_ERROR` | An unexpected internal error occurred. | Unexpected application/internal error |

Other error codes documented in `api-reference.md` belong to later phases and are not implemented in Phase 2. The 500 response is generic and does not include exception messages, class names, tracebacks, or request secrets.

Sensitive-information protection: `_AgriScanFlask.log_exception()` is a no-op so default Flask exception logging does not dump sensitive exception details. Tests verify that unrelated environment secrets, exception messages, request query values, and traceback text do not appear in captured logs or 500 response bodies.

### 2.6 Backend Logging

- Application logging uses the Flask application logger (`app.logger`) configured at `INFO` level with the format `%(asctime)s %(levelname)s %(name)s: %(message)s`.
- Application initialization logs only the fixed message `AgriScan backend application initialized`.
- Internal 500 handling logs only the fixed message `Unhandled application error`.
- Invalid startup configuration is reported only through a concise stderr `ConfigurationError` message; no traceback or unrelated environment values are printed.
- Tests verify that unrelated environment secrets, exception messages, request query values, and traceback text do not appear in captured logs or 500 response bodies.
- Debug mode remains disabled by default; the supported startup path calls `app.run(..., debug=False)`.

### 2.7 Backend Directory Structure (Implemented Subset)

```
backend/
├── app/
│   ├── routes/
│   │   ├── __init__.py       # Routes package marker
│   │   ├── health.py         # GET /api/health
│   │   └── predict.py        # Phase 4: POST /api/predict route handler
│   ├── services/
│   │   ├── __init__.py       # Phase 2: package marker only
│   │   └── prediction.py     # Phase 4: prediction coordination service
│   ├── __init__.py           # Flask application package and application factory
│   └── config.py             # Phase 2 configuration loading and validation
├── tests/
│   ├── conftest.py
│   ├── test_app_factory.py
│   ├── test_config.py
│   ├── test_errors.py
│   ├── test_health.py
│   ├── test_logging.py
│   └── test_main.py
├── main.py                   # Backend startup entry point
├── requirements.txt          # Runtime dependencies (Flask, Werkzeug, Pillow)
└── requirements-dev.txt      # Runtime plus development/testing dependencies
```

Note: `backend/app/routes/predict.py` and `backend/app/services/prediction.py` were added in Phase 4 and are not part of the original Phase 2 implementation. `/api/predict` is not registered by Phase 2's `create_app()`.

## 3. AI Service Architecture

Location: `ai_services/`

### 3.1 Purpose and Scope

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

### 3.2 Package Structure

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
│   └── keras_provider.py    # Keras provider (provider_id == "keras")
│   ├── models/
│   │   ├── __init__.py      # SixClassProbabilities type, validation helpers, p_healthy, p_diseased
│   │   └── classes.py       # Six-class mapping constants (canonical order)
│   ├── utils/
│   │   ├── __init__.py
│   │   └── confidence.py    # D2 aggregation and decision rule
│   └── tests/
│       ├── __init__.py
│       ├── test_provider_contract.py
│       ├── test_mock_provider.py
│       ├── test_confidence_rule.py
│       ├── test_preprocessing.py
│       ├── test_provider_selection.py
│       └── test_keras_provider.py
```

### 3.3 Module Responsibilities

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
| `ai_services/providers/keras_provider.py` | Keras provider (`provider_id == "keras"`); real model inference through TensorFlow/Keras |
| `ai_services/models/classes.py` | Canonical six-class constants (`DISEASE_CLASSES`, `HEALTHY_CLASS`, `ALL_CLASSES`) |
| `ai_services/models/__init__.py` | `SixClassProbabilities` type, `validate_probabilities()`, `p_healthy()`, `p_diseased()` |
| `ai_services/utils/confidence.py` | `aggregate_and_decide()` — D2 decision rule; `PredictionResult` type |

### 3.4 AI Service Independence from Flask/Backend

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

## 4. Image Preprocessing Contract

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

## 5. Provider Interface and Provider Selection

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

`select_provider()` returns `MockProvider` for `"mock"` or when unset, `KerasProvider` for `"keras"`, and raises `ValueError` for any other value. Selecting `"mock"` works without model artifacts or TensorFlow (`NFR-P3-003`). Selecting `"keras"` loads `models/best_model.keras` via TensorFlow/Keras; if the model artifact is missing or invalid, `ProviderUnavailableError` is raised.

## 6. Mock Provider Behavior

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

## 7. Keras Provider Behavior

Location: `ai_services/providers/keras_provider.py`

The Keras provider loads the trained MobileNetV2 checkpoint `models/best_model.keras` and performs real six-class inference when the artifact is available.

**Provider properties:**

| Property | Value |
|----------|-------|
| `provider_id` | `"keras"` |
| TensorFlow imported at module load | No (lazy import inside method calls) |
| Model artifact required | Yes — `models/best_model.keras` |
| `predict()` behavior | Raises `ProviderUnavailableError` if the model artifact is missing, invalid, or checksum mismatch |

The model artifact is verified by SHA-256 before loading:

| Attribute | Value |
|-----------|-------|
| Path | `models/best_model.keras` |
| Size | 9,662,605 bytes |
| SHA-256 | `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a` |
| Architecture | MobileNetV2 alpha=1.0, backbone frozen |
| Input shape | 224×224×3 RGB |
| Output classes | `Bacterial_spot`, `Early_blight`, `Late_blight`, `Leaf_Mold`, `Septoria_leaf_spot`, `healthy` |

The model artifact is **not** committed to Git. It must be obtained through an approved private distribution channel and placed at `models/best_model.keras`. Verify the SHA-256 checksum before use.

TensorFlow is imported lazily (inside method calls) so that importing `ai_services` does not require TensorFlow to be installed. TensorFlow is required only for Keras inference; the mock provider works without it.

## 8. Six-Class Canonical Label Order and Output Validation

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

## 9. Approved D2 Binary Decision Logic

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

**Boundary cases:**

| `p_healthy` | `p_diseased` | Confidence | Label | `is_uncertain` |
|-------------|--------------|------------|-------|----------------|
| 0.80 | 0.20 | 0.80 | `healthy` | false |
| 0.20 | 0.80 | 0.80 | `diseased` | false |
| 0.79 | 0.21 | 0.79 | `unknown` | true |
| 0.21 | 0.79 | 0.79 | `unknown` | true |
| 0.50 | 0.50 | 0.50 | `unknown` | true |
| 0.95 | 0.05 | 0.95 | `healthy` | false |
| 0.05 | 0.95 | 0.95 | `diseased` | false |

## 10. Public Prediction Result Contract

**Exactly four fields, no additions:**

| Field | Type | Description |
|-------|------|-------------|
| `label` | `str` | `"healthy"`, `"diseased"`, or `"unknown"` |
| `confidence` | `float` | `max(p_healthy, p_diseased)` |
| `provider` | `str` | `"mock"` or `"keras"` |
| `is_uncertain` | `bool` | `true` exactly when `label == "unknown"` |

The six-class probability mapping is **not** exposed in the public result. The model retains its six-class output probabilities internally; the API exposes only the aggregated three-label result.

## 11. AI Service Error Hierarchy and Handling

All exceptions inherit from a common `AIServiceError` base class. These exceptions are internal to `ai_services/` and must never be exposed directly through the public HTTP API. Phase 4 is responsible for catching them and translating them into generic approved HTTP error responses.

| Error | Base Class | When Raised | Exposure |
|-------|------------|-------------|----------|
| `AIServiceError` | `Exception` | Base class for all AI service errors | Internal |
| `InvalidProviderOutputError` | `AIServiceError` | Provider output fails validation | Internal |
| `ProviderUnavailableError` | `AIServiceError` | Keras provider `predict()` called when model unavailable | Internal |
| `PreprocessingError` | `AIServiceError` | Preprocessed output validation fails | Internal |

**Approved message templates:**

| Error | Approved Message Template |
|-------|---------------------------|
| `InvalidProviderOutputError` | `"Invalid provider output: {specific_reason}"` |
| `ProviderUnavailableError` | `"Provider '{provider_id}' is unavailable: {reason}"` |
| `PreprocessingError` | `"Preprocessing error: {specific_reason}"` |

**Permitted content:** invalid class key, validation reason, expected vs. actual shape/dtype, offending numeric probability value.

**Forbidden content:** image data or contents, absolute filesystem paths, model artifact paths, secrets or sensitive configuration, stack traces, unnecessary provider internals.

**Phase 4 translation:** Phase 4 catches internal AI service exceptions and translates them into generic approved HTTP error responses. Internal exception messages are never exposed through the public API.

## 12. Backend Integration Boundaries and Prediction API Compatibility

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

### Phase 2 compatibility

Phase 2 (`backend/`) implements only the Flask foundation: `GET /api/health`, foundational 404/405/500 errors, configuration, logging, startup. Phase 2 contains no `ai_services/` code and imports no AI service modules. `/api/predict` is not registered in Phase 2.

## 13. Approved Decisions Preserved (D1–D7)

| ID | Decision | Approved Direction / Status |
|----|----------|-----------------------------|
| D1 | Pillow runtime version | Pillow 10.4.0 remains the baseline. Pillow 13.0.0 is proposed, subject to compatibility verification and approval. |
| D2 | Confidence and uncertainty rule | `p_diseased` is the sum of the five disease-class probabilities. `confidence = max(p_healthy, p_diseased)`. Confidence below 0.80 returns `unknown`. Confidence at least 0.80 and `p_healthy` at least 0.50 returns `healthy`; otherwise `diseased`. Both boundaries must be tested. |
| D3 | Model input range | Shared preprocessing produces float32 values in `[0,1]`. MobileNetV2 rescaling to `[-1,1]` is performed inside the Keras provider/model. |
| D4 | Model acceptance criteria | Phase 6 evaluation targets are six-class macro F1 ≥ 0.90, diseased-to-healthy error ≤ 2%, healthy-to-healthy accuracy ≥ 90%, unknown rate ≤ 10%. Evaluation targets, not guaranteed field-performance results. |
| D5 | Upload limit, retries, and timeout | Upload limit is 5 MB. Eligible transient HTTP client failures may be retried up to twice. Request timeout 5 seconds. Permanent client errors 400, 413, 415 must not be retried. Actual upload validation belongs to Phase 4. |
| D6 | LAN access and security | Default bind address `127.0.0.1`. LAN access opt-in. Authentication and network security review before ESP32-CAM integration. |
| D7 | Development dependencies | `requests` for simulation/client use and `ruff` for linting. Both are development dependencies, not production requirements. |

## 14. Deferred Functionality

| Item | Status | Reason |
|------|--------|--------|
| EXIF orientation correction | Deferred | Explicitly deferred; not implemented; not assumed approved for future phases |
| Transparent-image compositing onto white | Deferred | Explicitly deferred; not implemented; not assumed approved for future phases |
| Real Keras model loading | Future phase | TensorFlow not a Phase 3 dependency |
| Real model inference | Future phase | Behind Keras provider interface |
| 5 MB upload limit enforcement | Phase 4 | Backend upload validation |
| 25-megapixel pixel limit enforcement | Phase 4 | Image decoding safety |

**Limitations:**

- The Keras provider requires `models/best_model.keras` to be present; without it, `ProviderUnavailableError` is raised.
- EXIF orientation and transparency compositing are not performed; images are processed as received.
- Phase 3 does not enforce the 5 MB upload limit or 25-megapixel pixel limit (Phase 4 responsibilities).
- The backend binds to `127.0.0.1` by default; LAN access is opt-in and requires security review.

## 15. Related Documents

| Document | Path | Relationship |
|----------|------|--------------|
| System Architecture | `architecture.md` | Approved target architecture, module boundaries, dependency rules |
| API and Interface Contracts | `api-reference.md` | HTTP API, D2 decision rule, provider contract, preprocessing contract |
| Backend Installation and Setup | `docs/installation-and-setup.md` | Windows PowerShell installation, test, startup instructions |
| Backend Configuration | `docs/configuration.md` | `HOST` and `PORT` configuration, validation, and startup failure behavior |
| Dataset Preparation | `docs/dataset.md` | Phase 5 dataset preparation and evaluation |
| Phase 7 Digital Simulation | `docs/simulation.md` | Simulation integration with Phase 3 providers |
