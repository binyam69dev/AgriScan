"""Keras provider for real model inference.

Loads and executes the accepted MobileNetV2 model artifact
``models/best_model.keras`` through TensorFlow/Keras.

Implements the approved ``AIProvider`` interface with real six-class
inference. The model artifact is verified by SHA-256 before loading
and cached after the first successful load.

TensorFlow is imported lazily (inside method calls) so that importing
this module does not require TensorFlow to be installed.

provider_id == "keras"
"""

from __future__ import annotations

import hashlib
import logging
import os
from pathlib import Path
from typing import Any

from ..errors import ProviderUnavailableError
from ..models import SixClassProbabilities, validate_probabilities
from .base import AIProvider

logger = logging.getLogger(__name__)

CLASS_NAMES = (
    "Bacterial_spot",
    "Early_blight",
    "Late_blight",
    "Leaf_Mold",
    "Septoria_leaf_spot",
    "healthy",
)

EXPECTED_SHA256 = "d5e4cca1b9f8fedce06e399c43aac658c40ed7df3d5ccda058053995bba5f86a"
EXPECTED_TF_VERSION = "2.15.1"

# Module-level model cache so the model is loaded once per process
# and reused across provider instances.
_loaded_model: Any = None
_loaded_model_path: str | None = None

# Default provider instance, created once and reused across requests.
_provider_instance: Any = None


class KerasProvider(AIProvider):
    """Keras provider for real MobileNetV2 inference.

    Loads ``models/best_model.keras`` via TensorFlow/Keras and performs
    real six-class inference. The model artifact is verified by SHA-256
    before loading and cached after the first successful load.

    provider_id == "keras"
    """

    provider_id: str = "keras"

    def __init__(self, model_path: str | None = None) -> None:
        self._model_path = model_path or os.environ.get(
            "MODEL_PATH", self._default_model_path()
        ).replace("\\", "/")
        self._model = None
        self._model_loaded = False
        self._verify_checksum(self._model_path)
        self._load_model()

    @staticmethod
    def _default_model_path() -> str:
        """Return the expected model artifact path."""
        repo_root = Path(__file__).resolve().parents[2]
        return str(repo_root / "models" / "best_model.keras")

    def _verify_checksum(self, path: str) -> None:
        """Verify the SHA-256 checksum of the model artifact.

        Raises:
            ProviderUnavailableError: If the file is missing, the checksum
                does not match, or the file cannot be read.
        """
        p = Path(path)
        if not p.is_file():
            raise ProviderUnavailableError(
                f"Model artifact not found: {path}"
            )
        hasher = hashlib.sha256()
        try:
            with open(path, "rb") as f:
                for chunk in iter(lambda: f.read(8192), b""):
                    hasher.update(chunk)
        except OSError as exc:
            raise ProviderUnavailableError(
                f"Cannot read model artifact: {path}: {exc}"
            ) from exc
        actual = hasher.hexdigest()
        if actual != EXPECTED_SHA256:
            raise ProviderUnavailableError(
                f"Model artifact checksum mismatch for {path}: "
                f"expected {EXPECTED_SHA256}, got {actual}"
            )

    def _load_model(self) -> Any:
        """Load the Keras model if not already loaded.

        Uses a module-level cache so the model is loaded once per process
        and reused across provider instances.

        Raises:
            ProviderUnavailableError: If the model cannot be loaded.
        """
        global _loaded_model, _loaded_model_path

        if self._model_loaded:
            return self._model

        # Reuse a model already loaded by another provider instance
        if (
            _loaded_model is not None
            and _loaded_model_path == self._model_path
        ):
            self._model = _loaded_model
            self._model_loaded = True
            return self._model

        try:
            import tensorflow as tf
        except ImportError as exc:
            raise ProviderUnavailableError(
                "TensorFlow is required for Keras inference but is not installed."
            ) from exc

        if tf.__version__ != EXPECTED_TF_VERSION:
            raise ProviderUnavailableError(
                f"TensorFlow version mismatch: expected {EXPECTED_TF_VERSION}, "
                f"got {tf.__version__}"
            )

        try:
            model = tf.keras.models.load_model(self._model_path)
        except Exception as exc:
            logger.warning("Failed to load Keras model: %s", exc)
            raise ProviderUnavailableError(
                f"Cannot load model artifact: {self._model_path}: {exc}"
            ) from exc

        _loaded_model = model
        _loaded_model_path = self._model_path
        self._model = model
        self._model_loaded = True
        logger.info("Keras model loaded from %s", self._model_path)
        return model

    def predict(self, input_tensor: Any) -> SixClassProbabilities:
        """Run real inference through the Keras model.

        Args:
            input_tensor: A preprocessed numpy tensor with shape
                (1, 224, 224, 3), dtype float32, values in [0, 1].

        Returns:
            A SixClassProbabilities mapping.

        Raises:
            ProviderUnavailableError: If the model cannot be loaded or
                inference fails.
        """
        # Load model (verified and cached at initialization)
        model = self._load_model()

        try:
            predictions = model.predict(input_tensor, verbose=0)
            probabilities = predictions[0]
        except Exception as exc:
            logger.warning("Keras inference failed: %s", exc)
            raise ProviderUnavailableError(
                f"Inference failed: {exc}"
            ) from exc

        # Build probabilities in canonical class order
        prob_dict: dict[str, float] = {}
        for i, class_name in enumerate(CLASS_NAMES):
            prob_dict[class_name] = float(probabilities[i])

        return SixClassProbabilities(validate_probabilities(prob_dict))


def get_default_provider() -> KerasProvider:
    """Return the default Keras provider instance, creating it once.

    The instance verifies the model checksum, enforces the TensorFlow
    version, and loads the model on first creation. Subsequent calls
    return the same instance, avoiding redundant checksum rehashing
    and model reloading.
    """
    global _provider_instance
    if _provider_instance is None:
        _provider_instance = KerasProvider()
    return _provider_instance
