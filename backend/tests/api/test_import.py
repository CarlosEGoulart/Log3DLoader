"""RED HTTP contract for the SPEC 008 load-plan preview endpoint.

An import only returns a normalized preview; applying it is a frontend action.
"""

import io
import unittest
import zipfile

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from log3dloader.api.app import create_app

from .test_packing import cargo, composition


ENDPOINT = "/api/v1/compositions/import/preview"
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class ImportApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app())

    def exported(self, payload):
        response = self.client.post("/api/v1/compositions/export", json=payload)
        self.assertEqual(200, response.status_code, response.text)
        return response.content

    def upload(self, content, filename="load-plan.xlsx"):
        return self.client.post(
            ENDPOINT,
            files={"file": (filename, content, XLSX_TYPE)},
        )

    def edited(self, content, change):
        book = load_workbook(io.BytesIO(content))
        change(book.active)
        output = io.BytesIO()
        book.save(output)
        book.close()
        return output.getvalue()

    def test_multipart_preview_normalizes_container_cargo_orientations_and_totals(self):
        payload = composition([
            cargo("A", length_cm=12.5, width_cm=8, height_cm=3,
                  weight_kg=0.25, quantity=3, above=True, below=False,
                  orientations=["turn_side_90", "standard_0"]),
            cargo("B", quantity=1, orientations=["turn_up_0"]),
        ])
        payload["cargo_items"][0]["loading_order"] = 4
        response = self.upload(self.exported(payload))
        self.assertEqual(200, response.status_code, response.text)
        preview = response.json()
        self.assertEqual(payload["container_template"]["id"], preview["container_template"]["id"])
        self.assertEqual("100", preview["container_template"]["length_cm"])
        self.assertEqual("10", preview["container_template"]["max_payload_kg"])
        self.assertEqual(["A", "B"], [item["id"] for item in preview["cargo_items"]])
        self.assertEqual("12.5", preview["cargo_items"][0]["length_cm"])
        self.assertEqual("0.25", preview["cargo_items"][0]["unit_weight_kg"])
        self.assertEqual(3, preview["cargo_items"][0]["quantity"])
        self.assertEqual(4, preview["cargo_items"][0]["loading_order"])
        self.assertTrue(preview["cargo_items"][0]["allow_items_above"])
        self.assertEqual(
            ["standard_0", "turn_side_90"],
            preview["cargo_items"][0]["allowed_orientations"],
        )
        self.assertEqual(2, preview["totals"]["cargo_type_count"])
        self.assertNotIn("content-disposition", response.headers)

    def test_empty_workbook_is_a_valid_preview_with_container(self):
        payload = composition(items=[])
        response = self.upload(self.exported(payload))
        self.assertEqual(200, response.status_code, response.text)
        self.assertEqual("CT-1", response.json()["container_template"]["id"])
        self.assertEqual("100", response.json()["container_template"]["length_cm"])
        self.assertEqual([], response.json()["cargo_items"])
        self.assertEqual(0, response.json()["totals"]["cargo_type_count"])

    def test_original_single_orientation_workbook_still_previews(self):
        payload = composition([cargo("OLD", orientations=["turn_up_0"])])
        content = self.edited(
            self.exported(payload),
            lambda sheet: [setattr(sheet.cell(1, column), "value", None)
                           for column in range(5, 11)],
        )
        response = self.upload(content)
        self.assertEqual(200, response.status_code, response.text)
        self.assertEqual(
            ["turn_up_0"],
            response.json()["cargo_items"][0]["allowed_orientations"],
        )

    def test_independent_cell_errors_have_coordinates_codes_and_no_preview(self):
        content = self.edited(
            self.exported(composition([cargo("A")])),
            lambda sheet: (
                setattr(sheet["C3"], "value", "not a number"),
                setattr(sheet["L3"], "value", "unknown"),
            ),
        )
        response = self.upload(content)
        self.assertEqual(422, response.status_code, response.text)
        body = response.json()
        self.assertEqual("load_plan_import_failed", body["error"])
        self.assertGreaterEqual(len(body["details"]), 2)
        for coordinate in ("C3", "L3"):
            self.assertTrue(any(
                detail["sheet"] == "Cargo"
                and detail["cell"] == coordinate
                and detail["code"]
                and detail["reason"]
                for detail in body["details"]
            ))
        self.assertNotIn("cargo_items", body)
        self.assertNotIn("container_template", body)

    def test_malformed_archive_is_a_global_structured_error(self):
        response = self.upload(b"not an xlsx")
        self.assertEqual(422, response.status_code, response.text)
        self.assertEqual("load_plan_import_failed", response.json()["error"])
        self.assertTrue(any(
            detail["cell"] is None and detail["code"] == "invalid_workbook"
            for detail in response.json()["details"]
        ))

    def test_upload_over_five_mib_has_distinct_size_error(self):
        response = self.upload(b"x" * (5 * 1024 * 1024 + 1))
        self.assertEqual(413, response.status_code, response.text)
        self.assertEqual("load_plan_import_failed", response.json()["error"])
        self.assertEqual("file_too_large", response.json()["details"][0]["code"])
        self.assertIsNone(response.json()["details"][0]["cell"])

    def test_zip_expansion_over_fifty_mib_has_distinct_size_error(self):
        content = self.exported(composition(items=[]))
        output = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(content)) as source:
            with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as target:
                for name in source.namelist():
                    target.writestr(name, source.read(name))
                target.writestr("xl/oversized.bin", b"0" * (50 * 1024 * 1024 + 1))
        self.assertLess(len(output.getvalue()), 5 * 1024 * 1024)
        response = self.upload(output.getvalue())
        self.assertEqual(413, response.status_code, response.text)
        self.assertEqual("zip_too_large", response.json()["details"][0]["code"])

    def test_more_than_one_thousand_cargo_rows_is_rejected(self):
        content = self.exported(composition([cargo("A")]))

        def add_rows(sheet):
            values = [cell.value for cell in sheet[3]]
            for index in range(2, 1002):
                sheet.append([f"ITEM-{index}", *values[1:]])

        response = self.upload(self.edited(content, add_rows))
        self.assertEqual(422, response.status_code, response.text)
        self.assertEqual("too_many_rows", response.json()["details"][0]["code"])
        self.assertNotIn("cargo_items", response.json())

    def test_missing_file_and_wrong_media_type_cannot_produce_preview(self):
        missing = self.client.post(ENDPOINT, data={})
        self.assertEqual(422, missing.status_code, missing.text)
        self.assertNotIn("cargo_items", missing.json())
        wrong = self.client.post(ENDPOINT, json=composition())
        self.assertEqual(422, wrong.status_code, wrong.text)
        self.assertNotIn("cargo_items", wrong.json())

    def test_openapi_describes_multipart_binary_preview_limits_and_errors(self):
        route = self.client.get("/openapi.json").json()["paths"][ENDPOINT]["post"]
        request = route["requestBody"]["content"]["multipart/form-data"]["schema"]
        self.assertTrue(route["requestBody"]["required"])
        # FastAPI may put the binary property in a referenced request-body schema.
        document = self.client.get("/openapi.json").json()
        if "$ref" in request:
            request = document["components"]["schemas"][request["$ref"].split("/")[-1]]
        self.assertEqual("string", request["properties"]["file"]["type"])
        self.assertEqual("binary", request["properties"]["file"]["format"])
        self.assertIn("5 MiB", str(route))
        self.assertIn("50 MiB", str(route))
        self.assertIn("200", route["responses"])
        self.assertIn("413", route["responses"])
        self.assertIn("422", route["responses"])
        self.assertIn("CompositionResponse", str(route["responses"]["200"]))
        self.assertIn("sheet", str(document["components"]["schemas"]))
        self.assertIn("cell", str(document["components"]["schemas"]))

    def test_existing_export_and_validation_routes_remain_available(self):
        payload = composition()
        self.assertEqual(200, self.client.post(
            "/api/v1/compositions/export", json=payload
        ).status_code)
        self.assertEqual(200, self.client.post(
            "/api/v1/compositions/validate", json=payload
        ).status_code)
        self.assertEqual(200, self.upload(self.exported(payload)).status_code)


if __name__ == "__main__":
    unittest.main()
