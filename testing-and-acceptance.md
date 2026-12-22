# Testing and Acceptance Plan

## Levels
| Level | Covers | Phase |
|---|---|---|
| Unit | Configuration, preprocessing, decision rule | 2–4 |
| API (Flask test client) | Success and every error code | 2, 4 |
| Integration | Route, service, provider | 3, 4, 7 |
| Contract regression | Health and prediction schema | from 2 |
| Dataset integrity | Counts, decode, hashes, leakage | 5 |
| Model artifact and inference | Checksum, shapes, class map | 6, 7 |
| Simulation | Outcomes, timeouts, retries, failures | 7 |

Test images are generated programmatically and used only to test software, never as accuracy evidence.

## Boundary cases
`p_healthy` of 0.80 and 0.20 (accepted), values just inside them (`unknown`), 0.5, NaN; file at and above the size limit; renamed GIF; truncated JPEG; transparent PNG; EXIF-rotated JPEG; oversized dimensions.

## Quality gate per phase
Inspect; run tests; test failures; verify interfaces and earlier contracts; check regressions; update documents; record exact commands and output; list open issues; present evidence; wait for approval. Failing tests are never removed or weakened to pass.

## Final acceptance
All phases accepted, every requirement traced to evidence, limitations and licensing documented, and your approval.
