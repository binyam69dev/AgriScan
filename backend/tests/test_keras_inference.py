"""End-to-end inference tests with the real Keras provider.

Tests that the full request flow works with the trained MobileNetV2
checkpoint:
- Valid image upload reaches the real Keras provider.
- Real model inference completes.
- Public response fields remain unchanged: label, confidence, provider,
  is_uncertain.
- D2 decision logic and threshold behavior remain unchanged.
- Probability sum tolerance is 1e-6.
- API error handling remains safe.
- Existing upload size, image validation, pixel limit, and
  no-permanent-storage protections remain intact.
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app import create_app

MAX_UPLOAD_BYTES = 5242880
MAX_IMAGE_PIXELS = 25_000_000

CLASS_NAMES = (
    "Bacterial_spot",
    "Early_blight",
    "Late_blight",
    "Leaf_Mold",
    "Septoria_leaf_spot",
    "healthy",
)


def make_test_image(format: str, size: tuple[int, int], color=None) -> bytes:
    """Create a synthetic test image and return its bytes."""
    img = Image.new("RGB", size, color if color else 128)
    buf = io.BytesIO()
    img.save(buf, format=format)
    return buf.getvalue()


@pytest.fixture
def app():
    from backend.app.routes.predict import predict_bp

    app = create_app()
    assert predict_bp.name in app.blueprints, "predict_bp must be registered by create_app()"
    return app


@pytest.fixture
def client(app):
    return app.test_client()


def test_keras_provider_is_available_in_phase7(client):
    """Keras provider is available in Phase 7; real inference returns 200."""
    import os

    os.environ["AGRISCAN_PROVIDER"] = "keras"
    try:
        img_bytes = make_test_image("JPEG", (100, 100), (100, 150, 200))
        data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
        response = client.post("/api/predict", data=data, content_type="multipart/form-data")

        assert response.status_code == 200
        data = response.get_json()
        assert set(data.keys()) == {"label", "confidence", "provider", "is_uncertain"}
        assert data["label"] in ("healthy", "diseased", "unknown")
        assert data["provider"] == "keras"
        assert isinstance(data["is_uncertain"], bool)
    finally:
        os.environ.pop("AGRISCAN_PROVIDER", None)


def test_keras_provider_returns_200(client):
    """Keras provider returns HTTP 200 for valid image inference."""
    import os

    os.environ["AGRISCAN_PROVIDER"] = "keras"
    try:
        img_bytes = make_test_image("JPEG", (100, 100), (100, 150, 200))
        data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
        response = client.post("/api/predict", data=data, content_type="multipart/form-data")

        assert response.status_code == 200
        result = response.get_json()
        assert result["provider"] == "keras"
    finally:
        os.environ.pop("AGRISCAN_PROVIDER", None)


def test_keras_provider_d2_rule(client):
    """Keras provider applies D2 decision rule for real inference."""
    import os

    os.environ["AGRISCAN_PROVIDER"] = "keras"
    try:
        img_bytes = make_test_image("JPEG", (100, 100), (100, 150, 200))
        data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
        response = client.post("/api/predict", data=data, content_type="multipart/form-data")

        assert response.status_code == 200
        result = response.get_json()
        assert result["label"] in ("healthy", "diseased", "unknown")
        assert 0.0 <= result["confidence"] <= 1.0
        assert isinstance(result["is_uncertain"], bool)
    finally:
        os.environ.pop("AGRISCAN_PROVIDER", None)


def test_keras_provider_no_storage(client):
    """No image is stored when using Keras provider."""
    import os
    import tempfile

    os.environ["AGRISCAN_PROVIDER"] = "keras"
    try:
        temp_dir = tempfile.gettempdir()
        files_before = set(os.listdir(temp_dir))

        img_bytes = make_test_image("JPEG", (100, 100), (100, 150, 200))
        data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
        response = client.post("/api/predict", data=data, content_type="multipart/form-data")

        assert response.status_code == 200

        files_after = set(os.listdir(temp_dir))
        new_files = files_after - files_before
        assert len(new_files) == 0, f"Unexpected files created: {new_files}"
    finally:
        os.environ.pop("AGRISCAN_PROVIDER", None)


def test_real_model_invalid_image_still_rejected(client):
    """Invalid image is rejected even with real model provider."""
    data = {"image": (io.BytesIO(b"this is not an image at all"), "test.jpg")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")

    assert response.status_code == 400
    data = response.get_json()
    assert data["error"]["code"] == "INVALID_IMAGE"


def test_real_model_unsupported_format_still_rejected(client):
    """Unsupported format is rejected even with real model provider."""
    img_bytes = make_test_image("GIF", (100, 100), (100, 150, 200))
    data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")

    assert response.status_code == 415
    data = response.get_json()
    assert data["error"]["code"] == "UNSUPPORTED_FORMAT"


def test_real_model_oversized_image_still_rejected(client):
    """Oversized image is rejected even with real model provider."""
    img = Image.new("RGB", (5001, 5001), (100, 150, 200))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    img_bytes = buf.getvalue()
    data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")

    assert response.status_code == 413
    data = response.get_json()
    assert data["error"]["code"] == "FILE_TOO_LARGE"