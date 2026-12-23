"""Deterministic load-plan workbook export (SPEC 007).

The workbook is generated with ``openpyxl`` using fixed metadata and fixed
ZIP timestamps so the same normalized composition always produces the exact
same bytes. Only the manual composition is exported; solver positions stay
out of scope.
"""

from __future__ import annotations

import io
import re
import zipfile
from dataclasses import dataclass
from datetime import datetime, timezone

from openpyxl import Workbook

from .composition import CompositionDraft
from .errors import DomainValidationError
from .orientation import Orientation

EXPORT_FILENAME = "load-plan.xlsx"
CARGO_SHEET_NAME = "Cargo"
CARGO_COLUMNS = (
    "Item ID",
    "Description",
    "Length",
    "Width",
    "Height",
    "Weight",
    "Quantity",
    "Total Weight",
    "Loading Order",
    "Allow Items Above",
    "Allow Items Below",
    "Orientation",
    "Container Length",
    "Container Width",
    "Container Height",
)
ORIENTATIONS = tuple(Orientation)

_FIXED_TIMESTAMP = datetime(2024, 1, 1, tzinfo=timezone.utc)
_FIXED_TIMESTAMP_TEXT = b"2024-01-01T00:00:00Z"
_ZIP_DATE_TIME = (1980, 1, 1, 0, 0, 0)
_MODIFIED_ELEMENT = re.compile(rb"(<dcterms:modified[^>]*>)[^<]*(</dcterms:modified>)")


@dataclass(frozen=True, slots=True)
class LoadPlanFile:
    """A generated workbook file with its generic download name."""

    filename: str
    content: bytes


def build_load_plan(draft: CompositionDraft) -> LoadPlanFile:
    """Return the deterministic ``load-plan.xlsx`` workbook for a draft."""

    if not isinstance(draft, CompositionDraft):
        raise DomainValidationError("draft", "must be a CompositionDraft", draft)
    container = draft.container_template
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = CARGO_SHEET_NAME
    workbook.properties.creator = "Log3DLoader"
    workbook.properties.lastModifiedBy = "Log3DLoader"
    workbook.properties.created = _FIXED_TIMESTAMP
    workbook.properties.modified = _FIXED_TIMESTAMP
    sheet.append((
        "Container", container.id, "Max Payload", container.max_payload_g,
        "Container Length", container.length_mm,
        "Container Width", container.width_mm,
        "Container Height", container.height_mm,
    ))
    sheet.append(CARGO_COLUMNS)
    for item in draft.cargo_items:
        orientations = ",".join(
            value.value for value in ORIENTATIONS if value in item.allowed_orientations
        )
        sheet.append(
            (
                item.id,
                None,
                item.length_mm,
                item.width_mm,
                item.height_mm,
                item.unit_weight_g,
                item.quantity,
                item.total_weight_g,
                item.loading_order,
                item.allow_items_above,
                item.allow_items_below,
                orientations,
                container.length_mm,
                container.width_mm,
                container.height_mm,
            )
        )
    buffer = io.BytesIO()
    workbook.save(buffer)
    return LoadPlanFile(EXPORT_FILENAME, _stable_zip(buffer.getvalue()))


def _stable_zip(source: bytes) -> bytes:
    """Rewrite the saved workbook with fixed entry order and timestamps."""

    stable = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(source)) as original:
        with zipfile.ZipFile(stable, "w", zipfile.ZIP_DEFLATED) as target:
            for name in original.namelist():
                info = zipfile.ZipInfo(name, date_time=_ZIP_DATE_TIME)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.external_attr = original.getinfo(name).external_attr
                data = original.read(name)
                if name == "docProps/core.xml":
                    # openpyxl stamps ``modified`` at save time; freeze it.
                    data = _MODIFIED_ELEMENT.sub(
                        rb"\g<1>" + _FIXED_TIMESTAMP_TEXT + rb"\g<2>", data
                    )
                target.writestr(info, data)
    return stable.getvalue()
