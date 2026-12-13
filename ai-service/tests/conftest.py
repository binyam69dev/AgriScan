"""Shared pytest fixtures.

Run from the ``ai-service`` directory::

    venv\\Scripts\\python.exe -m pytest -q
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

SERVICE_ROOT = Path(__file__).resolve().parents[1]
if str(SERVICE_ROOT) not in sys.path:
    sys.path.insert(0, str(SERVICE_ROOT))

from app import create_app  # noqa: E402  (path must be set first)
from image_processing import ProcessedImage  # noqa: E402


@pytest.fixture()
def app(tmp_path):
    """Application instance isolated to a temporary log/model directory."""
    application = create_app(
        {
            "TESTING": True,
            "LOG_DIR": str(tmp_path / "logs"),
            "MODEL_DIR": str(tmp_path / "model"),
            "CORS_ORIGINS": "*",
            "MAX_CONTENT_LENGTH": 1024,
        }
    )
    yield application


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def image_factory():
    """Return a helper that encodes a solid-colour image to bytes."""

    def _make(
        image_format: str = "JPEG",
        size: tuple[int, int] = (224, 224),
        color=(34, 139, 34),
        mode: str = "RGB",
    ) -> bytes:
        buffer = io.BytesIO()
        Image.new(mode, size, color).save(buffer, format=image_format)
        return buffer.getvalue()

    return _make


@pytest.fixture()
def processed_image() -> ProcessedImage:
    """A neutral 224x224 processed image for provider/service tests."""
    array = np.full((224, 224, 3), 0.5, dtype=np.float32)
    return ProcessedImage(
        array=array,
        width=224,
        height=224,
        source_format="JPEG",
        original_width=224,
        original_height=224,
    )
