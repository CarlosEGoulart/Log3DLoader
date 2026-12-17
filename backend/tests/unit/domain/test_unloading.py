"""RED contract for deterministic unloading semantics (SPEC 004)."""

import unittest
from dataclasses import FrozenInstanceError
from importlib import import_module
from unittest.mock import patch

from log3dloader import domain
from log3dloader.domain.cargo import CargoItem
from log3dloader.domain.composition import CompositionDraft
from log3dloader.domain.container import ContainerTemplate
from log3dloader.domain.errors import DomainValidationError
from log3dloader.domain.orientation import Orientation
from log3dloader.domain.physical import PieceRef, Placement


def cargo(identifier, group=1, quantity=1):
    return CargoItem(
        id=identifier,
        length_mm=100,
        width_mm=100,
        height_mm=100,
        unit_weight_g=100,
        quantity=quantity,
        loading_order=group,
        allow_items_above=True,
        allow_items_below=True,
    )


def draft(*items):
    return CompositionDraft(
        ContainerTemplate("BOX", 1000, 1000, 1000, 10_000), tuple(items)
    )


def ref(identifier, index=1):
    return PieceRef(identifier, index)


def place(identifier, index=1, *, supports=()):
    return Placement(
        piece=ref(identifier, index),
        container_index=1,
        orientation=Orientation.STANDARD_0,
        x_mm=0,
        y_mm=0,
        z_mm=0,
        supports=tuple(ref(*support) for support in supports),
    )


class UnloadingTests(unittest.TestCase):
    def setUp(self):
        # RED tests must be discovered even before the new domain module exists.
        unloading = import_module("log3dloader.domain.unloading")
        self.Dependency = unloading.UnloadingDependency
        self.validate = unloading.validate_unloading

    def edge(self, source, target):
        return self.Dependency(ref(*source), ref(*target))

    def report(self, items=(), placements=(), dependencies=()):
        return self.validate(draft(*items), tuple(placements), tuple(dependencies))

    def find(self, result, code, field=None):
        matches = [
            v for v in result.violations
            if v.code == code and (field is None or v.field == field)
        ]
        self.assertTrue(matches, (code, field, result.violations))
        return matches[0]

    def test_empty_composition_is_complete_valid_and_has_no_groups(self):
        result = self.report()
        self.assertEqual((), result.unloading_groups)
        self.assertEqual("complete", result.coverage)
        self.assertTrue(result.valid)
        self.assertEqual((), result.violations)

    def test_groups_descend_without_renumbering_and_expand_quantity(self):
        result = self.report(
            (cargo("Z", 3), cargo("B", 9, 2), cargo("A", 9)),
            (place("Z"), place("B", 1), place("B", 2), place("A")),
        )
        self.assertEqual("complete", result.coverage)
        self.assertTrue(result.valid, result.violations)
        self.assertEqual([9, 3], [g.loading_order for g in result.unloading_groups])
        self.assertEqual(
            (ref("A"), ref("B", 1), ref("B", 2)),
            result.unloading_groups[0].pieces,
        )
        self.assertEqual((ref("Z"),), result.unloading_groups[1].pieces)
        self.assertEqual((), result.violations)

    def test_same_group_has_no_implicit_precedence_but_explicit_edge_is_allowed(self):
        items = (cargo("A", 4), cargo("B", 4))
        placements = (place("A"), place("B"))
        without_edge = self.report(items, placements)
        with_edge = self.report(items, placements, (self.edge(("B", 1), ("A", 1)),))
        self.assertTrue(without_edge.valid)
        self.assertTrue(with_edge.valid)
        self.assertEqual((), with_edge.violations)
        self.assertEqual(without_edge.unloading_groups, with_edge.unloading_groups)

    def test_declared_edge_from_lower_to_higher_group_is_localizable_conflict(self):
        result = self.report(
            (cargo("A", 2), cargo("B", 7)),
            (place("A"), place("B")),
            (self.edge(("A", 1), ("B", 1)),),
        )
        conflict = self.find(result, "group_order_conflict", "dependencies")
        self.assertEqual(ref("A"), conflict.piece)
        self.assertEqual((ref("B"),), conflict.related_pieces)
        self.assertFalse(result.valid)
        self.assertEqual("complete", result.coverage)

    def test_support_edge_has_its_own_origin_and_follows_same_group_rule(self):
        items = (cargo("TOP", 1), cargo("BASE", 5))
        result = self.report(
            items,
            (place("TOP", supports=(("BASE", 1),)), place("BASE")),
        )
        conflict = self.find(result, "group_order_conflict", "supports")
        self.assertEqual(ref("TOP"), conflict.piece)
        self.assertEqual((ref("BASE"),), conflict.related_pieces)
        self.assertFalse(result.valid)
        allowed = self.report(
            (cargo("TOP", 5), cargo("BASE", 1)),
            (place("TOP", supports=(("BASE", 1),)), place("BASE")),
        )
        self.assertTrue(allowed.valid, allowed.violations)

    def test_same_edge_from_support_and_declaration_preserves_origin_without_duplicates(self):
        items = (cargo("TOP", 1), cargo("BASE", 5))
        result = self.report(
            items,
            (place("TOP", supports=(("BASE", 1),)), place("BASE")),
            (
                self.edge(("TOP", 1), ("BASE", 1)),
                self.edge(("TOP", 1), ("BASE", 1)),
            ),
        )
        self.assertEqual(
            ["dependencies", "supports"],
            sorted(v.field for v in result.violations if v.code == "group_order_conflict"),
        )

    def test_cycle_within_same_group_is_diagnosed_despite_no_group_precedence(self):
        result = self.report(
            (cargo("B", 3), cargo("A", 3)),
            (place("B"), place("A")),
            (self.edge(("B", 1), ("A", 1)), self.edge(("A", 1), ("B", 1))),
        )
        cycle = self.find(result, "unloading_cycle")
        self.assertEqual(
            (ref("A"), ref("B")),
            (cycle.piece, *cycle.related_pieces),
        )
        self.assertFalse(result.valid)

    def test_cycle_across_groups_including_support_is_diagnosed(self):
        result = self.report(
            (cargo("A", 8), cargo("B", 3)),
            (place("A", supports=(("B", 1),)), place("B")),
            (self.edge(("B", 1), ("A", 1)),),
        )
        self.find(result, "unloading_cycle")
        self.find(result, "group_order_conflict", "dependencies")

    def test_unknown_out_of_range_and_self_edges_are_diagnostics_not_crashes(self):
        result = self.report(
            (cargo("A", 1),),
            (place("A"),),
            (
                self.edge(("UNKNOWN", 1), ("A", 1)),
                self.edge(("A", 1), ("A", 2)),
                self.edge(("A", 1), ("A", 1)),
            ),
        )
        self.find(result, "unknown_dependency_piece", "dependencies")
        self.find(result, "self_dependency", "dependencies")
        self.assertFalse(result.valid)

    def test_invalid_support_refs_and_self_support_are_separate_from_declared_edges(self):
        result = self.report(
            (cargo("A"),),
            (place("A", supports=(("MISSING", 1), ("A", 1))),),
        )
        self.find(result, "unknown_support", "supports")
        self.find(result, "self_support", "supports")
        self.assertFalse(result.valid)

    def test_unplaced_pieces_remain_in_groups_and_known_conflicts_survive_partial(self):
        result = self.report(
            (cargo("A", 1, 2), cargo("B", 5)),
            (place("A", 1),),
            (self.edge(("A", 2), ("B", 1)),),
        )
        self.assertEqual("partial", result.coverage)
        self.assertFalse(result.valid)
        self.assertEqual((ref("B"),), result.unloading_groups[0].pieces)
        self.assertEqual((ref("A", 1), ref("A", 2)), result.unloading_groups[1].pieces)
        self.find(result, "group_order_conflict", "dependencies")

    def test_complete_and_partial_do_not_infer_accessibility_from_coordinates(self):
        items = (cargo("A"),)
        pending = self.report(items)
        self.assertEqual("partial", pending.coverage)
        self.assertFalse(pending.valid)
        complete = self.report(items, (place("A"),))
        self.assertEqual("complete", complete.coverage)
        self.assertTrue(complete.valid)

    def test_malformed_dependency_and_non_tuple_inputs_are_domain_errors(self):
        with self.assertRaises(DomainValidationError):
            self.Dependency(ref("A"), "B")
        with self.assertRaises(DomainValidationError):
            self.validate(draft(cargo("A")), [], ())
        with self.assertRaises(DomainValidationError):
            self.validate(draft(cargo("A")), (), [self.edge(("A", 1), ("A", 1))])

    def test_permutations_produce_identical_groups_and_violations(self):
        items = (cargo("B", 7), cargo("A", 2), cargo("C", 7))
        placements = (place("B"), place("C"), place("A"))
        edges = (
            self.edge(("A", 1), ("B", 1)),
            self.edge(("C", 1), ("A", 1)),
        )
        first = self.report(items, placements, edges)
        second = self.report(items[::-1], placements[::-1], edges[::-1])
        self.assertEqual(first, second)

    def test_inputs_and_public_models_are_immutable_and_domain_only(self):
        unloading = import_module("log3dloader.domain.unloading")
        dependency = self.edge(("A", 1), ("B", 1))
        items = (cargo("A"), cargo("B"))
        placements = (place("A"), place("B"))
        dependencies = (dependency,)
        composition = draft(*items)
        before = (composition.cargo_items, placements, dependencies)
        result = self.validate(composition, placements, dependencies)
        with self.assertRaises((FrozenInstanceError, AttributeError, TypeError)):
            dependency.target = ref("A")
        with self.assertRaises((FrozenInstanceError, AttributeError, TypeError)):
            result.unloading_groups = ()
        self.assertEqual((ref("A"), ref("B")), (dependency.piece, dependency.target))
        self.assertEqual(before, (composition.cargo_items, placements, dependencies))
        for name in ("UnloadingDependency", "UnloadingGroup", "UnloadingViolation",
                     "UnloadingValidationResult", "validate_unloading"):
            with self.subTest(name=name):
                self.assertIs(getattr(unloading, name), getattr(domain, name))
        with patch("log3dloader.domain.physical.validate_placements",
                   side_effect=AssertionError("physical validator called")):
            self.report(items, placements)


if __name__ == "__main__":
    unittest.main()
