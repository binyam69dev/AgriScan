# Architecture

## System context
```mermaid
flowchart LR
  C["API client"] --> API
  S["Simulated camera and robot"] --> API
  H["ESP32-CAM, future"] -.-> API
  API["Flask API"] --> SVC["Prediction service"]
  SVC --> P{"Provider"}
  P --> M["Mock"]
  P --> K["Keras model"]
  T["Training pipeline"] --> A["Model artifact and checksum"]
  A --> K
  D["Dataset pipeline"] --> T
```

## Request workflow
```mermaid
sequenceDiagram
  participant C as Client
  participant R as Route
  participant I as Preprocessing
  participant S as Service
  participant P as Provider
  C->>R: POST /api/predict (image)
  R->>I: validate and transform bytes
  alt invalid image
    I-->>R: ImageError
    R-->>C: 4xx error JSON
  else valid
    I-->>R: float32 (1,224,224,3)
    R->>S: predict(array)
    S->>P: predict(array)
    alt provider unavailable
      P-->>S: ProviderUnavailable
      S-->>R: ProviderUnavailable
      R-->>C: 503 error JSON
    else result
      P-->>S: p_healthy
      S-->>R: PredictionResult
      R-->>C: 200 JSON
    end
  end
```

## Proposed module structure
```text
agriscan/
  app/          __init__.py (factory), config.py, errors.py, logging_setup.py
    routes/     health.py, predict.py
  ai/           contracts.py, preprocessing.py, service.py
    providers/  base.py, mock.py, keras_provider.py
  ml/
    dataset/    verify.py, dedupe.py, split.py, manifest.py
    training/   train.py, evaluate.py, export.py
  simulation/   camera.py, client.py, robot.py
tests/          unit, api, integration, regression, dataset, simulation
requirements/   runtime.txt, inference.txt, training.txt, dev.txt
docs/ai-service/
data/  models/  (ignored by Git)
```

## Module responsibilities
| Module | Responsibility | May depend on |
|---|---|---|
| `app` | HTTP, configuration, errors, wiring | `ai` |
| `ai.preprocessing` | Validation and image transformation, shared with training | Pillow, NumPy |
| `ai.service` | Calls provider, applies the decision rule | `ai.contracts` |
| `ai.providers` | Produce `p_healthy` | TensorFlow only in `keras_provider` |
| `ml` | Offline data and training work | `ai.preprocessing` |
| `simulation` | HTTP client and robot decisions | Public API only |

`ai` never imports Flask. TensorFlow is imported only when the real provider is selected, so backend tests need no model and no TensorFlow.

## Provider design
- Interface: `name: str`, `is_ready() -> bool`, `predict(array) -> ProviderOutput(p_healthy)`.
- The threshold lives only in the service, so all providers behave identically.
- Selection is by `AGRISCAN_PROVIDER`. A failing real provider returns 503 and **never falls back to mock**.

## Simulation-first robot strategy
```mermaid
stateDiagram-v2
  [*] --> Capture
  Capture --> Submit
  Submit --> Continue: healthy
  Submit --> Flag: diseased
  Submit --> Capture: unknown, up to 2 recaptures
  Submit --> Flag: still unknown
  Submit --> Hold: error after retries
  Continue --> [*]
  Flag --> [*]
  Hold --> [*]
```
States are recorded as data only. No motor or pump interface exists. Results marked `provider: mock` are never treated as real detections.

## Security, privacy, performance, reliability
| Concern | Design |
|---|---|
| Hostile uploads | Byte limit, pixel limit, format allow-list checked from content, safe decode |
| Privacy | No image storage; uploads held in memory (Werkzeug's disk spooling overridden); no image content or client filenames in logs |
| Exposure | 127.0.0.1 default; debug off; development server is not for production |
| Errors | No stack traces or paths in responses |
| Performance | Model loaded once at startup; target in NFR-P7-001 |
| Model integrity | SHA-256 verified before loading |
