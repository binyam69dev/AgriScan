# AgriScan Phase 7 — Implementation Plan

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**HEAD:** `1687cffdada914406961c3125f354b3428b83687`
**Date:** 2026-12-27
**Status:** Plan only — not permission to implement
**Depends on:** Explicit owner approval of this architecture and requirements

---

## 1. Purpose

This document presents an ordered implementation plan for AgriScan Phase 7 — Digital Simulation. It is a **plan only**; it does not authorize implementation, does not create the `simulation/` package, and does not modify any code, tests, dependencies, datasets, or model files.

All tasks respect the approved boundaries: `simulation/` is separate from `ai_services/` and `backend/`; all inference flows through `POST /api/predict`; no new dependencies; no physical hardware.

---

## 2. Pre-Implementation Dependencies

Before any implementation task may begin, the following must be satisfied:

| Dependency | Status | Notes |
|---|---|---|
| Owner approval of `docs/phase-7-digital-simulation-architecture.md` | Pending | This document |
| Owner approval of `docs/phase-7-functional-and-nonfunctional-requirements.md` | Pending | This document |
| Owner approval of `docs/phase-7-testing-and-acceptance.md` | Pending | Acceptance criteria must be approved before tests are written |
| Phase 6 checkpoint `models/best_model.keras` present | ✅ Present | SHA-256 `d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a` |
| `POST /api/predict` endpoint registered | ✅ Present | Registered in `backend/app/__init__.py` |
| Test manifest `ai_training/dataset/split_manifest.json` present | ✅ Present | 1,403 test images; first 5 verified on disk |
| TensorFlow 2.15.1 installed (M-2 approved) | ✅ Present | Verified working |
| Flask version alignment | Review required | `backend/requirements.txt` declares `Flask==3.1.3`; installed runtime reports Flask 3.0.3. Documented as environment verification item; no dependency changes made. |

---

## 3. Ordered Implementation Tasks

| # | Task | Module | Dependencies | Verification Checkpoint |
|---|---|---|---|---|
| 1 | Create `simulation/__init__.py` (package marker) | `simulation/` | Owner approval | Package importable |
| 2 | Create `simulation/navigation.py` — five fixed locations | `simulation/navigation/` | Task 1 | Location list deterministic |
| 3 | Create `simulation/camera/camera.py` — load first 5 test-partition images from manifest | `simulation/camera/` | Task 1 | Reads manifest; rejects out-of-partition |
| 4 | Create `simulation/robot/robot.py` — state machine with valid/invalid transitions | `simulation/robot/` | Task 1 | Transition table enforced; invalid transitions rejected |
| 5 | Create `simulation/results.py` — JSON persistence with unique run IDs, never overwrite | `simulation/` | Task 1 | Unique file per run; schema matches spec |
| 6 | Create `simulation/controller.py` — inspection cycle: camera → `POST /api/predict` → record | `simulation/` | Tasks 2,3,4,5 | Explicit keras provider; multipart/form-data; 503 retry max 4 attempts |
| 7 | Create `simulation/run.py` — CLI entry point `python -m simulation.run` | `simulation/` | Tasks 1–6 | Invocable from repository root |
| 8 | Create `simulation/tests/test_camera.py` | `simulation/tests/` | Task 3 | Manifest loading, partition rejection |
| 9 | Create `simulation/tests/test_robot.py` | `simulation/tests/` | Task 4 | State transitions, invalid transitions, ERROR terminal |
| 10 | Create `simulation/tests/test_navigation.py` | `simulation/tests/` | Task 2 | Five fixed locations, deterministic movement |
| 11 | Create `simulation/tests/test_controller.py` | `simulation/tests/` | Task 6 | Retry policy, recoverable/fatal errors, completion |
| 12 | Create `simulation/tests/test_integration.py` — Flask test client vs `POST /api/predict` | `simulation/tests/` | Task 6 | End-to-end prediction with real test image |
| 13 | Run full test suite; verify all acceptance criteria pass | `simulation/tests/` | Tasks 8–12 | All tests pass; no regressions |

---

## 4. Boundaries and Constraints (Must Not Be Violated)

| Boundary | Enforced By |
|---|---|
| `simulation/` never imports model inference/preprocessing from `ai_services/` | Code review |
| All inference via `POST /api/predict` only | Code review |
| Explicit `keras` provider selection (not default `mock`) | Code review |
| `multipart/form-data` with `image` field | Code review |
| No new dependencies | Requirements files unchanged |
| No physical robot/hardware/GUI | Architecture |
| No training/retraining | D-09 boundary |
| Dataset splits/manifests/labels unchanged | Architecture |
| `development-roadmap.md` and `gitlog.txt` untouched | Git safeguards |
| `ERROR` terminal; no further inspections | State machine |
| `COMPLETED` requires HOME + persistence | State machine |
| Exactly 5 records per run | Results schema |
| No image bytes or probability arrays persisted | Results schema |
| Unique run IDs; never overwrite | Results persistence |

---

## 5. Verification Checkpoints

| Checkpoint | When | Criterion |
|---|---|---|
| CP-1 | After Task 1 | `simulation/` package importable from repository root |
| CP-2 | After Task 3 | Camera loads first 5 test-partition images in manifest order; rejects out-of-partition |
| CP-3 | After Task 4 | State machine accepts all valid transitions; rejects all invalid transitions; `ERROR` terminal |
| CP-4 | After Task 6 | Controller sends `multipart/form-data` with `image` field; explicitly selects keras; retries 503 max 4 attempts; no timeout retry |
| CP-5 | After Task 7 | `python -m simulation.run` executes end-to-end from repository root |
| CP-6 | After Task 12 | Integration test passes against real `POST /api/predict` with a real test image |
| CP-7 | After Task 13 | Full test suite passes; zero failures; no regressions in Phases 1–6 |

---

## 6. What This Plan Does NOT Authorize

- Creating the `simulation/` implementation package before owner approval
- Modifying any Phase 1–6 code, tests, dependencies, datasets, or model files
- Adding new dependencies to any requirements file
- Modifying `development-roadmap.md` or `gitlog.txt`
- Running tests or training
- Committing, pushing, or any Git operations

---

**Stop after reporting. Await explicit owner approval for any next action.**
