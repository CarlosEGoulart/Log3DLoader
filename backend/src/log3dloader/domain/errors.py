"""Structured errors raised by the domain model."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DomainValidationError(ValueError):
    """A domain value that cannot represent a valid entity."""

    field: str
    reason: str
    value: object | None = None
    code: str = "invalid_value"

    def __str__(self) -> str:
        return f"{self.field}: {self.reason}"
