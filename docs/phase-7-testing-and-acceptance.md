# AgriScan Phase 7 — Testing and Acceptance

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**HEAD:** `1687cffdada914406961c3125f354b3428b83687`
**Date:** 2026-12-27
**Status:** Documented — awaiting owner approval for implementation

---

## 1. Purpose

This document defines the test scenarios, expected results, failure cases, and objective acceptance criteria for AgriScan Phase 7 — Digital Simulation. All tests are consistent with the approved architecture (`docs/phase-7-digital-simulation-architecture.md`) and requirements (`docs/phase-7-functional-and-nonfunctional-requirements.md`).

Test images are existing images from `ai_training/dataset/split_manifest.json` test partition. No dataset images are created, copied, or distributed.

---

## 2. Test Files and Coverage

| Test File | Scope |
|---|---|
| `simulation/tests/test_camera.py` | Camera loads images from test-partition manifest only; rejects out-of-partition selections |
| `simulation/tests/test_robot.py` | State machine transitions and invalid transition rejection |
| `simulation/tests/test_navigation.py` | Five fixed locations, deterministic movement |
| `simulation/tests/test_controller.py` | Full inspection cycle: camera → API → record per location; error handling |
| `simulation/tests/test_integration.py` | End-to-end via Flask test client; `POST /api/predict` with real test image; verify response fields |

---

## 3. Required Test Scenarios

| Test ID | Scenario | Expected Result | Requirement Trace |
|---|---|---|---|
| T-P7-001 | Successful inspection returns to IDLE | Submit valid image, receive valid prediction; robot transitions `PROCESSING → IDLE`, ready for next inspection | FR-P7-011, FR-P7-020 |
| T-P7-002 | Recoverable failure returns to IDLE | Invalid image (e.g., corrupt JPEG); robot transitions `PROCESSING → IDLE`, proceeds to next location | FR-P7-008, FR-P7-028 |
| T-P7-003 | Provider-unavailable retry limit | HTTP 503 on first 3 attempts, success on 4th; system retries 3 times, succeeds on 4th, continues | FR-P7-026 |
| T-P7-004 | Provider-unavailable exhausted | HTTP 503 on all 4 attempts; robot records failure, continues to next location | FR-P7-026, FR-P7-028 |
| T-P7-005 | Timeout causes zero retries | API timeout; no retry, record failure, continue to next location | FR-P7-027 |
| T-P7-006 | Fatal failure stops inspections | Fatal error (e.g., manifest corruption); system enters `ERROR`, stops all further inspections | FR-P7-025, FR-P7-029 |
| T-P7-007 | Successful run returns HOME | All 5 inspections succeed; robot transitions `IDLE → RETURNING_HOME → COMPLETED` | FR-P7-003, FR-P7-023 |
| T-P7-008 | Persistence failure prevents COMPLETED | Result write fails on final record; system transitions `RETURNING_HOME → ERROR`, does not report `COMPLETED` | FR-P7-024 |
| T-P7-009 | Exactly five records | Records exist for all 5 locations, including any failed inspections | FR-P7-015 |
| T-P7-010 | Failed record retains location + image | Failed inspection record retains `virtual_location` and `image_identifier`; prediction fields null | FR-P7-016 |
| T-P7-011 | No image bytes or probabilities persisted | No probability vectors or image bytes in any output file | FR-P7-019 |
| T-P7-012 | Unique run ID; no overwrite | Each run generates unique run ID and new file; existing run results not overwritten | FR-P7-018 |
| T-P7-013 | Invalid transition rejected | `CAPTURING → MOVING` without API call is rejected | FR-P7-022 |
| T-P7-014 | Explicit keras provider | Controller selects `provider_id="keras"` explicitly, not default `mock` | FR-P7-013 |
| T-P7-015 | Multipart form data | Request uses `multipart/form-data` with file field named `image` | FR-P7-012 |
| T-P7-016 | First five test-partition images in manifest order | Camera selects first 5 images from `splits.test.files` in manifest order; image N → Location N | FR-P7-005, FR-P7-006 |
| T-P7-017 | No substitution/reordering/skipping | Missing image recorded as failed; no substitute image used; next location proceeds | FR-P7-008, FR-P7-009 |

---

## 4. Failure Cases

| Failure Case | HTTP Status | Expected Behavior |
|---|---|---|
| Missing image field | 400 (`MISSING_IMAGE`) | Record failure, continue to next location, no retry |
| Empty file | 400 (`EMPTY_FILE`) | Record failure, continue to next location, no retry |
| Invalid/corrupt image | 400 (`INVALID_IMAGE`) | Record failure, continue to next location, no retry |
| Oversized image | 413 (`FILE_TOO_LARGE`) | Record failure, continue to next location, no retry |
| Unsupported format | 415 (`UNSUPPORTED_FORMAT`) | Record failure, continue to next location, no retry |
| Provider unavailable (retryable) | 503 (`PROVIDER_UNAVAILABLE`) | Retry up to 3 times after initial (4 total); if exhausted, record failure, continue |
| Timeout | — | No retry, record failure, continue to next location |
| Other 4xx/5xx | Various | No retry, record failure, continue to next location |
| Internal server error | 500 (`INTERNAL_ERROR`) | No retry, record failure, continue to next location |
| Manifest corruption | — | Fatal; enter terminal `ERROR`, stop all inspections |
| Component init failure | — | Fatal; enter terminal `ERROR`, stop all inspections |
| Persistence failure | — | `RETURNING_HOME → ERROR`; do not report `COMPLETED`; stop all activity |
| Invalid state transition | — | Reject transition; if fatal, enter terminal `ERROR` |

---

## 5. Acceptance Criteria

Phase 7 implementation is accepted only when **all** of the following are satisfied:

| # | Criterion | Verification Method |
|---|---|---|
| AC-P7-001 | `simulation/` package is a top-level package separate from `ai_services/` and `backend/` | File system inspection; import test from repository root |
| AC-P7-002 | CLI command `python -m simulation.run` executes from repository root | Execute command; verify successful run |
| AC-P7-003 | Exactly five fixed locations defined (Location_1 … Location_5) | Code inspection; navigation test |
| AC-P7-004 | First five test-partition images selected in manifest order; image N → Location N | Camera test against `split_manifest.json` |
| AC-P7-005 | `POST /api/predict` called with `multipart/form-data`, file field `image` | Controller test; integration test |
| AC-P7-006 | `keras` provider explicitly selected (not default `mock`) | Controller test; verify `provider_id="keras"` |
| AC-P7-007 | HTTP 503 retried max 3 times after initial (4 total); no other error retried | Controller test; mock 503/timeout/invalid responses |
| AC-P7-008 | Timeout causes zero retries | Controller test; mock timeout |
| AC-P7-009 | Recoverable failures return to `IDLE` and continue | Robot test; controller test |
| AC-P7-010 | Fatal errors enter terminal `ERROR`; no further inspections | Robot test; manifest corruption scenario |
| AC-P7-011 | `COMPLETED` requires both HOME return and successful persistence | Robot test; results test |
| AC-P7-012 | Persistence failure → `RETURNING_HOME → ERROR`; no `COMPLETED` | Results test; simulate write failure |
| AC-P7-013 | Exactly five inspection records per run, including failures | Results test; count records |
| AC-P7-014 | Failed records retain location + image identifier; null prediction fields | Results test; inspect failed record fields |
| AC-P7-015 | No probability vectors or image bytes persisted | Results test; inspect output JSON |
| AC-P7-016 | Unique run ID per run; no overwrite of existing results | Results test; run twice, verify two files |
| AC-P7-017 | Invalid transitions rejected | Robot test; attempt invalid transitions |
| AC-P7-018 | Full test suite passes with zero failures | Execute `pytest simulation/tests -q` |
| AC-P7-019 | No new dependencies added | Requirements files unchanged |
| AC-P7-020 | `development-roadmap.md` and `gitlog.txt` untouched | Git diff verification |

---

## 6. Test Environment

- Run from repository root: `D:\PROJECTS\AgriScan`
- Use existing Python environment with Flask and TensorFlow installed
- Tests use Flask's test client (no live server required)
- No new dependencies installed
- No dataset images created, copied, or distributed

---

## 7. Cross-References

| Document | Purpose |
|---|---|
| `docs/phase-7-digital-simulation-architecture.md` | Architecture, components, state machine |
| `docs/phase-7-functional-and-nonfunctional-requirements.md` | Functional and non-functional requirements |
| `docs/phase-7-implementation-plan.md` | Ordered implementation tasks |
| `docs/phase-7-data-and-results-specification.md` | JSON schema, manifest selection, persistence rules |
| `docs/phase-7-risk-and-decision-register.md` | Risks, limitations, decisions |
| `phase-6-model-training-and-evaluation.md` | Phase 6 model and checkpoint details |

---

**Stop after reporting. Await explicit owner approval for any next action.**
