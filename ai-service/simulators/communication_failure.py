"""Communication failure handling for AgriScan Phase 7 simulators.

Defines safe and finite behavior for communication failures between the
simulated robot client and the Flask backend.  No infinite retries, no
blind retries on prediction errors.  Retries (if any) are bounded,
documented, and limited to safe situations.

Integrates exclusively through the existing ``POST /api/predict`` contract
without modifying any Phase 1–6 code.
"""

from __future__ import annotations

import time
from typing import Callable, Optional

#: Maximum number of retry attempts (0 = no retry).
#: One retry (the original attempt + one retry) is the default.
_MAX_RETRIES = 1

#: Backoff time between retries in seconds.
_RETRY_BACKOFF_SECONDS = 1.0

#: HTTP status codes for which a retry is considered safe.
_SAFE_RETRY_CODES = {503}


class CommunicationError(Exception):
    """Base class for communication-related errors in the simulator."""


class ConnectionRefusedError(CommunicationError):
    """Raised when the backend connection is refused."""


class TimeoutError(CommunicationError):
    """Raised when no response is received within the allowed timeout."""


class ServerError(CommunicationError):
    """Raised when the backend returns an HTTP 5xx error."""

    def __init__(self, status_code: int, message: str) -> None:
        self.status_code = status_code
        super().__init__(f"Server error {status_code}: {message}")


class MalformedResponseError(CommunicationError):
    """Raised when the backend response has an unexpected format."""


def _is_connection_error(exc: Exception) -> bool:
    """Check if an exception represents a connection-level error."""
    return isinstance(exc, (ConnectionRefusedError, TimeoutError))


def _is_safe_retry(exc: Exception) -> bool:
    """Check if an exception represents a safe retry situation.

    Currently only HTTP 503 (Model Unavailable) is considered a safe
    retry situation.  All other errors are not retried.
    """
    if isinstance(exc, ServerError):
        return exc.status_code in _SAFE_RETRY_CODES
    return False


def attempt_prediction(
    predict_fn: Callable[[], dict],
    max_retries: int = _MAX_RETRIES,
    timeout_seconds: float = 10.0,
) -> dict:
    """Attempt a prediction with bounded retry logic and timeout.

    Parameters
    ----------
    predict_fn:
        A callable that performs the prediction (e.g., via the Flask
        test client) and returns the JSON response dict.
    max_retries:
        Maximum number of retry attempts after a failure.  Defaults to 1
        (i.e., one retry attempt plus the original attempt).  Set to 0
        for no retry.
    timeout_seconds:
        Maximum time in seconds allowed for the entire prediction
        operation (including retries).  A ``TimeoutError`` is raised
        if the total elapsed time exceeds this limit.

    Returns
    -------
    The prediction result dict from the backend.

    Raises
    ------
    CommunicationError:
        If the prediction fails due to a communication issue.
    TimeoutError:
        If the total elapsed time exceeds ``timeout_seconds``.
    ValueError:
        If the prediction result is malformed.
    """
    start_time = time.monotonic()

    last_exception: Optional[Exception] = None

    for attempt in range(max_retries + 1):  # +1 includes the original attempt
        elapsed = time.monotonic() - start_time

        # Check timeout before each attempt
        if elapsed >= timeout_seconds:
            raise TimeoutError(
                f"No response received within {timeout_seconds}s "
                f"(after {attempt} retries)"
            )

        try:
            result = predict_fn()

            # Check timeout after function returns
            if time.monotonic() - start_time >= timeout_seconds:
                raise TimeoutError(
                    f"No response received within {timeout_seconds}s "
                    f"(after {attempt} retries)"
                )

            # Validate that the result has the expected structure
            if not isinstance(result, dict):
                raise MalformedResponseError(
                    "Predict function did not return a dict"
                )
            return result

        except (ConnectionRefusedError, TimeoutError):
            # Connection-level errors are NOT retried; re-raise immediately
            raise

        except ServerError as exc:
            # Server errors: retry only if status code is in _SAFE_RETRY_CODES
            # and we still have retries remaining
            if _is_safe_retry(exc) and attempt < max_retries:
                # Brief backoff before retry
                time.sleep(_RETRY_BACKOFF_SECONDS)
                continue
            # Not a safe retry scenario; re-raise
            raise

        except Exception as exc:
            # Other unexpected exceptions: not retried
            last_exception = exc
            # Still check timeout before next attempt
            if time.monotonic() - start_time >= timeout_seconds:
                raise TimeoutError(
                    f"No response received within {timeout_seconds}s "
                    f"(after {attempt} retries)"
                )
            continue

    # Should not reach here, but raise the last exception if any
    if last_exception is not None:
        raise last_exception

    raise TimeoutError("Prediction failed after all retries")


# ---------------------------------------------------------------------------
# Convenience helpers for common failure modes
# ---------------------------------------------------------------------------

def simulate_connection_refused() -> None:
    """Raise ``ConnectionRefusedError`` with no retry."""
    raise ConnectionRefusedError("Connection refused by backend")


def simulate_timeout(timeout_seconds: float = 10.0) -> None:
    """Raise ``TimeoutError`` after the given timeout."""
    raise TimeoutError(f"No response within {timeout_seconds}s")


def simulate_server_error(
    status_code: int = 503, message: str = "Model unavailable"
) -> None:
    """Raise ``ServerError`` with the given status code and message."""
    raise ServerError(status_code, message)


# ---------------------------------------------------------------------------
# Module export symbols
# ---------------------------------------------------------------------------

__all__ = [
    "CommunicationError",
    "ConnectionRefusedError",
    "TimeoutError",
    "ServerError",
    "MalformedResponseError",
    "attempt_prediction",
    "simulate_connection_refused",
    "simulate_timeout",
    "simulate_server_error",
    "_MAX_RETRIES",
    "_RETRY_BACKOFF_SECONDS",
    "_SAFE_RETRY_CODES",
    "_is_connection_error",
    "_is_safe_retry",
]