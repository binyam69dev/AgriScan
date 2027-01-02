# AgriScan Flutter — Hardware Connection Guide

**Repository:** `D:\PROJECTS\AgriScan`  
**Flutter project:** `agri_scan_mobile`  
**Document type:** Hardware connection and setup guide  
**Status:** Documentation only — not authorized for implementation of hardware changes

---

## 1. Purpose

This document provides a practical, step-by-step guide for connecting and configuring the physical AgriScan hardware components. It is intended for hardware integration work after Flutter Phase 1–4 software is complete.

**Do not perform physical hardware integration until this document has been reviewed and all safety precautions understood.**

---

## 2. Component Identification

The AgriScan system uses the following hardware components:

| Component | Role | Notes |
|-----------|------|-------|
| ESP32-CAM | Camera capture and image upload to Flask AI backend | AI-Thinker-style form factor, OV3660 camera sensor |
| ESP32-CAM-MB V809 | USB programming adapter only | USB programming adapter, not a runtime controller |
| ESP-12E | Main robot controller | Movement, inspection coordination, pump control and safety enforcement |

**ESP-32S is explicitly excluded from this architecture.**

### Component Roles

| Component | Responsibility |
|-----------|--------------|
| ESP32-CAM | Captures JPEG images, uploads to Flask API, forwards prediction results to ESP-12E |
| ESP32-CAM-MB V809 | USB-to-UART programming adapter for flashing ESP32-CAM firmware only |
| ESP-12E | Main robot controller — owns movement, inspection coordination, pump control and safety enforcement |

---

## 3. Physical Programming Connection (ESP32-CAM)

### ESP32-CAM Programming Workflow

1. Connect the ESP32-CAM to the ESP32-CAM-MB V809 programming adapter using its matching board connector.
2. Connect the ESP32-CAM-MB V809 adapter to the development computer using USB.
3. Identify the correct serial port in the development environment.
4. Use the verified ESP32-CAM board configuration for flashing.
5. Upload firmware and inspect serial output to verify successful initialization.
6. Disconnect programming equipment before changing the runtime power arrangement.

### Important Notices

- **ESP32-CAM-MB V809 is a USB programming adapter only.** It is not the main runtime controller.
- **Do not assume AI-Thinker pin mapping without verification.** The exact OEM manufacturer and internal wiring revision of the physical ESP32-CAM board are not conclusively verified. Physical photographs support AI-Thinker-style board identification but do not prove exact pin-level wiring.
- **Do not invent GPIO assignments.** Board-specific GPIO mappings must be verified from physical hardware documentation before wiring.

---

## 4. Runtime Network Connection

All devices (ESP32-CAM, ESP-12E, Flutter app, Flask backend) must connect to **one shared Wi-Fi network**.

### Network Configuration

| Item | Configuration |
|------|---------------|
| Wi-Fi network | Single shared LAN for all devices |
| ESP-12E | Connects to shared Wi-Fi as a client |
| ESP32-CAM | Connects to shared Wi-Fi as a client |
| Flask backend | Runs on a host reachable from ESP32-CAM and Flutter |
| Flutter app | Runs on Android device on same Wi-Fi |

### Network Addresses

**Important:** Do **not** use the Android emulator address `10.0.2.2` for physical hardware. Physical devices require the actual reachable LAN IP address of the Flask computer.

| Component | Address Type | Notes |
|-----------|--------------|-------|
| Flask backend | Local LAN IP | Must be reachable from both ESP32-CAM and Flutter app |
| ESP-12E | Local LAN IP | Configured in Flutter app as ESP-12E base URL |
| ESP32-CAM | Local LAN IP | Configured for Flask uploads and ESP-12E result forwarding |

### Configuration Steps

1. Configure Wi-Fi SSID and password in ESP-12E firmware.
2. Configure Wi-Fi SSID and password in ESP32-CAM firmware.
3. Connect both devices to the same Wi-Fi network.
4. Determine the IP address of each device (via router DHCP table or serial output).
5. Configure Flask base URL in Flutter settings (use actual LAN IP, not 10.0.2.2).
6. Configure ESP32-CAM upload URL (Flask API base URL).
7. Configure ESP32-CAM result forwarding URL (ESP-12E base URL).
8. Verify connectivity by pinging each device from the development computer.

---

## 5. Motor and Pump Electrical Connections

**Critical:** Do not invent GPIO assignments, board pin mappings, voltage ratings, wiring diagrams or electrical specifications. The exact ESP-12E board variant, ESP32-CAM clone routing, motor driver and pump electrical specifications must be verified from physical hardware and manufacturer documentation before wiring instructions can be finalized.

### General Architecture

| Component | Connection Responsibility |
|-----------|---------------------------|
| ESP-12E GPIO | Control signals to motor driver |
| Motor driver | Power output to DC motors |
| Pump relay/driver | Switched pump power |
| External power supply | Power for motors and pump |
| Common ground | Shared ground reference where required |

### Critical Safety Rules

| Rule | Reason |
|------|--------|
| **Motor and pump loads must NOT be powered directly from ESP-12E GPIO pins.** | GPIO pins cannot supply motor/pump current. |
| **Use an appropriate external power supply for motors and pump.** | GPIO pins cannot supply sufficient current. |
| **Establish a common ground where required by the chosen driver/control circuit.** | Prevents floating ground issues. |
| **Verify voltage, current, polarity and component ratings before connecting power.** | Prevents component damage. |
| **Provide suitable protection against inductive voltage spikes and electrical noise.** | Protects electronics from motor/pump switching transients. |
| **Keep ESP32-CAM power stable during camera operation.** | Prevents camera brownout during image capture. |

### What Is NOT Approved

- **Do not invent GPIO assignments.** Pin numbers must come from board documentation.
- **Do not invent pinout tables.** Exact ESP-12E board variant, ESP32-CAM clone routing, motor driver and pump electrical specifications must be verified from physical hardware documentation.
- **Do not connect motors or pumps directly to ESP-12E GPIO pins.** GPIO pins cannot supply motor/pump current.
- **Do not connect or disconnect high-current loads while powered.** This is unsafe.

---

## 6. Safety and First-Power-Up Sequence

### Staged Power-Up Procedure

Follow this sequence exactly. Do not skip steps.

| Step | Action | Purpose |
|------|--------|---------|
| 1 | Identify and verify every board and component | Confirm correct hardware before powering |
| 2 | Verify supply voltage and polarity using appropriate instruments | Prevent damage from incorrect voltage |
| 3 | Verify ground connections | Prevent floating ground issues |
| 4 | Test controller power without motors or pump | Verify ESP-12E boots correctly |
| 5 | Test Wi-Fi connectivity | Verify network communication |
| 6 | Test ESP32-CAM programming and camera initialization | Verify camera works |
| 7 | Test motor-driver outputs without attaching mechanical loads | Verify motor driver without load risk |
| 8 | Test motor direction with robot safely supported | Verify movement direction safely |
| 9 | Test pump switching separately with appropriate fluid and electrical precautions | Verify pump control safely |
| 10 | Integrate the system only after individual checks pass | Full system integration |
| 11 | Verify emergency-stop behavior before autonomous movement or spraying | Safety-critical validation |
| 12 | Perform supervised inspection and spraying validation only after safety checks | Full operational testing |

### Critical Safety Rules

| Rule | Reason |
|------|--------|
| Never connect or disconnect high-current loads while powered. | Prevents arcing and damage. |
| Verify voltage and polarity before connecting power. | Prevents component destruction. |
| Verify all ground connections. | Prevents floating ground issues. |
| Test motor direction with robot safely supported. | Prevents unexpected movement. |
| Verify emergency-stop behavior before autonomous movement or spraying. | Safety-critical validation. |
| Perform supervised inspection and spraying only after safety checks pass. | Prevents unsafe operation. |

---

## 7. Communication and Responsibility Diagram

```mermaid
graph LR
    subgraph Flutter_App [Flutter Android App]
        F1[Flutter UI]
        F2[Flutter API Client]
    end

    subgraph Flask [Flask Backend + Keras Model]
        F3[POST /api/predict]
        F4[GET /api/health]
    end

    subgraph ESP32CAM [ESP32-CAM]
        C1[Camera Capture]
        C2[JPEG Upload to Flask]
        C3[Prediction Result Forward]
    end

    subgraph ESP12E [ESP-12E Controller]
        E1[Movement Control]
        E2[Inspection Coordination]
        E3[Pump Control & Safety]
        E4[Emergency Stop Latch]
    end

    subgraph Motors [Motors & Pump]
        M1[Left Motor]
        M2[Right Motor]
        M3[Pump via Relay]
    end

    %% Network connections
    F1 ---|HTTP| E1
    F1 ---|HTTP| F3
    C1 ---|JPEG| F3
    C3 ---|Result| E2
    E1 ---|Control| M1
    E1 ---|Control| M2
    E3 ---|Switch| M3

    %% Network
    F1 -.->|Shared Wi-Fi| F3
    C1 -.->|Shared Wi-Fi| F3
    C3 -.->|Shared Wi-Fi| E2
    E1 -.->|Shared Wi-Fi| M1
    E1 -.->|Shared Wi-Fi| M2
    E3 -.->|Shared Wi-Fi| M3
```

**Device Responsibilities:**

| Component | Responsibility |
|-----------|----------------|
| Flutter App | Supervisory UI, inspection requests, history display |
| ESP-12E | Main controller: movement, inspection coordination, pump control, safety |
| ESP32-CAM | Camera capture, image upload to Flask, prediction result forwarding |
| Flask | AI prediction using Keras model |
| Motor Driver | ESP-12E-controlled motor power |
| Pump Relay | ESP-12E-controlled pump switching |

---

## 8. Automatic Spraying Policy

**Spraying is automatic.** Flutter does not request user approval for every treatment.

### ESP-12E Evaluation Criteria

The ESP-12E alone evaluates the following before authorizing spraying:

| Factor | Requirement |
|--------|-------------|
| Prediction validity | Prediction must be valid (parseable, well-formed) |
| Provider | Must be an approved provider (e.g., Keras) |
| Disease classification | Label must be "diseased" |
| Confidence threshold | At least 0.80 |
| Uncertainty | Must NOT be uncertain |
| Inspection state | Inspection must be completed |
| Emergency stop | Must NOT be active |
| Local actuator safety | Local safety conditions must pass |

### Spraying Blocked For

Spraying is **blocked** for:
- Healthy predictions
- Uncertain predictions
- Invalid predictions
- Failed or timed-out inspections
- Mock, unknown or non-production predictions
- Emergency-stop conditions
- Unsafe controller states

### Flutter Responsibilities

Flutter is **supervisory only**:
- Displays treatment authorization status (approved/denied/pending)
- Displays pump state (on/off) from telemetry — read-only
- Displays spraying progress (started/in-progress/complete)
- Displays spraying completion status
- Reports spraying errors and timeouts
- Maintains spraying history with `source: 'robot'`

Flutter **does not**:
- Authorize spraying
- Control pump activation/deactivation
- Make treatment decisions
- Bypass ESP-12E safety

**No automatic spraying or movement restart after reconnection or emergency stop.**

---

## 9. ESP-12E Firmware Endpoint Contract

The following routes are **firmware responsibilities**. Flutter consumes them but does not implement them.

| Method | Route | Purpose | Status |
|--------|-------|---------|--------|
| GET | `/api/v1/robot/status` | Robot status | Firmware responsibility |
| POST | `/api/v1/robot/autonomy/start` | Start autonomy | Firmware responsibility |
| POST | `/api/v1/robot/autonomy/stop` | Stop autonomy | Firmware responsibility |
| POST | `/api/v1/robot/emergency-stop` | Emergency stop | Firmware responsibility |
| POST | `/api/v1/robot/movement/{direction}` | Movement command | Firmware responsibility |
| POST | `/api/v1/inspection/start` | Start inspection | Firmware responsibility |
| GET | `/api/v1/inspection/status` | Inspection status | Firmware responsibility |
| POST | `/api/v1/inspection/result` | Receive prediction result | Firmware responsibility |
| GET | `/api/v1/spraying/status` | Spraying status | Firmware responsibility |
| POST | `/api/v1/spraying/stop` | Stop spraying | Firmware responsibility |

**Clearly separate:** Flutter HTTP client code exists for these routes, but the Flask/ESP-12E server-side implementation is firmware responsibility and has **not** been hardware-verified.

---

## 10. Phase Status Summary

| Phase | Status |
|-------|--------|
| Phase 1 — Foundation and architecture | Flutter software complete |
| Phase 2 — Manual AI diagnosis | Flutter software complete, validation limitation documented |
| Phase 3 — Robot communication and movement | Flutter software complete, firmware integration unverified |
| Phase 4 — Automatic inspection | Flutter software complete, firmware integration unverified |
| Phase 5 — Automatic spraying supervision | Flutter software complete; hardware unverified |
| Phase 6 — Telemetry and system monitoring | Flutter software complete; hardware unverified |
| Phase 7 — Full integration and delivery | Flutter software complete; hardware unverified |

**Flutter software implementation complete across all seven phases.** Firmware integration and physical hardware validation remain pending.

---

**This document is a planning document only. It does not authorize hardware modification or physical integration. Physical hardware work requires separate owner approval.**

**End of document.**