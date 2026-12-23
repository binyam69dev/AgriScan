# API and Interface Contracts

## 1. Status and Scope

This document defines the planned AgriScan HTTP API and AI prediction response contract.

The contracts are design specifications and must not be described as implemented or verified until their owning phases complete the required tests.

Implementation status (2026-12-23): Phase 2 implements and verifies `GET /api/health`, the foundational 404/405/500 JSON error responses, centralized `HOST`/`PORT` configuration, safe logging, and the backend startup foundation. All other endpoints, provider contracts, preprocessing, upload validation, and prediction behavior remain planned for later phases.

- `GET /api/health` belongs to Phase 2 and is implemented and verified.
- AI provider contracts and confidence rules belong to Phase 3.
- `POST /api/predict`, real image upload reception, validation, decoding, preprocessing, and prediction coordination belong to Phase 4.
- Real-model provider integration belongs to Phase 7.

## 2. GET /api/health

### Request

```http
GET /api/health
```

### Success Response

HTTP `200`

```json
{
  "status": "ok"
}
```

The exact response body bytes are `{"status":"ok"}` with no trailing newline or extra whitespace, and the content type is `application/json`. The response must match the approved contract exactly.

### Independence Requirement

The health endpoint must remain independent of:

- AI provider availability
- Model artifact availability
- TensorFlow/Keras installation
- Image preprocessing
- Prediction logic
- Confidence thresholds
- Dataset or training status

Phase 2 health checks must pass even when AI services or model artifacts are unavailable.

## 3. POST /api/predict

### Request

```http
POST /api/predict
Content-Type: multipart/form-data
```

Required multipart file field:

`image`

Accepted image formats:

- JPEG
- PNG

Actual image content must be checked. Filename extensions and client-supplied MIME types alone are insufficient to establish image validity.

This endpoint is planned for Phase 4.

### Success Response

HTTP `200`

```json
{
  "label": "healthy",
  "confidence": 0.95,
  "provider": "mock",
  "is_uncertain": false
}
```

### Response Fields

| Field            | Type    | Contract                                                                                      |
| ---------------- | ------- | --------------------------------------------------------------------------------------------- |
| `label`        | string  | One of `healthy`, `diseased`, or `unknown`                                              |
| `confidence`   | number  | `max(p_healthy, p_diseased)`, in the range 0.5–1.0 for valid six-class model probabilities |
| `provider`     | string  | Identifies the provider, initially `mock` or `keras`                                      |
| `is_uncertain` | boolean | `true` exactly when `label` is `unknown`                                                |

The confidence value is a model score. It is not a calibrated probability of correctness.

The response contract must remain consistent between mock and real providers.

## 4. Approved Decision Rule

The initial model is a six-class classifier. Its output probabilities are aggregated into the API's binary healthy/diseased decision.

Let:

- `p_healthy` be the probability of the healthy class.
- `p_diseased` be the sum of the probabilities of the five disease classes.

For valid six-class probabilities that sum to 1:

```text
p_diseased = p_bacterial_spot
           + p_early_blight
           + p_late_blight
           + p_leaf_mold
           + p_septoria_leaf_spot

confidence = max(p_healthy, p_diseased)

if confidence < 0.80:
    label = "unknown"
    is_uncertain = true

elif p_healthy >= 0.50:
    label = "healthy"
    is_uncertain = false

else:
    label = "diseased"
    is_uncertain = false
```

### Boundary Conditions

- Confidence `0.80` is accepted.
- `p_healthy >= 0.50` is the healthy decision boundary.
- At `p_healthy = 0.50`, confidence is `0.50`, so the result is `unknown`.
- For confidence at least `0.80`, a valid six-class probability distribution results in either a healthy or diseased prediction.
- The confidence threshold is `0.80`.
- The healthy probability boundary is `0.50`.
- Both approved boundaries must be tested.

### Invalid Provider Output

Invalid provider output includes:

- Non-finite probabilities such as NaN or infinity.
- Negative probabilities.
- Probabilities greater than 1.
- Invalid six-class probability distributions that do not satisfy the approved probability-sum requirement.

Invalid output must be treated as a provider/internal prediction error, not converted to `unknown`.

## 5. Error Response Contract

Errors use the following JSON structure:

```json
{
  "error": {
    "code": "MISSING_IMAGE",
    "message": "Field 'image' is required."
  }
}
```

### Error Codes

| HTTP | Code                     | Condition                                                                    |
| ---- | ------------------------ | ---------------------------------------------------------------------------- |
| 400  | `MISSING_IMAGE`        | Required `image` field is absent                                           |
| 400  | `EMPTY_FILE`           | Uploaded file has zero bytes                                                 |
| 400  | `INVALID_IMAGE`        | Image is corrupt, undecodable, or invalid under approved image safety checks |
| 404  | `NOT_FOUND`            | Unknown route                                                                |
| 405  | `METHOD_NOT_ALLOWED`   | Route exists but request method is unsupported                               |
| 413  | `FILE_TOO_LARGE`       | Request or uploaded image exceeds the approved byte limit                    |
| 415  | `UNSUPPORTED_FORMAT`   | Actual image content is not JPEG or PNG                                      |
| 500  | `INTERNAL_ERROR`       | Unexpected backend or internal failure                                       |
| 503  | `PROVIDER_UNAVAILABLE` | Required provider or model artifact is unavailable                           |

### Phase 2 implemented error messages

The Phase 2 foundational error responses use the envelope above with these exact messages:

| HTTP | Code | Message |
|---|---|---|
| `404` | `NOT_FOUND` | `The requested resource was not found.` |
| `405` | `METHOD_NOT_ALLOWED` | `The requested method is not allowed for this resource.` |
| `500` | `INTERNAL_ERROR` | `An unexpected internal error occurred.` |

Messages for later-phase error codes are defined by their owning phases. The 500 response is generic and must not include exception messages, class names, tracebacks, or request secrets.

### Error Ownership and Phase Boundaries

- Phase 2 verifies foundational backend errors such as 404, 405, and 500, along with the health endpoint.
- Phase 3 establishes the provider-unavailable mechanism and AI provider error behavior.
- Phase 4 implements and verifies actual image upload validation and applicable 400, 413, and 415 responses.
- Phase 7 verifies real model artifact and provider integration behavior.

A documented error code does not mean the corresponding feature has already been implemented or tested.

## 6. Image Upload and Preprocessing Contract

### Phase 3 — Independent AI Preprocessing Foundation

Phase 3 establishes the independent AI preprocessing foundation, including:

- Image preprocessing interfaces and reusable logic.
- Approved image dimensions and color representation.
- RGB conversion and normalization behavior.
- Output tensor shape and data type.
- Input validation rules required by the AI service.
- Preprocessing tests using sample images.

This foundation must remain independent of Flask and must not implement the HTTP upload workflow.

### Phase 4 — Actual Upload and Preprocessing Integration

The Phase 4 image processing workflow is:

1. Receive the uploaded image through the `image` multipart field.
2. Check the upload byte limit.
3. Detect the image format from actual content, not filename extension alone.
4. Accept JPEG and PNG only.
5. Reject images exceeding the approved pixel limit before full image decoding where technically possible.
6. Decode the image fully and validate its integrity.
7. Apply EXIF orientation where applicable.
8. Convert to RGB.
9. Composite transparency onto a white background where applicable.
10. Resize to 224 × 224 using the approved bilinear interpolation behavior, without cropping.
11. Convert to `float32`.
12. Normalize pixel values by dividing by `255.0`.
13. Produce a tensor with shape `(1, 224, 224, 3)` and values in `[0,1]`.
14. Pass the processed input to the independent AI service for prediction.

The Phase 4 implementation must reuse the approved Phase 3 preprocessing foundation rather than introducing a conflicting preprocessing implementation.

The preprocessing implementation must remain independent of Flask and must not permanently store uploaded images.

### Training and Inference Consistency

Training and inference must use the same approved preprocessing behavior or a verified equivalent implementation.

The model's internal MobileNetV2 rescaling to `[-1,1]` must not be duplicated in the external preprocessing function.

Preprocessing output parity and runtime compatibility must be verified, especially if the approved Pillow version changes.

## 7. Upload Limits and Client Behavior

Approved baseline:

- Maximum image upload: 5 MB (`5242880` bytes)
- Supported formats: JPEG and PNG
- Image dimension safety limit: 25 megapixels
- HTTP client timeout: 5 seconds
- Eligible transient failures: retry up to two times
- Permanent client errors: do not retry

Permanent errors include:

- 400
- 413
- 415

Retry behavior belongs to the client/simulation integration and must not cause repeated prediction requests for permanent validation failures.

The backend performs actual upload validation and returns definitive validation errors. It must not implement client retry behavior.

## 8. Provider Contract

### Provider Responsibilities

The AI provider interface must remain independent of Flask and support replaceable implementations.

The initial provider identifiers are:

- `mock`
- `keras`

### Mock Provider

The mock provider:

- Supports development and testing without a trained model artifact.
- Implements the approved provider interface.
- Returns the established prediction result fields.
- Follows the approved confidence and uncertainty behavior.

### Keras Provider

The Keras provider:

- Loads the approved six-class model artifact.
- Performs real six-class inference when the artifact is available.
- Preserves the six-class output probabilities.
- Validates model output before aggregation.
- Calculates `p_healthy` from the healthy class probability.
- Calculates `p_diseased` by summing the five disease-class probabilities.
- Applies the approved confidence and decision rule.
- Returns the established API-compatible prediction result fields.

The six-class probabilities must not be discarded before the API-level aggregation is completed.

The API response exposes `healthy`, `diseased`, or `unknown`; it does not initially expose individual disease subtypes.

Providers must remain replaceable through the approved interface without introducing Flask dependencies into `ai_services/`.

## 9. Security and Privacy

- The backend binds to `127.0.0.1` by default.
- LAN exposure is opt-in and requires security review.
- The API must not permanently store uploaded prediction images.
- Upload byte and pixel limits must be enforced.
- Client-supplied filenames and MIME types must not be trusted as validation evidence.
- Errors and logs must not expose secrets or unnecessary uploaded-image content.
- Authentication is outside the initial API scope and must be reviewed before network or hardware exposure.

## 10. Contract Verification

Each phase must verify the contracts it owns.

- Phase 2: health response, backend startup, configuration, foundational error handling.
- Phase 3: provider interface, mock result contract, confidence boundaries, invalid provider output, independent preprocessing foundation, and provider-unavailability mechanism.
- Phase 4: actual image reception, upload validation, decoding, preprocessing integration, prediction request coordination, and API response/error contracts.
- Phase 7: real-model loading, six-class probability handling, artifact verification, end-to-end inference, simulation, and regression checks.

All tests must preserve the approved earlier-phase contracts.
