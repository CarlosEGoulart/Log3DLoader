"""Translation between domain errors and structured HTTP errors."""

from __future__ import annotations

import math
from decimal import Decimal

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from log3dloader.domain.errors import DomainValidationError
from log3dloader.domain.importer import LoadPlanImportError


def _json_safe(value: object | None) -> object | None:
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, Decimal):
        return format(value, "f")
    if isinstance(value, float):
        return value if math.isfinite(value) else str(value)
    if isinstance(value, (list, tuple)):
        return [_json_safe(item) for item in value]
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    return str(value)


def _error(
    field: str,
    code: str,
    reason: str,
    value: object | None = None,
) -> dict[str, object]:
    return {
        "field": field,
        "code": code,
        "reason": reason,
        "value": _json_safe(value),
    }


def domain_error_response(error: DomainValidationError) -> JSONResponse:
    """Return a stable structured response for a domain validation error."""

    return JSONResponse(
        status_code=422,
        content={
            "error": "domain_validation_failed",
            "details": [
                _error(
                    error.field,
                    error.code,
                    error.reason,
                    error.value,
                )
            ],
        },
    )


def import_error_response(error: LoadPlanImportError) -> JSONResponse:
    """Translate workbook diagnostics without returning any partial preview."""

    return JSONResponse(
        status_code=413 if any(
            issue.code in {"file_too_large", "zip_too_large"} for issue in error.issues
        ) else 422,
        content={
            "error": "load_plan_import_failed",
            "details": [
                {
                    "sheet": issue.sheet,
                    "cell": issue.cell,
                    "code": issue.code,
                    "reason": issue.reason,
                }
                for issue in error.issues
            ],
        },
    )


def request_error_response(error: RequestValidationError) -> JSONResponse:
    """Return a stable structured response for request schema validation."""

    details = []
    for item in error.errors():
        location = ".".join(str(part) for part in item.get("loc", ()) if part != "body")
        details.append(
            _error(
                location or "body",
                str(item.get("type", "request_validation_failed")),
                item.get("msg", "invalid value"),
                item.get("input"),
            )
        )
    return JSONResponse(
        status_code=422,
        content={"error": "request_validation_failed", "details": details},
    )
