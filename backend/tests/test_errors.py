"""Centralized JSON error handling tests."""

from __future__ import annotations


def _assert_error_response(response, status_code, code, message):
    assert response.status_code == status_code
    assert response.is_json
    payload = response.get_json()
    assert set(payload) == {"error"}
    assert set(payload["error"]) == {"code", "message"}
    assert payload["error"]["code"] == code
    assert payload["error"]["message"] == message


def test_unknown_route_returns_json_404(client):
    response = client.get("/api/does-not-exist")
    _assert_error_response(
        response,
        404,
        "NOT_FOUND",
        "The requested resource was not found.",
    )


def test_unsupported_method_returns_json_405(client):
    response = client.delete("/api/health")
    _assert_error_response(
        response,
        405,
        "METHOD_NOT_ALLOWED",
        "The requested method is not allowed for this resource.",
    )


def test_unexpected_error_returns_safe_json_500(app):
    def raise_error():
        raise RuntimeError("secret-token-should-not-leak")

    app.add_url_rule("/api/test-error", "test_error", raise_error)
    response = app.test_client().get("/api/test-error")

    _assert_error_response(
        response,
        500,
        "INTERNAL_ERROR",
        "An unexpected internal error occurred.",
    )
    assert b"secret-token-should-not-leak" not in response.data
    assert b"RuntimeError" not in response.data
    assert b"Traceback" not in response.data
