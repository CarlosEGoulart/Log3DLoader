"""Reusable domain model for cargo and containers."""

from .cargo import CargoItem
from .composition import CompositionDraft, CompositionTotals
from .container import Container, ContainerTemplate
from .errors import DomainValidationError
from .orientation import Orientation
from .packing import (
    PackedContainer,
    PackingResult,
    UnplacedPiece,
    pack,
)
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
    "PackedContainer",
    "PackingResult",
    "PhysicalValidationResult",
    "PhysicalViolation",
    "PieceRef",
    "Placement",
    "UnplacedPiece",
    "UnloadingDependency",
    "UnloadingGroup",
    "UnloadingValidationResult",
    "UnloadingViolation",
    "pack",
    "validate_placements",
    "validate_unloading",
]
