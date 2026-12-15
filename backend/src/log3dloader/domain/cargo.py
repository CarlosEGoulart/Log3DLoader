"""Cargo item domain entity."""

from __future__ import annotations

from dataclasses import dataclass

from .errors import DomainValidationError
from .orientation import Orientation


def _require_text(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise DomainValidationError(field, "must be a non-empty string", value)
    return value.strip()


def _require_positive_integer(value: object, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise DomainValidationError(field, "must be an integer", value)
    if value <= 0:
        raise DomainValidationError(field, "must be greater than zero", value)
    return value


@dataclass(frozen=True, slots=True)
class CargoItem:
    """A type of cargo represented by identical physical pieces."""

    id: str
    length_mm: int
    width_mm: int
    height_mm: int
    unit_weight_g: int
    quantity: int
    allowed_orientations: frozenset[Orientation] = frozenset(Orientation)
    allow_items_above: bool = False
    allow_items_below: bool = False
    loading_order: int = 1

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", _require_text(self.id, "id"))
        object.__setattr__(self, "length_mm", _require_positive_integer(self.length_mm, "length_mm"))
        object.__setattr__(self, "width_mm", _require_positive_integer(self.width_mm, "width_mm"))
        object.__setattr__(self, "height_mm", _require_positive_integer(self.height_mm, "height_mm"))
        if isinstance(self.unit_weight_g, bool) or not isinstance(self.unit_weight_g, int):
            raise DomainValidationError("unit_weight_g", "must be an integer", self.unit_weight_g)
        if self.unit_weight_g < 0:
            raise DomainValidationError(
                "unit_weight_g",
                "must be greater than or equal to zero",
                self.unit_weight_g,
            )
        if isinstance(self.quantity, bool) or not isinstance(self.quantity, int):
            raise DomainValidationError("quantity", "must be an integer", self.quantity)
        if self.quantity < 1:
            raise DomainValidationError(
                "quantity",
                "must be greater than or equal to one",
                self.quantity,
            )
        if not isinstance(self.allowed_orientations, (frozenset, set, tuple)):
            raise DomainValidationError(
                "allowed_orientations",
                "must be a collection of Orientation values",
                self.allowed_orientations,
            )
        values = tuple(self.allowed_orientations)
        if not values:
            raise DomainValidationError(
                "allowed_orientations",
                "must contain at least one orientation",
                self.allowed_orientations,
            )
        if not all(isinstance(value, Orientation) for value in values):
            raise DomainValidationError(
                "allowed_orientations",
                "must contain only Orientation values",
                self.allowed_orientations,
            )
        object.__setattr__(self, "allowed_orientations", frozenset(values))
        if not isinstance(self.allow_items_above, bool):
            raise DomainValidationError(
                "allow_items_above",
                "must be a boolean",
                self.allow_items_above,
            )
        if not isinstance(self.allow_items_below, bool):
            raise DomainValidationError(
                "allow_items_below",
                "must be a boolean",
                self.allow_items_below,
            )
        if isinstance(self.loading_order, bool) or not isinstance(self.loading_order, int):
            raise DomainValidationError("loading_order", "must be an integer", self.loading_order)
        if self.loading_order < 1:
            raise DomainValidationError(
                "loading_order",
                "must be greater than or equal to one",
                self.loading_order,
            )

    @property
    def unit_volume_mm3(self) -> int:
        """Return the intrinsic volume of one piece."""

        return self.length_mm * self.width_mm * self.height_mm

    @property
    def total_weight_g(self) -> int:
        """Return the total weight of all identical pieces."""

        return self.unit_weight_g * self.quantity

    @property
    def total_volume_mm3(self) -> int:
        """Return the total intrinsic volume of all identical pieces."""

        return self.unit_volume_mm3 * self.quantity
