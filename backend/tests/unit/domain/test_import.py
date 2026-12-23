"""RED contracts for the load-plan XLSX importer (SPEC 008).

The imported aggregate is the manual composition, not a solver placement.
Every recoverable spreadsheet error carries a sheet, a cell, a code and a
reason; global ZIP/size errors have no meaningful cell.
"""

from __future__ import annotations

import io
import unittest
import warnings
import zipfile
from importlib import import_module

from openpyxl import load_workbook

from log3dloader.domain.cargo import CargoItem
from log3dloader.domain.composition import CompositionDraft
from log3dloader.domain.container import ContainerTemplate
from log3dloader.domain.export import CARGO_COLUMNS, build_load_plan
from log3dloader.domain.orientation import Orientation


def draft(*items: CargoItem) -> CompositionDraft:
    return CompositionDraft(
        ContainerTemplate("BOX-1", 1200, 800, 900, 85_000),
        tuple(items),
    )


def item(identifier: str, *, orientations=None, quantity=2) -> CargoItem:
    return CargoItem(
        identifier, 250, 120, 80, 500, quantity,
        allowed_orientations=orientations or (Orientation.STANDARD_0,),
        allow_items_above=True,
        allow_items_below=False,
        loading_order=3,
    )


def edit_workbook(content: bytes, changes) -> bytes:
    book = load_workbook(io.BytesIO(content))
    changes(book)
    output = io.BytesIO()
    book.save(output)
    return output.getvalue()


class ExportFormatEvolutionTests(unittest.TestCase):
    def test_export_preserves_all_orientations_in_canonical_order(self):
        original = draft(item("A", orientations=(
            Orientation.TURN_SIDE_90,
            Orientation.STANDARD_0,
            Orientation.TURN_UP_0,
        )))
        first = build_load_plan(original).content
        second = build_load_plan(original).content
        book = load_workbook(io.BytesIO(first))
        self.assertEqual(["Cargo"], book.sheetnames)
        self.assertEqual(tuple(CARGO_COLUMNS), tuple(c.value for c in book.active[2]))
        self.assertEqual(
            "standard_0,turn_up_0,turn_side_90",
            book.active["L3"].value,
        )
        self.assertEqual(first, second, "export remains byte-for-byte deterministic")


class ImportDomainTests(unittest.TestCase):
    def setUp(self):
        # Import inside setUp so the RED suite is discoverable before GREEN.
        importer = import_module("log3dloader.domain.importer")
        self.import_load_plan = importer.import_load_plan
        self.ImportError = importer.LoadPlanImportError

    def assert_diagnostics(self, content, *coordinates):
        with self.assertRaises(self.ImportError) as error:
            self.import_load_plan(content)
        issues = error.exception.issues
        self.assertTrue(issues)
        for issue in issues:
            self.assertIsInstance(issue.code, str)
            self.assertTrue(issue.code)
            self.assertIsInstance(issue.reason, str)
            self.assertTrue(issue.reason)
        for coordinate in coordinates:
            self.assertIn(("Cargo", coordinate), {(d.sheet, d.cell) for d in issues})
        return issues

    def test_empty_composition_round_trip(self):
        original = draft()
        actual = self.import_load_plan(build_load_plan(original).content)
        self.assertEqual(original, actual)
        self.assertEqual(0, actual.totals.piece_count)

    def test_single_orientation_legacy_workbook_round_trip(self):
        original = draft(item("A"))
        # The 007 workbook had no dimension block in row 1; cargo rows carry it.
        def old_header(book):
            for column in range(5, 11):
                book.active.cell(1, column).value = None

        content = edit_workbook(build_load_plan(original).content, old_header)
        self.assertEqual("standard_0", load_workbook(io.BytesIO(content)).active["L3"].value)
        self.assertEqual(original, self.import_load_plan(content))

    def test_legacy_empty_workbook_without_dimensions_is_not_silently_guessed(self):
        content = build_load_plan(draft()).content

        def old_header(book):
            for column in range(5, 11):
                book.active.cell(1, column).value = None

        issues = self.assert_diagnostics(edit_workbook(content, old_header))
        self.assertIn("missing_container", {d.code for d in issues})

    def test_multiple_items_preserve_order_units_loading_and_stacking(self):
        first = item("Z", quantity=4)
        second = CargoItem(
            "A", 101, 202, 303, 405, 1,
            allowed_orientations=(Orientation.TURN_UP_90,),
            allow_items_above=False,
            allow_items_below=True,
            loading_order=1,
        )
        original = draft(first, second)
        actual = self.import_load_plan(build_load_plan(original).content)
        self.assertEqual(original, actual)
        self.assertEqual(("Z", "A"), tuple(i.id for i in actual.cargo_items))
        self.assertEqual(2405, actual.totals.total_weight_g)

    def test_multi_orientation_round_trip_uses_same_fifteen_columns(self):
        original = draft(item("A", orientations=(
            Orientation.TURN_SIDE_90,
            Orientation.STANDARD_0,
            Orientation.TURN_UP_0,
        )))
        content = build_load_plan(original).content
        book = load_workbook(io.BytesIO(content))
        self.assertEqual(tuple(CARGO_COLUMNS), tuple(c.value for c in book.active[2]))
        self.assertEqual(["Cargo"], book.sheetnames)
        self.assertEqual(
            "standard_0,turn_up_0,turn_side_90",
            book.active["L3"].value,
        )
        self.assertEqual(original, self.import_load_plan(content))
        self.assertEqual(content, build_load_plan(original).content, "export stays deterministic")

    def test_invalid_headers_and_missing_container_reference_have_coordinates(self):
        content = build_load_plan(draft(item("A"))).content

        def corrupt(book):
            book.active["C2"] = "Wrong Length"
            book.active["B1"] = None

        issues = self.assert_diagnostics(edit_workbook(content, corrupt), "C2", "B1")
        self.assertGreaterEqual(len(issues), 2)

    def test_all_independent_cell_errors_are_reported_together(self):
        content = build_load_plan(draft(item("A"), item("B"))).content

        def corrupt(book):
            sheet = book.active
            sheet["C3"] = "not a length"
            sheet["G3"] = 0
            sheet["J4"] = "yes"
            sheet["L4"] = "unknown_orientation"

        issues = self.assert_diagnostics(
            edit_workbook(content, corrupt), "C3", "G3", "J4", "L4"
        )
        self.assertGreaterEqual(len(issues), 4)

    def test_rejects_total_mismatch_and_container_dimensions_per_row(self):
        content = build_load_plan(draft(item("A"))).content

        def corrupt(book):
            book.active["H3"] = 999
            book.active["M3"] = 1

        self.assert_diagnostics(edit_workbook(content, corrupt), "H3", "M3")

    def test_rejects_duplicate_identifiers_on_second_row(self):
        content = build_load_plan(draft(item("A"), item("B"))).content
        self.assert_diagnostics(
            edit_workbook(content, lambda book: setattr(book.active["A4"], "value", "A")),
            "A4",
        )

    def test_orientation_tokens_must_be_nonempty_known_and_unique(self):
        content = build_load_plan(draft(item("A"))).content
        for value in ("", "standard_0,standard_0", "standard_0,unknown"):
            with self.subTest(value=value):
                self.assert_diagnostics(
                    edit_workbook(
                        content, lambda book: setattr(book.active["L3"], "value", value)
                    ),
                    "L3",
                )

    def test_formula_is_not_evaluated_or_treated_as_a_valid_number(self):
        content = build_load_plan(draft(item("A"))).content
        self.assert_diagnostics(
            edit_workbook(content, lambda book: setattr(book.active["C3"], "value", "=1+1")),
            "C3",
        )

    def test_only_the_cargo_sheet_and_exact_columns_are_accepted(self):
        content = build_load_plan(draft())

        def corrupt(book):
            book.create_sheet("Extra")
            book.active["P2"] = "Unexpected"

        issues = self.assert_diagnostics(edit_workbook(content.content, corrupt))
        self.assertTrue(any(d.code for d in issues))

    def test_rejects_non_zip_and_truncated_xlsx_without_partial_result(self):
        content = build_load_plan(draft(item("A"))).content
        for invalid in (b"not a workbook", content[:50], b""):
            with self.subTest(invalid=invalid[:12]):
                issues = self.assert_diagnostics(invalid)
                self.assertTrue(any(d.cell is None for d in issues))

    def test_rejects_unsafe_and_duplicate_zip_members(self):
        original = build_load_plan(draft()).content
        for member in ("../outside.xml", "C:/outside.xml", "xl/workbook.xml", "xl/externalLinks/externalLink1.xml"):
            with self.subTest(member=member):
                output = io.BytesIO()
                with zipfile.ZipFile(io.BytesIO(original)) as source:
                    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as target:
                        for name in source.namelist():
                            target.writestr(name, source.read(name))
                        with warnings.catch_warnings():
                            warnings.simplefilter("ignore", UserWarning)
                            target.writestr(member, b"untrusted")
                issues = self.assert_diagnostics(output.getvalue())
                self.assertIn("invalid_workbook", {d.code for d in issues})

    def test_upload_limit_is_five_mebibytes(self):
        issues = self.assert_diagnostics(b"x" * (5 * 1024 * 1024 + 1))
        self.assertIn("file_too_large", {d.code for d in issues})

    def test_more_than_one_thousand_cargo_rows_is_rejected(self):
        content = build_load_plan(draft(item("A"))).content

        def corrupt(book):
            row = [book.active.cell(3, column).value for column in range(1, 16)]
            for index in range(4, 1004):
                book.active.append([f"ITEM-{index}", *row[1:]])

        issues = self.assert_diagnostics(edit_workbook(content, corrupt))
        self.assertIn("too_many_rows", {d.code for d in issues})

    def test_expanded_zip_budget_is_fifty_mebibytes(self):
        original = build_load_plan(draft()).content
        output = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(original)) as source:
            with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as target:
                for name in source.namelist():
                    target.writestr(name, source.read(name))
                target.writestr("xl/oversized.bin", b"0" * (50 * 1024 * 1024 + 1))
        self.assertLess(len(output.getvalue()), 5 * 1024 * 1024)
        issues = self.assert_diagnostics(output.getvalue())
        self.assertIn("zip_too_large", {d.code for d in issues})


if __name__ == "__main__":
    unittest.main()
