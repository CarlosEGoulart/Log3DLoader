"""Shared validation primitives for immutable domain entities."""

from __future__ import annotations

from .errors import DomainValidationError


def require_text(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise DomainValidationError(field, "must be a non-empty string", value)
    return value.strip()


def require_integer(
    value: object, field: str, *, minimum: int = 0, reason: str | None = None
) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise DomainValidationError(field, "must be an integer", value)
    if value < minimum:
        code = "must_be_at_least_one" if minimum == 1 and reason is None else (
            "must_be_positive" if minimum == 1 else "invalid_value"
        )
        raise DomainValidationError(
            field,
            reason or (
                "must be greater than or equal to one"
                if minimum == 1
                else "must be greater than or equal to zero"
            ),
            value,
            code,
        )
    return value
