# AgriScan Flutter — Phase 3: Robot Communication and Movement

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**Flutter project:** `agri_scan_mobile`
**Document type:** Implementation specification
**Status:** Documentation only — not authorized for implementation

---

## 1. Phase Title and Objective

**Title:** Phase 3 — Robot Communication and Movement

**Objective:** Establish Flutter ↔ ESP-12E communication for robot operations: connection management, movement commands (supervised), autonomous start/stop requests, connection status monitoring, emergency stop, reconnection, and error handling. Flutter is strictly supervisory; the ESP-12E owns the autonomous lifecycle and safety.

---

## 2. Scope and Responsibilities

**In scope:**
- `Esp32RobotCommunication` implementation (HTTP REST over Wi-Fi to ESP-12E)
- `SimulatorRobotCommunication` implementation (simulator for development/testing)
- Connection state machine: disconnected → connecting → connected → error
- `startAutonomousMode()` / `stopAutonomousMode()` supervisory requests
- Movement commands: forward, backward, left, right, stop (controller-arbitrated)
- Connection status monitoring and display
- Emergency stop (always available)
- Reconnection logic on network loss
- Error handling: `RobotNotConnectedError`, `CommandRejectedError`, `CommandTimeoutError`, `StreamFailureError`
- Read-only pump status from telemetry (Flutter does not control pump)

**Out of scope:**
- Manual AI diagnosis (Phase 2)
- Inspection coordination (Phase 4)
- Spraying supervision (Phase 5)
- Telemetry system monitoring (Phase 6)
- Backend endpoint creation (ESP-12E endpoints are firmware responsibility)
- Physical hardware integration (ESP-12E firmware is separate workstream)

---

## 3. Detailed Functional Requirements

| ID | Requirement | Description |
|----|-------------|-------------|
| F3-01 | Connection | `connect()` establishes HTTP connection to ESP-12E |
| F3-02 | Disconnection | `disconnect()` terminates Flutter↔ESP-12E channel (does not stop controller-owned autonomous operation) |
| F3-03 | Connection check | `isConnected()` returns current connection status |
| F3-04 | Autonomous start | `startAutonomousMode()` sends supervisory request to ESP-12E |
| F3-05 | Autonomous stop | `stopAutonomousMode()` sends supervisory request to ESP-12E |
| F3-06 | Movement commands | `sendMovementCommand(direction)` sends supervised movement command |
| F3-07 | Movement rejection | Controller rejects non-stop movement while inspection active; stop always available |
| F3-08 | Telemetry | `subscribeToTelemetry()` streams `RobotTelemetry` updates |
| F3-09 | Disease events | `subscribeToDiseaseEvents()` streams `DiseaseEvent` updates |
| F3-10 | Emergency stop | Always available when connected; sends `stop` command |
| F3-11 | Reconnection | Automatic reconnection after network loss |
| F3-12 | Pump status | Read-only display from telemetry; Flutter does not control pump |
| F3-13 | Error handling | Typed errors for connection, rejection, timeout, stream failure |

---

## 4. Technical and Architectural Requirements

| ID | Requirement | Description |
|----|-------------|-------------|
| T3-01 | Interface | `RobotCommunicationInterface` abstract class (already defined) |
| T3-02 | Implementation 1 | `Esp32RobotCommunication` — HTTP REST over Wi-Fi |
| T3-03 | Implementation 2 | `SimulatorRobotCommunication` — simulator for development/testing |
| T3-04 | Protocol | HTTP REST (protocol decision pending owner approval) |
| T3-05 | ESP-12E endpoints | `GET /api/v1/robot/status`, `POST /api/v1/robot/autonomy/start`, `POST /api/v1/robot/autonomy/stop` |
| T3-06 | App wiring | `AgriScanHome(esp32BaseUrl: ...)` — when provided uses `Esp32RobotCommunication`, otherwise falls back to `SimulatorRobotCommunication` |
| T3-07 | Nullable telemetry fields | `batteryLevel`, `pumpState`, `leftMotorActive`, `rightMotorActive`, `lastInspectionLocation` are nullable when not available |
| T3-08 | No simulated hardware data | Telemetry readings must come from real telemetry or be explicitly marked as simulated |

---

## 5. Required Flutter Screens and UI Components

| Component | File | Status |
|-----------|------|--------|
| Robot/drone monitoring screen | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Connection status display | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Movement controls | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Emergency stop button | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| Pump status card | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented (read-only telemetry) |

---

## 6. Required Services, Models, and Interfaces

| Service/Model | File | Status |
|---------------|------|--------|
| `Esp32RobotCommunication` | `lib/services/esp32_robot_communication.dart` | Implemented |
| `SimulatorRobotCommunication` | `lib/services/simulator_robot_communication.dart` | Implemented |
| `RobotCommunicationInterface` | `lib/services/robot_communication_interface.dart` | Implemented |
| `RobotController` | `lib/services/robot_controller.dart` | Implemented |
| `CommandResponse` | `lib/services/robot_communication_interface.dart` | Implemented |
| `RobotTelemetry` | `lib/services/robot_communication_interface.dart` | Implemented |
| `MovementDirection` | `lib/services/robot_communication_interface.dart` | Implemented |
| Error classes | `lib/services/robot_communication_interface.dart` | Implemented |

---

## 7. Communication Requirements and Integration Dependencies

| Communication | Direction | Protocol | Endpoint | Status |
|---------------|-----------|----------|----------|--------|
| Flutter → ESP-12E | Outbound | HTTP (future) | `GET /api/v1/robot/status` | Interface defined, not implemented |
| Flutter → ESP-12E | Outbound | HTTP (future) | `POST /api/v1/robot/autonomy/start` | Interface defined, not implemented |
| Flutter → ESP-12E | Outbound | HTTP (future) | `POST /api/v1/robot/autonomy/stop` | Interface defined, not implemented |
| ESP-12E → Flutter | Inbound | HTTP (future) | Telemetry stream | Interface defined, not implemented |

**Protocol decision required:** The final physical communication protocol between Flutter and ESP-12E is not selected. Options: direct ESP-12E Wi-Fi HTTP, direct ESP-12E Wi-Fi WebSocket, Flask-mediated communication.

---

## 8. Data Storage and History Requirements

| Requirement | Description |
|-------------|-------------|
| None specific to Phase 3 | No history storage for movement commands or connection status |
| Telemetry not persisted | Telemetry is real-time only, not stored locally |

---

## 9. Error Handling and Safety Requirements

| ID | Requirement |
|----|-------------|
| E3-01 | `RobotNotConnectedError` thrown when command sent while disconnected |
| E3-02 | `CommandRejectedError` thrown when controller rejects command |
| E3-03 | `CommandTimeoutError` thrown when command exceeds timeout |
| E3-04 | `StreamFailureError` thrown when telemetry/disease-event stream fails |
| E3-05 | Emergency stop always available when connected |
| E3-06 | Controller rejects non-stop movement while inspection active |
| E3-07 | Stop command always available as safety operation |
| E3-08 | No automatic movement resumption after reconnection |
| E3-09 | Flutter cannot bypass controller safety |
| E3-10 | Telemetry poll failures are non-fatal; last known state preserved |

---

## 10. Detailed Implementation Tasks

| Task | Description | File(s) | Status |
|------|-------------|---------|--------|
| T3-1 | Complete `Esp32RobotCommunication` HTTP implementation | `lib/services/esp32_robot_communication.dart` | Implemented |
| T3-2 | Complete `SimulatorRobotCommunication` implementation | `lib/services/simulator_robot_communication.dart` | Implemented |
| T3-3 | Implement connection state machine | `lib/services/esp32_robot_communication.dart` | Implemented |
| T3-4 | Implement movement command methods | `lib/services/esp32_robot_communication.dart` | Implemented |
| T3-5 | Implement autonomous start/stop methods | `lib/services/esp32_robot_communication.dart` | Implemented |
| T3-6 | Implement telemetry stream | `lib/services/esp32_robot_communication.dart` | Implemented |
| T3-7 | Implement disease event stream | `lib/services/esp32_robot_communication.dart` | Implemented |
| T3-8 | Implement error handling classes | `lib/services/robot_communication_interface.dart` | Implemented |
| T3-9 | Implement connection status UI | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| T3-10 | Implement movement control UI | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| T3-11 | Implement emergency stop UI | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| T3-12 | Implement pump status display (read-only) | `lib/screens/robot_drone_monitoring_screen.dart` | Implemented |
| T3-13 | Add widget and service tests | `test/screens/`, `test/services/` | Implemented |

---

## 11. Testing Requirements

| Test Type | Description | File(s) |
|-----------|-------------|---------|
| Service tests | `Esp32RobotCommunication` connect/disconnect/isConnected | `test/services/esp32_robot_communication_test.dart` |
| Service tests | `Esp32RobotCommunication` start/stop autonomous mode | `test/services/esp32_robot_communication_test.dart` |
| Service tests | `Esp32RobotCommunication` movement commands | `test/services/esp32_robot_communication_test.dart` |
| Service tests | `SimulatorRobotCommunication` connection lifecycle | `test/services/simulator_robot_communication_test.dart` |
| Service tests | `SimulatorRobotCommunication` autonomous mode | `test/services/simulator_robot_communication_test.dart` |
| Service tests | `SimulatorRobotCommunication` disease events | `test/services/simulator_robot_communication_test.dart` |
| Service tests | `SimulatorRobotCommunication` pump state | `test/services/simulator_robot_communication_test.dart` |
| Widget tests | Robot/drone monitoring screen rendering | `test/screens/robot_drone_monitoring_screen_test.dart` |

---

## 12. Acceptance Criteria

| # | Criterion | Verification |
|---|-----------|--------------|
| A3-01 | `connect()` establishes connection | `isConnected()` returns `true` |
| A3-02 | `disconnect()` terminates connection | `isConnected()` returns `false` |
| A3-03 | `startAutonomousMode()` sends request | Controller accepts (200 OK) |
| A3-04 | `stopAutonomousMode()` sends request | Controller accepts (200 OK) |
| A3-05 | Movement command accepted | `CommandResponse.status == "accepted"` |
| A3-06 | Movement rejected during inspection | Controller returns rejection; stop still available |
| A3-07 | Emergency stop available | Stop command always accepted |
| A3-08 | Connection lost detected | `connectionStatus` transitions to `"error"` |
| A3-09 | Reconnection works | `connect()` succeeds after loss |
| A3-10 | Pump status read-only | Flutter displays pump state but cannot control |
| A3-11 | `flutter test` passes all related tests | Run `flutter test` |
| A3-12 | `flutter analyze` reports zero new errors | Run `flutter analyze` |

---

## 13. Expected Deliverables

| Deliverable | File(s) |
|-------------|---------|
| `Esp32RobotCommunication` | `lib/services/esp32_robot_communication.dart` |
| `SimulatorRobotCommunication` | `lib/services/simulator_robot_communication.dart` |
| Connection state machine | `lib/services/esp32_robot_communication.dart` |
| Movement command implementation | `lib/services/esp32_robot_communication.dart` |
| Autonomous start/stop | `lib/services/esp32_robot_communication.dart` |
| Telemetry stream | `lib/services/esp32_robot_communication.dart` |
| Disease event stream | `lib/services/esp32_robot_communication.dart` |
| Error classes | `lib/services/robot_communication_interface.dart` |
| Robot monitoring UI | `lib/screens/robot_drone_monitoring_screen.dart` |
| Tests | `test/services/`, `test/screens/` |

---

## 14. Dependencies

| Type | Dependency |
|------|------------|
| Earlier phases | Phase 1 (Foundation and Architecture) |
| Later phases | Phase 4 (Automatic Inspection) depends on Phase 3 |
| Backend | ESP-12E REST endpoints (firmware responsibility, not yet defined) |
| Hardware | ESP-12E on same Wi-Fi network |

---

## 15. Known Limitations

- Movement commands implemented via `POST /api/v1/robot/movement/{direction}` (firmware-dependent)
- Pump state shown as `null` in telemetry when not reported by hardware (to be implemented)
- Disease events not yet implemented (deferred to Phase 6)
- Battery telemetry not yet implemented (to be implemented)
- Protocol not selected for physical hardware

---

## 16. Completion Report Requirements

Upon Phase 3 implementation, the completion report must include:
- Exact files created/modified
- `flutter test` results (pass/fail count)
- `flutter analyze` results (error count)
- Confirmation that no backend or firmware files were modified
- Confirmation that production repository was untouched
- Confirmation that no Git operations were performed

---

**This document is a planning document only. It does not authorize implementation, dependency installation, code changes, commits, pushes, merges, or any Phase 3 work. Each development phase requires separate explicit owner approval.**

**End of document.**