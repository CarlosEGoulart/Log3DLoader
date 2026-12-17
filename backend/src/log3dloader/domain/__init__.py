"""Reusable domain model for cargo and containers."""

from .cargo import CargoItem
from .composition import CompositionDraft, CompositionTotals
from .container import Container, ContainerTemplate
from .errors import DomainValidationError
from .orientation import Orientation
from .physical import (
    PhysicalValidationResult,
    PhysicalViolation,
    PieceRef,
    Placement,
    validate_placements,
)
from .unloading import (
    UnloadingDependency,
    UnloadingGroup,
    UnloadingValidationResult,
    UnloadingViolation,
    validate_unloading,
)

__all__ = [
    "CargoItem",
    "CompositionDraft",
    "CompositionTotals",
    "Container",
    "ContainerTemplate",
    "DomainValidationError",
    "Orientation",
    "PhysicalValidationResult",
    "PhysicalViolation",
    "PieceRef",
    "Placement",
    "validate_placements",
    "UnloadingDependency",
    "UnloadingGroup",
    "UnloadingValidationResult",
    "UnloadingViolation",
    "validate_unloading",
]
