"""Phase 4 prediction API tests.

Tests the POST /api/predict endpoint including image upload validation,
preprocessing integration, AI service coordination, and error handling.

Uses synthetic Pillow-generated images as test fixtures.
"""

from __future__ import annotations

import io
import sys
from pathlib import Path

import pytest
from PIL import Image

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from app import create_app

MAX_UPLOAD_BYTES = 5242880
MAX_IMAGE_PIXELS = 25_000_000


def make_test_image(format: str, size: tuple[int, int], color=None) -> bytes:
    """Create a synthetic test image and return its bytes.

    Args:
        format: Output image format ("JPEG", "PNG", "GIF").
        size: (width, height) tuple.
        color: Optional fill color.
    """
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


# --- Upload validation tests ---

def test_missing_image_field(client):
    """POST /api/predict without image field returns 400 MISSING_IMAGE."""
    response = client.post("/api/predict")
    assert response.status_code == 400
    data = response.get_json()
    assert data == {"error": {"code": "MISSING_IMAGE", "message": "Field 'image' is required."}}


def test_empty_upload(client):
    """Upload of empty file returns 400 EMPTY_FILE."""
    data = {"image": (io.BytesIO(b""), "empty.jpg")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")
    assert response.status_code == 400
    data = response.get_json()
    assert data == {"error": {"code": "EMPTY_FILE", "message": "Uploaded file is empty."}}


def test_valid_jpeg_upload(client):
    """Valid JPEG image returns 200 with four-field prediction result."""
    img_bytes = make_test_image("JPEG", (100, 100), (100, 150, 200))
    data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")
    assert response.status_code == 200
    data = response.get_json()
    assert set(data.keys()) == {"label", "confidence", "provider", "is_uncertain"}
    assert data["label"] in ("healthy", "diseased", "unknown")
    assert 0.0 <= data["confidence"] <= 1.0
    assert data["provider"] == "mock"
    assert isinstance(data["is_uncertain"], bool)


def test_valid_png_upload(client):
    """Valid PNG image returns 200 with four-field prediction result."""
    img_bytes = make_test_image("PNG", (100, 100), (100, 150, 200))
    data = {"image": (io.BytesIO(img_bytes), "test.png")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")
    assert response.status_code == 200
    data = response.get_json()
    assert set(data.keys()) == {"label", "confidence", "provider", "is_uncertain"}
    assert data["label"] in ("healthy", "diseased", "unknown")
    assert 0.0 <= data["confidence"] <= 1.0
    assert data["provider"] == "mock"
    assert isinstance(data["is_uncertain"], bool)


def test_unsupported_format(client):
    """GIF image with .jpg extension returns 415 UNSUPPORTED_FORMAT."""
    img_bytes = make_test_image("GIF", (100, 100), (100, 150, 200))
    data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")
    assert response.status_code == 415
    data = response.get_json()
    assert data["error"]["code"] == "UNSUPPORTED_FORMAT"
    assert data["error"]["message"] == "Image format is not supported. Only JPEG and PNG are accepted."


def test_incorrect_extension_with_valid_png_content(client):
    """PNG image with .jpg extension is accepted (format detected from content)."""
    img_bytes = make_test_image("PNG", (100, 100), (100, 150, 200))
    data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")
    assert response.status_code == 200
    data = response.get_json()
    assert set(data.keys()) == {"label", "confidence", "provider", "is_uncertain"}


def test_corrupt_jpeg(client):
    """Corrupt JPEG bytes return 400 INVALID_IMAGE."""
    data = {"image": (io.BytesIO(b"\xff\xd8\xff\xe0 corrupt data"), "test.jpg")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")
    assert response.status_code == 400
    data = response.get_json()
    assert data["error"]["code"] == "INVALID_IMAGE"
    assert data["error"]["message"] == "Image is corrupt, undecodable, or invalid."


def test_invalid_image_data(client):
    """Non-image bytes return 400 INVALID_IMAGE."""
    data = {"image": (io.BytesIO(b"this is not an image at all"), "test.jpg")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")
    assert response.status_code == 400
    data = response.get_json()
    assert data["error"]["code"] == "INVALID_IMAGE"


def test_upload_at_byte_limit(client):
    """Upload exactly at 5 MB byte limit with a valid image is accepted."""
    img = Image.new("RGB", (100, 100), (100, 150, 200))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    img_bytes = buf.getvalue()

    # Pad to exactly MAX_UPLOAD_BYTES with trailing bytes (JPEG decoders ignore trailing data after EOI marker)
    pad_bytes = MAX_UPLOAD_BYTES - len(img_bytes)
    if pad_bytes < 0:
        # Image already exceeds limit, make it smaller first
        img = Image.new("RGB", (10, 10), (100, 150, 200))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        img_bytes = buf.getvalue()
        pad_bytes = MAX_UPLOAD_BYTES - len(img_bytes)

    padded = img_bytes + b"\x00" * pad_bytes
    assert len(padded) == MAX_UPLOAD_BYTES

    data = {"image": (io.BytesIO(padded), "test.jpg")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")
    assert response.status_code == 200
    result = response.get_json()
    assert set(result.keys()) == {"label", "confidence", "provider", "is_uncertain"}
    assert result.get("label") in ("healthy", "diseased", "unknown")


def test_upload_exceeding_byte_limit(client):
    """Upload exceeding 5 MB byte limit returns 413 FILE_TOO_LARGE."""
    large_bytes = b"\x00" * (MAX_UPLOAD_BYTES + 1)
    data = {"image": (io.BytesIO(large_bytes), "test.jpg")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")
    assert response.status_code == 413
    data = response.get_json()
    assert data["error"]["code"] == "FILE_TOO_LARGE"
    assert data["error"]["message"] == "Image exceeds the approved size limit."


def test_upload_exceeding_pixel_limit(client):
    """Upload image exceeding 25 MP pixel limit returns 413 FILE_TOO_LARGE."""
    img = Image.new("RGB", (5001, 5001), (100, 150, 200))
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    img_bytes = buf.getvalue()
    data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")
    assert response.status_code == 413
    data = response.get_json()
    assert data["error"]["code"] == "FILE_TOO_LARGE"
    assert data["error"]["message"] == "Image exceeds the approved size limit."


def test_upload_exceeding_byte_limit(client):
    """Upload exceeding 5 MB byte limit returns 413 FILE_TOO_LARGE."""
    large_bytes = b"\x00" * (MAX_UPLOAD_BYTES + 1)
    data = {"image": (io.BytesIO(large_bytes), "test.jpg")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")
    assert response.status_code == 413
    data = response.get_json()
    assert data["error"]["code"] == "FILE_TOO_LARGE"
    assert data["error"]["message"] == "Image exceeds the approved size limit."


def test_upload_decompression_bomb(client):
    """Upload image exceeding Pillow's MAX_IMAGE_PIXELS returns 413 FILE_TOO_LARGE."""
    original_open = Image.open

    def mock_open(*args, **kwargs):
        raise Image.DecompressionBombError("Image too large")

    try:
        Image.open = mock_open
        img = Image.new("RGB", (100, 100), (100, 150, 200))
        buf = io.BytesIO()
        img.save(buf, format="JPEG")
        img_bytes = buf.getvalue()
        data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
        response = client.post("/api/predict", data=data, content_type="multipart/form-data")
        assert response.status_code == 413
        data = response.get_json()
        assert data["error"]["code"] == "FILE_TOO_LARGE"
        assert data["error"]["message"] == "Image exceeds the approved size limit."
    finally:
        Image.open = original_open


def test_preprocessing_error_maps_to_500_internal_error(client):
    """PreprocessingError maps to HTTP 500 INTERNAL_ERROR, not exposed to client."""
    from unittest.mock import patch

    from ai_services.errors import PreprocessingError

    img_bytes = make_test_image("JPEG", (100, 100), (100, 150, 200))

    with patch("ai_services.preprocessing.transforms.preprocess_image") as mock_preprocess:
        mock_preprocess.side_effect = PreprocessingError("Preprocessing failed internally")

        data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
        response = client.post("/api/predict", data=data, content_type="multipart/form-data")

        assert response.status_code == 500
        result = response.get_json()
        assert result == {
            "error": {
                "code": "INTERNAL_ERROR",
                "message": "An unexpected internal error occurred.",
            }
        }

        # Internal exception details must not leak to the client
        body = response.get_data(as_text=True)
        assert "PreprocessingError" not in body
        assert "Preprocessing failed internally" not in body
        assert "Traceback" not in body


def test_keras_provider_available(client):
    """Keras provider returns 200 for real inference."""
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


def test_upload_not_permanently_stored(client):
    """Uploaded image is not permanently stored on disk."""
    import os
    import tempfile

    # Count files in temp dir before
    temp_dir = tempfile.gettempdir()
    files_before = set(os.listdir(temp_dir))

    img_bytes = make_test_image("JPEG", (100, 100), (100, 150, 200))
    data = {"image": (io.BytesIO(img_bytes), "test.jpg")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")
    assert response.status_code == 200

    # Count files after
    files_after = set(os.listdir(temp_dir))
    new_files = files_after - files_before
    # No new files should have been created in temp dir
    assert len(new_files) == 0, f"Unexpected files created: {new_files}"


def test_no_sensitive_info_in_error(client):
    """Error responses do not expose internal details."""
    data = {"image": (io.BytesIO(b"not an image"), "test.jpg")}
    response = client.post("/api/predict", data=data, content_type="multipart/form-data")
    assert response.status_code == 400
    data = response.get_json()
    # Message should not contain file paths, stack traces, or internal details
    message = data["error"]["message"]
    assert "Traceback" not in message
    assert "/proc" not in message
    assert "/root" not in message
    assert "/home" not in message


def test_health_endpoint_still_works(client):
    """Phase 2 health endpoint still works after adding predict route."""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.data == b'{"status":"ok"}'


def test_unknown_route_still_404(client):
    """Phase 2 404 error handling still works."""
    response = client.get("/api/does-not-exist")
    assert response.status_code == 404
    data = response.get_json()
    assert data["error"]["code"] == "NOT_FOUND"
    assert data["error"]["message"] == "The requested resource was not found."


def test_method_not_allowed_on_predict(client):
    """GET on /api/predict returns 405 METHOD_NOT_ALLOWED."""
    response = client.get("/api/predict")
    assert response.status_code == 405
    data = response.get_json()
    assert data["error"]["code"] == "METHOD_NOT_ALLOWED"
