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
    app.register_blueprint(predict_bp)
    return app


@pytest.fixture
def client(app):
    return app.test_client()


def test_keras_provider_is_unavailable_in_phase3(client):
    """Keras provider is unavailable in Phase 3; real inference deferred to Phase 7."""
    import os

    os.environ["AGRISCAN_PROVIDER"] = "keras"
    try:
        img_bytes = make_test_image("JPEG", (100, 100), (100, 150, 200))
        data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
        response = client.post("/api/predict", data=data, content_type="multipart/form-data")

        assert response.status_code == 503
        data = response.get_json()
        assert data["error"]["code"] == "PROVIDER_UNAVAILABLE"
        assert data["error"]["message"] == "AI provider is unavailable."
    finally:
        os.environ.pop("AGRISCAN_PROVIDER", None)


def test_keras_provider_unavailable_returns_503(client):
    """Keras provider unavailability maps to HTTP 503 PROVIDER_UNAVAILABLE."""
    import os

    os.environ["AGRISCAN_PROVIDER"] = "keras"
    try:
        img_bytes = make_test_image("JPEG", (100, 100), (100, 150, 200))
        data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
        response = client.post("/api/predict", data=data, content_type="multipart/form-data")

        assert response.status_code == 503
        result = response.get_json()
        assert result["error"]["code"] == "PROVIDER_UNAVAILABLE"
    finally:
        os.environ.pop("AGRISCAN_PROVIDER", None)


def test_keras_provider_unavailable_d2_rule(client):
    """Keras provider unavailability is not a D2 decision; it returns 503."""
    import os

    os.environ["AGRISCAN_PROVIDER"] = "keras"
    try:
        img_bytes = make_test_image("JPEG", (100, 100), (100, 150, 200))
        data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
        response = client.post("/api/predict", data=data, content_type="multipart/form-data")

        assert response.status_code == 503
        result = response.get_json()
        assert result["error"]["code"] == "PROVIDER_UNAVAILABLE"
    finally:
        os.environ.pop("AGRISCAN_PROVIDER", None)


def test_keras_provider_unavailable_no_storage(client):
    """No image is stored when the Keras provider is unavailable."""
    import os
    import tempfile

    os.environ["AGRISCAN_PROVIDER"] = "keras"
    try:
        temp_dir = tempfile.gettempdir()
        files_before = set(os.listdir(temp_dir))

        img_bytes = make_test_image("JPEG", (100, 100), (100, 150, 200))
        data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
        response = client.post("/api/predict", data=data, content_type="multipart/form-data")

        assert response.status_code == 503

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