# AgriScan API Reference

## Endpoints

### GET /api/health

Returns the service health status.

**Request**
```
GET /api/health
```

**Response**
- Status: `200 OK`
- Content-Type: `application/json`
- Body: `{"status":"ok"}`

The health endpoint is independent of AI providers, model artifacts, TensorFlow, and prediction logic.

### POST /api/predict

Accepts an uploaded image and returns a prediction result.

**Request**
```
POST /api/predict
Content-Type: multipart/form-data
```

Required multipart field:
- `image` — the image file to classify

**Accepted formats:** JPEG and PNG (format is detected from file content, not filename extension)

**Limits:**
- Maximum upload size: 5 MB (5,242,880 bytes)
- Maximum image dimensions: 25 megapixels

**Response**
- Status: `200 OK`
- Content-Type: `application/json`
- Body:

```json
{
  "label": "healthy",
  "confidence": 0.95,
  "provider": "mock",
  "is_uncertain": false
}
```

**Response fields:**

| Field | Type | Description |
|-------|------|-------------|
| `label` | string | `healthy`, `diseased`, or `unknown` |
| `confidence` | number | `max(p_healthy, p_diseased)`, range 0.0 to 1.0 |
| `provider` | string | `mock` or `keras` |
| `is_uncertain` | boolean | `true` when `label` is `unknown`, otherwise `false` |

## Prediction behavior

The model produces six-class probabilities. These are aggregated into a binary decision:

- `p_healthy` is the probability of the `healthy` class
- `p_diseased` is the sum of the five disease-class probabilities
- `confidence = max(p_healthy, p_diseased)`

**Decision rule:**
- Confidence below 0.80 → `label: "unknown"`, `is_uncertain: true`
- Confidence at least 0.80 and `p_healthy` at least 0.50 → `label: "healthy"`, `is_uncertain: false`
- Confidence at least 0.80 and `p_healthy` below 0.50 → `label: "diseased"`, `is_uncertain: false`

The confidence threshold is inclusive at 0.80. The confidence value is a model score, not a calibrated probability of correctness.

## Error responses

Errors use the following JSON structure:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description."
  }
}
```

| HTTP Status | Code | Condition |
|-------------|------|-----------|
| 400 | `MISSING_IMAGE` | Required `image` field is absent |
| 400 | `EMPTY_FILE` | Uploaded file has zero bytes |
| 400 | `INVALID_IMAGE` | Image is corrupt, undecodable, or invalid |
| 404 | `NOT_FOUND` | Unknown route |
| 405 | `METHOD_NOT_ALLOWED` | Route exists but request method is unsupported |
| 413 | `FILE_TOO_LARGE` | Uploaded image exceeds the size limit |
| 415 | `UNSUPPORTED_FORMAT` | Image content is not JPEG or PNG |
| 500 | `INTERNAL_ERROR` | Unexpected backend or internal failure |
| 503 | `PROVIDER_UNAVAILABLE` | Required provider or model artifact is unavailable |

Error responses do not expose exception details, stack traces, or request secrets.
