# Project Overview

## Objectives
1. Accept a tomato leaf image and return `healthy`, `diseased`, or `unknown` with a confidence value.
2. Provide this through a stable Flask HTTP API with replaceable mock and real providers.
3. Make dataset preparation, training, and evaluation reproducible.
4. Demonstrate the robot workflow entirely in software.

## Boundaries
**In scope:** AI Service, backend, image processing, dataset and training pipelines, simulation, tests, documentation.

**Out of scope:** Flutter or any mobile UI, Arduino firmware, physical assembly, wiring.

**Model coverage:** the initial model covers **tomato leaves only**, with five diseases and healthy. It is not a general plant disease detector.

## Actors and external components
| Actor / component | Interaction |
|---|---|
| API client (developer, future app) | Uploads images, reads predictions |
| Simulated camera / robot | Submits images and acts on results in software |
| ESP32-CAM and robot controller (future) | Same HTTP contract; not tested |
| ML engineer | Prepares data, trains, evaluates, approves models |
| PlantVillage repository | Source of training data |

## Assumptions
- A1: Development and inference run on Windows 10/11, 64-bit, CPU only.
- A2: One request carries one image of one leaf.
- A3: The service runs on a developer machine or trusted local network.
- A4: No user accounts or prediction history are required.
- A5: The repository workspace is new. **No folder structure or files were supplied, so none were inspected.**

## Constraints
- Python 3.11 and the versions in [technology-stack.md](technology-stack.md).
- No raw or processed data, secrets, or unapproved model files in Git.
- No commit or push without approval.

## Risks
| ID | Risk | Effect | Mitigation |
|---|---|---|---|
| R1 | Four or more tomato conditions are outside the model (Target Spot, Yellow Leaf Curl Virus, mosaic virus, spider mites) | A sick leaf may be reported `healthy` | State coverage clearly; measure false-healthy on excluded classes as a separate stress test |
| R2 | Softmax confidence does not detect non-leaf or non-tomato images | Confident wrong answers | Test with out-of-scope images; decide on a rejection method in Phase 6 |
| R3 | PlantVillage images are controlled; field and ESP32-CAM images differ | Lower real-world accuracy | No field claims; collect a licensed field test set if possible |
| R4 | Dataset licence statements conflict | Distribution of data or model restricted | Treat as CC BY-SA 3.0; distribute nothing without approval |
| R5 | Leaf-group map covers only part of some classes | Leakage between splits | Add perceptual-hash grouping and manual review |
| R6 | Pillow 10.4.0 has published vulnerabilities and decodes untrusted uploads | Security exposure | Upgrade decision D1 (pending runtime compatibility verification). |
| R7 | TensorFlow 2.15.1 pins an older stack | Limited upgrades | Keep behind the provider interface |
| R8 | No authentication | Anyone on the network can call the API | Bind to 127.0.0.1 by default |

## Open decisions (approval needed)
| ID | Question | Recommendation |
|---|---|---|
| D1 | Replace Pillow 10.4.0? | Yes, 13.0.0 proposed. Resolves with rest of stack but runtime compatibility (preprocessing output parity) not yet verified. See decision D1. |
| D2 | How do the 0.5 rule and 0.80 threshold combine? | confidence = max(p_healthy, 1 - p_healthy); confidence < 0.80 → unknown; confidence ≥ 0.80 and p_healthy ≥ 0.50 → healthy; confidence ≥ 0.80 and p_healthy < 0.50 → diseased. Boundary: confidence = 0.80 accepted; the p_healthy ≥ 0.50 check is the secondary decision boundary. See api-reference.md for full rule. |
| D3 | MobileNetV2 expects inputs in [-1, 1]; the contract gives [0, 1] | Keep [0, 1] outside; rescale inside the model |
| D4 | Model acceptance thresholds | See [data-and-model.md](data-and-model.md#proposed-acceptance-criteria) |
| D5 | Upload limit, retries, timeout | 5 MB upload limit (backend config); 2 retries for eligible transient failures (HTTP client); 5 s request timeout. Backend validates uploads and returns definitive errors; HTTP client implements retry/timeout per policy. Do not retry permanent client errors (400, 413, 415). |
| D6 | LAN access and security | Default bind address 127.0.0.1; LAN access opt-in only. Before ESP32-CAM integration, review authentication and network security. Do not enable unauthenticated LAN access by default. |
| D7 | Add `requests` (simulator) and `ruff` (linting)? | Yes, development environment only |
