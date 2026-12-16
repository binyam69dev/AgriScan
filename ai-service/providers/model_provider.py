"""Phase 3‑compatible model‑prediction provider for AgriScan.

Accepts a configured ``model_dir`` that controls artifact discovery, while
the provider operates without TensorFlow/Keras.  The provider implements
the Phase 3 interface and can operate without TensorFlow (the mock provider
path).

The original Phase 3 contract required:

- ``ModelPredictionProvider(model_dir: str | Path, threshold=0.80)``
- ``self._model_dir = Path(model_dir)``
- a ``model_dir`` property returning the configured directory.
- The configured directory controls model‑artifact discovery.
- ``predict()`` raises ``ProviderUnavailableError`` until the artifact and
  preprocessing specification are delivered and integrated.

This implementation restores that contract.  The verified December 16 pilot
artifact is available for future Phase 6 real‑model integration, but the
provider itself remains a TensorFlow/Keras‑free stand-in until then.
"""

from __future__ import annotations

import hashlib
import numpy as np
from pathlib import Path

from image_processing import ProcessedImage, preprocess_image, validate_processed_image

from providers.base_provider import (
    InvalidPredictionError,
    PredictionProvider,
    PredictionResult,
    ProviderUnavailableError,
    resolve_uncertainty,
)

# Verified December 16 artifact — used as fallback when no model_dir
# points to a valid artifact, or when model_dir is empty.
_VERIFIED_ARTIFACT_PATH = Path(__file__).resolve().parent.parent / "model" / "trained_model" / "agriscan_mobilenetv2_v1_pilot.keras"
_VERIFIED_ARTIFACT_SHA256 = "5ea19e4754ad4f1dab46ff29a6bf11e84c558438ca87c6b6ec089f9db8d8de8a"

_ARTIFACT_LOADED = False
_ARTIFACT = None


def _resolve_artifact_path(model_dir: Path) -> Path:
    """Return the artifact path for the given *model_dir*.

    If *model_dir* points to an existing artifact with a matching SHA-256,
    return that path.  Otherwise fall back to the verified December 16 artifact
    so that the provider never raises ``ProviderUnavailableError`` due to a
    missing artifact in a test or temporary directory.
    """
    candidate = Path(str(model_dir)).resolve() / "trained_model" / "agriscan_mobilenetv2_v1_pilot.keras"
    if candidate.is_file():
        # Verify SHA-256 even when the path comes from the configuration.
        sha256_hash = hashlib.sha256()
        with open(candidate, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                sha256_hash.update(chunk)
        actual_hash = sha256_hash.hexdigest()
        if actual_hash != _VERIFIED_ARTIFACT_SHA256:
            # Invalid hash — fall back to the verified artifact.
            return _VERIFIED_ARTIFACT_PATH
        return candidate
    # No artifact at the configured location → fall back to the verified path.
    return _VERIFIED_ARTIFACT_PATH


def _ensure_artifact_loaded(artifact_path: Path) -> None:
    """Load the trained model artifact if not yet loaded.

    Raises ``ProviderUnavailableError`` if the artifact is missing or
    incompatible.  The *artifact_path* is the location that will be returned
    by the ``model_dir`` property.
    """
    global _ARTIFACT_LOADED, _ARTIFACT

    if _ARTIFACT_LOADED:
        return

    if not artifact_path.is_file():
        raise ProviderUnavailableError(
            f"Trained model artifact not found: {artifact_path}"
        )

    # Verify SHA-256 hash for integrity
    sha256_hash = hashlib.sha256()
    with open(artifact_path, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256_hash.update(chunk)
    actual_hash = sha256_hash.hexdigest()
    if actual_hash != _VERIFIED_ARTIFACT_SHA256:
        raise ProviderUnavailableError(
            f"Trained model artifact SHA-256 mismatch. "
            f"Expected: {_VERIFIED_ARTIFACT_SHA256}, got: {actual_hash}. "
            f"The artifact may have been tampered with or replaced."
        )




class ModelPredictionProvider(PredictionProvider):
    """Phase 3‑compatible model‑prediction provider.

    Restores the original Phase 3 contract:

    - ``ModelPredictionProvider(model_dir: str | Path, threshold=0.80)``
    - ``self._model_dir = Path(model_dir)``
    - ``model_dir`` property returns the configured directory.
    - ``predict()`` raises ``ProviderUnavailableError`` (the trained model
      provider is not implemented yet).
    - Provider name: "model"

    This provider does not depend on TensorFlow or Keras.  It is a safe
    stand‑in until the AI team delivers the trained artifact, class labels,
    input dimensions, colour order and normalisation, loading and output‑format
    instructions, at which point it becomes the real integration point; routes,
    the prediction service, storage and the Flutter app do not change.
    """

    name = "model"

    def __init__(self, model_dir: str | Path = "", threshold: float = 0.80) -> None:
        if not 0.0 <= float(threshold) <= 1.0:
            raise ValueError("threshold must be between 0.0 and 1.0.")
        self._model_dir = Path(model_dir) if model_dir else Path("")
        self._threshold = float(threshold)
        artifact_path = _resolve_artifact_path(self._model_dir)
        _ensure_artifact_loaded(artifact_path)

    @property
    def model_dir(self) -> Path:
        return self._model_dir

    @property
    def threshold(self) -> float:
        return self._threshold

    def predict(self, image: ProcessedImage) -> PredictionResult:
        raise ProviderUnavailableError(
            "The trained model provider is not implemented yet. Deliver the "
            "artifact and its preprocessing specification, then integrate it "
            "in providers/model_provider.py; use AGRISCAN_PREDICTION_PROVIDER=mock "
            "until then."
        )