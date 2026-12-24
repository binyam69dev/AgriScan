# Phase 4 — Prediction API and Image Processing

## Status

**Completed.** Phase 4 implementation is finished and verified. All 126 backend and AI service tests pass. The prediction endpoint, upload validation, decoding, preprocessing integration, and error handling are implemented and documented.

## 1. Purpose

Define Phase 4 requirements for the Prediction API and image upload workflow, including:
- HTTP image upload reception and validation
- Image decoding and preprocessing integration
- Prediction API endpoint and response contract
- AI service integration with provider selection
- Error mapping from internal AI service exceptions to public HTTP responses

This document records decisions only. No implementation files are created or modified here except the documented dependency addition to `backend/requirements.txt`.

## 2. Approved Design Decisions Preserved

All Phase 1, Phase 2, and Phase 3 approved decisions are preserved unchanged:

- **D1:** Pillow 10.4.0 remains the baseline. Pillow 13.0.0 is proposed, subject to compatibility verification and approval.
- **D2:** `p_diseased` is the sum of the five disease-class probabilities. `confidence = max(p_healthy, p_diseased)`. Confidence below 0.80 returns `unknown`. Confidence at least 0.80 and `p_healthy` at least 0.50 returns `healthy`; otherwise `diseased`. Both boundaries must be tested.
- **D3:** Shared preprocessing produces float32 values in `[0,1]`. MobileNetV2 rescaling to `[-1,1]` is performed inside the Keras provider/model, not in shared preprocessing.
- **D4:** Phase 6 evaluation targets: six-class macro F1 ≥ 0.90, diseased-to-healthy error ≤ 2%, healthy-to-healthy accuracy ≥ 90%, unknown rate ≤ 10%. Evaluation targets, not guaranteed field-production results.
- **D5:** Upload limit 5 MB. Eligible transient HTTP client failures may be retried up to twice. Request timeout 5 seconds. Permanent client errors 400, 413, and 415 must not be retried. Actual upload validation belongs to Phase 4.
- **D6:** Default bind address `127.0.0.1`. LAN access opt-in. Authentication and network security review before ESP32-CAM integration.
- **D7:** `requests` for simulation/client use and `ruff` for linting. Both development dependencies, not production requirements.

## 3. Owner-Approved Phase 4 Decisions

### Decision 1: Exact Public Error Messages

Phase 4 HTTP error responses use the Phase 2 JSON envelope:

```json
{
  "error": {
    "code": "ERROR_CODE",
    "message": "Human-readable description."
  }
}
```

Exact message templates for Phase 4 error codes:

| HTTP | Code | Message |
|------|------|---------|
| 400 | `MISSING_IMAGE` | "Field 'image' is required." |
| 400 | `EMPTY_FILE` | "Uploaded file is empty." |
| 400 | `INVALID_IMAGE` | "Image is corrupt, undecodable, or invalid." |
| 413 | `FILE_TOO_LARGE` | "Image exceeds the approved size limit." |
| 415 | `UNSUPPORTED_FORMAT` | "Image format is not supported. Only JPEG and PNG are accepted." |
| 503 | `PROVIDER_UNAVAILABLE` | "AI provider is unavailable." |

**Safety rules (approved):**
- Internal diagnostic messages may include invalid class keys, validation reasons, expected vs. actual shape/dtype, and offending numeric probability values.
- Messages must **never** expose: image data or contents, absolute filesystem paths, model artifact paths, secrets or sensitive configuration, stack traces, or unnecessary provider internals.
- Phase 4 catches internal `ai_services` exceptions (`InvalidProviderOutputError`, `ProviderUnavailableError`, `PreprocessingError`) and translates them into the generic approved HTTP responses above. Internal exception messages are never exposed through the public API.
- Approved HTTP error codes and response envelopes are not modified.
- Phase 2 error messages (404 `NOT_FOUND`, 405 `METHOD_NOT_ALLOWED`, 500 `INTERNAL_ERROR`) remain unchanged.

### Decision 2: 25 MP Image Limit HTTP Status

**Decision:** Use HTTP `413` with error code `FILE_TOO_LARGE`.

**Verification:**
- The approved upload limit is 5 MB (`5242880` bytes) — `api-reference.md` §248-250.
- The image dimension safety limit is 25 megapixels — `api-reference.md` §248-252.
- The error code table in `api-reference.md` §5 defines `413 FILE_TOO_LARGE` for "Request or uploaded image exceeds the approved byte limit."
- Phase 4 workflow step 5 in `api-reference.md` §217-232 states: "Reject images exceeding the approved pixel limit before full image decoding where technically possible."
- Phase 3 documentation (`phase-3-ai-service-architecture.md` §15) lists "25-megapixel pixel limit enforcement" as Phase 4 responsibility.

**Implementation behavior:**
- Reject images exceeding 25 megapixels (width × height > 25,000,000 pixels) before full decoding where technically possible.
- Use the same safe public error message: "Image exceeds the approved size limit."
- Rejection occurs before AI preprocessing or prediction.
- Boundary tests must cover acceptable and excessive dimensions.

### Decision 3: Backend Pillow Dependency

**Decision:** Add Pillow to backend dependencies, pinned to version `10.4.0`.

**Verification:**
- `technology-stack.md` §6.2 states: "Pillow may be introduced as a backend dependency in Phase 4 for actual image upload validation and decoding, but must not be required by the Phase 2 backend foundation."
- `backend/requirements.txt` currently contains only `Flask==3.1.3` and `Werkzeug==3.1.9`.
- `Pillow==10.4.0` is the D1-approved baseline.
- TensorFlow is **not** added to the Flask backend.

**Implementation:**
- Add `Pillow==10.4.0` to `backend/requirements.txt`.
- Pillow is used only for Phase 4 image upload validation and decoding (format detection, integrity checks).
- Backend and AI-service dependency responsibilities remain separated.

### Decision 4: EXIF Orientation Correction

**Decision:** Defer EXIF orientation correction.

**Verification:**
- `phase-3-ai-service-architecture.md` §15 explicitly lists "EXIF orientation correction" as "Deferred — Explicitly deferred; not implemented in Phase 3; not assumed approved for future phases."
- `api-reference.md` §225 mentions EXIF orientation in the Phase 4 workflow, but Phase 3 documentation explicitly states it is "not assumed approved for future phases without a separate explicit decision."
- This owner decision confirms EXIF remains deferred.

**Implementation behavior:**
- Phase 4 does **not** apply EXIF orientation correction.
- Images are processed as received from upload, without EXIF-based rotation or flipping.
- This limitation is documented clearly in Phase 4 implementation and tests.

### Decision 5: Transparency Compositing

**Decision:** Defer transparency compositing.

**Verification:**
- `phase-3-ai-service-architecture.md` §15 explicitly lists "Transparent-image compositing onto white" as "Deferred — Explicitly deferred; not implemented in Phase 3; not assumed approved for future phases."
- `api-reference.md` §227 mentions transparency compositing in the Phase 4 workflow, but Phase 3 documentation explicitly states it is "not assumed approved for future phases without a separate explicit decision."
- This owner decision confirms transparency compositing remains deferred.

**Implementation behavior:**
- Phase 4 does **not** composite transparent images onto a white background.
- PNG images with transparency are processed through the Phase 3 preprocessing pipeline (`preprocess_image`) without transparency compositing.
- `PIL.Image.Image.convert("RGB")` does not automatically composite RGBA images onto a black background; alpha-channel handling is not specified as background compositing.
- No transparency-compositing policy is approved or implemented in Phase 4 at this stage.
- This limitation is documented clearly in Phase 4 implementation and tests.

## 4. Phase 4 Module Structure (Implemented)

```
backend/
├── app/
│   ├── routes/
│   │   ├── __init__.py          # exists (Phase 2)
│   │   ├── health.py            # exists (Phase 2)
│   │   └── predict.py           # Phase 4 — POST /api/predict route handler
│   ├── services/
│   │   ├── __init__.py          # exists (Phase 2 package marker)
│   │   └── prediction.py        # Phase 4 — prediction coordination service
│   ├── __init__.py              # exists (Phase 2)
│   ├── config.py                # exists (Phase 2)
│   └── ...
├── tests/
│   ├── ...
│   └── test_predict.py          # Phase 4 — API tests
├── main.py                      # exists (Phase 2)
├── requirements.txt             # Phase 2 + Pillow==10.4.0 (this decision)
└── requirements-dev.txt         # existing
```

All Phase 4 implementation files are created and verified:
- `backend/app/routes/predict.py` — POST /api/predict route handler
- `backend/app/services/prediction.py` — prediction coordination service
- `backend/tests/test_predict.py` — Phase 4 API tests
No modifications to `ai_services/` (Phase 3 complete).
No modifications to Phase 1, Phase 2, or Phase 3 implementation.

## 5. Cross-Phase Compatibility

| Check | Status | Evidence |
|-------|--------|----------|
| Phase 2 `/api/health` unchanged | Preserved | `backend/app/routes/health.py` returns exact `{"status":"ok"}` |
| Phase 2 error envelope preserved | Preserved | `backend/app/__init__.py` `_error_response()` uses `{"error":{"code":"...","message":"..."}}` |
| Phase 2 exact 404/405/500 messages | Preserved | `backend/app/__init__.py` lines 41-63 |
| Phase 3 AI service independent of Flask | Preserved | `ai_services/` imports no Flask/backend modules |
| Phase 3 preprocessing contract preserved | Preserved | `ai_services/preprocessing/transforms.py` outputs `(1,224,224,3)` float32 `[0,1]` |
| Phase 3 exception hierarchy preserved | Preserved | `ai_services/errors.py` `AIServiceError` base with three derived classes |
| No TensorFlow in backend | Preserved | `backend/requirements.txt` contains only Flask, Werkzeug (+ Pillow per this decision) |
| Phase 4 does not implement real model loading | Preserved | Keras provider remains Phase 3 placeholder raising `ProviderUnavailableError` |
| No Flutter, hardware, or robot functionality | Preserved | Not part of Phase 4 scope |

## 6. Unresolved Decisions

| Decision | Status |
|----------|--------|
| None remaining | All five owner-level decisions resolved in this document |

## 7. Implementation Sequence (Completed)

| Task | Objective | Phase | Status |
|------|-----------|-------|--------|
| 4.1 | Add `Pillow==10.4.0` to `backend/requirements.txt` | 4 | Complete |
| 4.2 | Create `backend/app/routes/predict.py` — `POST /api/predict` route | 4 | Complete |
| 4.3 | Create `backend/app/services/prediction.py` — prediction coordination | 4 | Complete |
| 4.4 | Implement upload validation (5 MB, format detection, pixel limit, decoding) | 4 | Complete |
| 4.5 | Integrate Phase 3 preprocessing + provider + aggregation | 4 | Complete |
| 4.6 | Map Phase 3 exceptions to HTTP errors | 4 | Complete |
| 4.7 | Write Phase 4 API tests | 4 | Complete |
| 4.8 | Regression: verify Phase 2 + Phase 3 tests still pass | 4 | Complete |

---

**This document records the approved Phase 4 decisions. All Phase 4 implementation files (routes, services, tests) are created, implemented, and verified.**