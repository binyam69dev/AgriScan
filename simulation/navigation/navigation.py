"""AgriScan Phase 7 — Virtual navigation.

Defines five fixed virtual inspection locations. Movement is instantaneous
and deterministic.
"""

from __future__ import annotations

from typing import Final, List

LOCATION_1: Final[str] = "Location_1"
LOCATION_2: Final[str] = "Location_2"
LOCATION_3: Final[str] = "Location_3"
LOCATION_4: Final[str] = "Location_4"
LOCATION_5: Final[str] = "Location_5"

ALL_LOCATIONS: Final[List[str]] = [
    LOCATION_1,
    LOCATION_2,
    LOCATION_3,
    LOCATION_4,
    LOCATION_5,
]

NUM_LOCATIONS: Final[int] = len(ALL_LOCATIONS)


def get_location(index: int) -> str:
    """Return the location name for a zero-based inspection index.

    Args:
        index: Zero-based inspection index (0..4).

    Returns:
        The virtual location name (e.g., "Location_1").

    Raises:
        IndexError: If index is out of range.
    """
    return ALL_LOCATIONS[index]


def is_valid_location(name: str) -> bool:
    """Return True if name is one of the five fixed virtual locations."""
    return name in ALL_LOCATIONS
