"""Piece-level physical validation contract (SPEC 003)."""

import unittest
from dataclasses import FrozenInstanceError
from importlib import import_module
from unittest.mock import patch

from log3dloader import domain
from log3dloader.domain.cargo import CargoItem
from log3dloader.domain.composition import CompositionDraft
from log3dloader.domain.container import ContainerTemplate
from log3dloader.domain.orientation import Orientation


def cargo(
    identifier="A",
    *,
    size=(100, 100, 100),
    weight=100,
    quantity=1,
    above=True,
    below=True,
    allowed=None,
):
    return CargoItem(
        id=identifier,
        length_mm=size[0],
        width_mm=size[1],
        height_mm=size[2],
        unit_weight_g=weight,
        quantity=quantity,
        allowed_orientations=frozenset(Orientation) if allowed is None else frozenset(allowed),
        allow_items_above=above,
        allow_items_below=below,
    )


def draft(*items, size=(500, 500, 500), payload=5_000):
    return CompositionDraft(
        container_template=ContainerTemplate(
            id="BOX",
            length_mm=size[0],
            width_mm=size[1],
            height_mm=size[2],
            max_payload_g=payload,
        ),
        cargo_items=tuple(items),
    )


class PhysicalValidationTests(unittest.TestCase):
    def setUp(self):
        # Import at execution time so the RED commit discovered each scenario.
        physical = import_module("log3dloader.domain.physical")
        self.PieceRef = physical.PieceRef
        self.Placement = physical.Placement
        self.validate = physical.validate_placements

    def ref(self, identifier="A", index=1):
        return self.PieceRef(cargo_item_id=identifier, piece_index=index)

    def place(
        self,
        identifier="A",
        index=1,
        *,
        x=0,
        y=0,
        z=0,
        orientation=Orientation.STANDARD_0,
        supports=(),
        container_index=1,
    ):
        return self.Placement(
            piece=self.ref(identifier, index),
            container_index=container_index,
            orientation=orientation,
            x_mm=x,
            y_mm=y,
            z_mm=z,
            supports=tuple(self.ref(*support) for support in supports),
        )

    def codes(self, result):
        return [violation.code for violation in result.violations]

    def assert_has(self, result, code, piece=None, field=None):
        matches = [
            violation
            for violation in result.violations
            if violation.code == code
            and (piece is None or violation.piece == self.ref(*piece))
            and (field is None or violation.field == field)
        ]
        self.assertTrue(matches, (code, piece, field, result.violations))
        return matches[0]

    def test_empty_draft_is_valid_with_zero_totals(self):
        composition = draft()
        result = self.validate(composition, ())
        self.assertTrue(result.valid)
        self.assertEqual((), result.placements)
        self.assertEqual((), result.violations)
        self.assertEqual(composition.totals, result.totals)

    def test_quantity_expands_to_individual_refs_without_mutation(self):
        composition = draft(cargo(quantity=3))
        before = composition.cargo_items
        result = self.validate(composition, (self.place(index=2),))
        self.assertFalse(result.valid)
        self.assertEqual(3, result.totals.piece_count)
        self.assertEqual(
            [self.ref("A", 1), self.ref("A", 3)],
            [v.piece for v in result.violations if v.code == "piece_unplaced"],
        )
        self.assertEqual(before, composition.cargo_items)
        self.assertEqual(1, len(result.placements))

    def test_duplicate_unknown_and_out_of_range_placements_are_diagnostic(self):
        result = self.validate(
            draft(cargo()),
            (
                self.place(),
                self.place(x=100),
                self.place("UNKNOWN"),
                self.place(index=2),
            ),
        )
        self.assert_has(result, "duplicate_placement", ("A", 1))
        self.assert_has(result, "unknown_piece", ("UNKNOWN", 1))
        self.assert_has(result, "unknown_piece", ("A", 2))
        self.assertFalse(result.valid)
        self.assertEqual((self.ref("A", 1),), tuple(p.piece for p in result.placements))

    def test_other_container_index_is_a_violation_not_an_implicit_container(self):
        result = self.validate(draft(cargo()), (self.place(container_index=2),))
        self.assert_has(result, "unknown_container", ("A", 1), "container_index")
        self.assertFalse(result.valid)

    def test_piece_refs_and_placements_are_immutable_and_supports_cannot_mutate(self):
        placement = self.place(supports=(("B", 1),))
        with self.assertRaises((FrozenInstanceError, AttributeError, TypeError)):
            placement.x_mm = 7
        with self.assertRaises((FrozenInstanceError, AttributeError, TypeError)):
            placement.piece.piece_index = 2
        with self.assertRaises((AttributeError, TypeError)):
            placement.supports.append(self.ref("C"))
        self.assertEqual((self.ref("B", 1),), placement.supports)

    def test_physical_models_are_public_from_the_domain_package(self):
        physical = import_module("log3dloader.domain.physical")
        for name in (
            "PieceRef",
            "Placement",
            "PhysicalViolation",
            "PhysicalValidationResult",
            "validate_placements",
        ):
            with self.subTest(name=name):
                self.assertIs(getattr(physical, name), getattr(domain, name))

    def test_orientation_uses_all_six_canonical_extents(self):
        item = cargo(size=(100, 60, 20))
        expected = {
            Orientation.STANDARD_0: (100, 60, 20),
            Orientation.STANDARD_90: (60, 100, 20),
            Orientation.TURN_UP_0: (100, 20, 60),
            Orientation.TURN_UP_90: (20, 100, 60),
            Orientation.TURN_SIDE_0: (60, 20, 100),
            Orientation.TURN_SIDE_90: (20, 60, 100),
        }
        for orientation, extent in expected.items():
            with self.subTest(orientation=orientation):
                result = self.validate(
                    draft(item, size=extent), (self.place(orientation=orientation),)
                )
                self.assertTrue(result.valid, result.violations)

    def test_canonical_but_disallowed_orientation_is_a_violation(self):
        item = cargo(allowed=(Orientation.STANDARD_0,))
        result = self.validate(
            draft(item), (self.place(orientation=Orientation.TURN_SIDE_90),)
        )
        self.assert_has(result, "orientation_not_allowed", ("A", 1), "orientation")

    def test_exact_container_edges_are_valid_and_negative_or_exceeding_axes_fail(self):
        composition = draft(cargo(size=(100, 60, 20)), size=(100, 60, 20))
        self.assertTrue(self.validate(composition, (self.place(),)).valid)
        for axis, values in (
            ("x_mm", (-1, 1)),
            ("y_mm", (-1, 1)),
            ("z_mm", (-1, 1)),
        ):
            for value in values:
                with self.subTest(axis=axis, value=value):
                    origin = {"x": 0, "y": 0, "z": 0}
                    origin[axis[0]] = value
                    result = self.validate(composition, (self.place(**origin),))
                    self.assert_has(result, "out_of_bounds", ("A", 1), axis)

    def test_positive_volume_intersection_collides_but_touching_does_not(self):
        composition = draft(cargo("A"), cargo("B"))
        for coordinates in ({"x": 100}, {"y": 100}, {"z": 100}, {"x": 100, "y": 100}):
            with self.subTest(contact=coordinates):
                result = self.validate(
                    composition, (self.place("A"), self.place("B", **coordinates))
                )
                self.assertNotIn("collision", self.codes(result))
        for coordinates in ({"x": 99}, {"y": 99}, {"z": 99}):
            with self.subTest(overlap=coordinates):
                result = self.validate(
                    composition, (self.place("A"), self.place("B", **coordinates))
                )
                self.assert_has(result, "collision", ("A", 1))

    def test_payload_exact_limit_is_valid(self):
        result = self.validate(
            draft(cargo("A", weight=500), cargo("B", weight=500), payload=1_000),
            (self.place("A"), self.place("B", x=100)),
        )
        self.assertTrue(result.valid, result.violations)

    def test_single_piece_and_total_overload_have_distinct_codes(self):
        result = self.validate(
            draft(cargo(weight=1_200), payload=1_000), (self.place(),)
        )
        self.assert_has(result, "piece_over_payload", ("A", 1), "unit_weight_g")
        self.assert_has(result, "total_over_payload", field="total_weight_g")
        self.assertEqual(1_200, result.totals.total_weight_g)

    def test_total_payload_includes_unplaced_pieces(self):
        result = self.validate(
            draft(cargo(weight=600, quantity=2), payload=1_000), (self.place(),)
        )
        self.assert_has(result, "piece_unplaced", ("A", 2))
        self.assert_has(result, "total_over_payload", field="total_weight_g")
        self.assertNotIn("piece_over_payload", self.codes(result))
        self.assertEqual(1_200, result.totals.total_weight_g)

    def test_floor_does_not_require_support_or_stacking_permissions(self):
        result = self.validate(
            draft(cargo(above=False, below=False)), (self.place(z=0),)
        )
        self.assertTrue(result.valid, result.violations)

    def test_fully_supported_above_one_piece_is_valid(self):
        composition = draft(
            cargo("BOTTOM", size=(100, 100, 20)),
            cargo("TOP", size=(100, 100, 10)),
        )
        result = self.validate(
            composition,
            (
                self.place("BOTTOM"),
                self.place("TOP", z=20, supports=(("BOTTOM", 1),)),
            ),
        )
        self.assertTrue(result.valid, result.violations)

    def test_two_adjacent_supports_cover_full_base_without_double_counting(self):
        composition = draft(
            cargo("LEFT", size=(50, 100, 20)),
            cargo("RIGHT", size=(50, 100, 20)),
            cargo("TOP", size=(100, 100, 10)),
        )
        result = self.validate(
            composition,
            (
                self.place("TOP", z=20, supports=(("RIGHT", 1), ("LEFT", 1))),
                self.place("RIGHT", x=50),
                self.place("LEFT"),
            ),
        )
        self.assertTrue(result.valid, result.violations)

    def test_gap_between_supports_invalidates_elevated_piece(self):
        composition = draft(
            cargo("LEFT", size=(40, 100, 20)),
            cargo("RIGHT", size=(40, 100, 20)),
            cargo("TOP", size=(100, 100, 10)),
        )
        result = self.validate(
            composition,
            (
                self.place("LEFT"),
                self.place("RIGHT", x=60),
                self.place("TOP", z=20, supports=(("LEFT", 1), ("RIGHT", 1))),
            ),
        )
        self.assert_has(result, "insufficient_support", ("TOP", 1), "supports")

    def test_partial_footprint_in_y_is_not_full_support(self):
        result = self.validate(
            draft(
                cargo("BOTTOM", size=(100, 99, 20)),
                cargo("TOP", size=(100, 100, 10)),
            ),
            (
                self.place("BOTTOM"),
                self.place("TOP", z=20, supports=(("BOTTOM", 1),)),
            ),
        )
        self.assert_has(result, "insufficient_support", ("TOP", 1), "supports")

    def test_missing_wrong_height_or_nonoverlapping_support_is_diagnostic(self):
        composition = draft(
            cargo("BOTTOM", size=(100, 100, 20)),
            cargo("TOP", size=(100, 100, 10)),
        )
        for origin, supports in (
            ({"z": 20}, ()),
            ({"z": 21}, (("BOTTOM", 1),)),
            ({"z": 20, "x": 100}, (("BOTTOM", 1),)),
        ):
            with self.subTest(origin=origin, supports=supports):
                result = self.validate(
                    composition,
                    (self.place("BOTTOM"), self.place("TOP", supports=supports, **origin)),
                )
                self.assert_has(result, "insufficient_support", ("TOP", 1), "supports")

    def test_stacking_permissions_are_independent_for_direct_contact(self):
        for bottom_above, top_below in ((False, True), (True, False)):
            with self.subTest(bottom_above=bottom_above, top_below=top_below):
                result = self.validate(
                    draft(
                        cargo("BOTTOM", size=(100, 100, 20), above=bottom_above),
                        cargo("TOP", size=(100, 100, 10), below=top_below),
                    ),
                    (
                        self.place("BOTTOM"),
                        self.place("TOP", z=20, supports=(("BOTTOM", 1),)),
                    ),
                )
                self.assert_has(result, "stacking_forbidden", ("TOP", 1), "supports")

    def test_missing_duplicate_and_self_supports_are_reported(self):
        result = self.validate(
            draft(cargo("A"), cargo("B")),
            (
                self.place("A", z=100, supports=(("B", 1), ("B", 1), ("A", 1), ("LOST", 1))),
                self.place("B"),
            ),
        )
        for code in ("duplicate_support", "self_support", "unknown_support"):
            self.assert_has(result, code, ("A", 1), "supports")

    def test_cycle_is_reported_despite_impossible_geometric_contact(self):
        result = self.validate(
            draft(cargo("A"), cargo("B")),
            (
                self.place("A", z=100, supports=(("B", 1),)),
                self.place("B", z=200, supports=(("A", 1),)),
            ),
        )
        self.assert_has(result, "support_cycle")
        self.assertFalse(result.valid)

    def test_report_is_stable_under_permutation_with_multi_piece_collisions(self):
        composition = draft(cargo("A", quantity=2), cargo("B"))
        placements = (
            self.place("B", x=20),
            self.place("A", 2, x=10),
            self.place("A", 1, x=0),
        )
        forward = self.validate(composition, placements)
        backward = self.validate(composition, tuple(reversed(placements)))
        self.assertEqual(forward.violations, backward.violations)
        self.assertEqual(forward.placements, backward.placements)
        self.assertFalse(forward.valid)
        self.assert_has(forward, "collision", ("A", 1))

    def test_loading_order_does_not_change_physical_validation(self):
        first = cargo("A")
        second = CargoItem(
            id=first.id,
            length_mm=first.length_mm,
            width_mm=first.width_mm,
            height_mm=first.height_mm,
            unit_weight_g=first.unit_weight_g,
            quantity=first.quantity,
            allowed_orientations=first.allowed_orientations,
            allow_items_above=first.allow_items_above,
            allow_items_below=first.allow_items_below,
            loading_order=9,
        )
        placement = (self.place(),)
        self.assertTrue(self.validate(draft(first), placement).valid)
        self.assertTrue(self.validate(draft(second), placement).valid)
        self.assertEqual(
            self.validate(draft(first), placement).violations,
            self.validate(draft(second), placement).violations,
        )

    def test_separated_pieces_do_not_require_all_pair_collision_checks(self):
        physical = import_module("log3dloader.domain.physical")
        count = 300
        composition = draft(
            cargo("A", size=(5, 5, 5), quantity=count, weight=1),
            size=(count * 6, 10, 10),
            payload=count,
        )
        placements = tuple(self.place("A", index, x=(index - 1) * 6)
                           for index in range(1, count + 1))
        with patch.object(physical, "_overlap", wraps=physical._overlap) as overlap:
            result = self.validate(composition, placements)
        self.assertTrue(result.valid, result.violations)
        self.assertLess(overlap.call_count, count * 10)
        self.assertEqual(tuple(range(1, count + 1)),
                         tuple(p.piece.piece_index for p in result.placements))

    def test_violation_contract_has_english_reason_field_piece_and_related_refs(self):
        result = self.validate(
            draft(cargo("A"), cargo("B")),
            (self.place("A"), self.place("B", x=50)),
        )
        violation = self.assert_has(result, "collision", ("A", 1), "placements")
        self.assertIn(self.ref("B", 1), violation.related_pieces)
        self.assertTrue(violation.reason)
        self.assertTrue(violation.reason.isascii())
        self.assertEqual(violation.reason, violation.reason.strip())
        with self.assertRaises((FrozenInstanceError, AttributeError, TypeError)):
            violation.code = "changed"
        with self.assertRaises((FrozenInstanceError, AttributeError, TypeError)):
            result.valid = True


if __name__ == "__main__":
    unittest.main()
