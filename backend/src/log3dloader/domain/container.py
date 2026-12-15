"""Container domain entities."""

from __future__ import annotations

from dataclasses import dataclass

from .errors import DomainValidationError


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
class ContainerTemplate:
    """The dimensions and payload capacity shared by container copies."""

    id: str
    length_mm: int
    width_mm: int
    height_mm: int
    max_payload_g: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", _require_text(self.id, "id"))
        object.__setattr__(self, "length_mm", _require_positive_integer(self.length_mm, "length_mm"))
        object.__setattr__(self, "width_mm", _require_positive_integer(self.width_mm, "width_mm"))
        object.__setattr__(self, "height_mm", _require_positive_integer(self.height_mm, "height_mm"))
        if isinstance(self.max_payload_g, bool) or not isinstance(self.max_payload_g, int):
            raise DomainValidationError("max_payload_g", "must be an integer", self.max_payload_g)
        if self.max_payload_g < 0:
            raise DomainValidationError(
                "max_payload_g",
                "must be greater than or equal to zero",
                self.max_payload_g,
            )

    @property
    def volume_mm3(self) -> int:
        """Return the internal volume in cubic millimeters."""

        return self.length_mm * self.width_mm * self.height_mm


@dataclass(frozen=True, slots=True)
class Container:
    """A numbered copy of a container template."""

    index: int
    template: ContainerTemplate

    def __post_init__(self) -> None:
        if isinstance(self.index, bool) or not isinstance(self.index, int):
            raise DomainValidationError("index", "must be an integer", self.index)
        if self.index < 1:
            raise DomainValidationError("index", "must be greater than or equal to one", self.index)
        if not isinstance(self.template, ContainerTemplate):
            raise DomainValidationError(
                "template",
                "must be a ContainerTemplate",
                self.template,
            )
