"""Independent backend health endpoint."""

from flask import Blueprint, Response

health_bp = Blueprint("health", __name__)


@health_bp.get("/api/health")
def health():
    return Response(b'{"status":"ok"}', status=200, mimetype="application/json")
