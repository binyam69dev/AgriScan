"""Logging behavior tests."""

from __future__ import annotations

import logging

from app import create_app


def test_startup_log_is_generic(caplog):
    with caplog.at_level(logging.INFO):
        create_app(
            {"TESTING": True},
            environ={
                "HOST": "127.0.0.1",
                "PORT": "5000",
                "SECRET_TOKEN": "startup-secret-value",
            },
        )

    assert "AgriScan backend application initialized" in caplog.text
    assert "startup-secret-value" not in caplog.text


def test_internal_error_log_does_not_expose_sensitive_details(app, caplog):
    def raise_error():
        raise RuntimeError("secret-error-detail")

    app.add_url_rule("/api/log-test-error", "log_test_error", raise_error)

    with caplog.at_level(logging.ERROR):
        response = app.test_client().get("/api/log-test-error?token=secret-query")

    assert response.status_code == 500
    assert "Unhandled application error" in caplog.text
    assert "secret-error-detail" not in caplog.text
    assert "secret-query" not in caplog.text
    assert "Traceback" not in caplog.text
