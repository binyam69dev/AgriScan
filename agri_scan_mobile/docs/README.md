# AgriScan Flutter Documentation Index

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**Flutter project:** `agri_scan_mobile`
**Document type:** Implementation specifications for Flutter development phases 1–7

---

## Purpose

This directory contains the official Flutter implementation specifications for all seven phases of AgriScan mobile development. These documents are **design and requirements specifications only**. They do not authorize implementation, dependency installation, code changes, commits, pushes, merges, or any phase work. Each development phase requires separate explicit owner approval before execution begins.

---

## Confirmed System Architecture

All seven documents follow this hardware architecture:

| Component | Role |
|-----------|------|
| **ESP-12E** | Main robot controller: movement, inspection coordination, automatic spraying |
| **ESP32-CAM** | Camera, image capture, AI communication |
| **ESP32-CAM-MB** | USB programming adapter only |
| **ESP-32S** | Not required |
| **Flask + Keras model** | AI inference (`POST /api/predict`) |
| **Flutter Android app** | User interface, supervision, monitoring, history |

All devices communicate over one shared Wi-Fi network.

### Intended Integration Flow

```
Flutter → ESP-12E                          (robot operations: start/stop, status)
Flutter → Flask                            (manual AI diagnosis: POST /api/predict)
ESP32-CAM → Flask                          (automatic image prediction: POST /api/predict)
ESP32-CAM → ESP-12E                        (inspection result communication)
ESP-12E → Flutter                          (inspection, spraying, robot status)
```

No additional backend endpoints or communication protocols may be invented. Protocol details that must be confirmed by the backend/firmware workstream are noted in the relevant phase documents.

---

## Seven-Phase Roadmap

| Phase | Title | Status | Dependencies |
|-------|-------|--------|--------------|
| Phase 1 | Foundation and Architecture | Implemented | None |
| Phase 2 | Manual AI Diagnosis | Implemented | Phase 1 |
| Phase 3 | Robot Communication and Movement | Implemented | Phase 1, Phase 2 |
| Phase 4 | Automatic Inspection | Implemented | Phase 1, Phase 2, Phase 3 |
| Phase 5 | Automatic Spraying Supervision | Software complete; hardware unverified | Phase 1–4 |
| Phase 6 | Telemetry and System Monitoring | Software complete; hardware unverified | Phase 1–4 |
| Phase 7 | Full Integration and Delivery | Complete; hardware unverified | Phase 1–6 |

### Execution Order

Phases must be executed in numerical order: 1 → 2 → 3 → 4 → 5 → 6 → 7. Each phase requires separate explicit owner approval before implementation begins.

---

## Links to Phase Documents

1. [Phase 1 — Foundation and Architecture](phase-1-foundation-architecture.md)
2. [Phase 2 — Manual AI Diagnosis](phase-2-manual-ai-diagnosis.md)
3. [Phase 3 — Robot Communication and Movement](phase-3-robot-communication-movement.md)
4. [Phase 4 — Automatic Inspection](phase-4-automatic-inspection.md)
5. [Phase 5 — Automatic Spraying Supervision](phase-5-automatic-spraying-supervision.md)
6. [Phase 6 — Telemetry and System Monitoring](phase-6-telemetry-system-monitoring.md)
7. [Phase 7 — Full Integration and Delivery](phase-7-full-integration-delivery.md)

---

## Architectural and Safety Rules (All Phases)

- **ESP-12E owns actual movement and pump safety.** Flutter is a supervisory application and cannot bypass controller safety.
- **Emergency stop must remain available** at all times when connected.
- **No automatic movement or spraying resumption after reconnection.**
- **Uncertain or invalid predictions must not be presented as approved treatment.**
- **Hardware readings must come from real telemetry.** Missing or stale telemetry must be clearly identified.
- **Failed operations must not be stored as successful operations.**
- **Prevent duplicate inspection, prediction, and spraying records.**
- **Preserve the existing manual diagnosis workflow.**
- **Do not introduce simulated hardware data as real operational data.**

---

## Current Reported Phase Status

| Phase | Implementation Status | Notes |
|-------|----------------------|-------|
| Phase 1 — Foundation and Architecture | Implemented | Flutter source complete; firmware integration unverified |
| Phase 2 — Manual AI Diagnosis | Implemented | Flutter source complete; image validation and AI diagnosis documented |
| Phase 3 — Robot Communication and Movement | Implemented; firmware integration unverified | Flutter adapters implemented; ESP-12E endpoints not implemented or verified |
| Phase 4 — Automatic Inspection | Implemented; firmware integration unverified | Flutter inspection workflow complete; ESP-12E endpoints not implemented or verified |
| Phase 5 — Automatic Spraying Supervision | Software complete; hardware unverified | Flutter-side spraying supervision implemented; ESP-12E endpoints not implemented or verified |
| Phase 6 — Telemetry and System Monitoring | Software complete; hardware unverified | Flutter telemetry UI implemented; ESP-12E endpoints not implemented or verified |
| Phase 7 — Full Integration and Delivery | Complete; hardware unverified | All Flutter phases integrated and tested; 222/222 tests pass; Android debug APK built; ESP-12E firmware endpoints not implemented or verified |

Completed Flutter source code does not establish physical hardware validation. All ESP-12E firmware endpoints for Phases 3–5 remain unimplemented and unverified against physical hardware.

---

## Documentation Maintenance Rules

- All seven documents must remain consistent with each other and with the overall AgriScan roadmap.
- Do not contradict terminology or architecture across documents.
- Update documents when backend, firmware, or Flutter interfaces change.
- Distinguish clearly between already implemented functionality, functionality requiring extension, functionality not yet implemented, and functionality dependent on future backend or physical hardware integration.
- Documentation creation does not authorize feature implementation.

---

**This document is a planning document only. It does not authorize implementation, dependency installation, code changes, commits, pushes, merges, or any Flutter development work.**

**End of document.**