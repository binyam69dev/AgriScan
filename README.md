# AgriScan — Agricultural AI Software Project

## Project Status

**Phase 1 — Requirements, System Analysis, and Software Design: Approved**
**Phase 2 — Backend Foundation: Approved and implemented**

- Phase 1 design decisions D1–D7 finalized and approved on 2026-12-22.
- Phase 2 provides the Flask backend foundation, centralized configuration, `GET /api/health`, foundational JSON error handling, safe logging, startup entry point, and automated tests.
- Phase 1 and Phase 2 documentation and implementation are finalized and verified.
- Phase 3 — AI Service and Providers: Approved — implementation complete, all 56 tests passing, documentation complete.
- Phase 4 — Prediction API and Image Processing: Approved — implementation complete, all 126 tests passing (56 backend + 70 AI service), documentation complete.
- Phase 7 — Digital Simulation: Implemented and verified — software-only virtual robot inspection pipeline exercising the Phase 6 model through `POST /api/predict`, with 28 tests passing and a completed end-to-end CLI run.
- Physical robot hardware is not required for the planned software development, AI training, or simulation work.

## Project Overview

AgriScan is an agricultural software project designed to support plant health detection through AI-based image analysis and provide a foundation for future agricultural robot integration.

The software uses a Python Flask backend foundation with an independent AI service, a trained image-classification model, and software simulation planned for later phases.

The project is developed incrementally through seven defined phases. Each phase must preserve approved requirements, architecture, interfaces, and decisions from earlier phases.

## Documentation

### Phase 1 — Requirements and Design

The following documents define the approved Phase 1 design and planning baseline at the repository root.

| Document                                                                | Content                                                            |
| ----------------------------------------------------------------------- | ------------------------------------------------------------------ |
| [project-overview.md](project-overview.md)                               | Purpose, boundaries, actors, assumptions, risks, and decisions     |
| [requirements.md](requirements.md)                                       | Central functional and non-functional requirements registry        |
| [architecture.md](architecture.md)                                       | Architecture, module responsibilities, and diagrams                |
| [api-reference.md](api-reference.md)                                     | HTTP and internal contracts, preprocessing, and prediction rules   |
| [data-and-model.md](data-and-model.md)                                   | Dataset, licensing, training, and evaluation                       |
| [technology-stack.md](technology-stack.md)                               | Technology versions, dependency policy, and configuration baseline |
| [development-roadmap.md](development-roadmap.md)                         | Development phases 1–7 and phase boundaries                       |
| [testing-and-acceptance.md](testing-and-acceptance.md)                   | Test strategy, verification, and acceptance criteria               |
| [phase-1-requirements-and-design.md](phase-1-requirements-and-design.md) | Phase 1 scope, design record, and verification evidence            |

### Phase 2 — Backend Foundation

The following Phase 2 documents are in `docs/`.

| Document                                                                | Content                                                                 |
| ----------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| [docs/phase-2-backend-foundation.md](docs/phase-2-backend-foundation.md) | Phase 2 scope, backend architecture, contracts, setup, and evidence     |
| [docs/configuration.md](docs/configuration.md)                           | `HOST` and `PORT` configuration, validation, and startup failure behavior |
| [docs/installation-and-setup.md](docs/installation-and-setup.md)         | Windows PowerShell installation, test, and startup instructions         |
| [docs/running-and-testing.md](docs/running-and-testing.md)               | Runtime behavior, health checks, test results, and troubleshooting      |

### Phase 3 — AI Service Foundation

The following Phase 3 documents are at the repository root.

| Document                                                                 | Content                                                                 |
| ----------------------------------------------------------------------- | ----------------------------------------------------------------------- |
| [phase-3-ai-service-architecture.md](phase-3-ai-service-architecture.md) | Phase 3 architecture, provider interface, preprocessing contract, confidence rule, error contracts |
| [team-development-guide.md](team-development-guide.md)                   | Team setup, workflow, environment setup, test commands |
| [github-and-data-management.md](github-and-data-management.md)           | Git workflow, dataset/model management, secrets handling, reproducibility |
| [glossary.md](glossary.md)                                               | Terminology, decision rules, phase responsibilities |

### Phase 6 — Model Training and Evaluation

The following Phase 6 documents are at the repository root.

| Document                                                                 | Content                                                                 |
|--------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [phase-6-model-training-and-evaluation.md](phase-6-model-training-and-evaluation.md) | Phase 6 training configuration, execution, evaluation results (Tiers 1/2/3), acceptance criteria, deviations, and limitations |
| [FINAL_PHASE_6_DECISION_PACKAGE.md](FINAL_PHASE_6_DECISION_PACKAGE.md) | Formal owner decision record and closure record — training authorization (D-09), configuration approval (M-1), acceptance criteria (M-4), deviation register, and research-baseline acceptance |

### Phase 7 — Digital Simulation

The following Phase 7 documents are at the repository root.

| Document                                                                 | Content                                                                 |
|--------------------------------------------------------------------------|-------------------------------------------------------------------------|
| [phase-7-model-integration-and-simulation.md](phase-7-model-integration-and-simulation.md) | Phase 7 implementation: MobileNetV2 model integration, virtual robot state machine, `POST /api/predict` integration, retry and failure handling, result persistence |
| [integration-guide.md](integration-guide.md) | Practical implementation guide: prerequisites, dependency installation, model configuration, Keras provider selection, backend startup, simulation execution, result interpretation, troubleshooting, and test execution |
| [limitations-and-future-work.md](limitations-and-future-work.md) | Documented limitations: PlantVillage dataset constraints, research-baseline model performance, licensing restrictions, Flask version discrepancy, software-only virtual robot scope, and future work items |

## Planned Documentation

Additional documentation will be created in the phase responsible for producing and verifying the relevant implementation or evidence.

| Phase | Planned Documents                                                                                                         |
| ----- | ------------------------------------------------------------------------------------------------------------------------- |
| 4     | `phase-4-prediction-api-and-image-processing.md` (completed), `troubleshooting.md` (planned, not yet created)           |
| 5     | `phase-5-dataset-preparation.md` (prepared; accepted with documented limitations)                                      |
| 7     | `phase-7-model-integration-and-simulation.md` (completed), `integration-guide.md` (completed), `limitations-and-future-work.md` (completed)             |

Documents are considered completed and verified once their assigned phases produce and review them. Completed documentation is marked accordingly in the table above; remaining entries are planned for their respective phases.

## Development Principles

- Preserve the approved architecture and module ownership.
- Keep AI services independent of Flask and backend application modules.
- Develop and test software without requiring physical robot hardware.
- Keep datasets, generated artifacts, local runtime files, and secrets out of Git.
- Verify each phase against its requirements and acceptance criteria.
- Review changes for compatibility with earlier phases.
- Do not begin a new phase without explicit approval.

## Development Roadmap

| Phase | Focus                                                          |
| ----- | -------------------------------------------------------------- |
| 1     | Requirements, system analysis, and software design             |
| 2     | Flask backend foundation                                       |
| 3     | Independent AI service foundation                              |
| 4     | Prediction API and image processing                            |
| 5     | Dataset preparation and verification                           |
| 6     | AI model training and evaluation                               |
| 7     | Model integration, end-to-end testing, and software simulation |

See [development-roadmap.md](development-roadmap.md) for the detailed phase plan and approval gates.

## Current Development Status

**Phase 1:** Approved — requirements, architecture, decisions D1–D7, contracts, and roadmap approved.

**Phase 2:** Approved — Flask backend foundation implemented and documented with `GET /api/health`, configuration, JSON errors, safe logging, startup behavior, and verified automated tests.

**Phase 3 — AI Service and Providers:** Approved — implementation complete, all 56 tests passing, documentation complete.

**Phase 4 — Prediction API and Image Processing:** Approved — implementation complete, all 126 tests passing, documentation complete.

**Phase 7 — Digital Simulation:** Implemented and verified — software-only virtual robot inspection pipeline exercising the Phase 6 MobileNetV2 model through `POST /api/predict`, 28 tests passing, end-to-end CLI run completed with five successful inspections.
