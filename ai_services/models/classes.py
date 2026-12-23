"""Six-class model class mapping constants.

Canonical class order (insertion order):

1. Bacterial_spot
2. Early_blight
3. Late_blight
4. Leaf_Mold
5. Septoria_leaf_spot
6. healthy
"""

DISEASE_CLASSES: tuple[str, ...] = (
    "Bacterial_spot",
    "Early_blight",
    "Late_blight",
    "Leaf_Mold",
    "Septoria_leaf_spot",
)

HEALTHY_CLASS: str = "healthy"

ALL_CLASSES: tuple[str, ...] = DISEASE_CLASSES + (HEALTHY_CLASS,)

__all__ = ["DISEASE_CLASSES", "HEALTHY_CLASS", "ALL_CLASSES"]
