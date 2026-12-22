# API and Interface Contracts

Design contract; not yet implemented.

## GET /api/health
`200`: `{"status": "ok"}`. Independent of the provider and model.

## POST /api/predict
`multipart/form-data`, required file field `image` (JPEG or PNG).

`200`:
```json
{"label": "healthy", "confidence": 0.95, "provider": "mock", "is_uncertain": false}
```

| Field | Type | Meaning and validation |
|---|---|---|
| `label` | string | `healthy`, `diseased`, or `unknown` |
| `confidence` | number | `max(p_healthy, 1 - p_healthy)`, 0.5–1.0; a model score, not a calibrated probability |
| `provider` | string | `mock` or `keras` |
| `is_uncertain` | boolean | `true` exactly when `label` is `unknown` |

## Decision rule
- `confidence = max(p_healthy, 1 - p_healthy)`, range 0.5–1.0; a model score, not a calibrated probability.
- `confidence < 0.80`: `unknown`, `is_uncertain = true`.
- `confidence >= 0.80` and `p_healthy >= 0.50`: `healthy`.
- `confidence >= 0.80` and `p_healthy < 0.50`: `diseased`.
- Boundary cases: `confidence = 0.80` is accepted (routes to step 2); `p_healthy = 0.50` with `confidence >= 0.80` decides healthy/diseased per p_healthy value.
- Non-finite or out-of-range `p_healthy` is a provider error (500), not `unknown`.
- Decision D2 is mathematically consistent: at threshold 0.80, the p_healthy >= 0.50 check never produces `unknown` because confidence >= 0.80 implies p_healthy >= 0.80 (healthy) or p_healthy <= 0.20 (diseased).
- The threshold 0.80 must lie in [0.5, 1.0].

## Errors
```json
{"error": {"code": "MISSING_IMAGE", "message": "Field 'image' is required."}}
```

| HTTP | Code | Condition |
|---|---|---|
| 400 | `MISSING_IMAGE` | No `image` field |
| 400 | `EMPTY_FILE` | Zero bytes |
| 400 | `INVALID_IMAGE` | Corrupt, undecodable, or too many pixels |
| 404 | `NOT_FOUND` | Unknown route |
| 405 | `METHOD_NOT_ALLOWED` | Wrong method |
| 413 | `FILE_TOO_LARGE` | Request exceeds limit |
| 415 | `UNSUPPORTED_FORMAT` | Recognised content is not JPEG or PNG |
| 500 | `INTERNAL_ERROR` | Unexpected failure |
| 503 | `PROVIDER_UNAVAILABLE` | Provider or artifact not ready |

## Preprocessing contract
1. Check size; detect format from content, not extension.
2. Reject images above 25 megapixels before full decode.
3. Decode fully; apply EXIF orientation.
4. Convert to RGB (transparency composited on white).
5. Resize to 224 × 224, bilinear, no cropping.
6. `float32 / 255.0`, shape `(1, 224, 224, 3)`.

Training and inference use the same function.
