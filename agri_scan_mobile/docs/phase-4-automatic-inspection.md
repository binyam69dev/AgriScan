# AgriScan Flutter — Phase 4: Automatic Inspection

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**Flutter project:** `agri_scan_mobile`
**Document type:** Implementation specification
**Status:** Documentation only — not authorized for implementation

---

## 1. Phase Title and Objective

**Title:** Phase 4 — Automatic Inspection

**Objective:** Enable Flutter to request inspections from the ESP-12E controller, monitor inspection progress (requested → capturing → predicting → completed/failed), display inspection ID and prediction results, save successful robot predictions to history with `source: 'robot'`, handle communication errors and timeouts, and prevent duplicate history records from repeated status polling.

---

## 2. Scope and Responsibilities

**In scope:**
- `requestInspection()` — Flutter requests inspection from ESP-12E via ESP-12E `/api/v1/inspection/start`
- `getInspectionStatus()` — Flutter polls inspection status via ESP-12E `/api/v1/inspection/status`
- Inspection ID display and progress monitoring
- Inspection state display: idle, requested, capturing, predicting, completed, failed, error
- Prediction result display (label, confidence, provider, uncertainty)
- Save successful robot predictions to `HistoryService` with `source: 'robot'`
- Duplicate prevention when status is polled repeatedly
- Failed inspections NOT stored as successful predictions
- Communication error and timeout handling
- Real `Esp32RobotCommunication` implementation for production
- Simulator implementation restricted to simulator/testing use
- Preserve existing manual diagnosis workflow

**Out of scope:**
- ESP32-CAM firmware capture (firmware responsibility)
- Flask prediction endpoint (read-only, existing)
- Movement commands (Phase 3)
- Spraying supervision (Phase 5)
- Telemetry monitoring (Phase 6)
- MQTT or WebSockets (not permitted)
- Pump/spraying/treatment functionality (not permitted)

---

## 3. Detailed Functional Requirements

| ID | Requirement | Description |
|----|-------------|-------------|
| F4-01 | Request inspection | `requestInspection()` sends request to ESP-12E, receives inspection ID |
| F4-02 | Inspection ID unique | Each inspection gets a unique ID assigned by ESP-12E |
| F4-03 | Duplicate rejection | ESP-12E rejects duplicate inspection requests while inspection active |
| F4-04 | Status polling | `getInspectionStatus()` polls ESP-12E for current state and result |
| F4-05 | State display | Show inspection state: idle, requested, capturing, predicting, completed, failed, error |
| F4-06 | Prediction display | Show label, confidence, provider, uncertainty from completed inspection |
| F4-07 | History save | Save successful predictions to `HistoryService` with `source: 'robot'` |
| F4-08 | Duplicate prevention | Skip saving if most recent history entry is identical (same label, confidence, provider, uncertainty, source, no image) |
| F4-09 | Failed inspection | Failed inspections are NOT stored as successful predictions |
| F4-10 | Error handling | Display communication errors and timeouts |
| F4-11 | Real implementation | `Esp32RobotCommunication` used for production |
| F4-12 | Simulator restricted | `SimulatorRobotCommunication` for simulator/testing use only |

---

## 4. Technical and Architectural Requirements

| ID | Requirement | Description |
|----|-------------|-------------|
| T4-01 | ESP-12E endpoints | `POST /api/v1/inspection/start`, `GET /api/v1/inspection/status`, `POST /api/v1/inspection/result` |
| T4-02 | Interface methods | `requestInspection(): Future<InspectionResult>`, `getInspectionStatus(): Future<InspectionStatus>` |
| T4-03 | `InspectionResult` | Fields: `accepted` (bool), `inspectionId` (int?), `state` (String), `message` (String) |
| T4-04 | `InspectionStatus` | Fields: `inspectionId` (int), `state` (String), `active` (bool), `prediction` (PredictionResponse?) |
| T4-05 | No MQTT/WebSockets | HTTP-only communication |
| T4-06 | No treatment functionality | No pump or spraying control in this phase |
| T4-07 | Real implementation | `Esp32RobotCommunication` for production builds |
| T4-08 | Simulator restricted | `SimulatorRobotCommunication` for testing only |

---

## 5. Required Flutter Screens and UI Components

| Component | File | Status |
|-----------|------|--------|
| Robot/drone monitoring screen | `lib/screens/robot_drone_monitoring_screen.dart` | To be extended with inspection UI |
| Inspection request button | `lib/screens/robot_drone_monitoring_screen.dart` | To be implemented |
| Inspection ID display | `lib/screens/robot_drone_monitoring_screen.dart` | To be implemented |
| Inspection state display | `lib/screens/robot_drone_monitoring_screen.dart` | To be implemented |
| Progress indicator | `lib/screens/robot_drone_monitoring_screen.dart` | To be implemented |
| Prediction result display | `lib/screens/robot_drone_monitoring_screen.dart` | To be implemented |
| Error display | `lib/screens/robot_drone_monitoring_screen.dart` | To be implemented |

---

## 6. Required Services, Models, and Interfaces

| Service/Model | File | Status |
|---------------|------|--------|
| `Esp32RobotCommunication.requestInspection()` | `lib/services/esp32_robot_communication.dart` | Implemented |
| `Esp32RobotCommunication.getInspectionStatus()` | `lib/services/esp32_robot_communication.dart` | Implemented |
| `SimulatorRobotCommunication.requestInspection()` | `lib/services/simulator_robot_communication.dart` | Implemented |
| `SimulatorRobotCommunication.getInspectionStatus()` | `lib/services/simulator_robot_communication.dart` | Implemented |
| `InspectionResult` | `lib/services/robot_communication_interface.dart` | Implemented |
| `InspectionStatus` | `lib/services/robot_communication_interface.dart` | Implemented |
| `InspectionError` | `lib/services/robot_communication_interface.dart` | Implemented |
| `PredictionResponse` | `lib/models/prediction_response.dart` | Implemented |
| `HistoryService` | `lib/services/history_service.dart` | Implemented (with duplicate prevention) |

---

## 7. Communication Requirements and Integration Dependencies

| Communication | Direction | Protocol | Endpoint | Status |
|---------------|-----------|----------|----------|--------|
| Flutter → ESP-12E | Outbound | HTTP | `POST /api/v1/inspection/start` | Interface defined, not implemented |
| Flutter → ESP-12E | Outbound | HTTP | `GET /api/v1/inspection/status` | Interface defined, not implemented |
| ESP32-CAM → ESP-12E | Outbound | HTTP | `POST /api/v1/inspection/result` | Firmware responsibility |
| ESP32-CAM → Flask | Outbound | HTTP multipart | `POST /api/predict` | Firmware responsibility |

**Note:** ESP-12E inspection endpoints are firmware responsibility. Flutter only consumes them.

---

## 8. Data Storage and History Requirements

| Requirement | Description |
|-------------|-------------|
| Save robot predictions | `HistoryService.savePrediction(source: 'robot')` on successful inspection |
| Fields preserved | label, confidence, provider, isUncertain |
| Duplicate prevention | Skip if most recent entry identical (label, confidence, provider, uncertainty, source, no image) |
| Failed inspections | NOT stored as successful predictions |

---

## 9. Error Handling and Safety Requirements

| ID | Requirement |
|----|-------------|
| E4-01 | `InspectionError` thrown when inspection communication fails |
| E4-02 | Communication errors displayed to user |
| E4-03 | Timeout errors displayed to user |
| E4-04 | Failed inspections not stored as successful predictions |
| E4-05 | Duplicate prevention avoids duplicate history records |
| E4-06 | Manual diagnosis workflow preserved |

---

## 10. Detailed Implementation Tasks

| Task | Description | File(s) |
|------|-------------|---------|
| T4-1 | Implement `Esp32RobotCommunication.requestInspection()` | `lib/services/esp32_robot_communication.dart` |
| T4-2 | Implement `Esp32RobotCommunication.getInspectionStatus()` | `lib/services/esp32_robot_communication.dart` |
| T4-3 | Implement `SimulatorRobotCommunication.requestInspection()` | `lib/services/simulator_robot_communication.dart` |
| T4-4 | Implement `SimulatorRobotCommunication.getInspectionStatus()` | `lib/services/simulator_robot_communication.dart` |
| T4-5 | Implement inspection request UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| T4-6 | Implement inspection status display | `lib/screens/robot_drone_monitoring_screen.dart` |
| T4-7 | Implement prediction result display | `lib/screens/robot_drone_monitoring_screen.dart` |
| T4-8 | Implement error display | `lib/screens/robot_drone_monitoring_screen.dart` |
| T4-9 | Wire `HistoryService.savePrediction(source: 'robot')` | `lib/screens/robot_drone_monitoring_screen.dart` |
| T4-10 | Add service and widget tests | `test/services/`, `test/screens/` |

---

## 11. Testing Requirements

| Test Type | Description | File(s) |
|-----------|-------------|---------|
| Service tests | `Esp32RobotCommunication` inspection request | `test/services/esp32_robot_communication_test.dart` |
| Service tests | `Esp32RobotCommunication` inspection status | `test/services/esp32_robot_communication_test.dart` |
| Service tests | `SimulatorRobotCommunication` inspection methods | `test/services/simulator_robot_communication_test.dart` |
| Widget tests | Inspection UI rendering | `test/screens/robot_drone_monitoring_screen_test.dart` |
| Service tests | `RobotAutonomyService` inspection workflow | `test/services/robot_autonomy_service_test.dart` |

---

## 12. Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| A4-01 | `requestInspection()` returns inspection ID | `InspectionResult.inspectionId != null` |
| A4-02 | Duplicate inspection rejected | ESP-12E returns rejection while inspection active |
| A4-03 | Status polling returns current state | `getInspectionStatus()` returns `InspectionStatus` |
| A4-04 | State display shows all states | idle, requested, capturing, predicting, completed, failed, error |
| A4-05 | Prediction fields displayed | Label, confidence, provider, uncertainty |
| A4-06 | Robot prediction saved with `source: 'robot'` | `HistoryService` call verified |
| A4-07 | Duplicate prevention works | No duplicate entry on repeated polling |
| A4-08 | Failed inspection not stored | No history entry for failed inspection |
| A4-09 | Errors displayed | Communication errors shown to user |
| A4-10 | `flutter test` passes all related tests | Run `flutter test` |
| A4-11 | `flutter analyze` reports zero new errors | Run `flutter analyze` |

---

## 13. Expected Deliverables

| Deliverable | File(s) |
|-------------|---------|
| `requestInspection()` implementation | `lib/services/esp32_robot_communication.dart` |
| `getInspectionStatus()` implementation | `lib/services/esp32_robot_communication.dart` |
| Simulator inspection methods | `lib/services/simulator_robot_communication.dart` |
| Inspection request UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| Inspection status UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| Prediction result UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| Error handling UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| Tests | `test/services/`, `test/screens/` |

---

## 14. Dependencies

| Type | Dependency |
|------|------------|
| Earlier phases | Phase 1 (Foundation), Phase 3 (Robot Communication) |
| Later phases | Phase 5 (Spraying Supervision) depends on Phase 4 |
| Backend | ESP-12E inspection endpoints (firmware responsibility) |
| Hardware | ESP-12E, ESP32-CAM |

---

## 15. Known Limitations

- ESP-12E inspection endpoints not yet defined by firmware workstream
- Camera pin mapping for ESP32-CAM not verified (hardware-specific)
- No physical hardware validation performed

---

## 16. Completion Report Requirements

Upon Phase 4 implementation, the completion report must include:
- Exact files created/modified
- `flutter test` results (pass/fail count)
- `flutter analyze` results (error count)
- Confirmation that no backend or firmware files were modified
- Confirmation that production repository was untouched
- Confirmation that no Git operations were performed

---

**This document is a planning document only. It does not authorize implementation, dependency installation, code changes, commits, pushes, merges, or any Phase 4 work. Each development phase requires separate explicit owner approval.**

**End of document.**