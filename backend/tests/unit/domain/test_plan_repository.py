"""RED contracts for local, versioned persisted plans (SPEC 009)."""

import tempfile
import unittest
from importlib import import_module
from pathlib import Path

from log3dloader.domain.cargo import CargoItem
from log3dloader.domain.composition import CompositionDraft
from log3dloader.domain.container import ContainerTemplate
from log3dloader.domain.orientation import Orientation


def composition(*, cargo_id="PALLET"):
    return CompositionDraft(
        ContainerTemplate("CT-1", 12000, 2400, 2600, 20000000),
        (
            CargoItem(
                id=cargo_id,
                length_mm=775,
                width_mm=600,
                height_mm=450,
                unit_weight_g=12345,
                quantity=3,
                allowed_orientations=frozenset(
                    (Orientation.STANDARD_0, Orientation.TURN_UP_90)
                ),
                allow_items_above=True,
                allow_items_below=False,
                loading_order=4,
            ),
        ),
    )


class PlanRepositoryTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.db_path = Path(self.temp.name) / "plans.sqlite3"
        # Discover RED tests before the persistence implementation exists.
        module = import_module("log3dloader.storage.plans")
        self.repository = module.PlanRepository(self.db_path)
        self.NotFound = module.PlanNotFound
        self.Conflict = module.PlanConflict

    def test_create_and_reopen_preserves_exact_manual_composition(self):
        original = composition()
        plan = self.repository.create("Loading example", original)
        self.assertTrue(plan.id)
        self.assertEqual(1, plan.revision)
        self.assertEqual("Loading example", plan.name)
        self.assertEqual(original, plan.composition)
        self.assertEqual(plan.created_at, plan.updated_at)
        reopened = type(self.repository)(self.db_path).get(plan.id)
        self.assertEqual(plan, reopened)
        self.assertEqual(3, reopened.composition.cargo_items[0].quantity)
        self.assertEqual(4, reopened.composition.cargo_items[0].loading_order)
        self.assertEqual(
            frozenset((Orientation.STANDARD_0, Orientation.TURN_UP_90)),
            reopened.composition.cargo_items[0].allowed_orientations,
        )

    def test_empty_plan_survives_restart(self):
        empty = CompositionDraft(composition().container_template, ())
        plan = self.repository.create("Empty", empty)
        self.assertEqual(empty, type(self.repository)(self.db_path).get(plan.id).composition)

    def test_names_are_trimmed_and_unique_under_unicode_casefold(self):
        self.repository.create(" Straße ", composition())
        with self.assertRaises(self.Conflict):
            self.repository.create("STRASSE", composition(cargo_id="SECOND"))
        self.assertEqual(["Straße"], [item.name for item in self.repository.list()])

    def test_list_order_is_deterministic_and_excludes_deleted_plans(self):
        second = self.repository.create("Zulu", composition())
        first = self.repository.create("Alpha", composition(cargo_id="ALPHA"))
        self.assertEqual(
            [first.id, second.id],
            [item.id for item in self.repository.list()],
        )
        self.repository.delete(first.id, expected_revision=1)
        self.assertEqual([second.id], [item.id for item in self.repository.list()])

    def test_save_changes_revision_without_losing_identity_or_creation(self):
        original = self.repository.create("First", composition())
        changed = composition(cargo_id="UPDATED")
        saved = self.repository.save(original.id, changed, expected_revision=1)
        self.assertEqual(original.id, saved.id)
        self.assertEqual(original.created_at, saved.created_at)
        self.assertEqual(2, saved.revision)
        self.assertEqual(changed, type(self.repository)(self.db_path).get(original.id).composition)
        with self.assertRaises(self.Conflict):
            type(self.repository)(self.db_path).save(
                original.id, composition(cargo_id="STALE"), expected_revision=1
            )
        self.assertEqual(changed, self.repository.get(original.id).composition)

    def test_rename_uses_expected_revision_and_preserves_composition(self):
        first = self.repository.create("First", composition())
        self.repository.create("Second", composition(cargo_id="SECOND"))
        with self.assertRaises(self.Conflict):
            self.repository.rename(first.id, "second", expected_revision=1)
        with self.assertRaises(self.Conflict):
            self.repository.rename(first.id, "Renamed", expected_revision=0)
        renamed = self.repository.rename(first.id, " Renamed ", expected_revision=1)
        self.assertEqual(("Renamed", 2), (renamed.name, renamed.revision))
        self.assertEqual(first.composition, renamed.composition)

    def test_duplicate_creates_independent_identity_and_revision(self):
        first = self.repository.create("Original", composition())
        duplicate = self.repository.duplicate(first.id, "Copy")
        self.assertNotEqual(first.id, duplicate.id)
        self.assertEqual(first.composition, duplicate.composition)
        self.assertEqual(1, duplicate.revision)
        self.repository.save(duplicate.id, composition(cargo_id="COPY"), expected_revision=1)
        self.assertEqual(first.composition, self.repository.get(first.id).composition)

    def test_delete_checks_revision_and_does_not_remove_on_conflict(self):
        plan = self.repository.create("Original", composition())
        with self.assertRaises(self.Conflict):
            self.repository.delete(plan.id, expected_revision=0)
        self.assertEqual(plan, self.repository.get(plan.id))
        self.repository.delete(plan.id, expected_revision=1)
        with self.assertRaises(self.NotFound):
            self.repository.get(plan.id)

    def test_unknown_ids_and_invalid_names_have_no_side_effects(self):
        with self.assertRaises(self.NotFound):
            self.repository.get("not-found")
        with self.assertRaises(self.NotFound):
            self.repository.delete("not-found", expected_revision=1)
        for name in ("", " ", "x" * 101):
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.repository.create(name, composition())
        self.assertEqual([], self.repository.list())

    def test_two_repository_instances_detect_stale_write(self):
        left = self.repository
        right = type(self.repository)(self.db_path)
        plan = left.create("Concurrent", composition())
        right.save(plan.id, composition(cargo_id="RIGHT"), expected_revision=1)
        with self.assertRaises(self.Conflict):
            left.save(plan.id, composition(cargo_id="LEFT"), expected_revision=1)
        self.assertEqual("RIGHT", left.get(plan.id).composition.cargo_items[0].id)
