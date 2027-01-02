# AgriScan Flutter — Phase 1: Foundation and Architecture

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**Flutter project:** `agri_scan_mobile`
**Document type:** Implementation specification
**Status:** Documentation only — not authorized for implementation

---

## 1. Phase Title and Objective

**Title:** Phase 1 — Foundation and Architecture

**Objective:** Establish the Flutter application foundation: project structure, configuration, service interfaces, navigation, reusable components, application architecture, data models, and testing foundation. This phase creates the scaffolding upon which all subsequent phases (2–7) build.

---

## 2. Scope and Responsibilities

**In scope:**
- Flutter project structure configuration (`lib/`, `test/`, `assets/`, `android/`)
- Dependency management (`pubspec.yaml`) — http, image_picker, shared_preferences, path_provider, flutter_local_notifications
- App shell (`lib/app.dart`), theme (`lib/theme.dart`), entry point (`lib/main.dart`)
- Bottom navigation between Dashboard, Crop Camera, AI Prediction, History, Robot/Drone, Settings screens
- Reusable UI components (header, status cards, buttons, input fields)
- Data models (`PredictionResponse`, `PredictionHistoryEntry`, `RobotTelemetry`, `DiseaseEvent`, etc.)
- Service interfaces (`RobotCommunicationInterface`, `ApiService`, `HistoryService`, `NotificationService`)
- Theme and styling consistent with AgriScan green branding
- Unit and widget test foundation
- Static analysis configuration (`analysis_options.yaml`)

**Out of scope:**
- Robot movement command implementation (Phase 3)
- Manual AI diagnosis UI completion (Phase 2)
- Inspection coordination UI (Phase 4)
- Spraying supervision UI (Phase 5)
- Telemetry monitoring UI (Phase 6)
- Backend endpoint creation (Flask API is read-only, existing)
- Physical hardware integration (ESP-12E, ESP32-CAM)

---

## 3. Detailed Functional Requirements

| ID | Requirement | Description |
|----|-------------|-------------|
| F1-01 | App shell | `lib/app.dart` provides `MaterialApp` with bottom navigation and theme |
| F1-02 | Theme | `lib/theme.dart` defines AgriScan green color palette, text styles, card styles |
| F1-03 | Navigation | Bottom navigation bar with 6 destinations: Dashboard, Crop Camera, AI Prediction, History, Robot/Drone, Settings |
| F1-04 | Reusable components | Header widget, status card widget, button widget, input field widget |
| F1-05 | Data models | `PredictionResponse`, `PredictionHistoryEntry`, `RobotTelemetry`, `DiseaseEvent`, `CommandResponse`, `InspectionResult`, `InspectionStatus`, `ImageCaptureResult`, `PumpResponse`, `WorkflowState`, `WorkflowResult` |
| F1-06 | Service interfaces | `RobotCommunicationInterface` abstract class defining connect/disconnect/isConnected/sendMovementCommand/startAutonomousMode/stopAutonomousMode/subscribeToTelemetry/subscribeToDiseaseEvents/requestInspection/getInspectionStatus/dispose |
| F1-07 | Error classes | `RobotCommunicationError`, `RobotNotConnectedError`, `CommandRejectedError`, `CommandTimeoutError`, `StreamFailureError`, `ImageCaptureError`, `InspectionError` |
| F1-08 | API service | `ApiService` with `checkHealth()` (GET /api/health) and `predictImage()` (POST /api/predict, multipart field "image") |
| F1-09 | History service | `HistoryService` with `savePrediction()` (with `source` field), `loadHistory()`, `deleteEntry()`, `clearAll()` |
| F1-10 | Notification service | `NotificationService` for local notifications |
| F1-11 | Test foundation | `test/` directory with unit tests, widget tests, and mock implementations |
| F1-12 | Static analysis | `analysis_options.yaml` with lint rules |

---

## 4. Technical and Architectural Requirements

| ID | Requirement | Description |
|----|-------------|-------------|
| T1-01 | Flutter SDK | SDK constraint `^3.14.3` in `pubspec.yaml` |
| T1-02 | Material Design | `uses-material-design: true` |
| T1-03 | Package visibility | `publish_to: 'none'` (private project) |
| T1-04 | Interface segregation | Flutter UI depends on `RobotCommunicationInterface` abstract class, not concrete implementations |
| T1-05 | Dependency injection | Services accept dependencies via constructor (e.g., `ApiService(baseUrl, client, timeout)`) |
| T1-06 | Error handling | All service methods return `Future` and may throw typed errors; no silent error swallowing |
| T1-07 | Stream-based updates | Telemetry and disease events delivered via `Stream` for reactive UI updates |
| T1-08 | Local storage | `shared_preferences` for history metadata, `path_provider` for image storage |
| T1-09 | HTTP client | `http` package for REST communication with configurable timeout |
| T1-10 | Image selection | `image_picker` for camera/gallery selection |

---

## 5. Required Flutter Screens and UI Components

| Component | File | Status |
|-----------|------|--------|
| App shell / navigation | `lib/app.dart` | Implemented |
| Theme | `lib/theme.dart` | Implemented |
| Header | `lib/widgets/agri_scan_header.dart` | Implemented |
| Dashboard screen | `lib/screens/dashboard_screen.dart` | Implemented |
| Crop camera screen | `lib/screens/crop_camera_screen.dart` | Implemented |
| Prediction results screen | `lib/screens/prediction_results_screen.dart` | Implemented |
| Prediction history screen | `lib/screens/prediction_history_screen.dart` | Implemented |
| Robot/drone monitoring screen | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Settings screen | `lib/screens/settings_screen.dart` | Implemented |

---

## 6. Required Services, Models, and Interfaces

| Service/Model/Interface | File | Status |
|-------------------------|------|--------|
| `RobotCommunicationInterface` | `lib/services/robot_communication_interface.dart` | Implemented |
| `ApiService` | `lib/services/api_service.dart` | Implemented |
| `HistoryService` | `lib/services/history_service.dart` | Implemented |
| `NotificationService` | `lib/services/notification_service.dart` | Partially implemented |
| `PredictionResponse` | `lib/models/prediction_response.dart` | Implemented |
| `PredictionHistoryEntry` | `lib/models/prediction_history_entry.dart` | Implemented (with `source` field) |
| `RobotTelemetry` | `lib/services/robot_communication_interface.dart` | Implemented |
| `DiseaseEvent` | `lib/services/robot_communication_interface.dart` | Implemented |
| `CommandResponse` | `lib/services/robot_communication_interface.dart` | Implemented |
| `InspectionResult` | `lib/services/robot_communication_interface.dart` | Implemented |
| `InspectionStatus` | `lib/services/robot_communication_interface.dart` | Implemented |
| `ImageCaptureResult` | `lib/services/robot_communication_interface.dart` | Implemented |
| `PumpResponse` | `lib/services/robot_communication_interface.dart` | Implemented |
| `WorkflowState` / `WorkflowResult` | `lib/models/robot_workflow_state.dart` | Implemented |

---

## 7. Communication Requirements and Integration Dependencies

| Communication | Direction | Protocol | Endpoint | Status |
|---------------|-----------|----------|----------|--------|
| Flutter → Flask | Outbound | HTTP | `GET /api/health` | Implemented |
| Flutter → Flask | Outbound | HTTP multipart | `POST /api/predict` (field: `image`) | Implemented |
| Flutter → ESP-12E | Outbound | HTTP (future) | `POST /api/v1/robot/autonomy/start`, `POST /api/v1/robot/autonomy/stop` | Interface defined, not implemented |
| Flutter → ESP-12E | Inbound | HTTP (future) | `GET /api/v1/robot/status` | Interface defined, not implemented |

**Protocol decision required:** The final physical communication protocol between Flutter and ESP-12E (HTTP vs WebSocket vs Flask-mediated) is not selected. The `RobotCommunicationInterface` is designed to be protocol-agnostic.

---

## 8. Data Storage and History Requirements

| Requirement | Description |
|-------------|-------------|
| Local history storage | `shared_preferences` stores prediction history as JSON string list under key `agri_scan_prediction_history` |
| Image storage | `path_provider` copies images to app's documents directory |
| Source field | `PredictionHistoryEntry.source` distinguishes `manual` (user scan) from `robot` (robot detection) |
| Duplicate prevention | `HistoryService.savePrediction()` skips saving if most recent entry has identical label, confidence, provider, uncertainty, source, and no image |
| Entry deletion | `deleteEntry(index)` removes entry and associated image file |
| Clear all | `clearAll()` removes all entries and images |

---

## 9. Error Handling and Safety Requirements

| ID | Requirement |
|----|-------------|
| E1-01 | All service methods return `Future` and may throw typed errors |
| E1-02 | `RobotCommunicationError` is the base class for all communication errors |
| E1-03 | Connection failures (`SocketException`, `TimeoutException`) are caught and reported as `ApiFailure` |
| E1-04 | Invalid JSON responses (`FormatException`) are caught and reported |
| E1-05 | No error is silently swallowed |
| E1-06 | Stream failures (`StreamFailureError`) are reported to UI |
| E1-07 | Failed predictions must not be stored as successful history entries |

---

## 10. Detailed Implementation Tasks

| Task | Description | File(s) |
|------|-------------|---------|
| T1 | Configure `pubspec.yaml` dependencies | `pubspec.yaml` |
| T2 | Create app shell with bottom navigation | `lib/app.dart` |
| T3 | Define AgriScan theme | `lib/theme.dart` |
| T4 | Create reusable header widget | `lib/widgets/agri_scan_header.dart` |
| T5 | Create data models | `lib/models/*.dart` |
| T6 | Create error classes | `lib/services/robot_communication_interface.dart` |
| T7 | Define `RobotCommunicationInterface` | `lib/services/robot_communication_interface.dart` |
| T8 | Implement `ApiService` | `lib/services/api_service.dart` |
| T9 | Implement `HistoryService` | `lib/services/history_service.dart` |
| T10 | Implement `NotificationService` | `lib/services/notification_service.dart` |
| T11 | Create stub screen files | `lib/screens/*.dart` |
| T12 | Configure static analysis | `analysis_options.yaml` |
| T13 | Create test foundation | `test/` directory |

---

## 11. Testing Requirements

| Test Type | Description | File(s) |
|-----------|-------------|---------|
| Unit tests | `PredictionResponse.fromJson`, `PredictionHistoryEntry.toJson/fromJson`, `ApiService` | `test/models/`, `test/services/` |
| Widget tests | Screen rendering, navigation | `test/screens/` |
| Integration tests | App-level smoke test | `test/widget_test.dart` |
| Static analysis | `flutter analyze` with zero new errors | All files |

---

## 12. Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| A1-01 | `flutter analyze` reports zero new errors | Run `flutter analyze` |
| A1-02 | `flutter test` passes all unit and widget tests | Run `flutter test` |
| A1-03 | App builds without errors | `flutter build apk` or `flutter build` |
| A1-04 | Bottom navigation has 6 destinations | Visual inspection of `lib/app.dart` |
| A1-05 | `RobotCommunicationInterface` is abstract with all required methods | Code review |
| A1-06 | `ApiService.predictImage()` uses multipart field `image` | Code review of `lib/services/api_service.dart` |
| A1-07 | `HistoryService.savePrediction()` accepts `source` parameter | Code review |

---

## 13. Expected Deliverables

| Deliverable | File(s) |
|-------------|---------|
| App shell with navigation | `lib/app.dart` |
| Theme | `lib/theme.dart` |
| Reusable components | `lib/widgets/agri_scan_header.dart` |
| Data models | `lib/models/*.dart` |
| Service interfaces | `lib/services/robot_communication_interface.dart` |
| API service | `lib/services/api_service.dart` |
| History service | `lib/services/history_service.dart` |
| Notification service | `lib/services/notification_service.dart` |
| Stub screens | `lib/screens/*.dart` |
| Static analysis config | `analysis_options.yaml` |
| Test foundation | `test/` directory |

---

## 14. Dependencies

| Type | Dependency |
|------|------------|
| Earlier phases | None (foundation phase) |
| Later phases | Phases 2–7 depend on Phase 1 |
| Backend | Flask `POST /api/predict` and `GET /api/health` (existing, read-only) |
| Hardware | None |

---

## 15. Known Limitations

- No real hardware communication yet (ESP-12E, ESP32-CAM not connected)
- No protocol selected for Flutter ↔ ESP-12E communication
- No authentication or TLS for HTTP communication
- All screens are stubs or placeholders until later phases

---

## 16. Completion Report Requirements

Upon Phase 1 implementation, the completion report must include:
- Exact files created/modified
- `flutter test` results (pass/fail count)
- `flutter analyze` results (error count)
- Confirmation that no backend or firmware files were modified
- Confirmation that production repository was untouched
- Confirmation that no Git operations were performed

---

**This document is a planning document only. It does not authorize implementation, dependency installation, code changes, commits, pushes, merges, or any Phase 1 work. Each development phase requires separate explicit owner approval.**

**End of document.**