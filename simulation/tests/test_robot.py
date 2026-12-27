"""AgriScan Phase 7 — Robot state machine tests.

Tests valid and invalid state transitions, including ERROR terminal behavior.
"""

from __future__ import annotations

from simulation.robot.robot import (
    CAPTURING,
    COMPLETED,
    ERROR,
    IDLE,
    MOVING,
    PROCESSING,
    RETURNING_HOME,
    InvalidTransitionError,
    Robot,
)


def test_robot_initial_state_is_idle():
    """Robot starts in IDLE state."""
    robot = Robot()
    assert robot.state == IDLE
    assert robot.inspection_count == 0
    assert not robot.is_terminal


def test_successful_inspection_returns_to_idle():
    """Successful inspection: IDLE -> MOVING -> CAPTURING -> PROCESSING -> IDLE."""
    robot = Robot()
    robot.begin_inspection()           # IDLE -> MOVING
    assert robot.state == MOVING

    robot.arrive_at_location()         # MOVING -> CAPTURING
    assert robot.state == CAPTURING

    robot.submit_to_api()              # CAPTURING -> PROCESSING
    assert robot.state == PROCESSING

    robot.inspection_succeeded()       # PROCESSING -> IDLE
    assert robot.state == IDLE
    assert robot.inspection_count == 1


def test_recoverable_failure_returns_to_idle():
    """Recoverable failure: PROCESSING -> IDLE, next inspection proceeds."""
    robot = Robot()
    robot.begin_inspection()
    robot.arrive_at_location()
    robot.submit_to_api()

    robot.inspection_failed_recoverable()  # PROCESSING -> IDLE
    assert robot.state == IDLE
    assert robot.inspection_count == 0  # Not incremented for failure

    # Next inspection can proceed
    robot.begin_inspection()
    assert robot.state == MOVING


def test_provider_unavailable_retry_transition():
    """HTTP 503 retry: PROCESSING -> CAPTURING -> PROCESSING."""
    robot = Robot()
    robot.begin_inspection()
    robot.arrive_at_location()
    robot.submit_to_api()  # PROCESSING

    robot.retry_provider_unavailable()  # PROCESSING -> CAPTURING
    assert robot.state == CAPTURING

    robot.submit_to_api()  # CAPTURING -> PROCESSING
    assert robot.state == PROCESSING


def test_fatal_failure_enters_terminal_error():
    """Fatal failure: PROCESSING -> ERROR, ERROR is terminal."""
    robot = Robot()
    robot.begin_inspection()
    robot.arrive_at_location()
    robot.submit_to_api()  # PROCESSING

    robot.inspection_failed_fatal()  # PROCESSING -> ERROR
    assert robot.state == ERROR
    assert robot.is_terminal

    # No further transitions from ERROR
    try:
        robot.begin_inspection()
        assert False, "Should have raised InvalidTransitionError"
    except InvalidTransitionError:
        pass

    try:
        robot.transition(IDLE)
        assert False, "Should have raised InvalidTransitionError"
    except InvalidTransitionError:
        pass


def test_successful_run_returns_home_and_completes():
    """All 5 inspections: IDLE -> ... -> RETURNING_HOME -> COMPLETED."""
    robot = Robot()

    for _ in range(5):
        robot.begin_inspection()
        robot.arrive_at_location()
        robot.submit_to_api()
        robot.inspection_succeeded()

    assert robot.state == IDLE
    assert robot.inspection_count == 5

    robot.all_inspections_processed()  # IDLE -> RETURNING_HOME
    assert robot.state == RETURNING_HOME

    robot.return_home_success()  # RETURNING_HOME -> COMPLETED
    assert robot.state == COMPLETED
    assert robot.is_terminal


def test_invalid_transition_capturing_to_moving_rejected():
    """CAPTURING -> MOVING without API call is rejected."""
    robot = Robot()
    robot.begin_inspection()
    robot.arrive_at_location()  # CAPTURING

    try:
        robot.begin_inspection()  # Would be CAPTURING -> MOVING
        assert False, "Should have raised InvalidTransitionError"
    except InvalidTransitionError:
        pass


def test_invalid_transition_processing_to_moving_rejected():
    """PROCESSING -> MOVING without completing inspection is rejected."""
    robot = Robot()
    robot.begin_inspection()
    robot.arrive_at_location()
    robot.submit_to_api()  # PROCESSING

    try:
        robot.begin_inspection()  # Would be PROCESSING -> MOVING
        assert False, "Should have raised InvalidTransitionError"
    except InvalidTransitionError:
        pass


def test_completed_to_moving_rejected():
    """COMPLETED -> MOVING without new run is rejected."""
    robot = Robot()
    for _ in range(5):
        robot.begin_inspection()
        robot.arrive_at_location()
        robot.submit_to_api()
        robot.inspection_succeeded()
    robot.all_inspections_processed()
    robot.return_home_success()  # COMPLETED

    try:
        robot.begin_inspection()  # Would be COMPLETED -> MOVING
        assert False, "Should have raised InvalidTransitionError"
    except InvalidTransitionError:
        pass


def test_reset_returns_to_idle():
    """Reset returns robot to IDLE for a new run."""
    robot = Robot()
    robot.begin_inspection()
    assert robot.state == MOVING

    robot.reset()
    assert robot.state == IDLE
    assert robot.inspection_count == 0
    assert not robot.is_terminal
