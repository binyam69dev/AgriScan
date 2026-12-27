# AgriScan Phase 7 — Functional and Non-Functional Requirements

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**HEAD:** `1687cffdada914406961c3125f354b3428b83687`
**Date:** 2026-12-27
**Status:** Documented — awaiting owner approval for implementation

---

## 1. Purpose

This document defines the functional requirements (FR-P7-*) and non-functional requirements (NFR-P7-*) for AgriScan Phase 7 — Digital Simulation. All requirements are consistent with the approved Phase 7 architecture (`docs/phase-7-digital-simulation-architecture.md`) and the actual Phase 1–6 implementation.

---

## 2. Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| FR-P7-001 | The simulation shall be a top-level `simulation/` Python package at the repository root, separate from `ai_services/` and `backend/`. | Must |
| FR-P7-002 | The simulation shall provide a CLI entry point invocable as `python -m simulation.run` from the repository root. | Must |
| FR-P7-003 | The simulation shall define exactly five fixed virtual inspection locations (Location_1 … Location_5). | Must |
| FR-P7-004 | Robot movement between locations shall be instantaneous and deterministic. | Must |
| FR-P7-005 | The simulation shall select the first five images from the test partition of `ai_training/dataset/split_manifest.json` in manifest order. | Must |
| FR-P7-006 | Image N shall be assigned to Location N (first → Location_1, …, fifth → Location_5). | Must |
| FR-P7-006 | Each inspection record shall include the image identifier and `source_partition: "test"`. | Must |
| FR-P7-007 | The simulation shall not create, copy, or distribute dataset images. | Must |
| FR-P7-008 | If a selected image is missing, inaccessible, or invalid, that location's inspection shall be recorded as failed. | Must |
| FR-P7-009 | The simulation shall not substitute, reorder, or silently skip any selected image entry. | Must |
| FR-P7-010 | The simulation shall continue to the next location when safe after a recoverable failure. | Must |
| FR-P7-011 | The simulation shall submit each captured image to the backend via `POST /api/predict` using Flask's test client. | Must |
| FR-P7-012 | The request shall be `multipart/form-data` with the file field named `image`. | Must |
| FR-P7-013 | The simulation shall explicitly select the `keras` provider (`provider_id="keras"`); it must not silently use the default `mock` provider. | Must |
| FR-P7-014 | The simulation shall not create a second preprocessing or inference pipeline; it shall reuse the existing API and AI service. | Must |
| FR-P7-015 | The simulation shall record exactly five inspection records per run, one per location, including any failed inspections. | Must |
| FR-P7-016 | Failed inspection records shall retain the location and image identifier, with null prediction fields (`prediction_label`, `confidence`, `provider`, `is_uncertain` all null). | Must |
| FR-P7-017 | The simulation shall persist run-level and per-inspection results as JSON to `simulation/results/`. | Must |
| FR-P7-018 | Each run shall generate a unique run identifier and a new output file; existing run results shall never be overwritten. | Must |
| FR-P7-019 | The simulation shall not persist probability vectors or image bytes. | Must |
| FR-P7-020 | The robot state machine shall support states: `IDLE`, `MOVING`, `CAPTURING`, `PROCESSING`, `RETURNING_HOME`, `COMPLETED`, `ERROR`. | Must |
| FR-P7-021 | Valid transitions shall be exactly as defined in the state-transition table (Section 5.2 of the architecture document). | Must |
| FR-P7-022 | Invalid transitions shall be rejected (e.g., `CAPTURING → MOVING` without API call, `ERROR → any state`). | Must |
| FR-P7-023 | `COMPLETED` shall require both successful return to HOME and successful persistence of final JSON results. | Must |
| FR-P7-024 | Final persistence failure shall transition `RETURNING_HOME → ERROR` (terminal) and shall not report successful completion. | Must |
| FR-P7-025 | `ERROR` shall be terminal; no further inspections occur after entering `ERROR`. | Must |
| FR-P7-026 | Only HTTP 503 provider-unavailable errors shall be retried, with a maximum of 3 retries after the initial attempt (4 attempts total). | Must |
| FR-P7-027 | Timeouts, invalid images, unsupported formats, oversized images, and other HTTP errors shall not be retried. | Must |
| FR-P7-028 | Recoverable failures shall return to `IDLE` and allow the next inspection to proceed when safe. | Must |
| FR-P7-029 | Fatal internal errors (invalid state transition, corrupted manifest, component initialization failure, persistence failure) shall stop the simulation and enter `ERROR`. | Must |

---

## 3. Non-Functional Requirements

| ID | Requirement | Priority |
|---|---|---|
| NFR-P7-001 | The robot shall be software-only and virtual; no physical robot hardware, GUI, actuators, or hardware dependencies shall be required. | Must |
| NFR-P7-002 | No new dependencies shall be installed or added to requirements files. | Must |
| NFR-P7-003 | All AI inference and preprocessing shall remain exclusively in `ai_services/`. | Must |
| NFR-P7-004 | `simulation/` shall not import Flask, TensorFlow, Keras, Pillow, NumPy, or any model-loading/preprocessing logic directly. | Must |
| NFR-P7-005 | Dataset splits, manifests, labels, and image membership shall remain unchanged. | Must |
| NFR-P7-006 | `development-roadmap.md` and `gitlog.txt` shall not be modified. | Must |
| NFR-P7-007 | No redistribution of datasets, pretrained weights, or trained model artifacts without separate legal review (D-07). Internal use only. | Must |
| NFR-P7-008 | The simulation shall not authorize or perform any training, retraining, or fine-tuning (D-09 covers only the first completed run). | Must |
| NFR-P7-009 | Execution shall be deterministic given the same manifest order and provider behavior. | Should |
| NFR-P7-010 | Result files shall use unique run IDs to prevent accidental overwrite. | Must |

---

## 4. Operational Constraints (Preserved Owner Decisions)

| Decision | ID | Status | Constraint |
|---|---|---|---|
| Exactly five fixed locations | — | Approved | One fixed image per location; no substitution, reordering, or skipping |
| Retry policy | — | Approved | HTTP 503 only, max 3 retries after initial attempt (4 total) |
| No timeout retry | — | Approved | Timeouts cause zero retries |
| Recoverable failures | — | Approved | Recorded; simulation may continue when safe |
| Fatal errors | — | Approved | Stop simulation; `ERROR` is terminal |
| Completion | — | Approved | Requires HOME return AND successful persistence |
| Persistence failure | — | Approved | Prevents `COMPLETED`; terminal `ERROR` |
| Results storage | — | Approved | `simulation/results/`, unique run IDs, never overwrite |
| Record count | — | Approved | Exactly five location-level inspection records |
| Failed records | — | Approved | Retain location and image identifier; null prediction fields |
| No stored media | — | Approved | No image bytes or probability arrays |
| CLI command | — | Approved | `python -m simulation.run` |
| No new dependencies | — | Approved | No GUI, physical robot, hardware, actuators, or new dependencies |

---

**Stop after reporting. Await explicit owner approval for any next action.**
