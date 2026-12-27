# AgriScan Phase 7 — Risk and Decision Register

**Repository:** `D:\PROJECTS\AgriScan`
**Branch:** `backup/pre-flutter-development`
**HEAD:** `1687cffdada914406961c3125f354b3428b83687`
**Date:** 2026-12-27
**Status:** Documented — awaiting owner approval for implementation

---

## 1. Purpose

This document records risks, known limitations, accepted owner decisions, unresolved questions, and mitigations for AgriScan Phase 7 — Digital Simulation. All entries are consistent with Phases 1–6 and the approved Phase 7 architecture.

---

## 2. Accepted Owner Decisions (Carried Forward)

| Decision | ID | Status | Relevance to Phase 7 |
|---|---|---|---|
| Training authorization (first run only) | D-09 | Completed | Phase 7 uses the existing checkpoint; no retraining authorized |
| Training configuration | M-1 | Approved | Model architecture and parameters are fixed |
| Dependency versions | M-2 | Approved | TensorFlow 2.15.1 verified; no new dependencies |
| Acceptance criteria | M-4 | Approved (provisional) | Phase 7 exercises the accepted model; no new acceptance thresholds |
| Reproducibility protocol | M-5 | Approved | Phase 7 is deterministic by manifest order; no reproducibility runs required |
| Curator review | D-05 | Accepted with limitation | External curator confirmation remains unavailable; uncertainty documented; does not block simulation |
| Source-map confirmation | D-06 | Accepted with limitation | Unresolved identities do not block simulation |
| Licensing/ShareAlike | D-07 | Approved internal-use-only | No redistribution; simulation is internal use only |

---

## 3. Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|---|
| R-P7-001 | `POST /api/predict` requires `multipart/form-data` with `image` field; simulation might send raw bytes | Low | Medium | Explicitly document content type; controller test verifies |
| R-P7-002 | `select_provider()` defaults to `"mock"` unless `provider_id="keras"` is explicit | Low | High | Controller must explicitly select keras; test T-P7-014 verifies |
| R-P7-003 | Keras provider unavailable (checkpoint missing/corrupt) → HTTP 503 | Low | Medium | Retry policy (max 4 attempts); then record failure, continue |
| R-P7-004 | Checkpoint is research baseline, not production-ready | — | High | Disclosed in documentation; simulation results carry same caveats |
| R-P7-005 | CPU inference (MobileNetV2, 2.27M params) may be slow for 5 sequential inspections | Medium | Low | Acceptable for simulation; no real-time requirement |
| R-P7-006 | Manifest path references may be invalid on different machines | Low | Medium | First 5 test images verified present on current disk |
| R-P7-007 | Persistence failure prevents `COMPLETED` | Low | Medium | `RETURNING_HOME → ERROR`; test T-P7-008 verifies |
| R-P7-008 | Accidental overwrite of existing run results | Low | Medium | Unique run IDs; never overwrite; test T-P7-012 verifies |
| R-P7-009 | Flask version alignment | Low | Medium | `backend/requirements.txt` declares `Flask==3.1.3`; installed runtime reports Flask 3.0.3. Documented as environment verification item; no dependency changes made. |

---

## 4. Known Limitations

| Limitation | Detail |
|---|---|
| Research baseline, not production-ready | The Phase 6 checkpoint has documented deviations (data augmentation not implemented, preprocessing config mismatch, evidence incompleteness). Phase 7 results inherit these limitations. |
| No real-world performance claims | Evaluation uses PlantVillage data; does not establish outdoor/field performance. |
| Unresolved biological identities | 2,353 images (25.2% of dataset) have unresolved leaf identity; may introduce label noise. |
| Licensing restrictions | Dataset: CC BY-SA 3.0 ShareAlike (attribution required). Pretrained weights license unverified. No redistribution without legal review (D-07). |
| No retraining | D-09 authorized only the first controlled training run; no further training without owner approval. |
| Internal use only | Simulation results must not be redistributed without legal review. |

---

## 5. Unresolved Questions

| ID | Question | Owner | Status |
|---|---|---|---|
| U-P7-001 | Phase 7 implementation approval | Project owner | Pending — awaiting approval of this documentation package |
| U-P7-002 | D-05 curator disposition of pair/label conflicts | Data curator / source owner | Accepted with limitation; external confirmation unavailable; does not block simulation |
| U-P7-003 | D-06 source-map confirmation for RS_Erly.B 6341 | Source-map owner | Accepted with limitation; does not block simulation |
| U-P7-004 | Legal review for any future redistribution | Owner + legal | Not required for internal simulation |

---

## 6. Cross-References

| Document | Purpose |
|---|---|
| `docs/phase-7-digital-simulation-architecture.md` | Architecture |
| `docs/phase-7-functional-and-nonfunctional-requirements.md` | Requirements |
| `docs/phase-7-implementation-plan.md` | Implementation plan |
| `docs/phase-7-testing-and-acceptance.md` | Test scenarios |
| `docs/phase-7-data-and-results-specification.md` | Data and results |
| `phase-6-model-training-and-evaluation.md` | Phase 6 deviations and limitations |
| `FINAL_PHASE_6_DECISION_PACKAGE.md` | Owner decisions D-05 through D-09, M-1 through M-5 |

---

**Stop after reporting. Await explicit owner approval for any next action.**
