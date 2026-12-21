"""RED HTTP contract for the exact packing proof (SPEC 006, stage 5)."""

import unittest
from copy import deepcopy

from fastapi.testclient import TestClient

from log3dloader.api.app import create_app
from log3dloader.domain.packing import EXACT_PROOF_BUDGET

from .test_packing import ENDPOINT, cargo, composition


class PackingProofApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_app())

    def post(self, payload):
        response = self.client.post(ENDPOINT, json=payload)
        self.assertEqual(200, response.status_code, response.text)
        return response.json()

    def assert_proof(self, body, *, completed, searched):
        proof = body["proof"]
        self.assertEqual({"budget", "explored", "completed"}, set(proof))
        self.assertEqual(EXACT_PROOF_BUDGET, proof["budget"])
        self.assertIs(type(proof["budget"]), int)
        self.assertIs(type(proof["explored"]), int)
        self.assertIs(type(proof["completed"]), bool)
        self.assertGreaterEqual(proof["explored"], 0)
        self.assertLessEqual(proof["explored"], proof["budget"])
        self.assertEqual(completed, proof["completed"])
        if searched:
            self.assertGreater(proof["explored"], 0)
        else:
            self.assertEqual(0, proof["explored"])

    def test_small_load_returns_proven_minimum_and_technical_proof(self):
        body = self.post(composition([cargo("FULL", length_cm=100, width_cm=80,
                                            height_cm=60, quantity=2)]))
        self.assertEqual("proven", body["optimality"])
        self.assertEqual(2, len(body["containers"]))
        self.assertEqual([], body["outside"])
        self.assert_proof(body, completed=True, searched=True)
        self.assertEqual(2, body["totals"]["piece_count"])
        self.assertEqual("0.25", body["totals"]["total_weight_kg"])

    def test_outside_piece_is_conserved_in_proven_result(self):
        body = self.post(composition([
            cargo("TOOLONG", length_cm=200),
            cargo("SMALL", length_cm=10),
        ]))
        self.assertEqual("proven", body["optimality"])
        self.assert_proof(body, completed=True, searched=True)
        self.assertEqual(
            [{"piece": {"cargo_item_id": "TOOLONG", "piece_index": 1},
              "code": "piece_outside_container"}],
            body["outside"],
        )
        self.assertEqual(1, len(body["containers"][0]["placements"]))
        self.assertEqual(2, body["totals"]["piece_count"])

    def test_outside_benchmark_keeps_first_fit_and_reports_no_search(self):
        body = self.post(composition([cargo("A", quantity=13)]))
        self.assertEqual("not_proven", body["optimality"])
        self.assert_proof(body, completed=False, searched=False)
        self.assertEqual(13, sum(len(c["placements"]) for c in body["containers"]))
        self.assertEqual([], body["outside"])

    def test_empty_composition_has_explicit_incomplete_proof(self):
        body = self.post(composition(items=[]))
        self.assertEqual("not_proven", body["optimality"])
        self.assertEqual([], body["containers"])
        self.assertEqual([], body["outside"])
        self.assert_proof(body, completed=False, searched=False)

    def test_proof_is_reproducible_for_permuted_normalized_input(self):
        payload = composition([
            cargo("B", length_cm=20, quantity=2),
            cargo("A", length_cm=10, quantity=1),
        ])
        first = self.post(payload)
        self.assertEqual(first, self.post(deepcopy(payload)))
        permuted = deepcopy(payload)
        permuted["cargo_items"].reverse()
        other = self.post(permuted)
        for field in ("containers", "outside", "optimality", "proof", "totals"):
            self.assertEqual(first[field], other[field], field)

    def test_openapi_documents_required_proof_fields_and_preserves_request(self):
        document = self.client.get("/openapi.json").json()
        route = document["paths"][ENDPOINT]["post"]
        self.assertEqual(
            "#/components/schemas/PackingCompositionResponse",
            route["responses"]["200"]["content"]["application/json"]["schema"]["$ref"],
        )
        self.assertEqual(
            "#/components/schemas/ApiErrorResponse",
            route["responses"]["422"]["content"]["application/json"]["schema"]["$ref"],
        )
        schemas = document["components"]["schemas"]
        output = schemas["PackingCompositionResponse"]
        self.assertIn("proof", output["properties"])
        self.assertIn("proof", output["required"])
        self.assertEqual(
            {"not_proven", "proven"},
            set(output["properties"]["optimality"]["enum"]),
        )
        proof_schema = schemas["ProofResponse"]
        self.assertEqual(
            {"budget", "explored", "completed"},
            set(proof_schema["properties"]),
        )
        self.assertEqual(
            {"budget", "explored", "completed"}, set(proof_schema["required"])
        )
        self.assertEqual("integer", proof_schema["properties"]["budget"]["type"])
        self.assertEqual("integer", proof_schema["properties"]["explored"]["type"])
        self.assertEqual("boolean", proof_schema["properties"]["completed"]["type"])
        request = schemas["PackingCompositionRequest"]["properties"]
        self.assertNotIn("proof", request)
        self.assertNotIn("proof_budget", request)
        for path in (
            "/api/v1/compositions/validate",
            "/api/v1/compositions/validate-placements",
            "/api/v1/compositions/validate-unloading",
        ):
            self.assertIn("post", document["paths"][path])

    def test_invalid_request_keeps_structured_422_and_other_routes_unchanged(self):
        payload = composition()
        payload["cargo_items"][0]["quantity"] = 1.5
        response = self.client.post(ENDPOINT, json=payload)
        self.assertEqual(422, response.status_code, response.text)
        body = response.json()
        self.assertEqual("request_validation_failed", body["error"])
        self.assertTrue(any(
            detail["field"] == "cargo_items.0.quantity"
            and detail["code"] and detail["reason"] and "value" in detail
            for detail in body["details"]
        ))
        self.assertEqual(
            200,
            self.client.post("/api/v1/compositions/validate", json=composition()).status_code,
        )


if __name__ == "__main__":
    unittest.main()
