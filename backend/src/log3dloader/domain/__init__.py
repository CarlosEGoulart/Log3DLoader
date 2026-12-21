"""Reusable domain model for cargo and containers."""

from .cargo import CargoItem
from .composition import CompositionDraft, CompositionTotals
from .container import Container, ContainerTemplate
from .errors import DomainValidationError
from .orientation import Orientation
from .packing import (
    BENCHMARK_MAX_PIECES,
    EXACT_PROOF_BUDGET,
    PackedContainer,
    PackingResult,
    ProofInfo,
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
    "BENCHMARK_MAX_PIECES",
    "EXACT_PROOF_BUDGET",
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
    "ProofInfo",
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
