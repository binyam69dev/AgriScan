"""Consistent JSON response envelopes used by every API endpoint.

Success shape::

    {"success": true, ...payload...}

Error shape (frozen in the Phase 1 architecture)::

    {"success": false, "error": {"code": "INVALID_IMAGE", "message": "..."}}
"""

from __future__ import annotations

from typing import Any, Mapping

from flask import jsonify

# HTTP status -> stable machine-readable error code.
ERROR_CODES: dict[int, str] = {
    400: "BAD_REQUEST",
    404: "NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    413: "FILE_TOO_LARGE",
    415: "UNSUPPORTED_FORMAT",
    500: "INTERNAL_ERROR",
    503: "SERVICE_UNAVAILABLE",
}

ERROR_MESSAGES: dict[int, str] = {
    400: "The request could not be processed.",
    404: "The requested resource was not found.",
    405: "The HTTP method is not allowed for this endpoint.",
    413: "The uploaded file exceeds the maximum allowed size.",
    415: "The uploaded file format is not supported.",
    500: "An unexpected server error occurred.",
    503: "The requested service is currently unavailable.",
}


def success_response(
    payload: Mapping[str, Any] | None = None, status: int = 200
) -> tuple[Any, int]:
    """Return a success envelope with the payload merged at the top level."""
    body: dict[str, Any] = {"success": True}
    if payload:
        body.update(payload)
    return jsonify(body), status


def error_response(
    code: str,
    message: str,
    status: int = 400,
    details: Mapping[str, Any] | None = None,
) -> tuple[Any, int]:
    """Return an error envelope. Never includes stack traces or internals."""
    error: dict[str, Any] = {"code": code, "message": message}
    if details:
        error["details"] = dict(details)
    return jsonify({"success": False, "error": error}), status


def default_error_code(status: int) -> str:
    return ERROR_CODES.get(status, "INTERNAL_ERROR" if status >= 500 else "BAD_REQUEST")


def default_error_message(status: int) -> str:
    return ERROR_MESSAGES.get(
        status, "An unexpected server error occurred." if status >= 500 else "Request failed."
    )
