"""AgriScan Phase 7 — Virtual robot state machine.

Governs the inspection lifecycle with valid and invalid state transitions.
ERROR is terminal.
"""

from __future__ import annotations

from typing import Final, Set, Tuple

# States
IDLE: Final[str] = "IDLE"
MOVING: Final[str] = "MOVING"
CAPTURING: Final[str] = "CAPTURING"
PROCESSING: Final[str] = "PROCESSING"
RETURNING_HOME: Final[str] = "RETURNING_HOME"
COMPLETED: Final[str] = "COMPLETED"
ERROR: Final[str] = "ERROR"

ALL_STATES: Final[Set[str]] = {
    IDLE,
    MOVING,
    CAPTURING,
    PROCESSING,
    RETURNING_HOME,
    COMPLETED,
    ERROR,
}

# Valid transitions: (from, to) -> condition description
VALID_TRANSITIONS: Final[Set[Tuple[str, str]]] = {
    (IDLE, MOVING),
    (MOVING, CAPTURING),
    (CAPTURING, PROCESSING),
    (PROCESSING, CAPTURING),
    (PROCESSING, IDLE),
    (PROCESSING, ERROR),
    (IDLE, RETURNING_HOME),
    (RETURNING_HOME, COMPLETED),
    (RETURNING_HOME, ERROR),
}

# Terminal states (no outgoing transitions)
TERMINAL_STATES: Final[Set[str]] = {ERROR, COMPLETED}


class RobotError(Exception):
    """Raised for robot state machine errors."""


class InvalidTransitionError(RobotError):
    """Raised when an invalid state transition is attempted."""


class Robot:
    """Virtual robot state machine for the inspection lifecycle."""

    def __init__(self) -> None:
        self._state: str = IDLE
        self._inspection_count: int = 0
        self._max_inspections: int = 5

    @property
    def state(self) -> str:
        """Return the current robot state."""
        return self._state

    @property
    def inspection_count(self) -> int:
        """Return the number of inspections processed so far."""
        return self._inspection_count

    @property
    def is_terminal(self) -> bool:
        """Return True if the robot is in a terminal state."""
        return self._state in TERMINAL_STATES

    def is_valid_transition(self, from_state: str, to_state: str) -> bool:
        """Return True if the transition from_state -> to_state is valid."""
        if from_state in TERMINAL_STATES:
            return False
        return (from_state, to_state) in VALID_TRANSITIONS

    def transition(self, to_state: str, condition: str = "") -> None:
        """Transition to a new state, rejecting invalid transitions.

        Args:
            to_state: The target state.
            condition: Human-readable condition describing the transition.

        Raises:
            InvalidTransitionError: If the transition is invalid.
        """
        from_state = self._state

        if from_state in TERMINAL_STATES:
            raise InvalidTransitionError(
                f"Cannot transition from terminal state {from_state}."
            )

        if not self.is_valid_transition(from_state, to_state):
            raise InvalidTransitionError(
                f"Invalid transition {from_state} -> {to_state}."
            )

        self._state = to_state

        # Track inspection completion: IDLE -> RETURNING_HOME means
        # all inspections are processed.
        if from_state == IDLE and to_state == RETURNING_HOME:
            self._inspection_count = self._max_inspections

    def begin_inspection(self) -> None:
        """Transition IDLE -> MOVING to begin the next inspection."""
        self.transition(MOVING, "Begin next inspection")

    def arrive_at_location(self) -> None:
        """Transition MOVING -> CAPTURING on arrival at location."""
        self.transition(CAPTURING, "Arrive at inspection location")

    def submit_to_api(self) -> None:
        """Transition CAPTURING -> PROCESSING to submit image to API."""
        self.transition(PROCESSING, "Submit captured image to API")

    def retry_provider_unavailable(self) -> None:
        """Transition PROCESSING -> CAPTURING for HTTP 503 retry."""
        self.transition(CAPTURING, "HTTP 503 provider-unavailable retry")

    def inspection_succeeded(self) -> None:
        """Transition PROCESSING -> IDLE on successful prediction."""
        self.transition(IDLE, "Successful prediction")
        self._inspection_count += 1

    def inspection_failed_recoverable(self) -> None:
        """Transition PROCESSING -> IDLE on recoverable failure."""
        self.transition(IDLE, "Recoverable inspection failure")

    def inspection_failed_fatal(self) -> None:
        """Transition PROCESSING -> ERROR on fatal simulation failure."""
        self.transition(ERROR, "Fatal simulation failure")

    def all_inspections_processed(self) -> None:
        """Transition IDLE -> RETURNING_HOME after all inspections."""
        self.transition(RETURNING_HOME, "All five inspections processed")

    def return_home_success(self) -> None:
        """Transition RETURNING_HOME -> COMPLETED (persistence succeeded)."""
        self.transition(COMPLETED, "Robot returned HOME and results persisted")

    def persistence_failed(self) -> None:
        """Transition RETURNING_HOME -> ERROR (persistence failed)."""
        self.transition(ERROR, "Final JSON persistence failed")

    def reset(self) -> None:
        """Reset the robot to IDLE state for a new run."""
        self._state = IDLE
        self._inspection_count = 0
