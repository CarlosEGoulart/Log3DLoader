"""RED HTTP contracts for locally persisted plans (SPEC 009)."""

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from log3dloader.api.app import create_app

ROOT = "/api/v1/plans"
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
            "length_cm": 77.5,
            "width_cm": 80,
            "height_cm": 60,
            "unit_weight_kg": 0.125,
            "quantity": 8,
            "allowed_orientations": ["turn_side_90", "standard_0", "standard_90"],
            "allow_items_above": True,
            "allow_items_below": False,
            "loading_order": 2,
        }
    ],
}


class PlansApiTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "data" / "plans.sqlite3"
        self.client = TestClient(create_app(database_path=self.path))

    def create(self, name="Sample", composition=None):
        return self.client.post(
            ROOT,
            json={"name": name, "composition": composition or VALID_PAYLOAD},
        )

    def test_create_get_list_and_reopen_after_app_restart(self):
        created = self.create()
        self.assertEqual(201, created.status_code)
        plan = created.json()
        self.assertEqual(1, plan["revision"])
        self.assertEqual("Sample", plan["name"])
        self.assertEqual(
            VALID_PAYLOAD["cargo_items"][0]["loading_order"],
            plan["composition"]["cargo_items"][0]["loading_order"],
        )
        self.assertEqual(
            {"standard_0", "standard_90", "turn_side_90"},
            set(plan["composition"]["cargo_items"][0]["allowed_orientations"]),
        )
        self.assertEqual(200, self.client.get(f"{ROOT}/{plan['id']}").status_code)
        self.assertEqual([plan], self.client.get(ROOT).json())
        restarted = TestClient(create_app(database_path=self.path))
        self.assertEqual(plan, restarted.get(f"{ROOT}/{plan['id']}").json())

    def test_create_empty_plan_and_isolate_databases(self):
        empty = {**VALID_PAYLOAD, "cargo_items": []}
        created = self.create("Empty", empty)
        self.assertEqual(201, created.status_code)
        self.assertEqual([], created.json()["composition"]["cargo_items"])
        isolated = TestClient(
            create_app(database_path=Path(self.temp.name) / "separate.sqlite3")
        )
        self.assertEqual([], isolated.get(ROOT).json())

    def test_save_rename_duplicate_delete_with_revision(self):
        original = self.create().json()
        identifier = original["id"]
        updated = self.client.put(
            f"{ROOT}/{identifier}",
            json={
                "composition": {**VALID_PAYLOAD, "cargo_items": []},
                "expected_revision": 1,
            },
        )
        self.assertEqual(200, updated.status_code)
        self.assertEqual(2, updated.json()["revision"])
        renamed = self.client.patch(
            f"{ROOT}/{identifier}/name",
            json={"name": "Renamed", "expected_revision": 2},
        )
        self.assertEqual(200, renamed.status_code)
        self.assertEqual(3, renamed.json()["revision"])
        copy = self.client.post(
            f"{ROOT}/{identifier}/duplicate", json={"name": "Copy"}
        )
        self.assertEqual(201, copy.status_code)
        self.assertNotEqual(identifier, copy.json()["id"])
        self.assertEqual(1, copy.json()["revision"])
        self.assertEqual(
            204,
            self.client.delete(
                f"{ROOT}/{identifier}", params={"expected_revision": 3}
            ).status_code,
        )
        self.assertEqual(404, self.client.get(f"{ROOT}/{identifier}").status_code)
        self.assertEqual(200, self.client.get(f"{ROOT}/{copy.json()['id']}").status_code)

    def test_duplicate_name_or_stale_revision_returns_structured_409(self):
        plan = self.create("Straße").json()
        duplicate = self.create("STRASSE")
        self.assertEqual(409, duplicate.status_code)
        self.assertEqual("plan_conflict", duplicate.json()["error"])
        saved = self.client.put(
            f"{ROOT}/{plan['id']}",
            json={"composition": VALID_PAYLOAD, "expected_revision": 1},
        ).json()
        stale = self.client.put(
            f"{ROOT}/{plan['id']}",
            json={"composition": {**VALID_PAYLOAD, "cargo_items": []},
                  "expected_revision": 1},
        )
        self.assertEqual(409, stale.status_code)
        self.assertEqual(saved, self.client.get(f"{ROOT}/{plan['id']}").json())
        self.assertEqual(
            409,
            self.client.delete(
                f"{ROOT}/{plan['id']}", params={"expected_revision": 1}
            ).status_code,
        )

    def test_invalid_payloads_return_422_and_unknown_ids_404(self):
        for name in ("", " ", "x" * 101):
            with self.subTest(name=name):
                self.assertEqual(422, self.create(name).status_code)
        invalid = self.create("Invalid", {**VALID_PAYLOAD, "cargo_items": [
            {**VALID_PAYLOAD["cargo_items"][0], "quantity": 0}
        ]})
        self.assertEqual(422, invalid.status_code)
        self.assertEqual([], self.client.get(ROOT).json())
        for response in (
            self.client.get(f"{ROOT}/missing"),
            self.client.put(f"{ROOT}/missing", json={
                "composition": VALID_PAYLOAD, "expected_revision": 1
            }),
            self.client.patch(f"{ROOT}/missing/name", json={
                "name": "New", "expected_revision": 1
            }),
            self.client.delete(f"{ROOT}/missing", params={"expected_revision": 1}),
        ):
            self.assertEqual(404, response.status_code)
            self.assertEqual("plan_not_found", response.json()["error"])

    def test_openapi_describes_all_plan_operations_and_error_models(self):
        schema = self.client.get("/openapi.json").json()
        paths = schema["paths"]
        for path, verbs in (
            (ROOT, ("get", "post")),
            (f"{ROOT}/{{plan_id}}", ("get", "put", "delete")),
            (f"{ROOT}/{{plan_id}}/name", ("patch",)),
            (f"{ROOT}/{{plan_id}}/duplicate", ("post",)),
        ):
            for verb in verbs:
                self.assertIn(verb, paths[path])
                self.assertIn("responses", paths[path][verb])
        self.assertIn("409", paths[ROOT]["post"]["responses"])
