"""AgriScan Phase 7 — Navigation tests.

Tests five fixed locations and deterministic movement.
"""

from __future__ import annotations

from simulation.navigation.navigation import (
    ALL_LOCATIONS,
    LOCATION_1,
    LOCATION_2,
    LOCATION_3,
    LOCATION_4,
    LOCATION_5,
    NUM_LOCATIONS,
    get_location,
    is_valid_location,
)


def test_navigation_has_five_fixed_locations():
    """Navigation defines exactly five fixed virtual inspection locations."""
    assert NUM_LOCATIONS == 5
    assert len(ALL_LOCATIONS) == 5


def test_navigation_location_names():
    """Location names are Location_1 through Location_5."""
    assert LOCATION_1 == "Location_1"
    assert LOCATION_2 == "Location_2"
    assert LOCATION_3 == "Location_3"
    assert LOCATION_4 == "Location_4"
    assert LOCATION_5 == "Location_5"


def test_get_location_returns_correct_name():
    """get_location returns the correct name for each zero-based index."""
    assert get_location(0) == "Location_1"
    assert get_location(1) == "Location_2"
    assert get_location(2) == "Location_3"
    assert get_location(3) == "Location_4"
    assert get_location(4) == "Location_5"


def test_get_location_out_of_range_raises():
    """get_location raises IndexError for out-of-range index."""
    try:
        get_location(5)
        assert False, "Should have raised IndexError"
    except IndexError:
        pass


def test_is_valid_location():
    """is_valid_location returns True for valid locations, False otherwise."""
    assert is_valid_location("Location_1")
    assert is_valid_location("Location_5")
    assert not is_valid_location("Location_6")
    assert not is_valid_location("HOME")
    assert not is_valid_location("")


def test_navigation_non_integer_input():
    """get_location raises TypeError for non-integer input."""
    from simulation.navigation.navigation import get_location
    try:
        get_location("abc")
        assert False, "Should have raised TypeError"
    except TypeError:
        pass
