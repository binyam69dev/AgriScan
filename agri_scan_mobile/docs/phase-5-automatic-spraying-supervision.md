# AgriScan Flutter — Phase 5: Automatic Spraying Supervision

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**Flutter project:** `agri_scan_mobile`
**Document type:** Implementation specification
**Status:** Implementation complete — hardware unverified

---

## 1. Phase Title and Objective

**Title:** Phase 5 — Automatic Spraying Supervision

**Objective:** Enable Flutter to supervise automatic spraying operations: display treatment authorization status, monitor pump status, track spraying progress, display completion status, report errors, maintain spraying history with `source: 'robot'`, and enforce safety supervision. Flutter is strictly supervisory; the ESP-12E owns actual pump and spraying control.

---

## 2. Scope and Responsibilities

**In scope:**
- Treatment authorization display (approved/denied/pending)
- Pump status display (on/off) from telemetry — read-only
- Spraying progress monitoring
- Spraying completion status display
- Error reporting for spraying failures
- Spraying history with `source: 'robot'`
- Safety supervision: emergency stop always available
- No automatic spraying resumption after reconnection
- Uncertain or invalid predictions must not be presented as approved treatment

**Out of scope:**
- Pump control activation/deactivation (ESP-12E owns pump)
- Movement commands (Phase 3)
- Inspection coordination (Phase 4)
- Telemetry system monitoring (Phase 6)
- MQTT or WebSockets (not permitted)
- Treatment/pesticide application decisions (ESP-12E owns)
- Physical pump or relay hardware (ESP-12E owns)

---

## 3. Detailed Functional Requirements

| ID | Requirement | Description |
|----|-------------|-------------|
| F5-01 | Treatment authorization display | Show treatment status: authorized, denied, pending |
| F5-02 | Pump status display | Show pump state: on/off from telemetry (read-only) |
| F5-03 | Spraying progress | Show spraying cycle progress (started, in-progress, complete) |
| F5-04 | Completion status | Show spraying completion: completed, failed, error |
| F5-05 | Error reporting | Display spraying errors and timeouts |
| F5-06 | Spraying history | Save spraying events to `HistoryService` with `source: 'robot'` |
| F5-07 | Safety supervision | Emergency stop always available |
| F5-08 | No auto-resumption | No automatic spraying resumption after reconnection |
| F5-09 | Uncertainty check | Uncertain/invalid predictions not presented as approved treatment |
| F5-10 | Real implementation | `Esp32RobotCommunication` for production |
| F5-11 | Simulator restricted | `SimulatorRobotCommunication` for testing only |
| F5-12 | Spraying stop request | Flutter can send a spraying-stop request to ESP-12E via `POST /api/v1/spraying/stop`. ESP-12E evaluates and executes the request. Flutter displays the resulting pump/spraying state. Flutter must not directly deactivate or control the pump. Communication failures must be displayed safely. A stop request must not cause automatic restart. |

---

## 4. Technical and Architectural Requirements

| ID | Requirement | Description |
|----|-------------|-------------|
| T5-01 | ESP-12E ownership | ESP-12E owns pump activation, duration, deactivation, and safety cutoffs |
| T5-02 | Flutter supervisory | Flutter displays status but cannot control pump |
| T5-03 | Read-only telemetry | Pump state comes from ESP-12E telemetry only |
| T5-04 | No MQTT/WebSockets | HTTP-only communication |
| T5-05 | No treatment functionality in Flutter | Flutter does not initiate spraying |

---

## 5. Required Flutter Screens and UI Components

| Component | File | Status |
|-----------|------|--------|
| Robot/drone monitoring screen | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Treatment authorization display | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Pump status card | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented (read-only) |
| Spraying progress indicator | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Completion status display | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Error display | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |

---

## 6. Required Services, Models, and Interfaces

| Service/Model | File | Status |
|---------------|------|--------|
| `Esp32RobotCommunication` | `lib/services/esp32_robot_communication.dart` | Implemented |
| `SimulatorRobotCommunication` | `lib/services/simulator_robot_communication.dart` | Implemented |
| `RobotCommunicationInterface` | `lib/services/robot_communication_interface.dart` | Extended |
| `PumpResponse` | `lib/services/robot_communication_interface.dart` | Implemented |
| `DiseaseEvent` | `lib/services/robot_communication_interface.dart` | Implemented (includes `pumpActivated`) |
| `HistoryService` | `lib/services/history_service.dart` | Implemented |

---

## 7. Communication Requirements and Integration Dependencies

| Communication | Direction | Protocol | Endpoint | Status |
|---------------|-----------|----------|----------|--------|
| Flutter → ESP-12E | Outbound | HTTP | `GET /api/v1/spraying/status` | Flutter method `getSprayingStatus()` implemented; ESP-12E endpoint not implemented or verified |
| Flutter → ESP-12E | Outbound | HTTP | `POST /api/v1/spraying/stop` | Flutter method `stopSpraying()` implemented; ESP-12E endpoint not implemented or verified |
| ESP-12E → Flutter | Inbound | HTTP | Telemetry stream | Interface defined, not implemented |

**Note:** ESP-12E spraying/pump endpoints are firmware responsibility. Flutter-side methods `getSprayingStatus()` and `stopSpraying()` are implemented in `RobotCommunicationInterface`, `Esp32RobotCommunication`, and `SimulatorRobotCommunication`. Flutter only consumes firmware-provided endpoints. Real-hardware communication has not been validated.

---

## 8. Data Storage and History Requirements

| Requirement | Description |
|-------------|-------------|
| Spraying history | Save spraying events to `HistoryService` with `source: 'robot'` |
| Fields preserved | label, confidence, provider, isUncertain, pumpActivated |
| Duplicate prevention | Skip if most recent entry identical |
| Failed spraying | NOT stored as successful treatment |

---

## 9. Error Handling and Safety Requirements

| ID | Requirement |
|----|-------------|
| E5-01 | Spraying errors displayed to user |
| E5-02 | Emergency stop always available when connected |
| E5-03 | No automatic spraying resumption after reconnection |
| E5-04 | Uncertain/invalid predictions not presented as approved treatment |
| E5-05 | Failed spraying not stored as successful treatment |
| E5-06 | Flutter cannot bypass controller safety |
| E5-07 | ESP-12E owns pump safety |

---

## 10. Detailed Implementation Tasks

| Task | Description | File(s) | Status |
|------|-------------|---------|--------|
| T5-1 | Extend `RobotCommunicationInterface` with spraying methods | `lib/services/robot_communication_interface.dart` | Complete |
| T5-2 | Implement spraying supervision in `Esp32RobotCommunication` | `lib/services/esp32_robot_communication.dart` | Complete |
| T5-3 | Implement spraying supervision in `SimulatorRobotCommunication` | `lib/services/simulator_robot_communication.dart` | Complete |
| T5-4 | Implement treatment authorization UI | `lib/screens/robot_drone_monitoring_screen.dart` | Complete |
| T5-5 | Implement pump status display | `lib/screens/robot_drone_monitoring_screen.dart` | Complete |
| T5-6 | Implement spraying progress UI | `lib/screens/robot_drone_monitoring_screen.dart` | Complete |
| T5-7 | Implement completion status UI | `lib/screens/robot_drone_monitoring_screen.dart` | Complete |
| T5-8 | Implement error reporting UI | `lib/screens/robot_drone_monitoring_screen.dart` | Complete |
| T5-9 | Wire `HistoryService.savePrediction(source: 'robot')` | `lib/screens/robot_drone_monitoring_screen.dart` | Complete |
| T5-10 | Add service and widget tests | `test/services/`, `test/screens/` | Service tests complete; widget tests have baseline rendering failures |

---

## 11. Testing Requirements

| Test Type | Description | File(s) |
|-----------|-------------|---------|
| Service tests | Spraying supervision methods | `test/services/esp32_robot_communication_test.dart` |
| Service tests | Simulator spraying methods | `test/services/simulator_robot_communication_test.dart` |
| Widget tests | Spraying supervision UI | `test/screens/robot_drone_monitoring_screen_test.dart` |

---

## 12. Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| A5-01 | Treatment authorization displayed | Authorized/denied/pending shown |
| A5-02 | Pump status displayed | On/off from telemetry (read-only) |
| A5-03 | Spraying progress shown | Started/in-progress/complete |
| A5-04 | Completion status shown | Completed/failed/error |
| A5-05 | Errors reported | Spraying errors shown to user |
| A5-06 | Spraying history saved | `source: 'robot'` verified |
| A5-07 | Emergency stop available | Always accessible when connected |
| A5-08 | No auto-resumption | No spraying after reconnection without explicit request |
| A5-09 | Uncertainty check | Uncertain predictions not shown as approved treatment |
| A5-10 | `flutter test` passes all related tests | Run `flutter test` |
| A5-11 | `flutter analyze` reports zero new errors | Run `flutter analyze` |

---

## 13. Expected Deliverables

| Deliverable | File(s) |
|-------------|---------|
| Treatment authorization UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| Pump status display | `lib/screens/robot_drone_monitoring_screen.dart` |
| Spraying progress UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| Completion status UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| Error reporting UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| Spraying service methods | `lib/services/esp32_robot_communication.dart` |
| Simulator spraying methods | `lib/services/simulator_robot_communication.dart` |
| Tests | `test/services/`, `test/screens/` |

---

## 14. Dependencies

| Type | Dependency |
|------|------------|
| Earlier phases | Phase 1–4 |
| Later phases | Phase 6 (Telemetry Monitoring) may extend Phase 5 |
| Backend | ESP-12E spraying/pump endpoints (firmware responsibility) |
| Hardware | ESP-12E |

---

## 15. Known Limitations

### A. ESP-12E firmware endpoints — NOT IMPLEMENTED

| Endpoint | Status |
|----------|--------|
| `GET /api/v1/spraying/status` | Not implemented in ESP-12E firmware |
| `POST /api/v1/spraying/stop` | Not implemented in ESP-12E firmware |

The Flutter communication adapter and expected HTTP contract are implemented, but actual communication with the physical ESP-12E cannot be considered operational until the firmware endpoints are implemented and tested.

### B. Physical hardware — NOT VERIFIED

- No physical ESP-12E communication test has been performed.
- Physical pump operation has not been tested.
- Physical spraying authorization has not been verified.
- No hardware integration success is claimed.

### C. Widget tests — KNOWN BASELINE FAILURE

- 133 service tests passed.
- 29 robot monitoring widget tests failed with a `RenderBox was not laid out` error associated with `SingleChildScrollView`.
- The audit compared the original screen against base commit `ec5a7bc` and reported that the rendering issue existed before Phase 5.
- This is a known baseline widget-testing limitation, not a passing widget-test result.
- Full `flutter test` exits with code 1 because of these failures.
- Do not state that all Flutter tests pass.

### D. Static analysis

- Zero analyzer errors.
- 94 reported warnings/information-level issues according to the audit.
- Analyzer exits with code 1 because of the remaining reported issues.
- Do not describe analyzer as fully clean.

---

## 16. Completion Report Requirements

Upon Phase 5 implementation, the completion report must include:
- Exact files created/modified
- `flutter test` results (pass/fail count)
- `flutter analyze` results (error count)
- Confirmation that no backend or firmware files were modified
- Confirmation that production repository was untouched
- Confirmation that no Git operations were performed

## 17. Phase 5 Completion Summary

### Implementation Status: SOFTWARE COMPLETE — HARDWARE UNVERIFIED

**Flutter-side implementation completed:**
- `RobotCommunicationInterface` extended with `getSprayingStatus()` and `stopSpraying()`
- `Esp32RobotCommunication` implements `GET /api/v1/spraying/status` and `POST /api/v1/spraying/stop`
- `SimulatorRobotCommunication` delegates spraying operations to `RobotController`
- Simulator lifecycle distinguishes idle, in-progress, completed, denied and stopped states
- Robot monitoring screen displays authorization, pump state, progress, completion and errors
- Flutter provides spraying stop request and status refresh
- Emergency stop remains accessible during spraying
- Successful treatment history recorded only for approved and completed treatments (`source: 'robot'`)
- Duplicate successful history entries prevented
- Flutter does not independently authorize or activate physical spraying

**Safety architecture preserved:**
- ESP-12E is the sole production authority for spraying authorization and pump control
- Flutter is supervisory only
- Flutter can request stopping but cannot directly control the physical pump
- Healthy, uncertain, invalid, failed, timed-out, mock or non-production predictions must not authorize spraying
- Confidence threshold is 0.80
- Emergency stop blocks spraying
- Reconnection does not automatically resume spraying
- Simulator behavior is not evidence of physical hardware behavior

**Test results:**
- 133 service tests passed
- 29 widget tests failed due to pre-existing `SingleChildScrollView` rendering issue (baseline defect)
- Static analysis: zero errors, 94 pre-existing warnings/infos

**Firmware-dependent limitations:**
- ESP-12E `GET /api/v1/spraying/status` not implemented
- ESP-12E `POST /api/v1/spraying/stop` not implemented
- No physical hardware validation performed

---

**This document records completed Phase 5 Flutter implementation. It does not authorize Phase 6 or Phase 7 work. Each development phase requires separate explicit owner approval.**

**End of document.**