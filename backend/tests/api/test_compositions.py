import unittest

from fastapi.testclient import TestClient

from log3dloader.api.app import create_app


VALID_PAYLOAD = {
    "container_template": {
        "id": "CT-1",
        "length_cm": 1200,
        "width_cm": 240,
        "height_cm": 260,
        "max_payload_kg": 20000,
    },
    "cargo_items": [
        {
            "id": "ITEM-1",
            "length_cm": 100,
            "width_cm": 80,
            "height_cm": 60,
            "unit_weight_kg": 12,
            "quantity": 8,
            "allowed_orientations": [
                "turn_side_90",
                "standard_0",
                "standard_90",
            ],
            "allow_items_above": True,
            "allow_items_below": False,
            "loading_order": 2,
        }
    ],
}


class CompositionApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app())

    def test_health_returns_ok(self):
        response = self.client.get("/api/v1/health")
        self.assertEqual(200, response.status_code)
        self.assertEqual("ok", response.json()["status"])

    def test_validates_and_canonicalizes_container(self):
        response = self.client.post(
            "/api/v1/container-templates/validate",
            json=VALID_PAYLOAD["container_template"],
        )
        self.assertEqual(200, response.status_code)
        self.assertEqual(
            {
                "id": "CT-1",
                "length_cm": "1200",
                "width_cm": "240",
                "height_cm": "260",
                "max_payload_kg": "20000",
            },
            response.json(),
        )

    def test_container_accepts_representable_decimals_exactly(self):
        response = self.client.post(
            "/api/v1/container-templates/validate",
            json={**VALID_PAYLOAD["container_template"], "length_cm": 77.5, "max_payload_kg": 0.125},
        )
        self.assertEqual(200, response.status_code)
        self.assertEqual("77.5", response.json()["length_cm"])
        self.assertEqual("0.125", response.json()["max_payload_kg"])

    def test_container_error_is_structured(self):
        response = self.client.post(
            "/api/v1/container-templates/validate",
            json={**VALID_PAYLOAD["container_template"], "width_cm": 0.001},
        )
        self.assertEqual(422, response.status_code)
        data = response.json()
        self.assertEqual("domain_validation_failed", data["error"])
        self.assertEqual("width_cm", data["details"][0]["field"])
        self.assertEqual("must_be_whole_unit", data["details"][0]["code"])
        self.assertEqual("0.001", data["details"][0]["value"])
        self.assertIn("whole millimeters", data["details"][0]["reason"])

    def test_validates_and_canonicalizes_composition(self):
        response = self.client.post("/api/v1/compositions/validate", json=VALID_PAYLOAD)
        self.assertEqual(200, response.status_code)
        data = response.json()
        self.assertEqual(
            ["standard_0", "standard_90", "turn_side_90"],
            data["cargo_items"][0]["allowed_orientations"],
        )
        self.assertEqual(
            {
                "cargo_type_count": 1,
                "piece_count": 8,
                "total_weight_kg": "96",
                "total_volume_cm3": "3840000",
            },
            data["totals"],
        )
        dimensions = {
            item["orientation"]: (item["x_mm"], item["y_mm"], item["z_mm"])
            for item in data["cargo_items"][0]["orientation_dimensions"]
        }
        self.assertEqual((1000, 800, 600), dimensions["standard_0"])
        self.assertEqual((800, 1000, 600), dimensions["standard_90"])
        self.assertEqual((600, 800, 1000), dimensions["turn_side_90"])

    def test_composition_accepts_representable_decimals_exactly(self):
        payload = {
            **VALID_PAYLOAD,
            "cargo_items": [
                {**VALID_PAYLOAD["cargo_items"][0], "length_cm": 77.5, "unit_weight_kg": 0.125}
            ],
        }
        response = self.client.post("/api/v1/compositions/validate", json=payload)
        self.assertEqual(200, response.status_code)
        data = response.json()
        self.assertEqual("77.5", data["cargo_items"][0]["length_cm"])
        self.assertEqual("0.125", data["cargo_items"][0]["unit_weight_kg"])
        self.assertEqual("1", data["totals"]["total_weight_kg"])

    def test_all_six_orientation_dimensions_are_returned(self):
        payload = {
            **VALID_PAYLOAD,
            "cargo_items": [
                {
                    **VALID_PAYLOAD["cargo_items"][0],
                    "allowed_orientations": [
                        "turn_side_90", "turn_side_0", "turn_up_90",
                        "turn_up_0", "standard_90", "standard_0",
                    ],
                }
            ],
        }
        response = self.client.post("/api/v1/compositions/validate", json=payload)
        self.assertEqual(200, response.status_code)
        self.assertEqual(
            {
                "standard_0": (1000, 800, 600),
                "standard_90": (800, 1000, 600),
                "turn_up_0": (1000, 600, 800),
                "turn_up_90": (600, 1000, 800),
                "turn_side_0": (800, 600, 1000),
                "turn_side_90": (600, 800, 1000),
            },
            {
                dimension["orientation"]: (
                    dimension["x_mm"], dimension["y_mm"], dimension["z_mm"]
                )
                for dimension in response.json()["cargo_items"][0]["orientation_dimensions"]
            },
        )

    def test_invalid_domain_value_returns_structured_error(self):
        payload = {
            **VALID_PAYLOAD,
            "cargo_items": [{**VALID_PAYLOAD["cargo_items"][0], "quantity": 0}],
        }
        response = self.client.post("/api/v1/compositions/validate", json=payload)
        self.assertEqual(422, response.status_code)
        data = response.json()
        self.assertEqual("request_validation_failed", data["error"])
        detail = data["details"][0]
        self.assertEqual("cargo_items.0.quantity", detail["field"])
        self.assertIn("code", detail)
        self.assertIn("value", detail)
        self.assertIn("greater than or equal to 1", detail["reason"])

    def test_fractional_millimeter_returns_structured_error(self):
        payload = {
            **VALID_PAYLOAD,
            "cargo_items": [{**VALID_PAYLOAD["cargo_items"][0], "length_cm": 0.001}],
        }
        response = self.client.post("/api/v1/compositions/validate", json=payload)
        self.assertEqual(422, response.status_code)
        data = response.json()
        self.assertEqual("domain_validation_failed", data["error"])
        detail = data["details"][0]
        self.assertEqual("cargo_items.0.length_cm", detail["field"])
        self.assertEqual("must_be_whole_unit", detail["code"])
        self.assertEqual("0.001", detail["value"])
        self.assertIn("whole millimeters", detail["reason"])

    def test_nested_container_domain_error_has_unambiguous_path(self):
        payload = {
            **VALID_PAYLOAD,
            "container_template": {
                **VALID_PAYLOAD["container_template"],
                "length_cm": 0.001,
            },
        }
        response = self.client.post("/api/v1/compositions/validate", json=payload)
        self.assertEqual(422, response.status_code)
        self.assertEqual(
            "container_template.length_cm",
            response.json()["details"][0]["field"],
        )

    def test_nested_cargo_domain_error_has_unambiguous_path(self):
        item = {**VALID_PAYLOAD["cargo_items"][0], "length_cm": 0.001}
        response = self.client.post(
            "/api/v1/compositions/validate",
            json={**VALID_PAYLOAD, "cargo_items": [item]},
        )
        self.assertEqual(422, response.status_code)
        self.assertEqual("cargo_items.0.length_cm", response.json()["details"][0]["field"])
        self.assertEqual("must_be_whole_unit", response.json()["details"][0]["code"])

    def test_duplicate_identifiers_return_structured_error(self):
        payload = {
            **VALID_PAYLOAD,
            "cargo_items": [
                VALID_PAYLOAD["cargo_items"][0],
                VALID_PAYLOAD["cargo_items"][0],
            ],
        }
        response = self.client.post("/api/v1/compositions/validate", json=payload)
        self.assertEqual(422, response.status_code)
        data = response.json()
        self.assertEqual("request_validation_failed", data["error"])
        self.assertEqual("cargo_items", data["details"][0]["field"])

    def test_openapi_exposes_versioned_routes_and_error_contract(self):
        document = self.client.get("/openapi.json").json()
        self.assertEqual("Log3DLoader API", document["info"]["title"])
        self.assertEqual("0.1.0", document["info"]["version"])
        self.assertIn("cargo", document["info"]["description"].lower())
        self.assertIn("/api/v1/health", document["paths"])
        self.assertIn("/api/v1/container-templates/validate", document["paths"])
        self.assertIn("/api/v1/compositions/validate", document["paths"])
        container = document["paths"]["/api/v1/container-templates/validate"]["post"]
        composition = document["paths"]["/api/v1/compositions/validate"]["post"]
        self.assertEqual(
            "#/components/schemas/ContainerTemplateRequest",
            container["requestBody"]["content"]["application/json"]["schema"]["$ref"],
        )
        self.assertEqual(
            "#/components/schemas/CompositionRequest",
            composition["requestBody"]["content"]["application/json"]["schema"]["$ref"],
        )
        schemas = document["components"]["schemas"]
        for field in ("length_cm", "width_cm", "height_cm", "max_payload_kg"):
            self.assertEqual("string", schemas["ContainerTemplateResponse"]["properties"][field]["type"])
        for field in ("total_weight_kg", "total_volume_cm3"):
            self.assertEqual("string", schemas["CompositionTotalsResponse"]["properties"][field]["type"])
        for field in ("length_cm", "width_cm", "height_cm", "max_payload_kg"):
            self.assertIn(
                {"type": "number"},
                [
                    {"type": variant["type"]}
                    for variant in schemas["ContainerTemplateRequest"]["properties"][field]["anyOf"]
                ],
            )
        response_model = document["paths"]["/api/v1/compositions/validate"]["post"][
            "responses"
        ]["422"]["content"]["application/json"]["schema"]
        self.assertEqual("#/components/schemas/ApiErrorResponse", response_model["$ref"])
        self.assertEqual(
            "#/components/schemas/ApiErrorResponse",
            container["responses"]["422"]["content"]["application/json"]["schema"]["$ref"],
        )


if __name__ == "__main__":
    unittest.main()
