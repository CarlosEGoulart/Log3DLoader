"""Exact conversions between external and internal units."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from .errors import DomainValidationError


def _decimal(value: object, field: str) -> Decimal:
    if isinstance(value, bool) or not isinstance(value, (Decimal, int, float, str)):
        raise DomainValidationError(field, "must be a finite decimal number", value)
    try:
        result = value if isinstance(value, Decimal) else Decimal(str(value))
    except (InvalidOperation, ValueError):
        raise DomainValidationError(field, "must be a finite decimal number", value) from None
    if not result.is_finite():
        raise DomainValidationError(field, "must be a finite decimal number", value)
    if abs(result.adjusted()) > 100:
        raise DomainValidationError(field, "exceeds the supported magnitude", value)
    return result


def centimeters_to_millimeters(value: object, *, field: str = "length_cm") -> int:
    """Convert centimeters to integer millimeters without silent rounding."""

    millimeters = _decimal(value, field) * 10
    if millimeters != millimeters.to_integral_value():
        raise DomainValidationError(
            field, "must represent whole millimeters", value, "must_be_whole_unit"
        )
    return int(millimeters)


def kilograms_to_grams(value: object, *, field: str = "weight_kg") -> int:
    """Convert kilograms to integer grams without silent rounding."""

    grams = _decimal(value, field) * 1000
    if grams != grams.to_integral_value():
        raise DomainValidationError(field, "must represent whole grams", value, "must_be_whole_unit")
    return int(grams)


def millimeters_to_centimeters(value: int) -> Decimal:
    """Convert integer millimeters to exact centimeters."""

    return Decimal(value) / 10


def grams_to_kilograms(value: int) -> Decimal:
    """Convert integer grams to exact kilograms."""

    return Decimal(value) / 1000


def cubic_millimeters_to_cubic_centimeters(value: int) -> Decimal:
    """Convert integer cubic millimeters to exact cubic centimeters."""

    return Decimal(value) / 1000
