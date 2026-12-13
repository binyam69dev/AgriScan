"""API-level behaviour: error envelopes, 404/405/413/500 handling, logging."""

from __future__ import annotations

from pathlib import Path

from flask import request

from app import create_app


def _make_app(tmp_path, **overrides):
    config = {
        "TESTING": True,
        "LOG_DIR": str(tmp_path / "logs"),
        "MODEL_DIR": str(tmp_path / "model"),
        "CORS_ORIGINS": "*",
    }
    config.update(overrides)
    return create_app(config)


def test_unknown_route_returns_json_404(client):
    response = client.get("/api/does-not-exist")

    assert response.status_code == 404
    assert response.is_json
    body = response.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "NOT_FOUND"
    assert body["error"]["message"]


def test_unknown_non_api_route_returns_json_404(client):
    response = client.get("/")

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "NOT_FOUND"


def test_method_not_allowed_uses_error_envelope(client):
    response = client.delete("/api/health")

    assert response.status_code == 405
    body = response.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_oversized_request_returns_413_envelope(tmp_path):
    application = _make_app(tmp_path, MAX_CONTENT_LENGTH=1024)

    @application.route("/api/_test_body", methods=["POST"])
    def _read_body():
        return {"length": len(request.get_data())}

    response = application.test_client().post(
        "/api/_test_body", data=b"x" * 4096
    )

    assert response.status_code == 413
    body = response.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "FILE_TOO_LARGE"


def test_unexpected_exception_returns_safe_500_envelope(tmp_path):
    application = _make_app(
        tmp_path, PROPAGATE_EXCEPTIONS=False, TESTING=False
    )

    @application.route("/api/_test_boom")
    def _boom():
        raise RuntimeError("database password leaked here")

    response = application.test_client().get("/api/_test_boom")

    assert response.status_code == 500
    body = response.get_json()
    assert body["success"] is False
    assert body["error"]["code"] == "INTERNAL_ERROR"
    # Internals must never reach the client.
    assert "password" not in response.get_data(as_text=True)
    assert "RuntimeError" not in response.get_data(as_text=True)


def test_requests_are_written_to_the_log_file(tmp_path):
    application = _make_app(tmp_path)
    application.test_client().get("/api/health")

    log_file = Path(tmp_path / "logs" / "agriscan.log")
    assert log_file.is_file()
    content = log_file.read_text(encoding="utf-8")
    assert "GET /api/health" in content
    assert "-> 200" in content
    assert "client=127.0.0.1" in content


def test_default_upload_limit_is_eight_megabytes(tmp_path):
    application = create_app(
        {
            "TESTING": True,
            "LOG_DIR": str(tmp_path / "logs"),
            "MODEL_DIR": str(tmp_path / "model"),
            "CORS_ORIGINS": "*",
        }
    )

    assert application.config["MAX_CONTENT_LENGTH"] == 8 * 1024 * 1024
