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
]
