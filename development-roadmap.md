
# AgriScan Development Roadmap

## 1. Phase Overview

AgriScan development follows a seven-phase roadmap. Each phase builds incrementally inside the approved target folder structure.

The approved architecture is the single source of truth for module ownership, folder locations, and system boundaries.

The roadmap defines both technical dependencies and phase approval gates. A phase must not begin implementation until its required technical dependencies and contracts are satisfied and the user explicitly authorizes proceeding.

| Phase                         | Outcome                                                                                                       | Approved Location                                                       | Depends on                                                                                                                                | Exit Gate                                                                           |
| ----------------------------- | ------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------- |
| 1. Requirements and Design    | Approved requirements, architecture, technology decisions, API contracts, and development plan                | `docs/` and project documentation                                     | —                                                                                                                                        | Documentation reviewed and Phase 1 explicitly approved                              |
| 2. Backend Foundation         | Flask application foundation, configuration, health endpoint, error handling, and logging                     | `backend/`                                                            | Phase 1                                                                                                                                   | Backend startup, health, and foundational API tests pass                            |
| 3. AI Service and Providers   | Independent AI service foundation, provider contracts, service logic, and mock provider                       | `ai_services/`                                                        | Phase 1 and approved AI service/provider contracts; Phase 2 completion is a project workflow prerequisite, not a Flask runtime dependency | Deterministic AI service and provider tests pass                                    |
| 4. Prediction API             | Prediction endpoint, actual image reception, validation, decoding, preprocessing, and prediction coordination | `backend/` and `ai_services/`                                       | Phases 2 and 3                                                                                                                            | Actual JPEG/PNG upload, validation, preprocessing, prediction, and error tests pass |
| 5. Dataset Preparation        | Verified, grouped, deduplicated, and split dataset with documented reports                                    | `ai_training/dataset/`, `data/raw/`, and `data/processed/`        | Phase 1 and approved dataset, labeling, preprocessing, deduplication, and split contracts                                                 | Dataset integrity, split reliability, leakage checks, and reports reviewed          |
| 6. Training and Evaluation    | Trained model artifact, evaluation results, and acceptance evidence                                           | `ai_training/training/`, `ai_training/evaluation/`, and `models/` | Phase 5                                                                                                                                   | Approved model acceptance criteria met and evaluation reviewed                      |
| 7. Integration and Simulation | Integrated real AI provider, backend, and robot/camera simulation                                             | `backend/`, `ai_services/`, and `simulation/`                     | Phases 4 and 6                                                                                                                            | End-to-end, integration, and regression tests pass                                  |

## 2. Phase Dependencies

```mermaid
flowchart TD
    P1["Phase 1: Requirements and Design"]
    P2["Phase 2: Backend Foundation"]
    P3["Phase 3: AI Services and Providers"]
    P4["Phase 4: Prediction API"]
    P5["Phase 5: Dataset Preparation"]
    P6["Phase 6: Training and Evaluation"]
    P7["Phase 7: Integration and Simulation"]

    P1 --> P2
    P1 --> P3
    P2 --> P3
    P3 --> P4
    P1 --> P5
    P5 --> P6
    P4 --> P7
    P6 --> P7
```

This diagram describes the approved development and dependency sequence.

Phase 3 may follow Phase 2 in the project workflow, but the AI service remains architecturally independent of Flask and must not import Flask or depend on the backend runtime.

Dataset preparation and model training remain separate from Flask backend implementation and AI inference service implementation.

Phase 5 can proceed using the approved dataset and preprocessing contracts without waiting for the Phase 4 prediction endpoint to be implemented.

Phase 4 and Phase 5 may therefore be developed independently once their respective approved contracts and prerequisites are satisfied. Their integration must preserve the approved preprocessing and image-handling contracts.

The physical robot is not a prerequisite for backend development, AI service development, dataset preparation, model training, or simulation.

## 3. Phase Implementation Rules

- Each phase must follow the approved AgriScan folder structure.
- Each phase creates only the folders and files required by its approved responsibilities.
- Future folders may be documented as part of the target architecture without being created prematurely.
- No phase may introduce a competing folder structure or relocate previously approved components.
- Backend implementation belongs in `backend/`.
- AI inference implementation belongs in `ai_services/`.
- Dataset preparation, training, and evaluation belong in `ai_training/`.
- Simulation belongs in `simulation/`.
- Approved dataset and model storage must follow the `data/` and `models/` organization.
- AI services must not import Flask.
- Training must not run inside Flask request handling.
- Actual image reception, decoding, and upload validation belong to Phase 4, not Phase 5.
- Phase 2 must not claim complete prediction or image-upload validation functionality.
- Phase 1 is documentation-only.
- Phase 2 implementation may begin only after explicit user approval of Phase 1.
- Dataset preparation must follow the approved dataset, labeling, preprocessing, deduplication, and split contracts. It must not depend on the existence of the prediction API.
- Phase 3 AI service implementation must preserve its independent provider and service contracts, regardless of the project's phase execution order.
- No phase may silently change an approved contract or acceptance criterion. Required changes must be reviewed and explicitly approved before implementation.

## 4. Phase Workflow and Approval Gates

Each phase follows the approved development workflow:

1. Plan
2. Design
3. Implement
4. Test
5. Review
6. Fix
7. Verify
8. Approve
9. Commit
10. Push

Commit and push occur only after the user approves the exact file list and completed phase.

A phase is not considered complete merely because implementation has started or a coding AI reports success. Its exit criteria must be verified against the actual deliverables, tests, approved contracts, and integration requirements.

No phase may begin implementation, advance to the next phase, or commit and push its work without the required explicit user authorization.

## 5. Current Development Status

Phase 1 documentation has been prepared and committed for review.

Phase 2 backend implementation has not been authorized automatically by this roadmap.

The next phase may begin only after explicit user approval of Phase 1.

The roadmap itself does not authorize implementation, phase advancement, or changes to approved architecture and contracts.
