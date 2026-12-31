"""Prediction API route for Phase 4 image upload and prediction.

Handles POST /api/predict requests for image upload and prediction.
"""

from __future__ import annotations

import logging

from flask import Blueprint, Flask, jsonify, request

predict_bp = Blueprint("predict", __name__)

logger = logging.getLogger(__name__)


@predict_bp.post("/api/predict")
def predict():
    """Handle image upload and prediction request.

    Accepts a multipart/form-data upload with an 'image' file field.
    Validates, decodes, preprocesses, and runs AI prediction through
    the Phase 3 AI service. Returns the four-field prediction result.
    """
    from ..services.prediction import PredictionServiceError, process_upload

    uploaded_file = request.files.get("image")

    if uploaded_file is None:
        return (
            jsonify({"error": {"code": "MISSING_IMAGE", "message": "Field 'image' is required."}}),
            400,
        )

    file_bytes = uploaded_file.read()

    try:
        result = process_upload(file_bytes)
    except PredictionServiceError as exc:
        return (
            jsonify({"error": {"code": exc.error_code, "message": exc.message}}),
            exc.status_code,
        )
    except Exception:
        logger.warning("Unexpected error in prediction", exc_info=True)
        return (
            jsonify(
                {"error": {"code": "INTERNAL_ERROR", "message": "An unexpected internal error occurred."}}
            ),
            500,
        )

    return jsonify(result), 200


def register_prediction_routes(app: Flask) -> None:
    """Register prediction routes on the given Flask app.

    This is a Phase 4 composition step. The Phase 2 application factory
    (create_app in app/__init__.py) only registers the health endpoint.
    Phase 4 adds the prediction route on top of the base application.
    """
    app.register_blueprint(predict_bp)
