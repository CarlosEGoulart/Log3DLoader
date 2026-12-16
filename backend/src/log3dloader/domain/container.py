"""Container domain entities."""

from __future__ import annotations

from dataclasses import dataclass

from .errors import DomainValidationError
from .validation import require_integer, require_text


@dataclass(frozen=True, slots=True)
class ContainerTemplate:
    """The dimensions and payload capacity shared by container copies."""

    id: str
    length_mm: int
    width_mm: int
    height_mm: int
    max_payload_g: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "id", require_text(self.id, "id"))
        for field in ("length_mm", "width_mm", "height_mm"):
            object.__setattr__(
                self, field, require_integer(
                    getattr(self, field), field, minimum=1, reason="must be greater than zero"
                )
            )
        require_integer(self.max_payload_g, "max_payload_g")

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
        require_integer(self.index, "index", minimum=1)
        if not isinstance(self.template, ContainerTemplate):
            raise DomainValidationError(
                "template",
                "must be a ContainerTemplate",
                self.template,
            )
