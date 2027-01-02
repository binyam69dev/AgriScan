# AgriScan Mobile — Phase 7: Flutter Robot Integration Roadmap

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**Flutter project:** `agri_scan_mobile`
**Document type:** Requirements and roadmap specification

## Purpose and Scope

This document outlines the roadmap for adding robot, drone, and camera hardware integration to the AgriScan Flutter mobile application (Phase 7).

The current Flutter mobile application provides a complete smart agriculture UI with:
- Dashboard with environmental status, robot/drone monitoring, live crop view, robot/drone controls, crop health & prediction entry, and notifications
- Crop camera screen with image capture/gallery selection and AI prediction submission
- AI prediction results display (label, confidence, provider, uncertainty)
- Prediction history with local storage
- Robot/drone monitoring UI with live telemetry, health dashboard, emergency stop, spraying supervision, and notification state tracking
- Settings screen with backend URL configuration and persistence
- AgriScan green theme consistent with the AgriScan logo symbol

This document defines how the mobile app will evolve to communicate with AgriScan robot hardware (robot/drone hardware, ESP32-CAM camera, sensors, relay-controlled pumps). It is a **design and requirements document only**. It does not authorize implementation, dependency installation, code changes, commits, pushes, merges, or any Phase 7 work. Each development phase requires separate explicit owner approval.

## Existing Functionality vs. Planned Functionality

### Already Implemented (Flutter Mobile)

| Capability | File(s) |
|------------|---------|
| Camera/gallery image selection | `lib/screens/crop_camera_screen.dart` |
| Image prediction via Flask API `POST /api/predict` | `lib/services/api_service.dart` |
| Prediction results display (label, confidence, provider, uncertainty) | `lib/screens/prediction_results_screen.dart` |
| Local prediction history | `lib/screens/prediction_history_screen.dart` + `lib/services/history_service.dart` |
| Backend URL configuration with persistence | `lib/screens/settings_screen.dart` + `shared_preferences` |
| Robot/drone monitoring UI (simulation-only) | `lib/screens/robot_drone_monitoring_screen.dart` |
| Bottom navigation (Dashboard, Crop Camera, AI Prediction, History, Robot/Drone, Settings) | `lib/app.dart` |

### Planned (Phase 7) — Flutter Responsibilities

| Capability | Description |
|------------|-------------|
| Robot start/stop requests | Flutter requests autonomous robot start/stop via `startAutonomousMode()`/`stopAutonomousMode()`; controller executes autonomously |
| Disease-event and alert notifications | Flutter receives robot-generated disease events and important alerts via `subscribeToDiseaseEvents()`; displays notifications |
| Live robot status and movement monitoring | Flutter displays robot telemetry (status, battery, movement, pump state) via `subscribeToTelemetry()`; displays robot's current operating status |
| Manual crop diagnosis (existing feature) | Flutter user selects an existing image file and submits it to `POST /api/predict`; result saved with `source: 'manual'` |
| Supervised movement commands (permitted, controller-arbitrated) | Flutter sends permitted movement commands when autonomous mode is not active; controller rejects commands during autonomous operation |
| Pump status monitoring (read-only) | Flutter displays pump state read-only from telemetry; Flutter does not control pump activation or deactivation |

## Development Phases

### Phase 1 — Robot Communication Architecture

**Objective:** Define how the Flutter mobile app communicates with ESP32 hardware.

**Deliverables:**
- Communication architecture diagram (Flutter app ↔ Flask backend ↔ ESP32 hardware)
- Communication protocol selection (direct ESP32 Wi-Fi HTTP/WebSocket vs. Flask-mediated)
- Interface contracts between Flutter app and hardware
- Security considerations for device authentication and command integrity

**Dependencies:** None (read-only design phase)

**Exit Gate:** Architecture document approved by project owner

### Phase 2 — ESP32 / ESP32-CAM Connection

**Objective:** Establish connectivity between Flutter app and ESP32 hardware.

**Deliverables:**
- ESP32 Wi-Fi client firmware (connect to same network as Flutter app or Flask backend)
- Flutter service module for device discovery and connection
- Connection state machine (disconnected, connecting, connected, disconnected, error)
- Reconnection logic on network loss

**Dependencies:** Phase 1 architecture approval

**Exit Gate:** Flutter app can detect ESP32 on network and report connection status

### Phase 3 — ESP32-CAM Image Capture and Transfer

**Objective:** Enable Flutter to submit user-selected crop images for AI prediction via the existing `POST /api/predict` endpoint. Autonomous image capture is performed by the simulated ESP32-CAM hardware, not by Flutter.

**Deliverables:**
- Flutter UI for manual crop diagnosis: user selects an existing image file and submits it to `POST /api/predict`
- Flutter displays prediction results (label, confidence, provider, uncertainty)
- Flutter integration with `POST /api/predict` endpoint for manual prediction submission

**Dependencies:** Phase 2 (ESP32 connection)

**Exit Gate:** User can select a crop image file, submit it to `POST /api/predict`, and receive AI prediction results

### Phase 4 — Robot Movement Command Integration

**Objective:** Enable the Flutter app to send movement commands to ESP32 robot hardware.

**Deliverables:**
- ESP32 firmware motor control (forward, backward, left, right, stop)
- ESP32 HTTP/WebSocket command endpoint for movement
- Flutter directional control UI (up, down, left, right, stop buttons)
- Movement command transmission from Flutter to ESP32
- Command acknowledgment and status feedback

**Dependencies:** Phase 2 (ESP32 connection)

**Exit Gate:** User can send movement commands from Flutter app and observe robot movement

### Phase 5 — Pump Status Monitoring

**Objective:** Display pump status in Flutter app. Pump control is performed by the simulated ESP32 firmware autonomously; Flutter is supervisory only.

**Deliverables:**
- Pump status display (on/off, active/idle) via telemetry
- Pump activity LED status monitoring
- Pump duration control is simulator-side only; Flutter does not control pump

**Dependencies:** Phase 2 (ESP32 connection), Phase 6 (movement commands)

**Exit Gate:** Flutter displays pump state (on/off) from simulator telemetry; Flutter does not control pump

### Phase 6 — Robot Status and Telemetry

**Objective:** Display comprehensive robot status and telemetry in the Flutter app.

**Deliverables:**
- Robot status display (idle, moving, spraying, error, disconnected)
- Battery level monitoring
- Movement status (moving forward/backward/turning/stopped)
- Pump status display
- Connection status (connected/disconnected/lost communication)
- Stale telemetry detection and notification
- Robot health summary dashboard

**Dependencies:** Phase 2 (ESP32 connection), Phase 4 (movement commands), Phase 5 (pump control)

**Exit Gate:** User can see complete robot status and telemetry in Flutter app

### Phase 7 — Integration Testing and Readiness

**Objective:** Verify end-to-end functionality of the complete robot integration.

**Deliverables:**
- End-to-end test of ESP32-CAM image capture → Flask prediction → result display
- End-to-end test of robot movement commands from Flutter
- End-to-end test of pump status monitoring from simulator telemetry
- End-to-end test of telemetry display from ESP32 to Flutter
- Connection loss and reconnection testing
- Documentation of integration limitations
- Integration readiness report

**Dependencies:** All previous phases (1–6)

**Exit Gate:** Integration readiness review approved by project owner

**Final phase:** Yes — this is the last phase in the seven-phase roadmap.

## Autonomous Robot Workflow

The AgriScan mobile application is a supervisory interface for the autonomous robot workflow. The robot controller (simulated ESP32 firmware) independently performs the complete inspection workflow. Flutter displays results but does not control the autonomous loop.

1. **Robot moves forward** along the crop row under simulated ESP32 firmware control.
2. **ESP32-CAM captures** a crop image at the current location (simulated).
3. **Simulator submits image** from ESP32-CAM to the AgriScan backend API (`POST /api/predict`) via HTTP multipart upload. Flutter does not submit images autonomously.
4. **AI prediction** is performed by the backend using the trained Keras model (or mock provider).
5. **Prediction result** (`label`, `confidence`, `provider`, `is_uncertain`) is returned to the simulated ESP32-CAM.
6. **Simulator pushes prediction result and disease event** to Flutter via telemetry stream.
7. **If healthy** (confidence above threshold and classified as healthy): Robot continues moving to the next inspection point.
8. **If diseased** (confidence above threshold and classified as diseased, or uncertain): Simulated ESP32 stops the robot immediately.
9. **Simulated ESP32 activates the relay** and turns on the water pump for pesticide spraying.
10. **Pump sprays** for a configured duration (configurable in simulated ESP32 firmware).
11. **Simulated ESP32 stops the pump** and deactivates the relay.
12. **Robot resumes movement** and proceeds to the next inspection point.

### Important Clarifications

- **Autonomous control loop:** The robot movement decision loop (move → scan → predict → spray → move) runs entirely on the ESP32 firmware. The Flutter mobile app is a monitoring and supervisory interface, not the real-time controller.
- **No continuous Flutter connectivity required:** The ESP32 operates autonomously between Flutter app connections. The Flutter app is used for setup, monitoring, manual override, and reviewing results—not for real-time robot control during autonomous operation.
- **No AI retraining:** The existing trained Keras model (`models/best_model.keras`) is sufficient for disease prediction. No model retraining or new training data is required for Phase 7 hardware integration.
- **Safety:** All safety-critical decisions (emergency stop, spray duration limits, movement limits) must be implemented in ESP32 firmware, not in the Flutter app. The Flutter app should never be the sole safety control for pesticide spraying or robot movement.

## Component Responsibilities

| Component | Responsibilities |
|-----------|-----------------|
| **Flutter Mobile App** | Request robot autonomous start/stop; display disease-event and alert notifications; display live robot status and movement telemetry; initiate manual crop diagnosis (user-selected image); display pump status read-only from telemetry |
| **ESP32 / ESP32-CAM Firmware** | Camera capture; Wi-Fi communication; motor control; pump relay control; LED status indicators; button input; telemetry reporting; autonomous operation logic |
| **Flask Backend** | `POST /api/predict` endpoint for image prediction; `GET /api/health` health check; optional robot command/telemetry endpoints (future) |
| **AI Service** | Image preprocessing; AI model inference (Keras or mock); prediction result formatting |
| **Flutter AI Gateway** | Routes image to backend; receives prediction results; displays to user |

## Testing and Acceptance Criteria

| # | Criterion | Verification Method |
|---|-----------|---------------------|
| RQ-01 | Flutter app connects to ESP32 over Wi-Fi | Observe connection status change from "disconnected" to "connected" |
| RQ-02 | Image transfer from ESP32-CAM to Flutter | Observe captured image appears in Flutter app (simulator-side capture) |
| RQ-03 | Image transferred from ESP32-CAM to Flutter | Verify image displays correctly in Flutter UI |
| RQ-04 | Image sent to backend prediction API | Verify `POST /api/predict` receives image and returns prediction |
| RQ-05 | Prediction results displayed in Flutter app | Verify label, confidence, provider, and uncertainty shown |
| RQ-06 | Robot movement commands sent from Flutter | Observe robot moves in response to Flutter directional commands |
| RQ-07 | Robot telemetry displayed in Flutter app | Observe status, battery, and movement status update in UI |
| RQ-08 | Pump status from simulator | Observe pump state (on/off) reflected in UI from simulator telemetry |
| RQ-09 | Pump status displayed in Flutter | Observe pump state (on/off) reflected in UI |
| RQ-10 | Connection loss detection | Disconnect ESP32 Wi-Fi; observe Flutter app shows disconnected state within timeout |
| RQ-11 | Autonomous workflow test | Complete end-to-end: move → scan → predict → spray → move without Flutter intervention |
| RQ-12 | Safety stop test | Trigger emergency stop; observe robot stops immediately and pump deactivates |

## Safety Considerations

| Risk | Mitigation |
|------|------------|
| Unintended robot movement | All movement commands require explicit user confirmation; emergency stop always accessible |
| Unintended pesticide spraying | Pump activation and deactivation belong to the autonomous controller under its safety rules; Flutter displays pump state read-only from telemetry; spray duration limited by controller-side firmware timeout |
| Robot runs away on communication loss | ESP32 firmware implements safe-stop on communication loss |
| False positive disease detection | Human review of prediction results before manual spraying; autonomous spraying requires high confidence threshold |
| Unauthorized access | Wi-Fi network security; device authentication (future phase) |
| Battery depletion | Battery level monitoring and low-battery return-to-home behavior (future phase) |

### Important Safety Statements

- **The Flutter mobile app is a supervisory interface, not a safety-critical controller.** All safety-critical decisions (emergency stop, spray duration limits, movement limits) must be implemented in ESP32 firmware.
- **No real-time control dependency:** The Flutter app must not be required for robot safety. The ESP32 must operate safely and autonomously without Flutter connectivity.
- **Pesticide safety:** Pesticide spraying occurs only within controller-approved autonomous parameters under controller-side safety rules. Flutter displays spraying status read-only from telemetry; Flutter has no direct pump authority.

## Responsibilities Summary

| Component | Flutter Mobile | Flask Backend | AI Service | ESP32 Firmware |
|-----------|---------------|---------------|------------|----------------|
| Robot start/stop requests | Sends `startAutonomousMode()`/`stopAutonomousMode()` requests | (Future: coordinates) | N/A | Executes autonomously |
| Disease-event and alert notifications | Displays robot-generated disease events and alerts | (Future: coordinates) | N/A | Generates and pushes events |
| Live robot status and movement monitoring | Displays robot telemetry and movement status | (Future: stores) | N/A | Sends telemetry |
| Manual crop diagnosis (existing feature) | Submits user-selected image to `POST /api/predict` | Receives upload | Preprocessing | N/A |
| Pump status monitoring (read-only) | Displays pump state from telemetry | (Future: coordinates) | N/A | Activates relay |
| Robot movement (supervised) | Sends permitted movement commands when autonomous mode is not active | (Future: coordinates) | N/A | Executes movement |
| Connection | Manages communication channel | (Future: manages) | N/A | Maintains Wi-Fi |

## Appendix: File Locations

| Component | File Path |
|-----------|-----------|
| Flutter app entry | `D:\PROJECTS\AgriScan\agri_scan_mobile\lib/main.dart` |
| Flutter app shell | `D:\PROJECTS\AgriScan\agri_scan_mobile/lib/app.dart` |
| Flutter theme | `D:\PROJECTS\AgriScan\agri_scan_mobile/lib/theme.dart` |
| Flutter API service | `D:\PROJECTS\AgriScan\agri_scan_mobile/lib/services/api_service.dart` |
| Flutter dashboard screen | `D:\PROJECTS\AgriScan\agri_scan_mobile/lib/screens/dashboard_screen.dart` |
| Flutter crop camera screen | `D:\PROJECTS\AgriScan\agri_scan_mobile/lib/screens/crop_camera_screen.dart` |
| Flutter prediction results screen | `D:\PROJECTS\AgriScan\agri_scan_mobile/lib/screens/prediction_results_screen.dart` |
| Flutter prediction history screen | `D:\PROJECTS\AgriScan\agri_scan_mobile/lib/screens/prediction_history_screen.dart` |
| Flutter robot/drone monitoring screen | `D:\PROJECTS\AgriScan\agri_scan_mobile/lib/screens/robot_drone_monitoring_screen.dart` |
| Flutter settings screen | `D:\PROJECTS\AgriScan\agri_scan_mobile/lib/screens/settings_screen.dart` |
| Flask health endpoint | `D:\PROJECTS\AgriScan-main/backend/app/routes/health.py` |
| Flask prediction endpoint | `D:\PROJECTS\AgriScan-main/backend/app/routes/predict.py` |
| Flask prediction service | `D:\PROJECTS\AgriScan-main/backend/app/services/prediction.py` |
| AI service entry | `D:\PROJECTS\AgriScan-main/ai_services/main.py` |
| AI service providers | `D:\PROJECTS\AgriScan-main/ai_services/providers/` |
| AI service preprocessing | `D:\PROJECTS\AgriScan-main/ai_services/preprocessing/` |
| AI service models | `D:\PROJECTS\AgriScan-main/ai_services/models/` |
| AI service confidence logic | `D:\PROJECTS\AgriScan-main/ai_services/utils/confidence.py` |

---

**This document is a planning document only. It does not authorize implementation, dependency installation, code changes, commits, pushes, merges, or any Phase 7 work. Each development phase requires separate explicit owner approval.**

**End of document.**
