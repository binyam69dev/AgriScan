# AgriScan Flutter — ESP32/ESP32-CAM Robot Simulator Specification

**Repository:** `D:\PROJECTS\AgriScan`  
**Branch:** `backup/pre-flutter-development`  
**Flutter project:** `agri_scan_mobile`  
**New document:** `docs/flutter-robot-simulator.md`  
**Document type:** Implementation specification for Flutter robot simulator  
**Status:** Proposed (not implemented, not authorized)

---

## 1. Project Purpose and Simulator Scope

This document defines a comprehensive implementation specification for developing and testing all mandatory AgriScan Flutter robot functionality using a hardware-independent ESP32/ESP32-CAM simulator before physical hardware integration.

The simulator enables Flutter development and testing of robot communication for three core Flutter responsibilities: (1) robot start/stop requests, (2) disease-event and alert notifications, and (3) live robot status and movement monitoring. The simulator also supports simulator-internal camera capture, AI prediction integration, movement control, pump control, and safety behavior without requiring physical ESP32 hardware, drive motors, motor drivers, an actual pump, or power supplies.

### Scope

**In scope:**
- Flutter robot communication service architecture with replaceable interfaces
- ESP32/ESP32-CAM communication simulation (connection, disconnection, reconnection)
- Crop image capture simulation and Wi-Fi image receiving simulation
- AI prediction integration using the existing AgriScan Flask API (`POST /api/predict`)
- Autonomous disease-treatment workflow simulation
- Water pump relay and pump activity LED simulation
- Left/right movement command and motor LED simulation
- Servo motor simulation
- Robot status and live telemetry simulation
- Robot control API interfaces and contracts
- Dart data models and JSON structures
- Robot-generated disease notifications and event history
- Error handling, timeouts, and recovery
- Safety rules and emergency-stop behavior
- Simulator-to-real-hardware replacement architecture
- Testing strategy and acceptance criteria
- Implementation phases and approval gates

**Out of scope:**
- Physical ESP32 or ESP32-CAM hardware integration
- Real drive motors, motor drivers, or robot chassis
- Actual water pump or power supplies
- Physical wiring, GPIO assignments, or pin configurations
- Real pump spray duration measurement
- Device authentication or command integrity — simulator uses a no-op placeholder interface; real device authentication deferred to physical hardware integration
- Backend, AI service, or Flask API modification
- Physical robot deployment or field testing

---

## 2. Relationship with the Existing Flutter Robot Integration Roadmap

This document is a companion specification to `docs/flutter-robot.md` (Phase 9: Flutter Robot Integration Roadmap). It does not replace, modify, or supersede that document.

| Relationship | Detail |
|--------------|--------|
| `docs/flutter-robot.md` | Defines Phase 9 goals, planned capabilities, safety boundaries, and component responsibilities. Remains the authoritative roadmap. |
| `docs/flutter-robot-simulator.md` | Defines how the Flutter robot functionality can be developed and tested using a simulator before physical hardware is available. |
| Implementation dependency | This simulator specification must be approved before simulator code is written. Physical hardware integration requires separate owner approval and is not authorized by this document. |

The simulator is a **development and testing tool**, not a production component. It provides replaceable communication interfaces so that when physical ESP32 hardware becomes available, the simulator can be replaced with real hardware communication without rewriting Flutter UI, models, or services.

---

## 3. Robot Architecture and Component Responsibilities

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      Flutter Mobile App                          │
│  ┌─────────────┐  ┌─────────────────────────────────────────┐   │
│  │    UI       │  │         Robot Communication Service      │   │
│  │ (Screens)   │  │  ┌───────────────────────────────────┐  │   │
│  │             │  │  │   Robot Communication Interface   │  │   │
│  │             │  │  │  (replaceable: simulator or real) │  │   │   │
│  └─────────────┘  │  └───────────────────────────────────┘  │   │
│                   │  ┌───────────────────────────────────┐  │   │
│                   │  │    ESP32/ESP32-CAM Simulator      │  │   │
│                   │  │  (connection, camera, commands)   │  │   │   │
│                   │  └───────────────────────────────────┘  │   │   │
│                   └─────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ (simulated Wi-Fi, no real network)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Simulated ESP32 Hardware                     │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────────────┐   │
│  │ ESP32-CAM   │  │ Movement     │  │ Pump Relay + LEDs   │   │
│  │ (simulated) │  │ Controller   │  │ (simulated)         │   │   │
│  └─────────────┘  └──────────────┘  └─────────────────────┘   │   │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────────────┐   │
│  │ Servo Motor │  │ Telemetry    │  │ Connection Manager  │   │   │
│  │ (simulated) │  │ (simulated)  │  │ (simulated)         │   │   │
│  └─────────────┘  └──────────────┘  └─────────────────────┘   │   │
└─────────────────────────────────────────────────────────────────┘
                              │
                              │ (existing Flask API)
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                    AgriScan Flask Backend (existing)              │
│  POST /api/predict  →  AI prediction (mock or Keras provider)     │
│  GET  /api/health   →  Health check                               │
└─────────────────────────────────────────────────────────────────┘
```

### Component Responsibilities

| Component | Responsibility | Implementation Status |
|-----------|---------------|----------------------|
| Flutter UI screens | Request robot autonomous start/stop; display disease-event and alert notifications; display live robot status and movement telemetry; display manual crop diagnosis results | UI placeholders exist; robot communication wiring not implemented |
| Robot Communication Service | Manage connection, send commands, receive telemetry, dispatch disease events | Not implemented |
| Robot Communication Interface | Define contract between Flutter and ESP32 (simulator or real) | Not defined |
| ESP32/ESP32-CAM Simulator | Simulate ESP32 hardware behavior: connection, camera, commands, telemetry | Not implemented |
| Flask Backend (`POST /api/predict`) | AI prediction — existing, unchanged | Implemented |
| Flutter History Service | Store prediction history with `source` field (`manual`/`robot`) | Partially implemented (model field added) |
| Flutter Notification Service | Show local notifications for predictions — including robot-generated events | Partially implemented (initialization gap fixed) |

---

## 4. Autonomous Operating Mode

In autonomous mode, the robot controller (simulated ESP32 firmware) independently performs the inspection workflow. Flutter is a supervisory interface only.

### Autonomous Workflow Sequence

1. **Robot moves forward** along the crop row under simulated ESP32 firmware control.
2. **ESP32-CAM captures** a crop image at the current location (simulated).
3. **Image is sent** from the simulated ESP32-CAM to the AgriScan backend API (`POST /api/predict`) via HTTP multipart upload (simulated over Wi-Fi). In autonomous mode, the simulator (acting as the ESP32-CAM) performs this submission; Flutter does not submit the same image again.
4. **AI prediction** is performed by the backend using the trained Keras model or mock provider.
5. **Prediction result** (`label`, `confidence`, `provider`, `is_uncertain`) is returned to the simulated ESP32-CAM/Flutter app.
6. **If healthy** (confidence above threshold and classified as healthy): Robot continues moving to the next inspection point.
7. **If diseased** (confidence above threshold and classified as diseased, or uncertain): Simulated ESP32 stops the robot immediately.
8. **Simulated ESP32 activates the relay** and turns on the water pump for pesticide spraying.
9. **Pump sprays** for a configured duration (configurable in simulated ESP32 firmware).
10. **Simulated ESP32 stops the pump** and deactivates the relay.
11. **Robot resumes movement** and proceeds to the next inspection point.

**Mobile-control mode distinction:** In mobile-control mode (Section 5), Flutter sends permitted movement commands and monitors status via telemetry. Manual diagnosis (user-selected image submission to `POST /api/predict`) is separate from both mobile-control mode and autonomous robot diagnosis. Flutter does not request simulator capture for manual diagnosis. The simulator does not submit manually-diagnosed images again.

### Safety Rules for Autonomous Mode

- The autonomous control loop runs entirely on the simulated ESP32 firmware. Flutter is a monitoring interface only.
- No continuous Flutter connectivity is required. The simulated ESP32 operates autonomously between Flutter connections.
- All safety-critical decisions (emergency stop, spray duration limits, movement limits) must be implemented in the simulated ESP32 firmware, not in Flutter.
- Flutter must never be the sole safety control for pesticide spraying or robot movement.
- Pump activation requires explicit approval conditions (high-confidence disease detection) within the simulated firmware.

---

## 5. Mobile Remote-Control Operating Mode

In mobile control mode, Flutter sends permitted commands to the simulated ESP32 and displays status and telemetry.

### Flutter Capabilities in Mobile Control Mode

| Capability | Flutter Action | Simulated ESP32 Response |
|------------|---------------|-------------------------|
| Movement commands (supervised) | Send permitted supervisory movement commands (forward, backward, left, right, stop) when autonomous mode is not active | Execute movement simulation if autonomous mode is not active; reject with controller reason if autonomous mode is active, update motor LEDs |
| Image display | Display captured image and AI prediction result | Return image bytes and prediction data |
| Status display | Display connection status and telemetry | Report robot status, battery, pump state, sensor readings |
| Disease event review | Display robot-generated disease events from history | Log disease events with timestamp and source |

### Safety Rules for Mobile Control Mode

- All movement commands require explicit user confirmation in the Flutter UI.
- Emergency stop must always be accessible from the Flutter UI.
- Pump activation is simulator-side only; Flutter monitors pump state via telemetry but does not control the pump.
- Flutter must clearly indicate when spraying is active based on telemetry received from the simulator.
- Safety protections remain independent of Flutter — implemented in simulated ESP32 firmware.

---

## 6. ESP32 and ESP32-CAM Communication Simulation

### Communication Interface Contract

The Flutter robot communication service depends on a replaceable `RobotCommunicationInterface`. The simulator implements this interface without selecting a final physical protocol.

### Interface Methods (Not Yet Implemented)

| Method | Purpose | Direction | Signature (Dart) |
|--------|---------|-----------|------------------|
| `connect()` | Establish connection to simulated ESP32 | Flutter → Simulator | `Future<void> connect()` |
| `disconnect()` | Terminate connection | Flutter → Simulator | `Future<void> disconnect()` |
| `isConnected()` | Check connection status | Flutter ← Simulator | `Future<bool> isConnected()` |
| `sendMovementCommand(direction)` | Send movement command | Flutter → Simulator | `Future<CommandResponse> sendMovementCommand(MovementDirection direction)` |
| `requestCameraCapture()` | Transitional: simulator-internal crop image capture (autonomous only); existing Flutter callers migrate to controller-owned capture; method slated for removal from public interface | Simulator internal | `Future<ImageCaptureResult> requestCameraCapture()` |
| `requestPumpControl(on)` | Transitional: simulator-internal pump ON/OFF (autonomous only); zero Flutter callers; method slated for removal from public Flutter-facing interface | Simulator internal | `Future<PumpResponse> requestPumpControl(bool on)` |
| `subscribeToTelemetry()` | Subscribe to live telemetry updates | Simulator → Flutter | `Stream<RobotTelemetry> subscribeToTelemetry()` |
| `subscribeToDiseaseEvents()` | Subscribe to robot-generated disease events | Simulator → Flutter | `Stream<DiseaseEvent> subscribeToDiseaseEvents()` |
| `startAutonomousMode()` | Request simulated robot begin autonomous operation | Flutter → Simulator | `Future<void> startAutonomousMode()` |
| `stopAutonomousMode()` | Request simulated robot stop autonomous operation | Flutter → Simulator | `Future<void> stopAutonomousMode()` |

**Parameter and return types:**
- `MovementDirection` — enum: `forward`, `backward`, `left`, `right`, `stop`
- `CommandResponse` — fields: `command` (MovementDirection), `status` (`accepted`/`rejected`), `robotStatus` (string), `timestamp` (ISO 8601)
- `ImageCaptureResult` — fields: `imageId` (string), `imageData` (base64 string, simulator only), `timestamp` (ISO 8601), `location` (string)
- `PumpResponse` — fields: `action` (`on`/`off`), `pumpState` (`on`/`off`), `timestamp` (ISO 8601)
- `RobotTelemetry` — fields per Section 13
- `DiseaseEvent` — fields per Section 16

**Asynchronous behavior:** All command methods return `Future` and may throw typed communication errors (see Section I2 / Section 19). Stream methods emit events asynchronously; Flutter subscribes and listens without blocking.

### Protocol Decision (Owner Decision Required)

The final physical communication protocol is **not selected** in this document. Options include:
- Direct ESP32 Wi-Fi HTTP
- Direct ESP32 Wi-Fi WebSocket
- Flask-mediated communication

The simulator interface is designed to be protocol-agnostic so that the final protocol can be selected later without rewriting Flutter UI or service logic.

---

## 7. Crop Image Capture and Wi-Fi Image Receiving

### Simulated Image Capture

- The simulator generates synthetic crop images (placeholder image data, not real camera frames).
- Each capture is timestamped and assigned a location identifier.
- Images are "transferred" over simulated Wi-Fi to the Flutter app.
- Image metadata includes: capture timestamp, location, image size, format.

### Image Flow

1. Flutter user selects an existing crop image file for manual diagnosis.
2. Flutter submits the selected image to POST /api/predict for AI prediction.
3. Simulator autonomously captures synthetic crop images.
4. Simulator submits captured images to POST /api/predict for AI prediction.
5. Simulator sends prediction results to Flutter via telemetry stream.
6. Flutter displays prediction results alongside the image.

### Manual Diagnosis vs. Robot Diagnosis

- **Manual diagnosis:** Flutter user selects an existing crop image file and submits it to `POST /api/predict` via Flutter. Result is saved with `source: 'manual'`. Flutter does not request simulator capture for manual diagnosis.
- **Autonomous robot detection:** The simulator captures and submits images to `POST /api/predict` independently. Flutter does not initiate these captures. Results are saved with `source: 'robot'` and emitted via `subscribeToDiseaseEvents()`.

### Image Data Models

Simulated images carry the following metadata:
- `imageId`: Unique identifier for the captured image
- `timestamp`: ISO 8601 capture timestamp
- `location`: Virtual inspection location (e.g., `Location_1`)
- `imageData`: Base64-encoded synthetic image bytes (simulator only). **Base64 transfer is a simulator simplification; physical hardware integration may use binary or multipart transfer instead.**
- `source`: `simulator` (distinguishes from future real hardware)

---

## 8. AI Prediction Integration Using the Existing AgriScan Flask API

### Integration Approach

The simulator routes captured images through the AgriScan Flask backend API (`POST /api/predict`), which is unchanged from the current implementation. For simulator development and testing, either a **mock backend** (returning deterministic `PredictionResponse` without Flask) or the **existing Flask API** may be used. Tests that exercise the real prediction pipeline require the Flask backend; unit and widget tests may use the mock backend.

### Prediction Flow

1. Simulator captures a synthetic crop image.
2. **Autonomous mode:** The simulator (acting as ESP32-CAM) submits the image to `POST /api/predict` via multipart form-data (field name `image`).
3. **Manual diagnosis mode:** Flutter submits a user-selected image to `POST /api/predict` via multipart form-data (field name `image`). Flutter does not request simulator capture for manual diagnosis.
4. Backend validates, decodes, preprocesses, and runs AI inference (mock or Keras provider).
5. Backend returns the four-field prediction result: `label`, `confidence`, `provider`, `is_uncertain`.
6. Simulator receives the result and forwards it to Flutter.
7. Flutter displays the result and optionally saves to history with `source: 'robot'`.

**Duplicate prevention:** The same image is never submitted twice. In autonomous mode only the simulator submits; in manual diagnosis mode only Flutter submits.

### Reuse of Existing Functionality

- `ApiService` (existing Flutter service) is used for `POST /api/predict` calls.
- `PredictionResponse` model (existing) parses the API response.
- `HistoryService` (existing) saves results with `source` field support.
- `NotificationService` (existing) shows notifications for predictions.
- No modifications to Flask backend, AI services, or prediction algorithms are required.

---

## 9. Autonomous Disease-Treatment Workflow

### Treatment Decision Logic (Simulated ESP32 Firmware)

| Condition | Action |
|-----------|--------|
| Prediction `healthy`, confidence ≥ 0.80, `p_healthy` ≥ 0.50 | Continue movement to next inspection point |
| Prediction `diseased`, confidence ≥ 0.80, `p_healthy` < 0.50 | Stop robot, activate pump for configured duration, then resume |
| Prediction `unknown` (confidence < 0.80) | Log as uncertain, record/report the prediction, continue safe autonomous inspection (no automatic spray, no Flutter approval required). Stop only if a separate controller safety condition requires stopping. |
| API error or timeout | Log error, apply controller-owned recovery policy (Flutter displays reported error; no Flutter intervention required). No treatment from failed prediction results. Retry counts, intervals, and movement behavior during backend failure remain subject to Gate 4 approval. |

### Pump Activation Rules

- Pump activates **only** when disease is detected with sufficient confidence.
- Pump automatically switches off after its permitted duration (configurable in simulated firmware).
- Pump duration is a simulated value; no actual pump or power supply is involved.
- All spray duration limits are enforced in the simulated ESP32 firmware, not in Flutter.

### Robot Continuation

- After pump deactivation, robot resumes movement to the next inspection point.
- If disease persists at the next location, the cycle repeats.
- Robot continues inspection safely until manually stopped or all locations are inspected.

---

## 10. Water Pump Relay and Pump Activity LED Simulation

### Simulated Pump Control

| State | Simulated Behavior | Flutter Display |
|-------|-------------------|-----------------|
| Pump OFF | Relay deactivated, blue LED off | "Pump: Off" |
| Pump ON | Relay activated, blue LED on | "Pump: Spraying" |
| Pump duration elapsed | Relay deactivated automatically, blue LED off | "Pump: Off (cycle complete)" |

### Simulation Details

- No actual relay module, pump, or power supply is used.
- Pump state is maintained in the simulator's memory.
- Pump LED state (blue) is simulated and reported via telemetry.
- Pump ON/OFF commands from Flutter are simulated; no physical relay is activated.
- Pump duration is a configurable simulated value (owner decision required for actual value).

---

## 11. Left/Right Movement Command and Motor LED Simulation

### Simulated Movement Control

| Command | Simulated Behavior | Motor LEDs (Yellow) |
|---------|-------------------|---------------------|
| Forward | Robot moves forward (simulated) | Both LEDs off |
| Backward | Robot moves backward (simulated) | Both LEDs off |
| Left | Robot turns left (simulated) | Left yellow LED on |
| Right | Robot turns right (simulated) | Right yellow LED on |
| Stop | Robot stops (simulated) | Both LEDs off |

### Simulation Details

- No actual drive motors, motor drivers, or servo motor movement is involved.
- Movement commands are simulated state changes in the simulator.
- Motor LED states are reported via telemetry and displayed in Flutter.
- Movement commands from Flutter are simulated; no physical motors are activated.
- **Servo motor:** Simulated only. No physical servo movement occurs.

---

## 12. Servo Motor Simulation

### Simulated Servo Behavior

- The servo motor is simulated as a state variable in the simulator.
- Servo position changes are logged and reported via telemetry.
- No actual servo motor is connected or controlled.
- Servo simulation is included for completeness of the robot model; it does not drive any physical mechanism.

---

## 13. Robot Status and Live Telemetry

### Telemetry Fields (Simulated)

| Field | Type | Simulated Value Source |
|-------|------|----------------------|
| `connectionStatus` | string | `disconnected` / `connecting` / `connected` / `error` |
| `robotStatus` | string | `idle` / `moving` / `spraying` / `error` |
| `batteryLevel` | number (0–100) | Simulated value (e.g., 85%) |
| `pumpState` | string | `off` / `on` |
| `leftMotorActive` | boolean | Simulated yellow LED state |
| `rightMotorActive` | boolean | Simulated yellow LED state |
| `lastInspectionLocation` | string | Last virtual location inspected |
| `lastPrediction` | `PredictionResponse` | Last prediction result from the API |
| `lastDiseaseEvent` | `DiseaseEvent` | Last robot-generated disease event |
| `timestamp` | string | ISO 8601 telemetry timestamp |

### Telemetry Delivery

- Simulator pushes telemetry updates to Flutter via the `subscribeToTelemetry()` interface.
- Updates are delivered at a simulated interval (e.g., every 1–5 seconds).
- Flutter displays telemetry in the Robot/Drone Monitoring screen (currently UI placeholder).
- Telemetry is simulated; no real sensor readings are involved.

---

## 14. Device Connection, Disconnection and Reconnection

### Connection State Machine

| State | Meaning | Transition To |
|-------|---------|---------------|
| `disconnected` | No connection to simulated ESP32 | `connecting` (on `connect()`) |
| `connecting` | Attempting to establish connection | `connected` (success) or `error` (failure) |
| `connected` | Connection established | `disconnected` (on `disconnect()` or loss) or `error` |
| `error` | Connection failed or lost | `disconnected` or `connecting` (reconnect) |
| `autonomous` | Robot performing autonomous inspection cycle | `disconnected` (on `disconnect()`) or `error` (failure) |

### Reconnection Logic

- On connection loss, the simulator enters `error` state.
- Automatic reconnection is attempted after a configurable interval (owner decision).
- Maximum reconnection attempts are configurable (owner decision).
- Flutter displays connection status and provides manual reconnect option.
- Reconnection does not reset pending disease events or telemetry history.
- `disconnect()` closes Flutter-side communication but does **not** terminate autonomous operation. The robot continues its autonomous cycle independently; Flutter reconnects to telemetry on reconnect.

### Connection Lifecycle vs Autonomous Lifecycle

`connect()` / `disconnect()` manage the Flutter↔simulator communication channel only. `startAutonomousMode()` / `stopAutonomousMode()` manage the robot's autonomous inspection cycle. Flutter connecting or disconnecting does **not** start or terminate autonomous operation; autonomous operation continues independently of Flutter connectivity state. If Flutter disconnects, the simulator continues autonomous operation; on reconnection, telemetry resumes.

### Controller-Side Safe-State Behavior on Communication Loss

When Flutter communication is lost (via `disconnect()` or unexpected connection loss), the simulated ESP32 controller must maintain a safe state independently:

- **Pump:** Pump state is controller-owned. Flutter disconnection does not reset pump state merely because the communication channel closed. Flutter communication is not a prerequisite for autonomous pump activation; the controller may activate the pump while Flutter is disconnected provided its own treatment eligibility and safety conditions are satisfied. The controller owns pump activation, duration, deactivation, and safety cutoffs independently.
- **Movement:** The robot must stop or maintain its current safe movement state. No new movement commands may be accepted from Flutter until communication is restored.
- **Autonomous cycle:** If the robot was in autonomous operation when communication was lost, the autonomous cycle continues to completion under simulated firmware control. If the robot was idle, it remains idle.
- **Telemetry:** The simulator continues generating telemetry internally; Flutter receives missed updates on reconnection via the telemetry stream.
- **Disease events:** Disease events generated during the communication loss are buffered and delivered to Flutter on reconnection via `subscribeToDiseaseEvents()`.
- **Safe-state enforcement:** All safe-state requirements are enforced in the simulated ESP32 firmware, not in Flutter. Flutter must not be relied upon to enforce safety during communication loss.

---

## 15. Flutter Robot Communication Service Architecture

### Service Design

```
RobotCommunicationService
│
├── RobotCommunicationInterface (abstract)
│   ├── connect(): Future<void>
│   ├── disconnect(): Future<void>
│   ├── isConnected(): Future<bool>
│   ├── startAutonomousMode(): Future<void>
│   ├── stopAutonomousMode(): Future<void>
│   ├── sendMovementCommand(direction: MovementDirection): Future<CommandResponse>
│   ├── subscribeToTelemetry(): Stream<RobotTelemetry>
│   └── subscribeToDiseaseEvents(): Stream<DiseaseEvent>
│
├── SimulatorRobotCommunication (implements interface)
│   ├── Connection state machine
│   ├── Simulated ESP32-CAM image generation (internal: requestCameraCapture)
│   ├── Simulated command execution (internal: requestPumpControl)
│   ├── Simulated telemetry generation
│   └── Simulated disease event generation
│
└── RealRobotCommunication (future, implements interface)
    └── (Not implemented — physical hardware integration)
```

### Design Principles

- Flutter UI screens depend only on `RobotCommunicationInterface`, not on the simulator or real implementation.
- The simulator is injectable, allowing test environments to use simulated communication.
- Future real hardware communication replaces `SimulatorRobotCommunication` without changing UI code.
- Connection state is exposed as a Stream for reactive UI updates.
- Commands and telemetry are decoupled: commands flow Flutter → simulator; telemetry flows simulator → Flutter.

---

## 16. Robot Control API Interfaces and Contracts

### Movement Command Contract

**Request (Flutter → Simulator):**
```json
{
  "command": "forward" | "backward" | "left" | "right" | "stop",
  "timestamp": "ISO 8601",
  "source": "flutter"
}
```

**Response (Simulator → Flutter):**
```json
{
  "command": "forward",
  "status": "accepted" | "rejected",
  "robotStatus": "idle" | "moving" | "spraying" | "error",
  "timestamp": "ISO 8601"
}
```

### Pump Control Contract (Simulator Internal)

**Request (Simulator internal):**
```json
{
  "action": "on" | "off",
  "timestamp": "ISO 8601",
  "source": "simulator"
}
```

**Response (Simulator internal):**
```json
{
  "action": "on",
  "pumpState": "on" | "off",
  "timestamp": "ISO 8601"
}
```

### Camera Capture Contract (Simulator Internal)

**Request (Simulator internal):**
```json
{
  "action": "capture",
  "timestamp": "ISO 8601",
  "source": "simulator"
}
```

**Response (Simulator internal):**
```json
{
  "imageId": "string",
  "imageData": "base64 string (simulator only)",
  "timestamp": "ISO 8601",
  "location": "Location_1"
}
```

### Telemetry Contract (Simulator → Flutter, streaming)

```json
{
  "connectionStatus": "connected",
  "robotStatus": "idle",
  "batteryLevel": 85,
  "pumpState": "off",
  "leftMotorActive": false,
  "rightMotorActive": false,
  "lastInspectionLocation": "Location_3",
  "timestamp": "ISO 8601"
}
```

### Disease Event Contract (Simulator → Flutter, streaming)

```json
{
  "eventId": "string",
  "location": "Location_2",
  "label": "diseased",
  "confidence": 0.87,
  "isUncertain": false,
  "timestamp": "ISO 8601",
  "source": "robot",
  "pumpActivated": true
}
```

**Note:** These contracts are interface definitions only. No implementation exists yet. The final protocol (HTTP vs WebSocket) is not selected.

### Typed Communication Errors

The `RobotCommunicationInterface` may throw the following typed errors:

| Error Type | Condition | Flutter Handling |
|------------|-----------|------------------|
| `RobotNotConnectedError` | `connect()` or `sendMovementCommand()` called when not connected; simulator-internal operations (`requestCameraCapture()`, `requestPumpControl()`) are not directly invocable by Flutter | Show "Not connected" error; offer reconnect; do not auto-retry |
| `CommandRejectedError` | Simulator rejects a movement or pump command (e.g., robot in `error` state) | Show rejection reason; user must confirm retry |
| `CommandTimeoutError` | Command `Future` exceeds the configured timeout | Show "Command timed out"; offer retry |
| `StreamFailureError` | `subscribeToTelemetry()` or `subscribeToDiseaseEvents()` stream closes unexpectedly | Show "Telemetry/disease-event stream lost"; offer resubscribe |
| `ImageCaptureError` | `requestCameraCapture()` fails (simulated capture failure) | Show "Capture failed"; allow retry |

All errors extend a common `RobotCommunicationError` base class. Flutter catches these at the UI layer and displays user-facing messages; no error is silently swallowed.

---

## 17. Dart Data Models and JSON Structures

### Data Models (To Be Implemented)

| Model | Fields | Purpose |
|-------|--------|---------|
| `RobotConnectionState` | `status`, `timestamp` | Connection status tracking |
| `RobotTelemetry` | `connectionStatus`, `robotStatus`, `batteryLevel`, `pumpState`, `leftMotorActive`, `rightMotorActive`, `lastInspectionLocation`, `timestamp` | Live robot telemetry |
| `MovementCommand` | `command`, `timestamp`, `source` | Movement command request/response |
| `PumpCommand` | `action`, `timestamp`, `source` | Pump control request/response |
| `ImageCaptureResult` | `imageId`, `imageData`, `timestamp`, `location` | Camera capture result |
| `DiseaseEvent` | `eventId`, `location`, `label`, `confidence`, `isUncertain`, `timestamp`, `source`, `pumpActivated` | Robot-generated disease event |
| `RobotHistoryEntry` | `PredictionHistoryEntry` instantiated with `source: 'robot'` (no separate Dart subclass; the existing `PredictionHistoryEntry` class is reused with `source` set to `'robot'`) | History entry for robot detections |

### JSON Structures

All models support `toJson()` and `fromJson()` for serialization. The `source` field distinguishes `manual` (user scan) from `robot` (robot detection).

### Existing Model Reuse

- `PredictionResponse` (existing) — reused for AI prediction results.
- `PredictionHistoryEntry` (existing, updated with `source` field) — reused for history storage.
- `NotificationService` (existing, updated) — reused for notifications.

---

## 18. Robot-Generated Disease Notifications and Event History

### Disease Notification Flow

1. Simulated ESP32 detects disease with sufficient confidence.
2. Simulator generates a `DiseaseEvent` with `source: 'robot'`.
3. Simulator pushes the event to Flutter via `subscribeToDiseaseEvents()`.
4. Flutter shows a local notification via `NotificationService`.
5. Event is saved to history via `HistoryService` with `source: 'robot'`.
6. Flutter displays the event in the Prediction History screen.

### Notification Content

- Title: `"Robot Disease Alert"`
- Body: `"{label} detected at {location} ({confidence}% confidence)"`
- Payload: JSON containing the full `DiseaseEvent`
- Tap action: Navigate to Prediction History or Prediction Results

### History Storage

- Robot detections are stored in `shared_preferences` via `HistoryService`.
- Each entry has `source: 'robot'` to distinguish from manual scans.
- Existing manual entries (`source: 'manual'` or no source) remain readable and default to `manual`.
- Images associated with robot detections are stored using `path_provider` (same as manual predictions).

---

## 19. Error Handling, Timeouts and Recovery

### Error Categories

| Category | Simulated Behavior | Flutter Response |
|----------|-------------------|------------------|
| Connection timeout | Simulator enters `error` state after timeout | Show "Connection lost", offer reconnect |
| Command rejected | Simulator returns `status: "rejected"` | Show error message, do not retry automatically |
| Image capture failure | Simulator returns error | Show "Capture failed", allow retry |
| AI prediction failure | Backend returns error; simulator propagates | Show prediction error; controller applies recovery/retry policy independently |
| Pump activation failure | Simulator logs failure, pump remains off | Show "Pump error", do not retry automatically |
| Telemetry stream interruption | Simulator stops pushing updates | Show stale telemetry warning |

### Timeout Values (Provisional Simulator Defaults — Development Only)

The following timeout and reconnection values are **provisional development defaults for the simulator only**. They are **not** approved physical hardware values and must be reviewed and finalized by the owner before real hardware integration.

| Setting | Provisional Default | Notes |
|---------|--------------------|-------|
| Connection timeout | 10 seconds | Time allowed to establish simulator connection |
| Command timeout | 5 seconds | Time allowed for a command to complete |
| Image capture timeout | 10 seconds | Time allowed for simulated image capture |
| Reconnection interval | 5 seconds | Delay between automatic reconnection attempts |
| Maximum reconnection attempts | 3 | Maximum automatic reconnect attempts before entering `error` state |

These values are configurable in the simulator and must not be treated as production hardware specifications.

### Recovery Behavior

- Connection loss transitions to `error` state; automatic reconnection attempted.
- Failed commands do not auto-retry; user must confirm retry.
- Failed image capture does not block subsequent captures.
- Failed pump activation leaves pump off; user must confirm retry.
- Telemetry interruption shows warning; telemetry resumes on reconnection.

---

## 20. Safety Rules and Emergency-Stop Behavior

### Flutter App Safety Rules

1. **Flutter is supervisory, not safety-critical.** All safety-critical decisions (emergency stop, spray duration limits, movement limits) are implemented in the simulated ESP32 firmware.
2. **No continuous Flutter connectivity required.** The simulated ESP32 operates autonomously between Flutter connections.
3. **Emergency stop always accessible.** The Flutter UI must provide an emergency stop button that is always enabled when connected.
4. **Pump activation is controller-owned.** Flutter does not directly activate or deactivate the pump; pump control belongs to the autonomous controller under its safety rules.
5. **Flutter must indicate active spraying.** When pump is active, Flutter must clearly show spraying status.
6. **No real-time control dependency.** Flutter must not be required for robot safety.

### Emergency Stop

- **Flutter UI:** Emergency stop button sends `stop` command to simulator.
- **Simulated ESP32:** Receives stop command, stops movement immediately, deactivates pump relay.
- **Safety:** Emergency stop is enforced in simulated firmware, not dependent on Flutter.
- **After emergency stop:** Robot remains stopped until user explicitly resumes.

### Autonomous Safety

- Pump activates only on high-confidence disease detection.
- Pump automatically switches off within permitted duration.
- Robot stops on uncertain predictions or API errors.
- All safety limits enforced in simulated firmware.

---

## 21. Simulator-to-Real-Hardware Replacement Architecture

### Replacement Strategy

When physical ESP32 hardware becomes available, `SimulatorRobotCommunication` is replaced with `RealRobotCommunication` implementing the same `RobotCommunicationInterface`.

### What Changes

| Component | Simulator | Real Hardware |
|-----------|-----------|---------------|
| Connection | Simulated state machine | Wi-Fi connection to ESP32 IP |
| Camera capture | Synthetic image generation | HTTP GET from ESP32-CAM endpoint |
| Movement commands | Simulated state change | HTTP/WebSocket command to ESP32 |
| Pump control | Simulated relay state | HTTP/WebSocket relay control to ESP32 |
| Telemetry | Simulated values | HTTP/WebSocket telemetry from ESP32 |
| Disease events | Simulated detection | Real ESP32-CAM + AI prediction |
| Image data | Base64 synthetic bytes | Real image bytes from ESP32-CAM |

### What Stays the Same

- Flutter UI screens (depend on interface, not implementation)
- Robot Communication Service architecture
- Data models and JSON structures
- History service and notification service
- Safety rules and emergency-stop behavior
- Flutter integration with Flask `POST /api/predict`

### Owner Decisions Required Before Replacement

1. Communication protocol (HTTP vs WebSocket vs Flask-mediated)
2. ESP32 IP address and network configuration
3. GPIO assignments for motors, relay, LEDs
4. Pump spray duration value
5. Device authentication and command integrity approach
6. LAN access security review (per `architecture.md` D6)

---

## 22. Testing Strategy and Acceptance Criteria

### Test Levels

| Test Level | Scope | Simulator Usage |
|------------|-------|-----------------|
| Unit tests | Individual service methods | Mock simulator responses |
| Widget tests | Flutter screens with robot controls | Inject simulator mock |
| Integration tests | End-to-end robot workflows | Full simulator |
| Safety tests | Emergency stop, pump limits | Simulator safety behavior |

### Acceptance Criteria

| # | Criterion | Programmatic Assertion / Expected Outcome |
|---|-----------|-------------------------------------------|
| RQ-SIM-01 | Flutter connects to simulator | `RobotCommunicationService.isConnected()` returns `true` after `connect()`; telemetry stream emits `connectionStatus: "connected"` |
| RQ-SIM-02 | Simulator captures synthetic image | `requestCameraCapture()` returns `ImageCaptureResult` with non-null `imageId` and `imageData`; Flutter displays the image |
| RQ-SIM-03 | Image submitted to `/api/predict` | Mock or real Flask returns HTTP 200 with four-field `PredictionResponse` (`label`, `confidence`, `provider`, `is_uncertain`) |
| RQ-SIM-04 | Movement commands accepted | `sendMovementCommand(MovementDirection.forward)` returns `CommandResponse` with `status: "accepted"` and `robotStatus: "moving"` |
| RQ-SIM-05 | Motor LEDs reflect movement | `sendMovementCommand(MovementDirection.left)` → telemetry shows `leftMotorActive: true`, `rightMotorActive: false` |
| RQ-SIM-06 | Pump ON/OFF control | `requestPumpControl(true)` returns `PumpResponse` with `pumpState: "on"`; `requestPumpControl(false)` returns `pumpState: "off"` |
| RQ-SIM-07 | Pump auto-off after duration | Pump automatically transitions from `on` to `off` after the configured provisional duration; telemetry reflects `pumpState: "off"` |
| RQ-SIM-08 | Telemetry streaming | `subscribeToTelemetry()` emits at least one `RobotTelemetry` event within 5 seconds of subscription; `timestamp` is ISO 8601 |
| RQ-SIM-09 | Connection loss detection | `disconnect()` or simulated connection loss → `isConnected()` returns `false`; `connectionStatus` transitions to `"disconnected"` or `"error"` |
| RQ-SIM-10 | Reconnection | After `disconnect()`, `connect()` returns without error; `isConnected()` returns `true`; pending disease events preserved |
| RQ-SIM-11 | Autonomous workflow | Complete cycle: robot moves → simulator captures → image submitted to `/api/predict` → prediction received → pump activates on disease → pump auto-off → robot resumes movement |
| RQ-SIM-12 | Emergency stop | Emergency stop button sends `stop` command; robot status transitions to `idle`; pump state transitions to `off`; robot remains stopped until explicit resume |
| RQ-SIM-13 | Disease notification | Simulated disease event triggers `NotificationService.showPredictionNotification()`; notification payload contains `DiseaseEvent` with `source: 'robot'` |
| RQ-SIM-14 | History with source field | `HistoryService.savePrediction(..., source: 'robot')` stores entry; `loadHistory()` returns entry with `source == 'robot'` |
| RQ-SIM-15 | Legacy history compatibility | `PredictionHistoryEntry.fromJson()` on JSON without `source` field returns entry with `source == 'manual'` |

### Testing Environment

- Simulator runs entirely in Flutter test environment.
- No physical hardware required.
- Flask backend may be mocked or run locally for prediction integration tests (see Section M4 / Sections 8 and 23).

---

## 23. Implementation Phases and Phase Approval Gates

| Phase | Objective | Deliverables | Dependencies | Approval Gate |
|-------|-----------|--------------|--------------|---------------|
| S1 | Simulator architecture approval | This document approved | `flutter-robot.md` approved | Owner approval |
| S2 | Communication interface design | `RobotCommunicationInterface` abstract class | S1 | Owner verification |
| S3 | Simulator core | Connection state machine, basic simulation | S2 | Owner verification |
| S4 | Camera simulation | Synthetic image capture and transfer | S3 | Owner verification |
| S5 | AI integration | Route images to `POST /api/predict` (mock or real Flask backend), display results | S4 | Owner verification |
| S6 | Movement simulation | Movement commands, motor LED telemetry | S3 | Owner verification |
| S7 | Pump simulation | Pump ON/OFF, relay simulation, pump LED, auto-off | S3 | Owner verification |
| S8 | Servo simulation | Servo state simulation | S3 | Owner verification |
| S9 | Telemetry and connection | Telemetry streaming, connection/reconnection | S3 | Owner verification |
| S10 | Notifications and history | Disease notifications, history with `source` field | S5, S9 | Owner verification |
| S11 | Safety and emergency stop | Emergency stop behavior, safety rules | S6, S7 | Owner verification |
| S12 | Testing | Unit, widget, integration tests; acceptance criteria | S3–S11 | Owner verification |
| S13 | Real hardware replacement readiness | Document replacement architecture | S2–S12 | Owner review |

**Important:** Approval of this document does not authorize implementation. Each phase requires separate explicit owner approval before work begins.

---

## 24. Hardware Limitations and Unresolved Owner Decisions

### Available Prototype Hardware

| Component | Role in Simulation | Physical Functionality Available? |
|-----------|-------------------|-----------------------------------|
| ESP32 development board | Communication endpoint (simulated) | Yes — board exists but not integrated |
| ESP32-CAM | Camera endpoint (simulated) | Yes — board exists but not integrated |
| Two slide switches | Mode selection (simulated) | Yes — switches exist but not wired |
| Green push button | Diseased-leaf event (simulated) | Yes — button exists but not wired |
| Two yellow LEDs | Left/right motor activity (simulated) | Yes — LEDs exist but not wired |
| Servo motor | Movement simulation (simulated) | Yes — servo exists but not connected |
| Relay module | Pump control (simulated) | Yes — relay exists but not wired |
| Blue LED | Pump activity (simulated) | Yes — LED exists but not wired |
| Resistors and jumper wires | Circuit prototyping (simulated) | Yes — available but not assembled |

### Missing Hardware (Cannot Be Demonstrated Physically)

| Missing Component | Impact on Simulation | Impact on Physical Integration |
|-------------------|---------------------|-------------------------------|
| Drive motors | Movement is simulated only | Cannot move physical robot |
| Motor drivers | No motor driver interface defined | Cannot interface ESP32 to motors |
| Actual water pump | Pump is simulated only | Cannot spray pesticides |
| Suitable power supplies | No power supply specified | Cannot power motors/pump safely |
| Robot chassis | No physical robot platform | No mobile robot to mount components |

### Unresolved Owner Decisions

| Decision | Document Reference | Required Before |
|----------|-------------------|-----------------|
| Robot communication protocol | Section 6 | Simulator implementation (S2–S3) |
| ESP32 IP and network config | Section 21 | Real hardware replacement |
| GPIO assignments | Section 21 | Real hardware wiring |
| Pump spray duration value | Section 9 | Real hardware firmware |
| Device authentication approach | Section 6 / Section 1 | Simulator uses no-op placeholder; real device authentication deferred to physical hardware integration |
| LAN access security review | `architecture.md` D6 | Network exposure |
| Connection timeout values | Section 19 | Simulator testing |
| Reconnection interval and max attempts | Section 14 | Simulator testing |
| Disease event notification payload | Section 18 | Notification implementation |

---

## 25. Document Control

This document is a **design and requirements specification only**. It does not authorize implementation, dependency installation, code changes, commits, pushes, merges, or any Flutter robot simulator work. Each implementation phase requires separate explicit owner approval.

`docs/flutter-robot.md` remains unchanged and is the authoritative Phase 9 roadmap. This document is a companion specification for simulator-based development and testing.

**End of document.**

