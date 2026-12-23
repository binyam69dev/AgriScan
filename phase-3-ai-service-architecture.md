# Phase 3 — AI Service Architecture

## Status

**Complete.** Phase 3 AI service foundation is implemented and verified. All 56 Phase 3 tests pass, and all 55 Phase 2 regression tests pass with no regression. This document reflects the completed implementation.

## 1. Purpose

Define the independent AI service architecture for AgriScan Phase 3, including package structure, provider interface, preprocessing contract, provider selection, mock provider, Phase 3 Keras provider placeholder, six-class probability contract, validation rules, confidence and decision rules, and integration boundaries.

This document is a specification only. It does not implement source code.

## 2. Approved Design Decisions Preserved

All Phase 1 and Phase 2 approved decisions are preserved unchanged:

- **D1:** Pillow 10.4.0 remains the baseline. Pillow 13.0.0 is proposed, subject to compatibility verification and approval.
- **D2:** `p_diseased` is the sum of the five disease-class probabilities. `confidence = max(p_healthy, p_diseased)`. Confidence below 0.80 returns `unknown`. Confidence at least 0.80 and `p_healthy` at least 0.50 returns `healthy`; otherwise `diseased`. Both boundaries must be tested.
- **D3:** Shared preprocessing produces float32 values in `[0,1]`. MobileNetV2 rescaling to `[-1,1]` is performed inside the Keras provider/model, not in shared preprocessing.
- **D4:** Phase 6 evaluation targets: six-class macro F1 ≥ 0.90, diseased-to-healthy error ≤ 2%, healthy-to-healthy accuracy ≥ 90%, unknown rate ≤ 10%. Evaluation targets, not guaranteed field-performance results.
- **D5:** Upload limit 5 MB. Eligible transient HTTP client failures may be retried up to twice. Request timeout 5 seconds. Permanent client errors 400, 413, 415 must not be retried. Actual upload validation belongs to Phase 4.
- **D6:** Default bind address `127.0.0.1`. LAN access opt-in. Authentication and network security review before ESP32-CAM integration.
- **D7:** `requests` for simulation/client use and `ruff` for linting. Both development dependencies, not production requirements.

## 3. AI Service Responsibility and Independence

**Location:** `ai_services/`

**Responsibilities:**

- Provide independent image preprocessing and prediction functionality.
- Define and maintain the AI provider interface and prediction result contract.
- Apply the approved confidence and uncertainty decision rule (D2).
- Support deterministic mock predictions.
- Support real model inference through the Keras provider (deferred to Phase 7).
- Report provider unavailability through the approved mechanism.
- Remain independently testable without Flask.

**Mandatory constraint:** AI services must never import or depend on Flask or backend application modules (`NFR-P3-002`).

## 4. Package Structure

```
ai_services/
├── __init__.py              # Package marker, service entry, provider selection
├── config.py                # Phase 3 configuration (AGRISCAN_PROVIDER, etc.)
├── main.py                  # AI service entry point
├── errors.py                # Internal exception types
├── preprocessing/
│   ├── __init__.py
│   ├── transforms.py        # RGB conversion, resize 224×224 bilinear no crop, normalize /255, batch dimension
│   └── validation.py        # Preprocessed output validation (shape, dtype, range)
├── providers/
│   ├── __init__.py
│   ├── base.py              # AIProvider abstract interface
│   ├── mock_provider.py     # Deterministic mock provider (provider_id == "mock")
│   └── keras_provider.py    # Unavailable placeholder (provider_id == "keras")
├── models/
│   ├── __init__.py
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
    └── test_provider_selection.py
```

Each phase creates only the folders and files required by its approved responsibilities. Phase 3 creates `ai_services/` and its subfolders only.

## 5. Preprocessing Contract

**Input:** An already-decoded `PIL.Image.Image` object.

**Ownership boundary:**

- Phase 4 owns HTTP upload reception, file-size checks (5 MB), format validation from content (JPEG/PNG only), 25-megapixel limit enforcement, decoding, and all decode-error handling.
- Phase 3 receives the already-decoded PIL image and performs preprocessing transformations only.

**Phase 3 preprocessing transformations (in order):**

1. Convert to RGB.
2. Resize to 224×224 using bilinear interpolation, without cropping.
3. Convert to `float32`.
4. Normalize by dividing pixel values by `255.0` (values in `[0,1]`).
5. Add batch dimension → shape `(1, 224, 224, 3)`.

**Output:** `numpy.ndarray` with shape `(1, 224, 224, 3)`, dtype `float32`, values in `[0,1]`.

**Preprocessing occurs before provider selection.** Both MockProvider and KerasProvider receive this identical preprocessed tensor.

**Deferred:** EXIF orientation correction and transparent-image white-background compositing are explicitly deferred. They are not implemented in Phase 3 and are not assumed approved for future phases without a separate explicit decision.

**MobileNetV2-specific rescaling** from `[0,1]` to `[-1,1]` belongs inside the Keras provider/model (Phase 7), not in shared Phase 3 preprocessing (D3).

## 6. Provider Interface Contract

**Interface:** `AIProvider` (abstract base class).

**Methods:**

- `provider_id` (property) → `str`: Returns `"mock"` or `"keras"`.
- `predict(input_tensor: numpy.ndarray) -> SixClassProbabilities`: Returns six-class probability mapping.

**Provider input contract:**

- Type: `numpy.ndarray`
- Shape: `(1, 224, 224, 3)`
- Dtype: `float32`
- Value range: `[0,1]`

**Provider output contract:**

Providers return a six-class probability mapping, **not** the public prediction result.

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

Canonical class order (insertion order):

1. `Bacterial_spot`
2. `Early_blight`
3. `Late_blight`
4. `Leaf_Mold`
5. `Septoria_leaf_spot`
6. `healthy`

**Replaceability:** Providers must remain replaceable through the approved interface without introducing Flask dependencies into `ai_services/` (`NFR-P3-001`).

## 7. Provider Selection

**Configuration variable:** `AGRISCAN_PROVIDER`

- Default: `"mock"`
- Accepted values: `"mock"`, `"keras"`
- Phase 3 ownership

The AI service selects the provider based on `AGRISCAN_PROVIDER`. Selecting `"mock"` works without model artifacts or TensorFlow (`NFR-P3-003`). Selecting `"keras"` in Phase 3 returns the unavailable placeholder provider.

## 8. Mock Provider Behavior

**Location:** `ai_services/providers/mock_provider.py`

**Behavior:**

- `provider_id == "mock"`
- Supports development and testing without a trained model artifact (`NFR-P3-003`).
- Implements the approved provider interface.
- Returns deterministic predictions following the approved confidence and uncertainty behavior.
- Uses `MOCK_P_HEALTHY = 0.95` as the default healthy probability.
- Never requires TensorFlow.

## 9. Keras Provider Placeholder (Phase 3)

**Location:** `ai_services/providers/keras_provider.py`

**Phase 3 behavior:**

- `provider_id == "keras"`
- Implements the same `AIProvider` interface as MockProvider.
- Never loads, inspects, or executes a model artifact during Phase 3.
- Always raises `ProviderUnavailableError` when `predict()` is requested.
- Does not import TensorFlow at module import time.
- Does not require TensorFlow as a Phase 3 dependency.
- This behavior applies even if a model artifact happens to exist.

**Deferred to Phase 7:** Real TensorFlow/Keras import, `.keras` model artifact loading, SHA-256 checksum verification, real six-class inference, artifact compatibility validation.

## 10. Runtime Provider-Output Validation

**Owner:** AI service (not the provider).

**Validation performed before any aggregation or confidence calculation:**

| Check | Failure Action |
|-------|---------------|
| Exactly six keys present | `InvalidProviderOutputError` |
| No missing keys | `InvalidProviderOutputError` |
| No extra keys | `InvalidProviderOutputError` |
| No misspelled keys | `InvalidProviderOutputError` |
| Each value is numeric (int/float, not bool) | `InvalidProviderOutputError` |
| Each value is finite (not NaN, not ±inf) | `InvalidProviderOutputError` |
| Each value in `[0.0, 1.0]` inclusive | `InvalidProviderOutputError` |
| Sum ≈ 1.0 within tolerance | `InvalidProviderOutputError` |

**Approved probability-sum tolerance:**

```
abs(sum(probabilities.values()) - 1.0) <= 1e-6
```

This tolerance is an approved Phase 3 specification decision.

**TypedDict note:** `TypedDict` does not provide runtime validation. The AI service must perform explicit runtime validation of provider output before aggregation.

Invalid provider output raises `InvalidProviderOutputError` — never converted to `unknown`.

## 11. Confidence Aggregation and D2 Decision Rule

**Calculations (AI service owns):**

- `p_healthy = probabilities["healthy"]`
- `p_diseased = sum(probabilities[c] for c in DISEASE_CLASSES)` where `DISEASE_CLASSES = ("Bacterial_spot", "Early_blight", "Late_blight", "Leaf_Mold", "Septoria_leaf_spot")`
- `confidence = max(p_healthy, p_diseased)`

**D2 decision rule (threshold inclusive at 0.80):**

| Condition | Label | is_uncertain |
|-----------|-------|-------------|
| `confidence < 0.80` | `unknown` | `true` |
| `confidence >= 0.80` and `p_healthy >= 0.50` | `healthy` | `false` |
| `confidence >= 0.80` and `p_healthy < 0.50` | `diseased` | `false` |

## 12. Public Prediction Result Contract

**Exactly four fields, no additions:**

| Field | Type | Description |
|-------|------|-------------|
| `label` | `str` | `"healthy"`, `"diseased"`, or `"unknown"` |
| `confidence` | `float` | `max(p_healthy, p_diseased)` |
| `provider` | `str` | `"mock"` or `"keras"` |
| `is_uncertain` | `bool` | `true` exactly when `label == "unknown"` |

The six-class probability mapping is **not** exposed in the public result. The model retains its six-class output probabilities internally; the API exposes only the aggregated three-label result.

## 13. Internal Error Contracts

**Exception hierarchy (internal to AI service — never exposed to external HTTP clients):**

All three exceptions inherit from a common `AIServiceError` base class:

| Error | Base Class | When Raised | Exposure |
|-------|------------|-------------|----------|
| `AIServiceError` | `Exception` | Base class for all AI service errors | Internal |
| `InvalidProviderOutputError` | `AIServiceError` | Provider output fails validation (missing/extra keys, invalid values, non-finite, out of range, distribution outside tolerance) | Internal |
| `ProviderUnavailableError` | `AIServiceError` | Keras provider `predict()` called in Phase 3; or real model artifact unavailable in Phase 7 | Internal |
| `PreprocessingError` | `AIServiceError` | Preprocessed output validation fails (wrong shape/dtype/range) | Internal |

**Approved exception message templates:**

| Error | Approved Message Template |
|-------|---------------------------|
| `InvalidProviderOutputError` | `"Invalid provider output: {specific_reason}"` |
| `ProviderUnavailableError` | `"Provider '{provider_id}' is unavailable: {reason}"` |
| `PreprocessingError` | `"Preprocessing error: {specific_reason}"` |

**Permitted content in messages:**

Internal diagnostic messages may include:
- The relevant invalid class key (e.g., `'healthy'`, `'Bacterial_spot'`)
- The validation reason (e.g., "missing", "extra", "misspelled")
- Expected versus actual shape or dtype
- The offending numeric probability value when useful

**Forbidden content in messages:**

Messages must never expose:
- Image data or image contents
- Absolute filesystem paths
- Model artifact paths
- Secrets or sensitive configuration
- Stack traces
- Unnecessary provider internals beyond the key/value involved

**Phase 4 translation:**

Phase 4 shall catch internal AI service exceptions and translate them into generic approved HTTP error responses. Internal exception messages must never be exposed directly through the public API. Approved HTTP error codes and response envelopes are not modified.

## 14. Integration Boundaries

| Boundary | Responsibility |
|----------|---------------|
| Phase 3 → Phase 4 | Phase 4 integrates actual image reception, upload validation, decoding, and calls Phase 3 preprocessing. Phase 4 wraps the four-field public result into the HTTP `POST /api/predict` response. |
| Phase 3 → Phase 6 | Phase 6 trains the six-class MobileNetV2 model; preprocessing consistency must be maintained between training and inference. |
| Phase 3 → Phase 7 | Phase 7 replaces the Keras provider placeholder with real model loading, artifact verification, and inference behind the same `AIProvider` interface. |

Phase 3 does **not** implement:
- `/api/predict` or any Flask route (Phase 4)
- Image upload reception or validation (Phase 4)
- Image decoding from raw bytes (Phase 4)
- Dataset preparation or splitting (Phase 5)
- Model training or evaluation (Phase 6)
- Real model loading or inference (Phase 7)
- Software or hardware simulation (Phase 7)

## 15. Explicitly Deferred Functionality

| Item | Status | Reason |
|------|--------|--------|
| EXIF orientation correction | Deferred | Explicitly deferred; not implemented in Phase 3; not assumed approved for future phases |
| Transparent-image compositing onto white | Deferred | Explicitly deferred; not implemented in Phase 3; not assumed approved for future phases |
| Real Keras model loading | Deferred to Phase 7 | TensorFlow not a Phase 3 dependency |
| Real model inference | Deferred to Phase 7 | Behind Keras provider interface |
| 5 MB upload limit enforcement | Phase 4 | Backend upload validation |
| 25-megapixel pixel limit enforcement | Phase 4 | Image decoding safety |

## 16. Decisions Requiring Owner Approval

| Decision | Status |
|----------|--------|
| Creation of this document and sibling Phase 3 docs | Created and ready for owner authorization |

**Approved and preserved:**

- Probability-sum tolerance `abs(sum(probabilities) - 1.0) <= 1e-6` — approved Phase 3 specification decision.
- Exception message templates — approved owner decisions:
  - `InvalidProviderOutputError`: `"Invalid provider output: {specific_reason}"`
  - `ProviderUnavailableError`: `"Provider '{provider_id}' is unavailable: {reason}"`
  - `PreprocessingError`: `"Preprocessing error: {specific_reason}"`
- Exception base class `AIServiceError` — approved owner decision: all three exceptions inherit from `AIServiceError`.
- Permitted/forbidden message content — approved owner decision: messages may include invalid class keys, validation reasons, expected vs. actual shape/dtype, and offending probability values; must never expose image data, paths, model paths, secrets, stack traces, or sensitive provider internals.
- Phase 4 exception translation — approved owner decision: Phase 4 catches internal AI service exceptions and translates them into generic approved HTTP error responses; internal messages are never exposed through the public API.

## 17. Acceptance Criteria (Phase 3 Gate)

Per `testing-and-acceptance.md`, Phase 3 acceptance requires:

- AI provider interface implemented and tested.
- Mock provider implemented with deterministic behavior and tested.
- Confidence rule implemented with boundary tests for confidence 0.80 and healthy probability 0.50.
- Invalid provider output handling implemented and tested.
- Provider-unavailability mechanism implemented and tested.
- Independent preprocessing foundation implemented and tested.
- All Phase 3 tests pass.
- Phase 2 tests remain passing (no regression).

**Final Verification Results:**

- Phase 3 tests: **56 passed** (0 failed, 0 skipped)
- Phase 2 regression tests: **55 passed** (0 failed, 0 skipped)
- All acceptance criteria met.
