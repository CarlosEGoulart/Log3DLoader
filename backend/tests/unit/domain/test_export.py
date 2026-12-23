"""RED contract for the deterministic load-plan export (SPEC 007).

Approved decisions covered here:
- ``openpyxl`` with fixed metadata and deterministic ZIP timestamps;
- byte-for-byte reproducibility for the same normalized composition;
- only the manual composition is exported (solver positions stay out);
- a single ``Cargo`` sheet with the approved fifteen cargo columns in
  English; ``Max Payload`` belongs to the container header block and is not
  a cargo column;
- ``Loading Order`` carries the validated stop-group semantics of SPEC 004;
- the ``Orientation`` column uses the six canonical orientations, retaining
  every allowed one in canonical order (a single value keeps its old encoding);
- an empty composition exports a valid workbook with headers only;
- no operational client data (Millpar, PDA1006, TSW, CEA3022, CDA1022,
  SCRIPTS_P2P) appears in the workbook or the core.
"""

import hashlib
import time
import unittest
import zipfile
from importlib import import_module
from io import BytesIO

from log3dloader.domain.cargo import CargoItem
from log3dloader.domain.composition import CompositionDraft
from log3dloader.domain.container import ContainerTemplate
from log3dloader.domain.errors import DomainValidationError
from log3dloader.domain.orientation import Orientation


FORBIDDEN_OPERATIONAL_TOKENS = (
    "millpar",
    "pda1006",
    "tsw",
    "cea3022",
    "cda1022",
    "scripts_p2p",
)


def cargo(
    identifier,
    *,
    length=100,
    width=100,
    height=100,
    weight=100,
    quantity=1,
    above=False,
    below=False,
    loading_order=1,
    orientations=None,
):
    kwargs = {}
    if orientations is not None:
        kwargs["allowed_orientations"] = orientations
    return CargoItem(
        id=identifier,
        length_mm=length,
        width_mm=width,
        height_mm=height,
        unit_weight_g=weight,
        quantity=quantity,
        allow_items_above=above,
        allow_items_below=below,
        loading_order=loading_order,
        **kwargs,
    )


def template(*, length=1000, width=1000, height=1000, payload=100_000):
    return ContainerTemplate("BOX", length, width, height, payload)


def draft(items=(), *, container=None):
    return CompositionDraft(container or template(), tuple(items))


class ExportDomainTests(unittest.TestCase):
    def setUp(self):
        # RED tests must be discovered even before the export lands in the domain.
        export = import_module("log3dloader.domain.export")
        self.build_load_plan = export.build_load_plan
        self.EXPORT_FILENAME = export.EXPORT_FILENAME
        self.CARGO_SHEET_NAME = export.CARGO_SHEET_NAME
        self.CARGO_COLUMNS = export.CARGO_COLUMNS
        self.ORIENTATIONS = export.ORIENTATIONS

    # --- helpers ---------------------------------------------------------

    def workbook(self, result):
        import openpyxl

        return openpyxl.load_workbook(BytesIO(result.content))

    def sheet_rows(self, result):
        workbook = self.workbook(result)
        sheet = workbook[self.CARGO_SHEET_NAME]
        return [tuple(row) for row in sheet.iter_rows(values_only=True)]

    def header_index(self, rows):
        expected = tuple(self.CARGO_COLUMNS)
        for index, row in enumerate(rows):
            if row[: len(expected)] == expected:
                return index
        self.fail("the Cargo sheet must contain the fifteen approved cargo columns")

    def expected_row(self, item, container):
        orientation = ",".join(
            value.value for value in self.ORIENTATIONS if value in item.allowed_orientations
        )
        return (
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
            orientation,
            container.length_mm,
            container.width_mm,
            container.height_mm,
        )

    # --- filename and container header block -----------------------------

    def test_export_filename_is_the_generic_load_plan_xlsx(self):
        result = self.build_load_plan(draft([cargo("A")]))
        self.assertEqual("load-plan.xlsx", self.EXPORT_FILENAME)
        self.assertEqual("load-plan.xlsx", result.filename)
        self.assertEqual(b"PK", result.content[:2], "the export must be a real XLSX zip")

    def test_workbook_has_a_single_cargo_sheet_with_the_fifteen_columns(self):
        result = self.build_load_plan(draft([cargo("A"), cargo("B")]))
        workbook = self.workbook(result)
        self.assertEqual([self.CARGO_SHEET_NAME], workbook.sheetnames)
        self.assertEqual(
            (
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
            ),
            tuple(self.CARGO_COLUMNS),
        )
        self.assertEqual(15, len(self.CARGO_COLUMNS))

    def test_max_payload_lives_in_the_container_header_block_not_in_cargo_columns(self):
        container = template(payload=123_456)
        result = self.build_load_plan(draft([cargo("A")], container=container))
        rows = self.sheet_rows(result)
        header = self.header_index(rows)
        self.assertNotIn("Max Payload", self.CARGO_COLUMNS)
        block = rows[:header]
        self.assertTrue(
            any("Max Payload" in row and 123_456 in row for row in block),
            f"Max Payload must appear in the container header block: {block}",
        )

    # --- cargo rows -------------------------------------------------------

    def test_item_rows_follow_draft_order_with_quantities_and_totals(self):
        container = template()
        items = (
            cargo("A", weight=250, quantity=3),
            cargo("B", length=120, width=80, height=150, weight=450, quantity=2),
        )
        rows = self.sheet_rows(self.build_load_plan(draft(items, container=container)))
        header = self.header_index(rows)
        data = rows[header + 1 :]
        self.assertEqual(
            [self.expected_row(item, container) for item in items], data
        )

    def test_loading_order_and_stacking_controls_are_exported(self):
        items = (
            cargo("A", above=True, below=False, loading_order=2),
            cargo("B", above=False, below=True, loading_order=1),
        )
        rows = self.sheet_rows(self.build_load_plan(draft(items)))
        header = self.header_index(rows)
        data = rows[header + 1 :]
        self.assertEqual(
            [
                ("A", None, 100, 100, 100, 100, 1, 100, 2, True, False,
                 "standard_0,standard_90,turn_up_0,turn_up_90,turn_side_0,turn_side_90", 1000, 1000, 1000),
                ("B", None, 100, 100, 100, 100, 1, 100, 1, False, True,
                 "standard_0,standard_90,turn_up_0,turn_up_90,turn_side_0,turn_side_90", 1000, 1000, 1000),
            ],
            data,
        )

    def test_orientation_column_uses_all_allowed_values_in_canonical_order(self):
        self.assertEqual(
            list(Orientation), list(self.ORIENTATIONS), "six canonical orientations"
        )
        items = (
            cargo("A"),
            cargo("B", orientations=(Orientation.TURN_SIDE_90, Orientation.STANDARD_0)),
            cargo("C", orientations=(Orientation.TURN_UP_0,)),
        )
        rows = self.sheet_rows(self.build_load_plan(draft(items)))
        header = self.header_index(rows)
        data = rows[header + 1 :]
        self.assertEqual(
            ["standard_0,standard_90,turn_up_0,turn_up_90,turn_side_0,turn_side_90",
             "standard_0,turn_side_90", "turn_up_0"],
            [row[11] for row in data],
        )

    def test_empty_composition_exports_headers_only(self):
        result = self.build_load_plan(draft())
        rows = self.sheet_rows(result)
        header = self.header_index(rows)
        self.assertEqual([], rows[header + 1 :])

    # --- reproducibility and invariance ----------------------------------

    def test_same_composition_produces_identical_bytes_across_calls(self):
        items = (cargo("A", quantity=2), cargo("B", weight=450))
        first = self.build_load_plan(draft(items)).content
        time.sleep(1.05)
        second = self.build_load_plan(draft(items)).content
        self.assertEqual(
            hashlib.sha256(first).hexdigest(),
            hashlib.sha256(second).hexdigest(),
            "the export must be byte-for-byte reproducible",
        )

    def test_row_set_is_preserved_under_input_permutation(self):
        container = template()
        items = (
            cargo("A", quantity=2),
            cargo("B", weight=450),
            cargo("C", loading_order=3),
        )
        ordered = self.sheet_rows(self.build_load_plan(draft(items, container=container)))
        permuted = self.sheet_rows(
            self.build_load_plan(draft(items[::-1], container=container))
        )
        ordered_header = self.header_index(ordered)
        permuted_header = self.header_index(permuted)
        self.assertEqual(
            sorted(ordered[ordered_header + 1 :]),
            sorted(permuted[permuted_header + 1 :]),
        )

    # --- boundaries --------------------------------------------------------

    def test_no_operational_client_data_appears_in_the_workbook(self):
        result = self.build_load_plan(draft([cargo("A", weight=1, quantity=1)]))
        with zipfile.ZipFile(BytesIO(result.content)) as archive:
            payload = b"".join(
                archive.read(name) for name in archive.namelist()
            ).decode("utf-8", errors="ignore").lower()
        for token in FORBIDDEN_OPERATIONAL_TOKENS:
            self.assertNotIn(token, payload, f"operational token leaked: {token}")

    def test_invalid_draft_raises_a_structured_domain_error(self):
        for invalid in (None, {"container": {}}, "load-plan"):
            with self.subTest(invalid=invalid):
                with self.assertRaises(DomainValidationError):
                    self.build_load_plan(invalid)


if __name__ == "__main__":
    unittest.main()
