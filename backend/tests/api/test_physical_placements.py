"""RED HTTP contract for piece-level physical validation (SPEC 003)."""

import unittest
from copy import deepcopy

from fastapi.testclient import TestClient

from log3dloader.api.app import create_app


ENDPOINT = "/api/v1/compositions/validate-placements"


def composition():
    return {
        "container_template": {
            "id": "CT-1",
            "length_cm": 100,
            "width_cm": 80,
            "height_cm": 60,
            "max_payload_kg": 10,
        },
        "cargo_items": [
            {
                "id": "A",
                "length_cm": 20,
                "width_cm": 10,
                "height_cm": 5,
                "unit_weight_kg": 0.125,
                "quantity": 2,
                "allowed_orientations": ["standard_0", "standard_90"],
                "allow_items_above": True,
                "allow_items_below": True,
                "loading_order": 2,
            }
        ],
    }


def placement(identifier="A", index=1, **changes):
    return {
        "piece": {"cargo_item_id": identifier, "piece_index": index},
        "container_index": 1,
        "orientation": "standard_0",
        "x_mm": 0,
        "y_mm": 0,
        "z_mm": 0,
        "supports": [],
        **changes,
    }


class PhysicalPlacementsApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app())

    def post(self, payload):
        return self.client.post(ENDPOINT, json=payload)

    def test_openapi_documents_request_response_and_structured_422(self):
        document = self.client.get("/openapi.json").json()
        route = document["paths"][ENDPOINT]["post"]
        self.assertEqual(
            "#/components/schemas/PhysicalCompositionRequest",
            route["requestBody"]["content"]["application/json"]["schema"]["$ref"],
        )
        self.assertEqual(
            "#/components/schemas/PhysicalCompositionResponse",
            route["responses"]["200"]["content"]["application/json"]["schema"]["$ref"],
        )
        self.assertEqual(
            "#/components/schemas/ApiErrorResponse",
            route["responses"]["422"]["content"]["application/json"]["schema"]["$ref"],
        )
        schemas = document["components"]["schemas"]
        properties = schemas["PlacementRequest"]["properties"]
        for name in ("piece", "container_index", "orientation", "x_mm", "y_mm", "z_mm", "supports"):
            self.assertIn(name, properties)
        for name in ("x_mm", "y_mm", "z_mm"):
            self.assertEqual("integer", properties[name]["type"])
        self.assertEqual("array", properties["supports"]["type"])
        self.assertIn("/api/v1/compositions/validate", document["paths"])

    def test_valid_placements_return_canonical_totals_and_oriented_dimensions(self):
        payload = composition()
        payload["placements"] = [placement(index=2, x_mm=200, orientation="standard_90"), placement()]
        response = self.post(payload)
        self.assertEqual(200, response.status_code, response.text)
        body = response.json()
        self.assertTrue(body["valid"])
        self.assertEqual([], body["violations"])
        self.assertEqual(
            {
                "cargo_type_count": 1,
                "piece_count": 2,
                "total_weight_kg": "0.25",
                "total_volume_cm3": "2000",
            },
            body["totals"],
        )
        self.assertEqual(
            ["A", "A"],
            [p["piece"]["cargo_item_id"] for p in body["placements"]],
        )
        self.assertEqual([1, 2], [p["piece"]["piece_index"] for p in body["placements"]])
        self.assertEqual(
            {"x_mm": 100, "y_mm": 200, "z_mm": 50},
            body["placements"][1]["dimensions"],
        )
        self.assertEqual(200, body["placements"][1]["x_mm"])
        self.assertEqual("2", str(body["cargo_items"][0]["loading_order"]))
        self.assertEqual("100", body["container_template"]["length_cm"])

    def test_fractional_cm_and_kg_are_exact_and_positions_remain_integer(self):
        payload = composition()
        payload["container_template"]["length_cm"] = 77.5
        payload["cargo_items"][0]["length_cm"] = 20.5
        payload["cargo_items"][0]["quantity"] = 1
        payload["placements"] = [placement()]
        response = self.post(payload)
        self.assertEqual(200, response.status_code, response.text)
        body = response.json()
        self.assertTrue(body["valid"])
        self.assertEqual("77.5", body["container_template"]["length_cm"])
        self.assertEqual("20.5", body["cargo_items"][0]["length_cm"])
        self.assertEqual("0.125", body["totals"]["total_weight_kg"])
        self.assertEqual(205, body["placements"][0]["dimensions"]["x_mm"])
        self.assertIsInstance(body["placements"][0]["x_mm"], int)

    def test_missing_piece_is_a_200_violation_and_does_not_lose_total_weight(self):
        payload = composition()
        payload["placements"] = [placement()]
        response = self.post(payload)
        self.assertEqual(200, response.status_code, response.text)
        body = response.json()
        self.assertFalse(body["valid"])
        self.assertEqual("0.25", body["totals"]["total_weight_kg"])
        self.assertEqual(1, len(body["placements"]))
        self.assertEqual(
            {
                "code": "piece_unplaced",
                "reason": "Piece has no placement.",
                "field": "placements[A:2]",
                "piece": {"cargo_item_id": "A", "piece_index": 2},
                "related_pieces": [],
            },
            body["violations"][0],
        )

    def test_physical_conflicts_are_200_with_stable_piece_fields_and_references(self):
        payload = composition()
        payload["placements"] = [placement(index=2, x_mm=10), placement()]
        response = self.post(payload)
        self.assertEqual(200, response.status_code, response.text)
        body = response.json()
        self.assertFalse(body["valid"])
        collision = next(v for v in body["violations"] if v["code"] == "collision")
        self.assertEqual("placements[A:1]", collision["field"])
        self.assertEqual({"cargo_item_id": "A", "piece_index": 1}, collision["piece"])
        self.assertEqual(
            [{"cargo_item_id": "A", "piece_index": 2}],
            collision["related_pieces"],
        )
        self.assertEqual(body, self.post({**payload, "placements": payload["placements"][::-1]}).json())

    def test_bounds_orientation_and_container_conflicts_are_200_not_schema_errors(self):
        payload = composition()
        payload["cargo_items"][0]["quantity"] = 1
        payload["placements"] = [placement(x_mm=-1, orientation="standard_90", container_index=2)]
        response = self.post(payload)
        self.assertEqual(200, response.status_code, response.text)
        data = response.json()
        self.assertFalse(data["valid"])
        self.assertEqual(
            {"out_of_bounds", "unknown_container"},
            {v["code"] for v in data["violations"]},
        )
        self.assertIn("placements[A:1].x_mm", {v["field"] for v in data["violations"]})
        self.assertIn("placements[A:1].container_index", {v["field"] for v in data["violations"]})

    def test_disallowed_orientation_and_unknown_piece_are_physical_violations(self):
        payload = composition()
        payload["cargo_items"][0]["quantity"] = 1
        payload["placements"] = [
            placement(orientation="turn_up_0"),
            placement("UNKNOWN"),
        ]
        response = self.post(payload)
        self.assertEqual(200, response.status_code, response.text)
        data = response.json()
        self.assertFalse(data["valid"])
        self.assertIn("orientation_not_allowed", {v["code"] for v in data["violations"]})
        self.assertIn("unknown_piece", {v["code"] for v in data["violations"]})
        self.assertEqual("placements[A:1].orientation", next(
            v["field"] for v in data["violations"] if v["code"] == "orientation_not_allowed"
        ))
        self.assertEqual([1], [p["piece"]["piece_index"] for p in data["placements"]])

    def test_empty_composition_is_valid_with_zero_totals(self):
        payload = composition()
        payload["cargo_items"] = []
        payload["placements"] = []
        response = self.post(payload)
        self.assertEqual(200, response.status_code, response.text)
        data = response.json()
        self.assertTrue(data["valid"])
        self.assertEqual([], data["violations"])
        self.assertEqual([], data["placements"])
        self.assertEqual(0, data["totals"]["piece_count"])
        self.assertEqual("0", data["totals"]["total_weight_kg"])

    def test_payload_counts_all_declared_pieces_even_when_one_is_unplaced(self):
        payload = composition()
        payload["container_template"]["max_payload_kg"] = 0.1
        payload["placements"] = [placement()]
        response = self.post(payload)
        self.assertEqual(200, response.status_code, response.text)
        data = response.json()
        self.assertEqual(
            {"piece_unplaced", "piece_over_payload", "total_over_payload"},
            {v["code"] for v in data["violations"]},
        )
        self.assertEqual(
            "totals.total_weight_kg",
            next(v["field"] for v in data["violations"] if v["code"] == "total_over_payload"),
        )
        self.assertEqual(
            "cargo_items[A].unit_weight_kg",
            next(
                v["field"] for v in data["violations"]
                if v["code"] == "piece_over_payload" and v["piece"]["piece_index"] == 1
            ),
        )
        self.assertEqual("0.25", data["totals"]["total_weight_kg"])

    def test_support_violation_paths_identify_piece_and_related_support(self):
        payload = composition()
        payload["placements"] = [
            placement(index=1),
            placement(index=2, z_mm=50, supports=[{"cargo_item_id": "MISSING", "piece_index": 1}]),
        ]
        response = self.post(payload)
        self.assertEqual(200, response.status_code, response.text)
        body = response.json()
        self.assertFalse(body["valid"])
        missing = next(v for v in body["violations"] if v["code"] == "unknown_support")
        self.assertEqual("placements[A:2].supports", missing["field"])
        self.assertEqual({"cargo_item_id": "A", "piece_index": 2}, missing["piece"])
        self.assertEqual(
            [{"cargo_item_id": "MISSING", "piece_index": 1}],
            missing["related_pieces"],
        )
        self.assertIn("insufficient_support", {v["code"] for v in body["violations"]})

    def test_support_order_does_not_change_canonical_response(self):
        payload = composition()
        upper = deepcopy(payload["cargo_items"][0])
        upper.update({"id": "B", "length_cm": 40, "quantity": 1})
        payload["cargo_items"].append(upper)
        first = {"cargo_item_id": "A", "piece_index": 1}
        second = {"cargo_item_id": "A", "piece_index": 2}
        payload["placements"] = [
            placement(index=1),
            placement(index=2, x_mm=200),
            placement("B", z_mm=50, supports=[second, first]),
        ]
        response = self.post(payload)
        self.assertEqual(200, response.status_code, response.text)
        self.assertTrue(response.json()["valid"], response.text)
        reversed_supports = deepcopy(payload)
        reversed_supports["placements"][2]["supports"] = [first, second]
        self.assertEqual(response.json(), self.post(reversed_supports).json())
        self.assertEqual(
            [first, second], response.json()["placements"][2]["supports"]
        )

    def test_request_schema_errors_include_nested_field_paths_and_values(self):
        invalid = (
            (lambda p: p["placements"][0].__setitem__("x_mm", 1.25), "placements.0.x_mm"),
            (lambda p: p["placements"][0].__setitem__("y_mm", True), "placements.0.y_mm"),
            (lambda p: p["placements"][0]["piece"].__setitem__("piece_index", "wrong"), "placements.0.piece.piece_index"),
            (lambda p: p["placements"][0]["supports"].append({"cargo_item_id": "A"}), "placements.0.supports.0.piece_index"),
            (lambda p: p["placements"][0].__setitem__("orientation", "invalid"), "placements.0.orientation"),
            (lambda p: p["placements"][0].__setitem__("container_index", "invalid"), "placements.0.container_index"),
            (lambda p: p["placements"][0].__setitem__("extra", 4), "placements.0.extra"),
        )
        for change, field in invalid:
            with self.subTest(field=field):
                payload = {**composition(), "placements": [placement()]}
                change(payload)
                response = self.post(payload)
                self.assertEqual(422, response.status_code, response.text)
                data = response.json()
                self.assertEqual("request_validation_failed", data["error"])
                detail = next(item for item in data["details"] if item["field"] == field)
                self.assertTrue(detail["code"])
                self.assertTrue(detail["reason"].isascii())
                self.assertIn("value", detail)

    def test_placements_field_is_required_even_when_cargo_is_empty(self):
        payload = composition()
        payload["cargo_items"] = []
        response = self.post(payload)
        self.assertEqual(422, response.status_code, response.text)
        self.assertEqual("request_validation_failed", response.json()["error"])
        self.assertEqual("placements", response.json()["details"][0]["field"])

    def test_composition_domain_errors_remain_422_with_existing_field_paths(self):
        payload = composition()
        payload["placements"] = [placement()]
        payload["cargo_items"][0]["length_cm"] = 0.001
        response = self.post(payload)
        self.assertEqual(422, response.status_code, response.text)
        self.assertEqual("domain_validation_failed", response.json()["error"])
        self.assertEqual("cargo_items.0.length_cm", response.json()["details"][0]["field"])
        self.assertEqual("must_be_whole_unit", response.json()["details"][0]["code"])

        duplicate = composition()
        duplicate["cargo_items"].append(deepcopy(duplicate["cargo_items"][0]))
        duplicate["placements"] = []
        response = self.post(duplicate)
        self.assertEqual(422, response.status_code, response.text)
        self.assertEqual("request_validation_failed", response.json()["error"])
        self.assertEqual("cargo_items", response.json()["details"][0]["field"])

    def test_previous_health_template_and_composition_routes_are_unchanged(self):
        self.assertEqual("ok", self.client.get("/api/v1/health").json()["status"])
        payload = composition()
        before = self.client.post("/api/v1/compositions/validate", json=payload)
        self.assertEqual(200, before.status_code)
        self.assertEqual(
            "100",
            self.client.post(
                "/api/v1/container-templates/validate",
                json=payload["container_template"],
            ).json()["length_cm"],
        )
        payload["placements"] = []
        self.assertEqual(200, self.post(payload).status_code)
        self.assertEqual(
            before.json()["totals"],
            self.client.post("/api/v1/compositions/validate", json=composition()).json()["totals"],
        )


if __name__ == "__main__":
    unittest.main()
