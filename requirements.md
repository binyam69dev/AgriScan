# Requirements Registry

Phase 1 items are **Drafted**; all others are **Planned**. The verification column is also the acceptance criterion. Documentation, testing and security apply at every gate.

| ID | Requirement | Module / interface | Verification | Status |
|---|---|---|---|---|
| FR-P1-001 | Define scope, requirements, architecture and contracts | `docs` | User review | Drafted |
| NFR-P1-001 | Requirements are unique, testable and traceable | `requirements.md` | Unique ID check and review | Drafted |
| FR-P2-001 | Start through an application factory | `app` | Unit test builds a test app | Planned |
| FR-P2-002 | GET /api/health returns 200 with status ok | `app.routes.health` | API test | Planned |
| FR-P2-003 | Load and validate environment configuration | `app.config` | Valid and invalid value tests | Planned |
| FR-P2-004 | Return errors in one JSON shape | `app.errors` | API tests for 404, 405, 500 | Planned |
| NFR-P2-001 | Start and test without a model or TensorFlow | `app` | Test in runtime environment | Planned |
| NFR-P2-002 | Log startup and errors without sensitive content | `app.logging_setup` | Log capture test | Planned |
| FR-P3-001 | Define the provider interface and result contract | `ai.contracts` | Contract tests | Planned |
| FR-P3-002 | Service applies the confidence and uncertainty rule | `ai.service` | Boundary tests | Planned |
| FR-P3-003 | Mock provider returns a configured deterministic value | `ai.providers.mock` | Repeated-call test | Planned |
| FR-P3-004 | Select provider by configuration; report unavailability | `ai.service` | Selection and error tests | Planned |
| NFR-P3-001 | Providers are replaceable with no route change | `ai.providers` | Stub provider integration test | Planned |
| NFR-P3-002 | AI package does not depend on Flask | `ai` | Import check | Planned |
| FR-P4-001 | Accept multipart field image at POST /api/predict | `app.routes.predict` | API tests | Planned |
| FR-P4-002 | Validate presence, size, content format and decodability | `ai.preprocessing` | One test per error code | Planned |
| FR-P4-003 | Produce RGB float32 (1,224,224,3) in 0 to 1 | `ai.preprocessing` | Shape, range and mode tests | Planned |
| FR-P4-004 | Return label, confidence, provider and is_uncertain | `app.routes.predict` | Schema test | Planned |
| NFR-P4-001 | Never persist uploaded images | `app` | Filesystem inspection test | Planned |
| NFR-P4-002 | Limit bytes and pixels to resist hostile input | `ai.preprocessing` | Oversize tests | Planned |
| FR-P5-001 | Record source revision, licence, hashes and class counts | `ml.dataset.verify` | Manifest review | Planned |
| FR-P5-002 | Detect corrupt, exact and near-duplicate images | `ml.dataset.dedupe` | Fixture tests and report | Planned |
| FR-P5-003 | Split by group 70/15/15 | `ml.dataset.split` | Overlap test and ratio report | Planned |
| NFR-P5-001 | Same input and seed give identical manifests | `ml.dataset.manifest` | Run twice and compare | Planned |
| NFR-P5-002 | No dataset in Git; no redistribution without approval | `.gitignore` | File list review | Planned |
| FR-P6-001 | Train a six-class MobileNetV2 with recorded configuration and seed | `ml.training.train` | Pilot run log | Planned |
| FR-P6-002 | Report required metrics on an untouched test set | `ml.training.evaluate` | Evaluation report | Planned |
| FR-P6-003 | Export model, class map and SHA-256 | `ml.training.export` | Reload and checksum test | Planned |
| NFR-P6-001 | Runs are reproducible within a documented tolerance on CPU | `ml.training` | Repeat pilot comparison | Planned |
| NFR-P6-002 | Record duration, resource use and model size; no field claims | `ml.training` | Report review | Planned |
| NFR-P6-003 | Production use requires approved acceptance criteria | `ml.training.evaluate` | Sign-off record | Planned |
| FR-P7-001 | Verify and load the approved artifact | `ai.providers.keras_provider` | Missing and tampered file tests | Planned |
| FR-P7-002 | Real inference returns the established contract | `ai.providers.keras_provider` | HTTP end-to-end test | Planned |
| FR-P7-003 | Simulate capture and ESP32-CAM-compatible multipart submission | `simulation.client` | Simulation test | Planned |
| FR-P7-004 | Handle healthy, diseased, unknown, errors, timeouts and retries | `simulation.robot` | Scenario tests | Planned |
| NFR-P7-001 | p95 prediction time at most 2 s on the reference PC (proposed) | `ai` | Timed run, hardware recorded | Planned |
| NFR-P7-002 | Robot logic has a hardware interface but issues no actuator commands | `simulation` | Code review and tests | Planned |
| NFR-P7-003 | Earlier contracts and mock provider remain intact | `all` | Full regression run | Planned |
| NFR-P7-004 | A new developer can set up from documents on Windows 10/11 | `docs` | Clean-machine walkthrough | Planned |
