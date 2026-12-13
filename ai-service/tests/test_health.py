"""Health endpoint and CORS behaviour."""

from __future__ import annotations

from datetime import datetime

from app import create_app


def test_health_returns_success_envelope(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.is_json
    body = response.get_json()

    assert body["success"] is True
    assert body["status"] == "ok"
    assert body["service"] == "agriscan-backend"
    assert body["version"] == "1.0.0"
    assert body["provider"] == "mock"
    assert body["model_available"] is False
    assert isinstance(body["time"], str)


def test_health_timestamp_is_utc_iso8601(client):
    body = client.get("/api/health").get_json()

    # "Z" suffix is required by the frozen contract shared with ESP32/Flutter.
    assert body["time"].endswith("Z")
    parsed = datetime.fromisoformat(body["time"].replace("Z", "+00:00"))
    assert parsed.tzinfo is not None
    assert parsed.utcoffset().total_seconds() == 0


def test_health_reports_model_artifact_presence(tmp_path):
    model_dir = tmp_path / "model"
    (model_dir / "trained_model").mkdir(parents=True)
    (model_dir / "trained_model" / "plant_model.keras").write_bytes(b"placeholder")

    application = create_app(
        {
            "TESTING": True,
            "LOG_DIR": str(tmp_path / "logs"),
            "MODEL_DIR": str(model_dir),
            "CORS_ORIGINS": "*",
        }
    )

    body = application.test_client().get("/api/health").get_json()
    assert body["model_available"] is True


def test_health_reports_configured_provider_name(tmp_path):
    application = create_app(
        {
            "TESTING": True,
            "LOG_DIR": str(tmp_path / "logs"),
            "MODEL_DIR": str(tmp_path / "model"),
            "PREDICTION_PROVIDER": "model",
            "CORS_ORIGINS": "*",
        }
    )

    body = application.test_client().get("/api/health").get_json()
    assert body["provider"] == "model"
    # No artifact was placed in the temporary model directory.
    assert body["model_available"] is False


def test_health_allows_cross_origin_requests(client):
    origin = "http://10.2.23.222:5000"
    response = client.get("/api/health", headers={"Origin": origin})

    assert response.status_code == 200
    # Flask-CORS reflects the caller's origin for "*" configurations.
    allowed_origin = response.headers.get("Access-Control-Allow-Origin")
    assert allowed_origin in ("*", origin)


def test_health_uses_no_method_other_than_get(client):
    response = client.post("/api/health")

    assert response.status_code == 405
    assert response.get_json()["success"] is False
