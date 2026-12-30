# Configuration

## Backend configuration

The Flask backend reads the following settings from environment variables:

| Variable | Default | Accepted values |
|----------|---------|-----------------|
| `HOST` | `127.0.0.1` | Non-empty string; `localhost` (any case); or a valid IPv4/IPv6 address |
| `PORT` | `5000` | Integer or numeric string in range 1–65535 |

Invalid values cause the application to exit with status `1` before starting a server.

## AI service configuration

The AI service reads the following settings from environment variables:

| Variable | Default | Accepted values |
|----------|---------|-----------------|
| `AGRISCAN_PROVIDER` | `keras` | `mock` or `keras` |
| `IMAGE_WIDTH` | `224` | Positive integer |
| `IMAGE_HEIGHT` | `224` | Positive integer |
| `CONFIDENCE_THRESHOLD` | `0.80` | Number between 0.5 and 1.0 |
| `MOCK_P_HEALTHY` | `0.95` | Number between 0.0 and 1.0 |

## Model configuration

| Variable | Default | Description |
|----------|---------|-------------|
| `MODEL_PATH` | `models/best_model.keras` | Path to the Keras model artifact. Required only when `AGRISCAN_PROVIDER=keras`. |

## Provider selection

- `mock`: Deterministic predictions without TensorFlow or a model artifact.
- `keras` (default): Real model inference through TensorFlow/Keras. Requires `models/best_model.keras` to be present and valid.

The Keras provider is used when `AGRISCAN_PROVIDER` is unset or set to `keras`.
