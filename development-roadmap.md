# Development Roadmap

| Phase | Outcome | Depends on | Exit gate |
|---|---|---|---|
| 1 Requirements and design | This document set | — | Design and decisions D1–D7 approved |
| 2 Backend foundation | Factory, configuration, health, errors, logging | 1 | Startup and API tests pass |
| 3 AI Service and providers | Contracts, service, mock | 2 | Deterministic service tests pass |
| 4 Prediction API | Upload, validation, preprocessing | 3 | JPEG/PNG and error tests pass |
| 5 Dataset | Verified, grouped, split data | 1, 4 | No leakage; reports reviewed |
| 6 Training and evaluation | Model artifact and metrics | 5 | Approved criteria met |
| 7 Integration and simulation | Real provider, robot simulation | 4, 6 | End-to-end and regression tests pass |

```mermaid
flowchart LR
  P1-->P2-->P3-->P4-->P5-->P6-->P7
```

Each phase: plan, design, implement, test, review, fix, verify, approve, commit, push. Commit and push happen only after you approve the exact file list.
