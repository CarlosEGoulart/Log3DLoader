"""Initial composition aggregate and derived totals."""

from __future__ import annotations

from dataclasses import dataclass

from .cargo import CargoItem
from .container import ContainerTemplate
from .errors import DomainValidationError


@dataclass(frozen=True, slots=True)
class CompositionTotals:
    """Totals derived from an initial composition."""

    cargo_type_count: int
    piece_count: int
    total_weight_g: int
    total_volume_mm3: int


@dataclass(frozen=True, slots=True)
class CompositionDraft:
    """A container template and its cargo types before packing."""

    container_template: ContainerTemplate
    cargo_items: tuple[CargoItem, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.container_template, ContainerTemplate):
            raise DomainValidationError(
                "container_template",
                "must be a ContainerTemplate",
                self.container_template,
            )
        if not isinstance(self.cargo_items, tuple):
            raise DomainValidationError("cargo_items", "must be a tuple", self.cargo_items)
        if not all(isinstance(item, CargoItem) for item in self.cargo_items):
            raise DomainValidationError(
                "cargo_items",
                "must contain only CargoItem values",
                self.cargo_items,
            )
        identifiers = [item.id for item in self.cargo_items]
        if len(identifiers) != len(set(identifiers)):
            raise DomainValidationError(
                "cargo_items",
                "must contain unique cargo identifiers",
                identifiers,
                "must_be_unique",
            )

    @property
    def totals(self) -> CompositionTotals:
        """Return canonical totals for the composition."""

        return CompositionTotals(
            cargo_type_count=len(self.cargo_items),
            piece_count=sum(item.quantity for item in self.cargo_items),
            total_weight_g=sum(item.total_weight_g for item in self.cargo_items),
            total_volume_mm3=sum(item.total_volume_mm3 for item in self.cargo_items),
        )
