"""RED HTTP contract for the deterministic packing solver (SPEC 005)."""

import unittest
from copy import deepcopy

from fastapi.testclient import TestClient

from log3dloader.api.app import create_app


ENDPOINT = "/api/v1/compositions/pack"


def cargo(identifier, length_cm=20, width_cm=10, height_cm=5, weight_kg=0.125,
          quantity=1, above=False, below=False, orientations=None):
    return {
        "id": identifier,
        "length_cm": length_cm,
        "width_cm": width_cm,
        "height_cm": height_cm,
        "unit_weight_kg": weight_kg,
        "quantity": quantity,
        "allowed_orientations": orientations or ["standard_0"],
        "allow_items_above": above,
        "allow_items_below": below,
        "loading_order": 1,
    }


def composition(items=None, *, length_cm=100, width_cm=80, height_cm=60,
                payload_kg=10):
    return {
        "container_template": {
            "id": "CT-1",
            "length_cm": length_cm,
            "width_cm": width_cm,
            "height_cm": height_cm,
            "max_payload_kg": payload_kg,
        },
        "cargo_items": [cargo("A")] if items is None else items,
    }


class PackingApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app())

    def post(self, payload):
        return self.client.post(ENDPOINT, json=payload)

    def success(self, payload):
        response = self.post(payload)
        self.assertEqual(200, response.status_code, response.text)
        return response.json()

    def placed_pieces(self, body):
        return [
            placement["piece"]
            for container in body["containers"]
            for placement in container["placements"]
        ]

    def test_empty_composition_returns_no_containers_and_no_placements(self):
        body = self.success(composition(items=[]))
        self.assertEqual([], body["containers"])
        self.assertEqual([], body["outside"])
        self.assertEqual("not_proven", body["optimality"])
        self.assertEqual(0, body["totals"]["piece_count"])

    def test_single_piece_is_packed_with_exact_units_and_orientation_dimensions(self):
        body = self.success(composition([cargo("A", length_cm=20, width_cm=10,
                                               height_cm=5, weight_kg=0.125)]))
        self.assertEqual(1, len(body["containers"]))
        container = body["containers"][0]
        self.assertEqual(1, container["index"])
        self.assertEqual("0.125", container["total_weight_kg"])
        (placement,) = container["placements"]
        self.assertEqual({"cargo_item_id": "A", "piece_index": 1}, placement["piece"])
        self.assertEqual(1, placement["container_index"])
        self.assertEqual("standard_0", placement["orientation"])
        self.assertEqual({"x_mm": 200, "y_mm": 100, "z_mm": 50}, placement["dimensions"])
        self.assertEqual(0, placement["x_mm"])
        self.assertEqual(0, placement["y_mm"])
        self.assertEqual(0, placement["z_mm"])

    def test_quantities_expand_and_largest_pieces_are_placed_before_smaller(self):
        body = self.success(composition([
            cargo("SMALL", length_cm=5, width_cm=5, height_cm=5, quantity=4),
            cargo("BIG", length_cm=90, width_cm=70, height_cm=50, quantity=1,
                  above=True, below=False),
        ]))
        pieces = self.placed_pieces(body)
        self.assertEqual(5, len(pieces))
        self.assertIn({"cargo_item_id": "BIG", "piece_index": 1}, pieces)
        self.assertEqual(4, sum(1 for piece in pieces
                                if piece["cargo_item_id"] == "SMALL"))
        self.assertEqual([], body["outside"])

    def test_multiple_containers_open_when_the_first_is_full(self):
        body = self.success(composition(
            [cargo("FULL", length_cm=100, width_cm=80, height_cm=60, quantity=3)],
        ))
        self.assertEqual(3, len(body["containers"]))
        self.assertEqual([1, 2, 3], [container["index"] for container in body["containers"]])
        self.assertEqual([], body["outside"])

    def test_piece_larger_than_container_is_reported_outside_with_stable_code(self):
        body = self.success(composition([
            cargo("TOOLONG", length_cm=200, width_cm=10, height_cm=5),
            cargo("SMALL", length_cm=10, width_cm=10, height_cm=5),
        ]))
        self.assertEqual(
            [{"piece": {"cargo_item_id": "TOOLONG", "piece_index": 1},
              "code": "piece_outside_container"}],
            body["outside"],
        )
        self.assertEqual({"cargo_item_id": "SMALL", "piece_index": 1},
                         self.placed_pieces(body)[0])

    def test_piece_over_payload_is_reported_outside_without_rejecting_the_rest(self):
        body = self.success(composition(
            [cargo("HEAVY", weight_kg=15), cargo("LIGHT", weight_kg=1)],
            payload_kg=10,
        ))
        self.assertEqual(
            [{"piece": {"cargo_item_id": "HEAVY", "piece_index": 1},
              "code": "piece_outside_container"}],
            body["outside"],
        )
        self.assertEqual({"cargo_item_id": "LIGHT", "piece_index": 1},
                         self.placed_pieces(body)[0])

    def test_stacking_respects_flags_and_uses_declared_orientation_dimensions(self):
        body = self.success(composition([
            cargo("BASE", length_cm=90, width_cm=70, height_cm=10,
                  above=True, below=False),
            cargo("TOP", length_cm=90, width_cm=70, height_cm=10,
                  above=False, below=True),
        ], height_cm=60))
        placements = [
            placement
            for container in body["containers"]
            for placement in container["placements"]
        ]
        by_id = {placement["piece"]["cargo_item_id"]: placement for placement in placements}
        self.assertEqual({"BASE", "TOP"}, set(by_id))
        self.assertEqual(0, by_id["BASE"]["z_mm"])
        self.assertEqual(100, by_id["TOP"]["z_mm"])
        self.assertEqual([{"cargo_item_id": "BASE", "piece_index": 1}],
                         by_id["TOP"]["supports"])
        self.assertEqual([], body["outside"])

    def test_result_is_reproducible_and_invariant_under_item_permutation(self):
        payload = composition([
            cargo("A", length_cm=30, width_cm=20, height_cm=10, quantity=2,
                  above=True, below=True),
            cargo("B", length_cm=10, width_cm=10, height_cm=10, quantity=3),
        ])
        first = self.success(payload)
        self.assertEqual(first, self.success(deepcopy(payload)))
        reordered = deepcopy(payload)
        reordered["cargo_items"].reverse()
        second = self.success(reordered)
        for field in ("containers", "outside", "optimality", "totals"):
            self.assertEqual(first[field], second[field], field)

    def test_request_shape_errors_return_structured_422(self):
        invalid = (
            (lambda p: p.pop("cargo_items"), "cargo_items"),
            (lambda p: p["cargo_items"].append({"id": "X", "length_cm": 1}),
             "cargo_items.1.width_cm"),
            (lambda p: p["cargo_items"].append(cargo("A")), "cargo_items"),
            (lambda p: p["cargo_items"][0].update(quantity=1.5), "cargo_items.0.quantity"),
        )
        for change, field in invalid:
            with self.subTest(field=field):
                payload = composition()
                change(payload)
                response = self.post(payload)
                self.assertEqual(422, response.status_code, response.text)
                body = response.json()
                self.assertEqual("request_validation_failed", body["error"])
                detail = next(item for item in body["details"] if item["field"] == field)
                self.assertTrue(detail["code"])
                self.assertTrue(detail["reason"].isascii())
                self.assertIn("value", detail)

    def test_domain_errors_are_422_with_prefixed_field_paths(self):
        payload = composition()
        payload["cargo_items"][0]["length_cm"] = 0.001
        response = self.post(payload)
        self.assertEqual(422, response.status_code, response.text)
        body = response.json()
        self.assertEqual("domain_validation_failed", body["error"])
        self.assertEqual("cargo_items.0.length_cm", body["details"][0]["field"])

    def test_openapi_documents_new_route_and_preserves_previous_schemas(self):
        document = self.client.get("/openapi.json").json()
        route = document["paths"][ENDPOINT]["post"]
        self.assertEqual(
            "#/components/schemas/PackingCompositionRequest",
            route["requestBody"]["content"]["application/json"]["schema"]["$ref"],
        )
        self.assertEqual(
            "#/components/schemas/PackingCompositionResponse",
            route["responses"]["200"]["content"]["application/json"]["schema"]["$ref"],
        )
        self.assertEqual(
            "#/components/schemas/ApiErrorResponse",
            route["responses"]["422"]["content"]["application/json"]["schema"]["$ref"],
        )
        schemas = document["components"]["schemas"]
        response_properties = schemas["PackingCompositionResponse"]["properties"]
        for name in ("containers", "outside", "optimality", "totals"):
            self.assertIn(name, response_properties)
        self.assertNotIn("optimality", schemas["PackingCompositionRequest"]["properties"])
        for endpoint, schema in (
            ("/api/v1/compositions/validate-placements", "PhysicalCompositionRequest"),
            ("/api/v1/compositions/validate-unloading", "UnloadingCompositionRequest"),
            ("/api/v1/compositions/validate", "CompositionRequest"),
        ):
            old = document["paths"][endpoint]["post"]
            self.assertIn(schema, old["requestBody"]["content"]["application/json"]["schema"]["$ref"])

    def test_existing_routes_remain_available_after_adding_the_solver(self):
        self.assertEqual("ok", self.client.get("/api/v1/health").json()["status"])
        basic = self.client.post(
            "/api/v1/compositions/validate",
            json=composition(),
        )
        self.assertEqual(200, basic.status_code, basic.text)
        physical = self.client.post(
            "/api/v1/compositions/validate-placements",
            json={**composition(), "placements": []},
        )
        self.assertEqual(200, physical.status_code, physical.text)
        self.assertIn("piece_unplaced",
                      {item["code"] for item in physical.json()["violations"]})


if __name__ == "__main__":
    unittest.main()
