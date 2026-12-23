"""Bounded XLSX importer for the manual load-plan composition (SPEC 008).

Only the Cargo layout emitted by our exporter is accepted. The reader checks
ZIP metadata before asking openpyxl to parse any member and collects
independent cell errors instead of returning a partial composition.
"""

from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass

from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.utils.cell import coordinate_from_string, column_index_from_string

from .cargo import CargoItem
from .composition import CompositionDraft
from .container import ContainerTemplate
from .errors import DomainValidationError
from .export import CARGO_COLUMNS, CARGO_SHEET_NAME, ORIENTATIONS
from .orientation import Orientation

MAX_UPLOAD_BYTES = 5 * 1024 * 1024
MAX_EXPANDED_BYTES = 50 * 1024 * 1024
MAX_CARGO_ROWS = 1000
_MAX_ZIP_MEMBERS = 2048
_MAX_DIMENSION_MM = 10_000_000
_MAX_WEIGHT_G = 10_000_000_000
_MAX_COUNT = 1_000_000
_EXPECTED_MEMBERS = {
    "docProps/app.xml",
    "docProps/core.xml",
    "xl/theme/theme1.xml",
    "xl/worksheets/sheet1.xml",
    "xl/styles.xml",
    "_rels/.rels",
    "xl/workbook.xml",
    "xl/_rels/workbook.xml.rels",
    "[Content_Types].xml",
}


@dataclass(frozen=True, slots=True)
class ImportIssue:
    sheet: str | None
    cell: str | None
    code: str
    reason: str


class LoadPlanImportError(ValueError):
    """Validation failed; ``issues`` describes every recoverable error."""

    def __init__(self, issues: list[ImportIssue]):
        self.issues = tuple(issues)
        super().__init__("invalid load-plan.xlsx")


def _raise_global(code: str, reason: str) -> None:
    raise LoadPlanImportError([ImportIssue(None, None, code, reason)])


def _check_archive(content: bytes) -> None:
    if not isinstance(content, bytes):
        _raise_global("invalid_workbook", "workbook must be bytes")
    if len(content) > MAX_UPLOAD_BYTES:
        _raise_global("file_too_large", "workbook exceeds 5 MiB")
    try:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            members = archive.infolist()
            if len(members) > _MAX_ZIP_MEMBERS:
                _raise_global("invalid_workbook", "too many archive members")
            total = 0
            seen: set[str] = set()
            for entry in members:
                name = entry.filename
                parts = name.replace("\\", "/").split("/")
                if (
                    not name
                    or name.startswith(("/", "\\"))
                    or ".." in parts
                    or ":" in name
                    or entry.flag_bits & 1
                    or (entry.external_attr >> 16) & 0o170000 == 0o120000
                    or name in seen
                ):
                    _raise_global("invalid_workbook", "unsafe archive member")
                seen.add(name)
                total += entry.file_size
                if total > MAX_EXPANDED_BYTES:
                    _raise_global("zip_too_large", "expanded workbook exceeds 50 MiB")
            if seen != _EXPECTED_MEMBERS:
                _raise_global("invalid_workbook", "unexpected XLSX archive structure")
    except (zipfile.BadZipFile, OSError):
        _raise_global("invalid_workbook", "invalid XLSX archive")


def import_load_plan(content: bytes) -> CompositionDraft:
    """Validate XLSX and return a composition, or report all recoverable issues."""

    _check_archive(content)
    try:
        workbook = load_workbook(
            io.BytesIO(content), read_only=True, data_only=False, keep_links=False
        )
    except Exception:
        _raise_global("invalid_workbook", "invalid XLSX structure")

    try:
        if workbook.sheetnames != [CARGO_SHEET_NAME]:
            _raise_global("invalid_workbook", "expected exactly one Cargo sheet")
        sheet = workbook[CARGO_SHEET_NAME]
        issues: list[ImportIssue] = []

        def issue(cell: str, code: str, reason: str) -> None:
            issues.append(ImportIssue(CARGO_SHEET_NAME, cell, code, reason))

        def text(address: str) -> str | None:
            value = at(address)
            if (
                value.data_type == "f"
                or not isinstance(value.value, str)
                or not value.value.strip()
                or (isinstance(value.value, str) and len(value.value) > 100)
                or (isinstance(value.value, str) and value.value.strip() != value.value)
            ):
                issue(address, "invalid_cell", "expected a non-empty text of at most 100 characters")
                return None
            return value.value

        def number(
            address: str, *, minimum: int = 0, maximum: int | None = None
        ) -> int | None:
            value = at(address)
            raw = value.value
            if (
                value.data_type == "f"
                or isinstance(raw, bool)
                or not isinstance(raw, (int, float))
                or not float(raw).is_integer()
                or raw < minimum
                or (maximum is not None and raw > maximum)
            ):
                issue(address, "invalid_cell", "expected an integer within the permitted range")
                return None
            return int(raw)

        def boolean(address: str) -> bool | None:
            value = at(address)
            if value.data_type == "f" or type(value.value) is not bool:
                issue(address, "invalid_cell", "expected a boolean")
                return None
            return value.value

        if sheet.max_row > MAX_CARGO_ROWS + 2:
            _raise_global("too_many_rows", "workbook exceeds 1,000 cargo rows")
        if sheet.max_row < 2:
            _raise_global("invalid_workbook", "missing Cargo headers")
        if sheet.max_column > 32:
            _raise_global("invalid_workbook", "workbook exceeds permitted column range")
        # Read-only worksheet.cell() reparses XML for every access. Materialize
        # only this bounded rectangle once, then validate its cells in memory.
        rows = list(sheet.iter_rows(
            min_row=1, max_row=sheet.max_row, max_col=max(sheet.max_column, 15)
        ))

        def at(address: str):
            column, row = coordinate_from_string(address)
            return rows[row - 1][column_index_from_string(column) - 1]

        if at("A1").value != "Container":
            issue("A1", "invalid_header", "expected Container")
        identifier = text("B1")
        if at("C1").value != "Max Payload":
            issue("C1", "invalid_header", "expected Max Payload")
        payload = number("D1", maximum=_MAX_WEIGHT_G)
        header_dimensions: tuple[int | None, ...] | None = None
        if any(at(f"{column}1").value is not None for column in "EFGHIJ"):
            header_dimensions = tuple(
                number(f"{value_column}1", minimum=1, maximum=_MAX_DIMENSION_MM)
                for value_column in ("F", "H", "J")
            )
            for label_column, _, expected in (
                ("E", "F", "Container Length"),
                ("G", "H", "Container Width"),
                ("I", "J", "Container Height"),
            ):
                if at(f"{label_column}1").value != expected:
                    issue(f"{label_column}1", "invalid_header", f"expected {expected}")
        for column in range(11, max(sheet.max_column, 15) + 1):
            letter = get_column_letter(column)
            if at(f"{letter}1").value is not None:
                issue(f"{letter}1", "invalid_header", "unexpected container header cell")

        for column, title in enumerate(CARGO_COLUMNS, start=1):
            address = f"{get_column_letter(column)}2"
            value = at(address)
            if value.value != title or value.data_type == "f":
                issue(address, "invalid_header", f"expected {title}")
        for column in range(16, sheet.max_column + 1):
            address = f"{get_column_letter(column)}2"
            if at(address).value is not None:
                issue(address, "invalid_header", "unexpected cargo column")

        values: list[CargoItem] = []
        seen: set[str] = set()
        container_dimensions: tuple[int | None, ...] | None = header_dimensions
        for row_number in range(3, sheet.max_row + 1):
            row = rows[row_number - 1][:15]
            if all(cell.value is None for cell in row):
                issue(f"A{row_number}", "invalid_cell", "empty cargo row")
                continue
            cargo_id = text(f"A{row_number}")
            if row[1].value is not None:
                issue(f"B{row_number}", "invalid_cell", "Description is not part of the composition")
            dimensions = [
                number(f"{column}{row_number}", minimum=1, maximum=_MAX_DIMENSION_MM)
                for column in ("C", "D", "E")
            ]
            weight = number(f"F{row_number}", maximum=_MAX_WEIGHT_G)
            quantity = number(f"G{row_number}", minimum=1, maximum=_MAX_COUNT)
            total_weight = number(f"H{row_number}", maximum=_MAX_WEIGHT_G * _MAX_COUNT)
            loading_order = number(f"I{row_number}", minimum=1, maximum=_MAX_COUNT)
            above = boolean(f"J{row_number}")
            below = boolean(f"K{row_number}")
            orientation_text = row[11].value
            orientations: tuple[Orientation, ...] | None = None
            if row[11].data_type != "f" and isinstance(orientation_text, str):
                tokens = orientation_text.split(",")
                if (
                    tokens
                    and len(tokens) <= len(ORIENTATIONS)
                    and len(tokens) == len(set(tokens))
                    and all(token in Orientation._value2member_map_ for token in tokens)
                ):
                    orientations = tuple(Orientation(token) for token in tokens)
            if orientations is None:
                issue(f"L{row_number}", "invalid_cell", "expected unique known orientations")

            row_dimensions = tuple(
                number(f"{column}{row_number}", minimum=1, maximum=_MAX_DIMENSION_MM)
                for column in ("M", "N", "O")
            )
            if container_dimensions is None:
                container_dimensions = row_dimensions
            elif row_dimensions != container_dimensions:
                for index, column in enumerate(("M", "N", "O")):
                    if row_dimensions[index] != container_dimensions[index]:
                        issue(f"{column}{row_number}", "inconsistent_container", "container dimension differs")
            for column in range(16, sheet.max_column + 1):
                address = f"{get_column_letter(column)}{row_number}"
                if at(address).value is not None:
                    issue(address, "invalid_cell", "unexpected cargo column")

            if weight is not None and quantity is not None and total_weight is not None:
                if total_weight != weight * quantity:
                    issue(f"H{row_number}", "inconsistent_total", "Total Weight differs from Weight * Quantity")
            if cargo_id is not None:
                if cargo_id in seen:
                    issue(f"A{row_number}", "duplicate_item", "cargo identifier must be unique")
                seen.add(cargo_id)
            if (
                cargo_id is not None
                and all(value is not None for value in dimensions)
                and weight is not None
                and quantity is not None
                and loading_order is not None
                and above is not None
                and below is not None
                and orientations is not None
            ):
                try:
                    values.append(CargoItem(
                        cargo_id, *dimensions, weight, quantity,
                        allowed_orientations=orientations,
                        allow_items_above=above,
                        allow_items_below=below,
                        loading_order=loading_order,
                    ))
                except DomainValidationError:
                    issue(f"A{row_number}", "invalid_cell", "invalid cargo item")

        if container_dimensions is None:
            # An old empty workbook did not encode container dimensions.
            issue("M3", "missing_container", "container dimensions not present")
        if issues:
            raise LoadPlanImportError(issues)
        try:
            container = ContainerTemplate(
                identifier, *container_dimensions, payload
            )
            return CompositionDraft(container, tuple(values))
        except DomainValidationError:
            _raise_global("invalid_workbook", "invalid composition")
    except LoadPlanImportError:
        raise
    except Exception:
        _raise_global("invalid_workbook", "invalid XLSX content")
    finally:
        workbook.close()
