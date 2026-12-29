"""Dataset preparation module for AgriScan Phase 5.

Provides dataset extraction verification, integrity validation,
duplicate detection, grouping, and group-based splitting for the
PlantVillage tomato leaf dataset.
"""

from .prepare import (
    DatasetPreparator,
    PreparationConfig,
    PreparationResult,
)

__all__ = [
    "DatasetPreparator",
    "PreparationConfig",
    "PreparationResult",
]
