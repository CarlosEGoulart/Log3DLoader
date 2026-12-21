"""RED HTTP contract for SPEC 007 workbook export (stage 5)."""

import hashlib
import time
import unittest
from copy import deepcopy
from io import BytesIO

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from log3dloader.api.app import create_app

from .test_packing import cargo, composition


ENDPOINT = "/api/v1/compositions/export"
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
FILENAME = 'attachment; filename="load-plan.xlsx"'
COLUMNS = (
    "Item ID", "Description", "Length", "Width", "Height", "Weight",
    "Quantity", "Total Weight", "Loading Order", "Allow Items Above",
    "Allow Items Below", "Orientation", "Container Length",
    "Container Width", "Container Height",
)


class ExportApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app())

    def post(self, payload):
        return self.client.post(ENDPOINT, json=payload)

    def workbook(self, payload):
        response = self.post(payload)
        self.assertEqual(200, response.status_code, response.text)
        self.assertEqual(XLSX_TYPE, response.headers["content-type"])
        self.assertEqual(FILENAME, response.headers["content-disposition"])
        self.assertEqual(b"PK", response.content[:2])
        book = load_workbook(BytesIO(response.content))
        self.assertEqual(["Cargo"], book.sheetnames)
        return response, list(book.active.values)

    def test_post_returns_real_xlsx_with_generic_download_name_and_content_type(self):
        self.workbook(composition())

    def test_workbook_has_fifteen_english_cargo_columns_and_container_header(self):
        _, rows = self.workbook(composition())
        self.assertEqual(("Container", "CT-1", "Max Payload", 10_000), rows[0][:4])
        self.assertEqual(COLUMNS, rows[1])

    def test_request_uses_existing_composition_contract_and_exports_manual_rows(self):
        item = cargo("A", length_cm=12.5, width_cm=8, height_cm=3,
                     weight_kg=0.25, quantity=3, above=True, below=False,
                     orientations=["standard_90"])
        item["loading_order"] = 4
        _, rows = self.workbook(composition([item]))
        self.assertEqual(3, len(rows))
        self.assertEqual(
            ("A", None, 125, 80, 30, 250, 3, 750, 4, True, False,
             "standard_90", 1000, 800, 600),
            rows[2],
        )

    def test_empty_composition_is_valid_xlsx_with_headers_only(self):
        _, rows = self.workbook(composition(items=[]))
        self.assertEqual(2, len(rows))
        self.assertEqual(COLUMNS, rows[1])

    def test_same_request_yields_identical_file_bytes_across_calls(self):
        payload = composition([cargo("A", quantity=2)])
        first, _ = self.workbook(payload)
        time.sleep(1.05)
        second, _ = self.workbook(deepcopy(payload))
        self.assertEqual(
            hashlib.sha256(first.content).hexdigest(),
            hashlib.sha256(second.content).hexdigest(),
        )

    def test_request_shape_error_is_structured_422_not_a_workbook(self):
        payload = composition()
        payload["cargo_items"][0]["quantity"] = 1.5
        response = self.post(payload)
        self.assertEqual(422, response.status_code)
        self.assertEqual("request_validation_failed", response.json()["error"])
        self.assertTrue(any(
            detail["field"] == "cargo_items.0.quantity"
            for detail in response.json()["details"]
        ))
        self.assertNotIn("content-disposition", response.headers)

    def test_exact_units_domain_error_is_structured_422_not_a_workbook(self):
        payload = composition()
        payload["cargo_items"][0]["length_cm"] = 0.001
        response = self.post(payload)
        self.assertEqual(422, response.status_code)
        self.assertEqual("domain_validation_failed", response.json()["error"])
        self.assertTrue(any(
            detail["field"] == "cargo_items.0.length_cm"
            and detail["code"] == "must_be_whole_unit"
            for detail in response.json()["details"]
        ))
        self.assertNotIn("content-disposition", response.headers)

    def test_openapi_documents_binary_response_422_and_reuses_request_schema(self):
        document = self.client.get("/openapi.json").json()
        route = document["paths"][ENDPOINT]["post"]
        self.assertEqual(
            "#/components/schemas/CompositionRequest",
            route["requestBody"]["content"]["application/json"]["schema"]["$ref"],
        )
        self.assertEqual(
            {"type": "string", "format": "binary"},
            route["responses"]["200"]["content"][XLSX_TYPE]["schema"],
        )
        self.assertEqual(
            "#/components/schemas/ApiErrorResponse",
            route["responses"]["422"]["content"]["application/json"]["schema"]["$ref"],
        )
        for path in (
            "/api/v1/compositions/validate",
            "/api/v1/compositions/validate-placements",
            "/api/v1/compositions/validate-unloading",
            "/api/v1/compositions/pack",
        ):
            self.assertIn("post", document["paths"][path])

    def test_existing_routes_remain_usable_while_export_is_added(self):
        payload = composition()
        self.assertEqual(
            200,
            self.client.post("/api/v1/compositions/validate", json=payload).status_code,
        )
        self.assertEqual(
            200, self.client.post("/api/v1/compositions/pack", json=payload).status_code,
        )


if __name__ == "__main__":
    unittest.main()
