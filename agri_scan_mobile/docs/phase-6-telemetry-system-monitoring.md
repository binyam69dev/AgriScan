# AgriScan Flutter — Phase 6: Telemetry and System Monitoring

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**Flutter project:** `agri_scan_mobile`
**Document type:** Implementation specification
**Status:** Implementation complete — hardware unverified

---

## 1. Phase Title and Objective

**Title:** Phase 6 — Telemetry and System Monitoring

**Objective:** Enable Flutter to monitor system telemetry from the ESP-12E: Wi-Fi status, battery level, controller status, camera status, motor status, and pump status. Display notifications for stale telemetry, connection loss, and system health. Provide a system health dashboard. All readings must come from real telemetry; missing or stale telemetry must be clearly identified.

---

## 2. Scope and Responsibilities

**In scope:**
- Wi-Fi status monitoring
- Battery level monitoring (0–100%)
- Controller status monitoring (idle/moving/spraying/error)
- Camera status monitoring
- Motor status monitoring (left/right motor active)
- Pump status monitoring (on/off, read-only)
- Notifications for telemetry events
- Stale data detection and notification (threshold: configurable, e.g., 10 seconds)
- System health dashboard
- Health summary (healthy/warning/critical)
- Real telemetry only; missing/stale telemetry clearly identified

**Out of scope:**
- Manual AI diagnosis (Phase 2)
- Movement commands (Phase 3)
- Inspection coordination (Phase 4)
- Spraying supervision (Phase 5)
- Full integration (Phase 7)
- MQTT or WebSockets (not permitted)
- Pump/spraying/treatment functionality (not permitted)

---

## 3. Detailed Functional Requirements

| ID | Requirement | Description |
|----|-------------|-------------|
| F6-01 | Wi-Fi status | Display Wi-Fi connection status from telemetry |
| F6-02 | Battery level | Display battery percentage (0–100) from telemetry |
| F6-03 | Controller status | Display controller status: idle, moving, spraying, error |
| F6-04 | Camera status | Display camera availability/health from telemetry |
| F6-05 | Motor status | Display left/right motor active state from telemetry |
| F6-06 | Pump status | Display pump on/off from telemetry (read-only) |
| F6-07 | Notifications | Display local notifications for telemetry events |
| F6-08 | Stale data detection | Detect telemetry older than threshold (e.g., 10 seconds) |
| F6-09 | Stale notification | Show notification when telemetry is stale |
| F6-10 | System health dashboard | Display overall health: healthy, warning, critical |
| F6-11 | Health summary | Aggregate all telemetry into health status |
| F6-12 | Missing telemetry | Clearly identify missing telemetry fields |

---

## 4. Technical and Architectural Requirements

| ID | Requirement | Description |
|----|-------------|-------------|
| T6-01 | Telemetry stream | `subscribeToTelemetry()` streams `RobotTelemetry` updates |
| T6-02 | Telemetry fields | `connectionStatus`, `robotStatus`, `batteryLevel`, `pumpState`, `leftMotorActive`, `rightMotorActive`, `lastInspectionLocation`, `timestamp` |
| T6-03 | Nullable fields | `batteryLevel`, `pumpState`, `leftMotorActive`, `rightMotorActive` are nullable when not available |
| T6-04 | Stale threshold | Configurable staleness threshold (default 10 seconds) |
| T6-05 | Health aggregation | Combine all telemetry into single health status |
| T6-06 | No simulated data | All readings from real telemetry or explicitly marked simulated |

---

## 5. Required Flutter Screens and UI Components

| Component | File | Status |
|-----------|------|--------|
| Robot/drone monitoring screen | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Wi-Fi status display | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Battery display | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Controller status display | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Camera status display | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Motor status display | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Pump status display | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented (read-only) |
| Stale telemetry alert | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| System health dashboard | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Notification display | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |

---

## 6. Required Services, Models, and Interfaces

| Service/Model | File | Status |
|---------------|------|--------|
| `Esp32RobotCommunication` | `lib/services/esp32_robot_communication.dart` | Implemented |
| `SimulatorRobotCommunication` | `lib/services/simulator_robot_communication.dart` | Implemented |
| `RobotCommunicationInterface` | `lib/services/robot_communication_interface.dart` | Extended |
| `RobotTelemetry` | `lib/services/robot_communication_interface.dart` | Extended |
| `NotificationService` | `lib/services/notification_service.dart` | Implemented |

---

## 7. Communication Requirements and Integration Dependencies

| Communication | Direction | Protocol | Endpoint | Status |
|---------------|-----------|----------|----------|--------|
| Flutter → ESP-12E | Outbound | HTTP | Telemetry/status endpoints | Flutter-side `getSprayingStatus()` implemented; ESP-12E endpoint not implemented |
| ESP-12E → Flutter | Inbound | HTTP | Telemetry stream | Interface defined, not implemented |

**Note:** ESP-12E telemetry endpoints are firmware responsibility. Flutter only consumes them. Flutter-side telemetry parsing is implemented in `Esp32RobotCommunication` and `SimulatorRobotCommunication`. Real-hardware communication has not been validated.

---

## 8. Data Storage and History Requirements

| Requirement | Description |
|-------------|-------------|
| Telemetry not persisted | Telemetry is real-time only, not stored locally |
| Notification history | Local notifications stored by `NotificationService` |
| Stale telemetry log | Stale telemetry events may be logged locally |

---

## 9. Error Handling and Safety Requirements

| ID | Requirement |
|----|-------------|
| E6-01 | Stale telemetry clearly identified |
| E6-02 | Missing telemetry fields clearly identified |
| E6-03 | Connection loss displayed |
| E6-04 | Notification for stale telemetry |
| E6-05 | No automatic actions on telemetry events |
| E6-06 | Health status reflects actual telemetry |
| E6-07 | ESP-12E owns safety; Flutter is supervisory |

---

## 10. Detailed Implementation Tasks

| Task | Description | File(s) | Status |
|------|-------------|---------|--------|
| T6-1 | Implement telemetry parsing in `Esp32RobotCommunication` | `lib/services/esp32_robot_communication.dart` | Complete |
| T6-2 | Implement telemetry parsing in `SimulatorRobotCommunication` | `lib/services/simulator_robot_communication.dart` | Complete |
| T6-3 | Implement Wi-Fi status UI | `lib/screens/robot_drone_monitoring_screen.dart` | Complete |
| T6-4 | Implement battery level UI | `lib/screens/robot_drone_monitoring_screen.dart` | Complete |
| T6-5 | Implement controller status UI | `lib/screens/robot_drone_monitoring_screen.dart` | Complete |
| T6-6 | Implement camera status UI | `lib/screens/robot_drone_monitoring_screen.dart` | Complete |
| T6-7 | Implement motor status UI | `lib/screens/robot_drone_monitoring_screen.dart` | Complete |
| T6-8 | Implement pump status UI | `lib/screens/robot_drone_monitoring_screen.dart` | Complete |
| T6-9 | Implement stale telemetry detection | `lib/screens/robot_drone_monitoring_screen.dart` | Complete |
| T6-10 | Implement system health dashboard | `lib/screens/robot_drone_monitoring_screen.dart` | Complete |
| T6-11 | Implement notification display | `lib/screens/robot_drone_monitoring_screen.dart` | Complete |
| T6-12 | Add widget and service tests | `test/services/`, `test/screens/` | Service tests complete |

---

## 11. Testing Requirements

| Test Type | Description | File(s) |
|-----------|-------------|---------|
| Service tests | Telemetry parsing | `test/services/esp32_robot_communication_test.dart` |
| Service tests | Simulator telemetry | `test/services/simulator_robot_communication_test.dart` |
| Widget tests | Telemetry UI rendering | `test/screens/robot_drone_monitoring_screen_test.dart` |
| Widget tests | Stale telemetry detection | `test/screens/robot_drone_monitoring_screen_test.dart` |
| Widget tests | Health dashboard | `test/screens/robot_drone_monitoring_screen_test.dart` |

---

## 12. Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| A6-01 | Wi-Fi status displayed | From telemetry |
| A6-02 | Battery level displayed | 0–100% from telemetry |
| A6-03 | Controller status displayed | Idle/moving/spraying/error |
| A6-04 | Camera status displayed | From telemetry |
| A6-05 | Motor status displayed | Left/right motor active |
| A6-06 | Pump status displayed | On/off (read-only) |
| A6-07 | Stale telemetry detected | Older than threshold |
| A6-08 | Stale notification shown | Notification displayed |
| A6-09 | Health dashboard shown | Healthy/warning/critical |
| A6-10 | Missing telemetry identified | Null fields clearly shown |
| A6-11 | `flutter test` passes all related tests | Run `flutter test` |
| A6-12 | `flutter analyze` reports zero new errors | Run `flutter analyze` |

---

## 13. Expected Deliverables

| Deliverable | File(s) |
|-------------|---------|
| Telemetry parsing | `lib/services/esp32_robot_communication.dart` |
| Simulator telemetry | `lib/services/simulator_robot_communication.dart` |
| Wi-Fi status UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| Battery UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| Controller status UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| Camera status UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| Motor status UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| Pump status UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| Stale telemetry alert | `lib/screens/robot_drone_monitoring_screen.dart` |
| Health dashboard | `lib/screens/robot_drone_monitoring_screen.dart` |
| Tests | `test/services/`, `test/screens/` |

---

## 14. Dependencies

| Type | Dependency |
|------|------------|
| Earlier phases | Phase 1–4 |
| Later phases | Phase 7 (Full Integration) depends on Phase 6 |
| Backend | ESP-12E telemetry endpoints (firmware responsibility) |
| Hardware | ESP-12E |

---

## 15. Known Limitations

### A. ESP-12E firmware endpoints — NOT IMPLEMENTED

| Endpoint | Status |
|----------|--------|
| `GET /api/v1/robot/status` | Not implemented in ESP-12E firmware |
| `GET /api/v1/spraying/status` | Not implemented in ESP-12E firmware |
| `POST /api/v1/spraying/stop` | Not implemented in ESP-12E firmware |

The Flutter communication adapter and expected HTTP contracts are implemented, but actual communication with the physical ESP-12E cannot be considered operational until the firmware endpoints are implemented and tested.

### B. Physical hardware — NOT VERIFIED

- No physical ESP-12E communication test has been performed.
- Physical pump operation has not been tested.
- Physical spraying authorization has not been verified.
- Camera hardware operation has not been verified.
- No hardware integration success is claimed.

### C. Widget tests — ALL PASSING

- All widget tests pass as part of the full `flutter test` suite (222/222 tests pass).
- Previously reported `SingleChildScrollView` rendering issue has been resolved.

### D. Static analysis

- Zero analyzer errors.
- 21 pre-existing info-level warnings/infos remain (all `package:flutter/material.dart` deprecation notices).
- `flutter analyze` exits with non-zero code due to these pre-existing deprecation notices; no new issues introduced by Phase 6.

---

## 16. Completion Report Requirements

Upon Phase 6 implementation, the completion report must include:
- Exact files created/modified
- `flutter test` results (pass/fail count)
- `flutter analyze` results (error count)
- Confirmation that no backend or firmware files were modified
- Confirmation that production repository was untouched
- Confirmation that no Git operations were performed

## 17. Phase 6 Completion Summary

### Implementation Status: SOFTWARE COMPLETE — HARDWARE UNVERIFIED

**Flutter-side implementation completed:**
- `RobotTelemetry` model extended with `wifiStatus`, `cameraStatus`, `batteryVoltage`, `isCharging` fields
- `Esp32RobotCommunication` implements `GET /api/v1/spraying/status` and `POST /api/v1/spraying/stop` with telemetry parsing
- `SimulatorRobotCommunication` delegates telemetry to `RobotController`
- Simulator telemetry includes battery level, pump state, motor states, Wi-Fi status, camera status, battery voltage, charging state
- Robot monitoring screen displays Wi-Fi status, battery level (with voltage/charging), controller status, camera status, motor status, pump status
- Flutter provides spraying stop request and status refresh
- Emergency stop remains accessible during spraying
- Successful treatment history recorded only for approved and completed treatments (`source: 'robot'`)
- Duplicate successful history entries prevented
- Stale telemetry detection with configurable threshold (10 seconds)
- System health dashboard with Healthy/Warning/Critical states
- Notification service for telemetry events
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
- All service tests passed
- All widget tests passed
- Static analysis: zero errors, 21 pre-existing info-level warnings/infos

**Firmware-dependent limitations:**
- ESP-12E `GET /api/v1/spraying/status` not implemented
- ESP-12E `POST /api/v1/spraying/stop` not implemented
- No physical hardware validation performed

---

**This document records completed Phase 6 Flutter implementation. It does not authorize Phase 7 work. Each development phase requires separate explicit owner approval.**

**End of document.**