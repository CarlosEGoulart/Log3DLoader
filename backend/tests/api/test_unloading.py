"""RED HTTP contract for stop-group unloading validation (SPEC 004)."""

import unittest
from copy import deepcopy

from fastapi.testclient import TestClient

from log3dloader.api.app import create_app


ENDPOINT = "/api/v1/compositions/validate-unloading"
PHYSICAL_ENDPOINT = "/api/v1/compositions/validate-placements"


def piece(identifier, index=1):
    return {"cargo_item_id": identifier, "piece_index": index}


def cargo(identifier, group, quantity=1):
    return {
        "id": identifier,
        "length_cm": 20,
        "width_cm": 10,
        "height_cm": 5,
        "unit_weight_kg": 0.125,
        "quantity": quantity,
        "allowed_orientations": ["standard_0"],
        "allow_items_above": True,
        "allow_items_below": True,
        "loading_order": group,
    }


def composition(items=None, placements=None, dependencies=None):
    return {
        "container_template": {
            "id": "CT-1",
            "length_cm": 100,
            "width_cm": 80,
            "height_cm": 60,
            "max_payload_kg": 10,
        },
        "cargo_items": [cargo("A", 2, 2)] if items is None else items,
        "placements": [] if placements is None else placements,
        "dependencies": [] if dependencies is None else dependencies,
    }


def placement(identifier="A", index=1, *, supports=(), x=0):
    return {
        "piece": piece(identifier, index),
        "container_index": 1,
        "orientation": "standard_0",
        "x_mm": x,
        "y_mm": 0,
        "z_mm": 0,
        "supports": list(supports),
    }


def dependency(source, target):
    return {"piece": source, "target": target}


class UnloadingApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app())

    def post(self, payload):
        return self.client.post(ENDPOINT, json=payload)

    def success(self, payload):
        response = self.post(payload)
        self.assertEqual(200, response.status_code, response.text)
        return response.json()

    def violation(self, body, code, field):
        matches = [
            item for item in body["violations"]
            if item["code"] == code and item["field"] == field
        ]
        self.assertEqual(1, len(matches), body["violations"])
        return matches[0]

    def test_empty_composition_returns_complete_empty_order(self):
        body = self.success(composition(items=[]))
        self.assertEqual([], body["unloading_groups"])
        self.assertEqual("complete", body["coverage"])
        self.assertTrue(body["valid"])
        self.assertEqual([], body["violations"])
        self.assertEqual(0, body["totals"]["piece_count"])

    def test_groups_descend_expand_quantities_without_renumbering_or_inferred_precedence(self):
        payload = composition(
            items=[cargo("Z", 3), cargo("B", 9, 2), cargo("A", 9)],
            placements=[
                placement("Z"),
                placement("B", 2, x=400),
                placement("A", x=600),
                placement("B", 1, x=200),
            ],
        )
        body = self.success(payload)
        self.assertEqual("complete", body["coverage"])
        self.assertTrue(body["valid"], body["violations"])
        self.assertEqual(
            [
                {"loading_order": 9, "pieces": [piece("A"), piece("B", 1), piece("B", 2)]},
                {"loading_order": 3, "pieces": [piece("Z")]},
            ],
            body["unloading_groups"],
        )
        self.assertEqual([], body["violations"])
        reordered = deepcopy(payload)
        reordered["cargo_items"].reverse()
        reordered["placements"].reverse()
        self.assertEqual(body["unloading_groups"], self.success(reordered)["unloading_groups"])

    def test_declared_dependency_conflict_returns_200_with_localizable_piece_refs(self):
        payload = composition(
            items=[cargo("A", 1), cargo("B", 5)],
            placements=[placement("A"), placement("B", x=200)],
            dependencies=[dependency(piece("A"), piece("B"))],
        )
        body = self.success(payload)
        self.assertEqual("complete", body["coverage"])
        self.assertFalse(body["valid"])
        conflict = self.violation(body, "group_order_conflict", "dependencies[A:1]")
        self.assertEqual(piece("A"), conflict["piece"])
        self.assertEqual([piece("B")], conflict["related_pieces"])
        self.assertTrue(conflict["reason"].isascii())
        self.assertEqual([5, 1], [group["loading_order"] for group in body["unloading_groups"]])
        payload["cargo_items"][0]["loading_order"] = 5
        fixed = self.success(payload)
        self.assertTrue(fixed["valid"], fixed["violations"])
        self.assertEqual([], fixed["violations"])

    def test_support_edge_and_declared_edge_have_distinct_fields_and_deduplicate(self):
        payload = composition(
            items=[cargo("TOP", 1), cargo("BASE", 5)],
            placements=[placement("TOP", supports=[piece("BASE")]), placement("BASE")],
            dependencies=[
                dependency(piece("TOP"), piece("BASE")),
                dependency(piece("TOP"), piece("BASE")),
            ],
        )
        body = self.success(payload)
        self.violation(body, "group_order_conflict", "placements[TOP:1].supports")
        self.violation(body, "group_order_conflict", "dependencies[TOP:1]")
        self.assertFalse(body["valid"])

    def test_partial_keeps_known_conflicts_and_refs_for_unplaced_pieces(self):
        body = self.success(composition(
            items=[cargo("A", 1, 2), cargo("B", 5)],
            placements=[placement("A")],
            dependencies=[dependency(piece("A", 2), piece("B"))],
        ))
        self.assertEqual("partial", body["coverage"])
        self.assertFalse(body["valid"])
        self.assertEqual(
            [piece("A"), piece("A", 2)],
            body["unloading_groups"][1]["pieces"],
        )
        self.violation(body, "group_order_conflict", "dependencies[A:2]")
        self.assertNotIn("piece_unplaced", {item["code"] for item in body["violations"]})

    def test_unknown_refs_self_dependency_and_cycle_are_recoverable_and_stable(self):
        payload = composition(
            items=[cargo("A", 4), cargo("B", 4)],
            placements=[placement("A"), placement("B", x=200)],
            dependencies=[
                dependency(piece("A"), piece("B")),
                dependency(piece("B"), piece("A")),
                dependency(piece("MISSING"), piece("A")),
                dependency(piece("A"), piece("A", 2)),
                dependency(piece("B"), piece("B")),
            ],
        )
        body = self.success(payload)
        self.assertFalse(body["valid"])
        self.violation(body, "unloading_cycle", "dependencies[A:1]")
        self.violation(body, "self_dependency", "dependencies[B:1]")
        self.violation(body, "unknown_dependency_piece", "dependencies[MISSING:1]")
        self.violation(body, "unknown_dependency_piece", "dependencies[A:1]")
        reordered = deepcopy(payload)
        reordered["dependencies"].reverse()
        reordered["cargo_items"].reverse()
        reordered["placements"].reverse()
        self.assertEqual(body["violations"], self.success(reordered)["violations"])

    def test_request_shape_errors_return_structured_422(self):
        invalid = (
            (lambda p: p.pop("placements"), "placements"),
            (lambda p: p.pop("dependencies"), "dependencies"),
            (lambda p: p["dependencies"].append({"piece": piece("A")}),
             "dependencies.0.target"),
            (lambda p: p["dependencies"].append(
                dependency(piece("A"), {"cargo_item_id": "A", "piece_index": True})
            ), "dependencies.0.target.piece_index"),
            (lambda p: p["dependencies"].append(
                {**dependency(piece("A"), piece("A")), "extra": 1}
            ), "dependencies.0.extra"),
            (lambda p: p["placements"].append(placement(x=1.25)),
             "placements.0.x_mm"),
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

    def test_domain_errors_are_422_but_unknown_refs_remain_200(self):
        payload = composition(dependencies=[dependency(piece("A", 0), piece("NOPE"))])
        self.assertEqual(200, self.post(payload).status_code)
        payload["cargo_items"][0]["length_cm"] = 0.001
        response = self.post(payload)
        self.assertEqual(422, response.status_code, response.text)
        self.assertEqual("domain_validation_failed", response.json()["error"])
        self.assertEqual("cargo_items.0.length_cm", response.json()["details"][0]["field"])

    def test_openapi_documents_new_route_and_preserves_previous_schemas(self):
        document = self.client.get("/openapi.json").json()
        route = document["paths"][ENDPOINT]["post"]
        self.assertEqual(
            "#/components/schemas/UnloadingCompositionRequest",
            route["requestBody"]["content"]["application/json"]["schema"]["$ref"],
        )
        self.assertEqual(
            "#/components/schemas/UnloadingCompositionResponse",
            route["responses"]["200"]["content"]["application/json"]["schema"]["$ref"],
        )
        self.assertEqual(
            "#/components/schemas/ApiErrorResponse",
            route["responses"]["422"]["content"]["application/json"]["schema"]["$ref"],
        )
        schemas = document["components"]["schemas"]
        dependency_properties = schemas["UnloadingDependencyRequest"]["properties"]
        self.assertEqual({"piece", "target"}, set(dependency_properties))
        for name in ("piece", "target"):
            self.assertEqual(
                "#/components/schemas/PieceRefRequest",
                dependency_properties[name]["$ref"],
            )
        self.assertEqual(
            "array",
            schemas["UnloadingCompositionRequest"]["properties"]["dependencies"]["type"],
        )
        self.assertIn("placements", schemas["UnloadingCompositionRequest"]["properties"])
        for name in ("unloading_groups", "coverage", "valid", "violations"):
            self.assertIn(name, schemas["UnloadingCompositionResponse"]["properties"])
        old_route = document["paths"][PHYSICAL_ENDPOINT]["post"]
        self.assertEqual(
            "#/components/schemas/PhysicalCompositionRequest",
            old_route["requestBody"]["content"]["application/json"]["schema"]["$ref"],
        )
        self.assertEqual(
            "#/components/schemas/PhysicalCompositionResponse",
            old_route["responses"]["200"]["content"]["application/json"]["schema"]["$ref"],
        )
        self.assertNotIn(
            "dependencies", schemas["PhysicalCompositionRequest"]["properties"]
        )

    def test_existing_routes_remain_available_and_physically_authoritative(self):
        payload = composition(
            items=[cargo("A", 1), cargo("B", 5)],
            placements=[
                placement("A", supports=[piece("B")]),
                placement("B", x=200),
            ],
        )
        original = {key: value for key, value in payload.items() if key != "dependencies"}
        physical = self.client.post(PHYSICAL_ENDPOINT, json=original)
        self.assertEqual(200, physical.status_code, physical.text)
        self.assertNotIn("coverage", physical.json())
        self.assertNotIn("unloading_groups", physical.json())
        self.assertIn("support_not_in_contact",
                      {item["code"] for item in physical.json()["violations"]})
        self.assertEqual("ok", self.client.get("/api/v1/health").json()["status"])
        basic = self.client.post(
            "/api/v1/compositions/validate",
            json={key: value for key, value in original.items() if key != "placements"},
        )
        self.assertEqual(200, basic.status_code, basic.text)
        self.assertEqual(
            basic.json()["totals"],
            self.success(payload)["totals"],
        )
        self.assertEqual(
            physical.json(),
            self.client.post(PHYSICAL_ENDPOINT, json=original).json(),
        )


if __name__ == "__main__":
    unittest.main()
