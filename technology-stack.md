# Technology Stack and Dependency Policy

## Versions
| Component | Version | Environment |
|---|---|---|
| Python | 3.11.x | all |
| Flask / Werkzeug | 3.1.3 / 3.1.9 | runtime |
| Pillow | 10.4.0 baseline; 13.0.0 proposed (D1 - pending runtime compatibility verification) | runtime, training |
| NumPy | 1.26.4 | runtime, training |
| TensorFlow (includes Keras) | 2.15.1 | inference, training |
| scikit-learn | 1.3.2 | training |
| pytest | 9.2.0 | development |
| requests | 2.34.2 (D7) | development |
| ruff | 0.17.8 (D7) | development |

## Compatibility evidence (2026-12-22)
`pip install --dry-run` for Windows amd64 / CPython 3.11 wheels resolved both the baseline set and the set with Pillow 13.0.0. This shows dependency resolution only. **Nothing was installed or executed on Windows.** Runtime preprocessing output comparison (Pillow 10.4.0 vs 13.0.0) has not been empirically verified; see decision D1.

## Security findings
- PyPI lists 53 distinct CVE identifiers against Pillow 10.4.0 and no vulnerabilities for 13.0.0 on the check date. 12.3.0 also has listed entries.
- scikit-learn 1.3.2 is affected by CVE-2024-5206 (text vectoriser data leakage), which this project's metric use does not touch. Retained.

## Policy
Pin exact versions; add a package only with a stated need; record changes and approval; recheck vulnerabilities at each phase gate. Native Windows TensorFlow 2.15 is CPU only.

## Configuration baseline
| Variable | Default |
|---|---|
| `AGRISCAN_PROVIDER` | `mock` |
| `IMAGE_WIDTH` / `IMAGE_HEIGHT` | `224` / `224` (must match the model) |
| `ALLOWED_IMAGE_FORMATS` | `JPEG,PNG` |
| `CONFIDENCE_THRESHOLD` | `0.80` |
| `MAX_UPLOAD_BYTES` | `5242880` |
| `MAX_IMAGE_PIXELS` | `25000000` |
| `MOCK_P_HEALTHY` | `0.95` |
| `MODEL_PATH`, `MODEL_SHA256` | unset |
| `HOST` / `PORT` | `127.0.0.1` / `5000` |

Invalid values stop startup with a clear message. Settings come from environment variables; `.env.example` is a template only.

```powershell
$env:AGRISCAN_PROVIDER = "mock"
```
