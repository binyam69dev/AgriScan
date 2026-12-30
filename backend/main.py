"""Backend application startup entry point."""

import sys

if __package__:
    from .app import create_app
    from .app.config import ConfigurationError
else:
    from app import create_app
    from app.config import ConfigurationError

try:
    app = create_app()
except ConfigurationError as exc:
    print(f"ConfigurationError: {exc}", file=sys.stderr)
    raise SystemExit(1)

# Verify AI provider and model artifact at startup
from ai_services.providers.keras_provider import get_default_provider
from ai_services.errors import ProviderUnavailableError

try:
    provider = get_default_provider()  # Verifies checksum, enforces TF version, loads model
except ProviderUnavailableError as exc:
    print(f"ProviderUnavailableError: {exc}", file=sys.stderr)
    raise SystemExit(1)

print("AgriScan Backend Starting")
print("AI Provider: Keras")
import tensorflow as tf
print(f"TensorFlow: {tf.__version__}")
print(f"Model: models/best_model.keras")
print("Model checksum: VERIFIED")
print("AI Inference: READY")

if __name__ == "__main__":
    app.run(host=app.config["HOST"], port=app.config["PORT"], debug=False)
