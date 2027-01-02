# AgriScan Flutter — ESP32 Robot Communication (Phase 3)

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**Flutter project:** `agri_scan_mobile`
**Document type:** Implementation specification for Flutter ESP32 communication

---

## 1. Purpose and Scope

This document describes the Flutter-to-ESP32 communication implementation for
Phase 3 of the AgriScan robot integration roadmap.

The Flutter mobile app communicates directly with the ESP32 over HTTP REST on
the local Wi-Fi network. The ESP32 owns the autonomous lifecycle; Flutter is a
strictly supervisory interface that can request start/stop and read status, but
does not make autonomous decisions.

**This document describes the Flutter-side Phase 3 communication implementation.** It is not a proposal for firmware work. The Flutter-side communication interfaces (`RobotCommunicationInterface`) and adapters (`Esp32RobotCommunication`, `SimulatorRobotCommunication`) have been implemented. ESP-12E firmware endpoints have not yet been implemented or verified, and real-hardware communication has not been validated. ESP32-CAM firmware and physical camera operation must not be claimed as verified without evidence. ESP32-CAM-MB V809 is a USB programming adapter only, not the main robot controller.

---

## 2. Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      Flutter Mobile App                          │
│  ┌─────────────┐  ┌─────────────────────────────────────────┐   │
│  │    UI       │  │         Robot Communication Service      │   │
│  │  (Screens)  │  │  ┌───────────────────────────────────┐  │   │
│  │             │  │  │   Esp32RobotCommunication         │  │   │
│  │             │  │  │   (HTTP REST over Wi-Fi)          │  │   │
│  └─────────────┘  │  └───────────────────────────────────┘  │   │
│                   └─────────────────────────────────────────┘   │
│                                   │                               │
│                                   │ (HTTP over Wi-Fi)             │
│                                   ▼                               │
│                   ┌─────────────────────────────────┐            │
│                   │        ESP32 Firmware           │            │
│                   │  ┌─────────────────────────┐   │            │
│                   │  │   Lifecycle State Machine  │   │            │
│                   │  │   (idle/starting/running/   │   │            │
│                   │  │    stopping/error)         │   │            │
│                   │  └─────────────────────────┘   │            │
│                   │  └─────────────────────────────────┘   │            │
│                   │  REST API:                             │            │
│                   │   GET  /api/v1/robot/status             │            │
│                   │   POST /api/v1/robot/autonomy/start     │            │
│                   │   POST /api/v1/robot/autonomy/stop      │            │
│                   └─────────────────────────────────────────┘            │
└─────────────────────────────────────────────────────────────────┘
```

## 3. Flutter ESP32 Adapter (`SimulatorRobotCommunication` vs `Esp32RobotCommunication`)

Two implementations of `RobotCommunicationInterface` exist:

| Implementation | File | Purpose |
|----------------|------|---------|
| `SimulatorRobotCommunication` | `lib/services/simulator_robot_communication.dart` | Wraps `RobotController` (local simulation). Used for testing and development without hardware. |
| `Esp32RobotCommunication` | `lib/services/esp32_robot_communication.dart` | Talks to real ESP32 over HTTP REST. Production hardware implementation. |

### App Wiring

`AgriScanHome` accepts an optional `esp32BaseUrl` parameter:

```dart
AgriScanHome(esp32BaseUrl: "http://192.168.1.42")
```

- When `esp32BaseUrl` is provided: uses `Esp32RobotCommunication` (real hardware).
- When omitted: falls back to `SimulatorRobotCommunication` + `RobotController`
  (simulation, for development and testing without hardware).

---

## 4. ESP32 REST API Contract

The ESP32 exposes the following HTTP endpoints on port 80:

### GET /api/v1/robot/status

Returns the current robot status.

**Request:**
```
GET /api/v1/robot/status HTTP/1.1
Host: 192.168.1.42
```

**Response (200 OK):**
```json
{
  "status": "running",
  "autonomousMode": true,
  "timestamp": 1735689600
}
```

| Field | Type | Description |
|-------|------|-------------|
| `status` | string | `idle`, `starting`, `running`, `stopping`, or `error` |
| `autonomousMode` | boolean | Whether autonomous inspection is active |
| `timestamp` | number | ESP32 uptime in milliseconds |

### POST /api/v1/robot/autonomy/start

Requests the ESP32 to start autonomous operation.

**Request:**
```
POST /api/v1/robot/autonomy/start HTTP/1.1
Host: 192.168.1.42
Content-Length: 0
```

**Response (200 OK):**
```json
{
  "accepted": true,
  "state": "starting",
  "message": "Autonomous start requested"
}
```

**Response (409 Conflict):**
```json
{
  "accepted": false,
  "state": "running",
  "message": "Start rejected: controller not in idle state"
}
```

### POST /api/v1/robot/autonomy/stop

Requests the ESP32 to stop autonomous operation.

**Request:**
```
POST /api/v1/robot/autonomy/stop HTTP/1.1
Host: 192.168.1.42
Content-Length: 0
```

**Response (200 OK):**
```json
{
  "accepted": true,
  "state": "stopping",
  "message": "Autonomous stop requested"
}
```

**Response (409 Conflict):**
```json
{
  "accepted": false,
  "state": "idle",
  "message": "Stop rejected: controller not in running state"
}
```

## 4. Flutter Lifecycle States

The ESP32 lifecycle states map to Flutter telemetry as follows:

| ESP32 Status | Flutter RobotTelemetry.robotStatus | Flutter autonomousMode |
|--------------|-----------------------------------|------------------------|
| `idle` | `idle` | false |
| `starting` | `moving` | true |
| `running` | `moving` | true |
| `stopping` | `moving` | true |
| `error` | `error` | false |

## 5. Error Handling

The ESP32 adapter handles the following error conditions:

| Condition | Flutter Behavior |
|-----------|-----------------|
| Connection timeout | `StateError` thrown; connection status set to `error` |
| Invalid JSON response | `FormatException` caught; connection status set to `error` |
| HTTP error (4xx/5xx) | `RobotCommunicationError` with status code |
| ESP32 unreachable | `SocketException` caught; connection status set to `error` |
| Repeated command | `RobotCommunicationError` or `UnsupportedError` as appropriate |

Telemetry poll failures are non-fatal: the last known state is preserved and
polling continues. The connection status reflects the last known state.

## 6. Network Configuration

### ESP32 Wi-Fi Setup

1. Configure `WIFI_SSID` and `WIFI_PASSWORD` in `firmware/esp32_controller/src/main.cpp`.
2. Flash the firmware to the ESP32.
3. Note the ESP32's IP address from the serial monitor.

### Flutter Configuration

Pass the ESP32's IP address to `AgriScanHome`:

```dart
AgriScanHome(esp32BaseUrl: "http://192.168.1.42")
```

Both devices must be on the same Wi-Fi network.

### Android Cleartext HTTP

For Android 9+ (API 28+), cleartext HTTP is blocked by default. For local
prototyping, add `android:usesCleartextTraffic="true"` to the
`<application>` tag in `AndroidManifest.xml`, or configure
`network_security_config.xml` to allow cleartext to the ESP32's IP.

**Security warning:** This is prototype firmware using unauthenticated HTTP.
Do not deploy outside a trusted local network without adding authentication
and TLS.

## 7. Phase Boundaries

Phase 3 implements robot status, autonomous start/stop, movement commands, spraying status and stop, and emergency stop. The following are NOT implemented in this phase:

| Phase | Feature | Status |
|-------|---------|--------|
| Phase 5 | Spraying status and stop | Implemented in Flutter; ESP-12E endpoint not implemented or verified |
| Phase 6 | Telemetry fields (battery level, motor status, Wi-Fi, camera status) | Implemented in Flutter; ESP-12E endpoint not implemented or verified |

The `RobotTelemetry` model has nullable fields for `batteryLevel`, `pumpState`, `leftMotorActive`, `rightMotorActive`, and `lastInspectionLocation`. The ESP32 adapter sets these to `null` in Phase 3 — they are not fabricated.

## 8. Testing

### Flutter Tests

Run from `agri_scan_mobile/`:

```bash
flutter test test/services/esp32_robot_communication_test.dart
```

Tests cover:
- Connection success and failure
- Start/stop autonomous mode
- Invalid responses and timeouts
- Duplicate command prevention
- Connection loss and recovery

### ESP32 Firmware Tests

Host-side tests can verify the lifecycle state machine and request handling.
Physical hardware testing requires an actual ESP32 and is documented
separately.

## 9. Security Limitations

This is prototype firmware for development and testing:

- No authentication or authorization on HTTP endpoints
- No TLS/HTTPS encryption (plain HTTP)
- No rate limiting
- No IP allowlisting

These must be addressed before production deployment outside a trusted
prototype network.
