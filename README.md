# AgriScan — Agricultural AI Software Project

## Project Status

**Phase 1 — Requirements, System Analysis, and Software Design**

- Phase 1 design decisions D1–D7 finalized on 2026-12-22.
- Documentation and design stage.
- No Phase 2 implementation has been authorized.
- Physical robot hardware is not required for the planned software development, AI training, or simulation work.

## Project Overview

AgriScan is an agricultural software project designed to support plant health detection through AI-based image analysis and provide a foundation for future agricultural robot integration.

The software is planned to use a Python Flask backend, an independent AI service, a trained image-classification model, and software simulation.

The project is developed incrementally through seven defined phases. Each phase must preserve approved requirements, architecture, interfaces, and decisions from earlier phases.

## Documentation

The following documents define the approved Phase 1 design and planning baseline.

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

## Planned Documentation

Additional documentation will be created in the phase responsible for producing and verifying the relevant implementation or evidence.

| Phase | Planned Documents                                                                                                         |
| ----- | ------------------------------------------------------------------------------------------------------------------------- |
| 2     | `phase-2-backend-foundation.md`, `configuration.md`, `installation-and-setup.md`, `running-and-testing.md`        |
| 3     | `phase-3-ai-service-architecture.md`, `team-development-guide.md`, `github-and-data-management.md`, `glossary.md` |
| 4     | `phase-4-prediction-api-and-image-processing.md`, `troubleshooting.md`                                                |
| 5     | `phase-5-dataset-preparation.md`                                                                                        |
| 6     | `phase-6-model-training-and-evaluation.md`                                                                              |
| 7     | `phase-7-model-integration-and-simulation.md`, `integration-guide.md`, `limitations-and-future-work.md`             |

These documents are planned and are not considered completed or verified until their assigned phases produce and review them.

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

See [development-roadmap.md](development-roadmap.md) for the detailed plan and phase boundaries.

## Current Development Status

**Phase 1:** Documentation prepared and committed. Final review and explicit approval remain required before Phase 2 begins.

**Next planned phase:** Phase 2 — Backend Foundation.

No implementation phase is automatically authorized by completion of documentation or a Git commit.
