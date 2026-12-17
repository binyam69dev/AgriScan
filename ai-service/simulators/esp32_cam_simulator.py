"""Simulated ESP32-CAM client for AgriScan Phase 7.

Captures authorized sample images and transmits them to the Flask
prediction endpoint via the existing POST /api/predict contract.

DO NOT modify any Phase 1–6 source code, tests, datasets, or artifacts.
This module integrates ONLY through the existing approved interfaces.
"""

from __future__ import annotations

import io
from pathlib import Path

from werkzeug.datastructures import FileStorage

from utils.responses import success_response, error_response


def _load_authorized_image_bytes(format_hint: str = "jpeg") -> bytes:
    """Load authorized sample image bytes for the given format hint.

    Uses only images located in the ``simulators/images/`` directory
    relative to this module.  Images are authorized explicitly; no
    unapproved images are introduced, downloaded, or redistributed.

    Parameters
    ----------
    format_hint:
        ``"jpeg"`` or ``"png"``.  The simulator uses only authorized
        images; callers must not download, copy, redistribute, or
        permanently store dataset images without separate approval.

    Returns
    -------
    Raw image bytes suitable for POST as multipart/form-data field ``image``.
    """
    import sys
    from pathlib import Path as _Path

    _module_dir = _Path(__file__).resolve().parent
    _images_dir = _module_dir / "images"

    if not _images_dir.is_dir():
        raise RuntimeError("No authorized sample images directory found")

    _supported = (".jpg", ".jpeg", ".png")

    for _path in sorted(_images_dir.iterdir()):
        if not _path.is_file():
            continue
        _ext = _path.suffix.lower()
        if _ext not in _supported:
            continue
        try:
            _raw = _path.read_bytes()
            # Verify the image can be decoded
            from PIL import Image as _Image
            _img = _Image.open(io.BytesIO(_raw))
            _img.load()  # force full decode
            # Only accept if the decoded shape matches the expected model input
            if _img.size != (224, 224):
                continue
            return _raw
        except Exception:
            # Skip any file that is not a valid, decodable image
            continue

    raise RuntimeError("No authorized sample images available")


def predict_via_flask_app(
    app: Flask,
    image_bytes: bytes | None = None,
    format_hint: str = "jpeg",
) -> dict:
    """Send *image_bytes* to ``POST /api/predict`` via the Flask test client.

    This function uses the **test client** so no real HTTP server or
    network interface is required.  The request exactly matches the
    existing ``multipart/form-data`` contract that the ESP32-CAM firmware
    will use.

    Parameters
    ----------
    app:
        The AgriScan Flask application (created by ``app.py:create_app()``).
    image_bytes:
        Raw image bytes.  If ``None``, an authorized sample image is
        loaded automatically.
    format_hint:
        ``"jpeg"`` or ``"png"`` — which format the test client should
        send.

    Returns
    -------
    The JSON response body from the ``/api/predict`` endpoint, conforming
    to the ``PredictionResult`` contract:
        ``{label, confidence, provider, is_uncertain}`` on success (200),
        or an error envelope on failure (400 / 503 / 500).
    """
    if image_bytes is None:
        image_bytes = _load_authorized_image_bytes(format_hint)

    # Build the multipart/form-data request using Flask's test client.
    # The existing endpoint expects field name ``image`` with raw bytes.
    file_storage = FileStorage(
        stream=io.BytesIO(image_bytes),
        filename="authorized_sample.jpg",
        content_type="image/jpeg",
    )

    client = app.test_client()
    response = client.post(
        "/api/predict",
        data={"image": file_storage},
        content_type="multipart/form-data",
    )

    # Return the parsed JSON body (success or error envelope)
    return response.get_json(silent=True) or {"raw": response.data.decode()}


# ---------------------------------------------------------------------------
# Module export symbols
# ---------------------------------------------------------------------------

__all__ = [
    "_load_authorized_image_bytes",
    "predict_via_flask_app",
]