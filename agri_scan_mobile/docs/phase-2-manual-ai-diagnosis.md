# AgriScan Flutter — Phase 2: Manual AI Diagnosis

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**Flutter project:** `agri_scan_mobile`
**Document type:** Implementation specification
**Status:** Documentation only — not authorized for implementation

---

## 1. Phase Title and Objective

**Title:** Phase 2 — Manual AI Diagnosis

**Objective:** Enable users to manually select a crop image from camera or gallery, validate it, submit it to the Flask AI prediction API (`POST /api/predict`), display the prediction result with uncertainty handling, and save it to local history with `source: 'manual'`.

---

## 2. Scope and Responsibilities

**In scope:**
- Camera/gallery image selection via `image_picker`
- Image validation (file type JPEG/PNG, max 5MB)
- Flutter → Flask `POST /api/predict` with multipart field `image`
- Prediction result display (label, confidence, provider, uncertainty)
- Uncertainty warning for `is_uncertain == true`
- Save to local history with `source: 'manual'`
- Error handling for network failures, invalid responses, timeouts
- Preserve existing manual diagnosis workflow

**Out of scope:**
- Robot-triggered inspection (Phase 4)
- Automatic image capture by ESP32-CAM (firmware responsibility)
- Movement commands (Phase 3)
- Spraying supervision (Phase 5)
- Telemetry monitoring (Phase 6)
- Backend endpoint creation (Flask API is read-only, existing)

---

## 3. Detailed Functional Requirements

| ID | Requirement | Description |
|----|-------------|-------------|
| F2-01 | Image selection | User can select an image from camera or gallery using `image_picker` |
| F2-02 | Image validation | Validate JPEG/PNG format and max 5MB before submission |
| F2-03 | API submission | Submit image to `POST /api/predict` with multipart field `image` |
| F2-04 | Result display | Display prediction: label, confidence (percentage), provider, uncertainty (Yes/No) |
| F2-05 | Uncertainty warning | Show warning banner when `is_uncertain == true` |
| F2-06 | History storage | Save result to `HistoryService` with `source: 'manual'` |
| F2-07 | Error handling | Display error messages for network failure, invalid response, timeout |
| F2-08 | Loading state | Show loading indicator during API call |
| F2-09 | Retry | Allow user to retry failed prediction |

---

## 4. Technical and Architectural Requirements

| ID | Requirement | Description |
|----|-------------|-------------|
| T2-01 | API contract | `POST /api/predict`, multipart field `image`, JPEG/PNG, max 5MB, returns `{label, confidence, provider, is_uncertain}` |
| T2-02 | API service | Use existing `ApiService.predictImage(File imageFile)` |
| T2-03 | Result model | Use existing `PredictionResponse.fromJson()` |
| T2-04 | History model | Use existing `PredictionHistoryEntry` with `source: 'manual'` |
| T2-05 | No mock data | All results come from actual API or are reported as failures |
| T2-06 | Backend read-only | No new Flask endpoints created |

---

## 5. Required Flutter Screens and UI Components

| Component | File | Status |
|-----------|------|--------|
| Crop camera screen | `lib/screens/crop_camera_screen.dart` | Implemented |
| Prediction results screen | `lib/screens/prediction_results_screen.dart` | Implemented |
| Image picker button | `lib/screens/crop_camera_screen.dart` | Implemented |
| Loading indicator | `lib/screens/crop_camera_screen.dart` | Implemented |
| Error display | `lib/screens/crop_camera_screen.dart` | Implemented |
| Uncertainty banner | `lib/screens/prediction_results_screen.dart` | Implemented |

---

## 6. Required Services, Models, and Interfaces

| Service/Model | File | Status |
|---------------|------|--------|
| `ApiService` | `lib/services/api_service.dart` | Implemented |
| `PredictionResponse` | `lib/models/prediction_response.dart` | Implemented |
| `PredictionHistoryEntry` | `lib/models/prediction_history_entry.dart` | Implemented |
| `HistoryService` | `lib/services/history_service.dart` | Implemented |
| `NotificationService` | `lib/services/notification_service.dart` | Partially implemented |

---

## 7. Communication Requirements and Integration Dependencies

| Communication | Direction | Protocol | Endpoint | Status |
|---------------|-----------|----------|----------|--------|
| Flutter → Flask | Outbound | HTTP multipart | `POST /api/predict` (field: `image`) | Implemented in `ApiService` |
| Flutter → Flask | Outbound | HTTP | `GET /api/health` | Implemented in `ApiService` |

---

## 8. Data Storage and History Requirements

| Requirement | Description |
|-------------|-------------|
| History entry | `PredictionHistoryEntry` with `source: 'manual'` |
| Image storage | `path_provider` copies image to app's documents directory |
| Duplicate prevention | `HistoryService.savePrediction()` skips duplicates |
| Entry deletion | `HistoryService.deleteEntry(index)` |

---

## 9. Error Handling and Safety Requirements

| ID | Requirement |
|----|-------------|
| E2-01 | Network failures (`SocketException`) show "Cannot connect to backend" |
| E2-02 | Timeouts (`TimeoutException`) show "Prediction request timed out" |
| E2-03 | Invalid JSON (`FormatException`) shows "Invalid response format" |
| E2-04 | Invalid prediction response (null) shows "Invalid prediction response format" |
| E2-05 | HTTP errors (4xx/5xx) show "Prediction failed with status {code}" |
| E2-06 | Failed predictions are NOT stored as successful history entries |
| E2-07 | Uncertain predictions are displayed but not blocked |

---

## 10. Detailed Implementation Tasks

| Task | Description | File(s) |
|------|-------------|---------|
| T2-1 | Implement image picker integration | `lib/screens/crop_camera_screen.dart` |
| T2-2 | Add image validation (type, size) | `lib/screens/crop_camera_screen.dart` |
| T2-3 | Wire `ApiService.predictImage()` to UI | `lib/screens/crop_camera_screen.dart` |
| T2-4 | Implement loading state | `lib/screens/crop_camera_screen.dart` |
| T2-5 | Implement prediction results display | `lib/screens/prediction_results_screen.dart` |
| T2-6 | Implement uncertainty warning banner | `lib/screens/prediction_results_screen.dart` |
| T2-7 | Wire `HistoryService.savePrediction(source: 'manual')` | `lib/screens/crop_camera_screen.dart` |
| T2-8 | Implement error display and retry | `lib/screens/crop_camera_screen.dart` |
| T2-9 | Add widget tests | `test/screens/crop_camera_screen_test.dart` |

---

## 11. Testing Requirements

| Test Type | Description | File(s) |
|-----------|-------------|---------|
| Widget tests | Crop camera screen renders, shows Take Photo button | `test/screens/crop_camera_screen_test.dart` |
| Widget tests | Prediction results screen displays fields | `test/screens/prediction_results_screen_test.dart` |
| Service tests | `ApiService.predictImage()` success/failure | `test/services/api_service_test.dart` |
| Model tests | `PredictionResponse.fromJson()` validation | `test/models/prediction_response_test.dart` |
| Model tests | `PredictionHistoryEntry` source field | `test/models/prediction_history_entry_test.dart` |

---

## 12. Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| A2-01 | User can select image from camera or gallery | `image_picker` returns `XFile` |
| A2-02 | Image is validated before submission | JPEG/PNG check, max 5MB check |
| A2-03 | Image submitted to `POST /api/predict` with field `image` | Multipart request verified |
| A2-04 | Prediction result fields displayed | Label, confidence, provider, uncertainty |
| A2-05 | Uncertainty warning shown when `is_uncertain == true` | Visual inspection |
| A2-06 | Result saved with `source: 'manual'` | `HistoryService` call verified |
| A2-07 | Error messages shown for failures | Visual inspection |
| A2-08 | `flutter test` passes all related tests | Run `flutter test` |
| A2-09 | `flutter analyze` reports zero new errors | Run `flutter analyze` |

---

## 13. Expected Deliverables

| Deliverable | File(s) |
|-------------|---------|
| Image selection UI | `lib/screens/crop_camera_screen.dart` |
| Prediction results display | `lib/screens/prediction_results_screen.dart` |
| Uncertainty warning | `lib/screens/prediction_results_screen.dart` |
| Error handling | `lib/screens/crop_camera_screen.dart` |
| Widget tests | `test/screens/crop_camera_screen_test.dart` |
| Widget tests | `test/screens/prediction_results_screen_test.dart` |

---

## 14. Dependencies

| Type | Dependency |
|------|------------|
| Earlier phases | Phase 1 (Foundation and Architecture) |
| Later phases | Phase 4 (Automatic Inspection) reuses prediction display pattern |
| Backend | Flask `POST /api/predict` (existing, read-only) |
| Hardware | None |

---

## 15. Known Limitations

- No robot-triggered diagnosis (Phase 4)
- No automatic image capture (ESP32-CAM firmware responsibility)
- No real-time robot status during diagnosis
- Protocol for Flutter ↔ ESP-12E not yet selected

---

## 16. Completion Report Requirements

Upon Phase 2 implementation, the completion report must include:
- Exact files created/modified
- `flutter test` results (pass/fail count)
- `flutter analyze` results (error count)
- Confirmation that no backend or firmware files were modified
- Confirmation that production repository was untouched
- Confirmation that no Git operations were performed

---

**This document is a planning document only. It does not authorize implementation, dependency installation, code changes, commits, pushes, merges, or any Phase 2 work. Each development phase requires separate explicit owner approval.**

**End of document.**