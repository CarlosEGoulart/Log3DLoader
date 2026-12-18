"""RED contract for the deterministic initial packing solver (SPEC 005)."""

import unittest
from dataclasses import FrozenInstanceError
from importlib import import_module

from log3dloader.domain.cargo import CargoItem
from log3dloader.domain.composition import CompositionDraft
from log3dloader.domain.container import ContainerTemplate
from log3dloader.domain.errors import DomainValidationError
from log3dloader.domain.orientation import Orientation
from log3dloader.domain.physical import PieceRef


def cargo(
    identifier,
    *,
    length=100,
    width=100,
    height=100,
    weight=100,
    quantity=1,
    above=False,
    below=False,
    orientations=None,
):
    kwargs = {}
    if orientations is not None:
        kwargs["allowed_orientations"] = orientations
    return CargoItem(
        id=identifier,
        length_mm=length,
        width_mm=width,
        height_mm=height,
        unit_weight_g=weight,
        quantity=quantity,
        allow_items_above=above,
        allow_items_below=below,
        **kwargs,
    )


def template(*, length=1000, width=1000, height=1000, payload=100_000):
    return ContainerTemplate("BOX", length, width, height, payload)


def draft(items=(), *, container=None):
    return CompositionDraft(container or template(), tuple(items))


class PackingTests(unittest.TestCase):
    def setUp(self):
        # RED tests must be discovered even before the new domain module exists.
        packing = import_module("log3dloader.domain.packing")
        self.pack = packing.pack
        self.PackingResult = packing.PackingResult
        self.PackedContainer = packing.PackedContainer
        self.UnplacedPiece = packing.UnplacedPiece

    # --- helpers ---------------------------------------------------------

    def placed(self, result):
        return [
            placement
            for container in result.containers
            for placement in container.placements
        ]

    def refs(self, result):
        return {p.piece for p in self.placed(result)} | {
            u.placement.piece for u in result.outside
        }

    def items_of(self, composition):
        return {item.id: item for item in composition.cargo_items}

    def box(self, item, placement):
        dimensions = placement.orientation.dimensions(
            item.length_mm, item.width_mm, item.height_mm
        )
        return tuple(
            (origin, origin + extent)
            for origin, extent in zip(
                (placement.x_mm, placement.y_mm, placement.z_mm), dimensions
            )
        )

    def overlaps(self, first, second):
        return all(
            max(a[0], b[0]) < min(a[1], b[1]) for a, b in zip(first, second)
        )

    # --- tests -----------------------------------------------------------

    def test_empty_composition_uses_no_containers_and_reports_not_proven(self):
        result = self.pack(draft())
        self.assertEqual((), result.containers)
        self.assertEqual((), result.outside)
        self.assertEqual("not_proven", result.optimality)

    def test_single_piece_is_placed_on_the_container_floor(self):
        composition = draft([cargo("A", length=100, width=200, height=300)])
        result = self.pack(composition)
        self.assertEqual(1, len(result.containers))
        self.assertEqual((), result.outside)
        (placement,) = result.containers[0].placements
        self.assertEqual(PieceRef("A", 1), placement.piece)
        self.assertEqual(1, placement.container_index)
        self.assertEqual(0, placement.z_mm)
        self.assertIn(placement.orientation, self.items_of(composition)["A"].allowed_orientations)
        self.assertEqual(100, result.containers[0].total_weight_g)

    def test_same_composition_produces_identical_result(self):
        composition = draft([
            cargo("A", length=100, width=100, height=100, quantity=3),
            cargo("B", length=50, width=50, height=50, quantity=2, above=True, below=True),
        ])
        self.assertEqual(self.pack(composition), self.pack(composition))

    def test_result_is_invariant_under_item_permutation(self):
        first = draft([
            cargo("A", length=100, width=80, height=60, quantity=2),
            cargo("B", length=60, width=40, height=40, quantity=3, above=True, below=True),
        ])
        second = draft([
            cargo("B", length=60, width=40, height=40, quantity=3, above=True, below=True),
            cargo("A", length=100, width=80, height=60, quantity=2),
        ])
        self.assertEqual(self.pack(first), self.pack(second))

    def test_largest_pieces_are_placed_first_by_volume(self):
        # A (600k mm3) must reach the floor before B (400k mm3); B can only
        # be placed by stacking on A, which proves the decreasing-volume order.
        composition = draft([
            cargo("B", length=1000, width=1000, height=400, above=False, below=True),
            cargo("A", length=1000, width=1000, height=600, above=True, below=False),
        ])
        result = self.pack(composition)
        self.assertEqual(1, len(result.containers))
        self.assertEqual((), result.outside)
        by_id = {p.piece.cargo_item_id: p for p in self.placed(result)}
        self.assertEqual(0, by_id["A"].z_mm)
        self.assertEqual(600, by_id["B"].z_mm)

    def test_next_container_opens_when_the_first_is_full(self):
        composition = draft([cargo("FULL", length=1000, width=1000, height=1000, quantity=2)])
        result = self.pack(composition)
        self.assertEqual(2, len(result.containers))
        self.assertEqual((), result.outside)
        self.assertEqual([1, 2], [container.index for container in result.containers])
        self.assertEqual(1, len(result.containers[0].placements))
        self.assertEqual(1, len(result.containers[1].placements))

    def test_piece_larger_than_container_is_placed_outside(self):
        composition = draft([
            cargo("TOOLONG", length=2000, width=500, height=500),
            cargo("SMALL", length=100, width=100, height=100),
        ])
        result = self.pack(composition)
        self.assertEqual({"SMALL": 1}, {p.piece.cargo_item_id: 1 for p in self.placed(result)})
        self.assertEqual(1, len(result.outside))
        (unplaced,) = result.outside
        self.assertEqual(PieceRef("TOOLONG", 1), unplaced.placement.piece)
        self.assertEqual(0, unplaced.placement.container_index)
        self.assertEqual("piece_outside_container", unplaced.code)

    def test_piece_over_payload_is_placed_outside_without_rejecting_the_rest(self):
        composition = draft([
            cargo("HEAVY", weight=1500),
            cargo("LIGHT", weight=100, quantity=2),
        ], container=template(payload=1000))
        result = self.pack(composition)
        self.assertEqual({"LIGHT"}, {p.piece.cargo_item_id for p in self.placed(result)})
        self.assertEqual(
            [PieceRef("HEAVY", 1)],
            [u.placement.piece for u in result.outside],
        )
        self.assertEqual("piece_outside_container", result.outside[0].code)

    def test_stacking_respects_allow_flags(self):
        # A forbids items above and B forbids items below, so B can never be
        # stacked on A; first-fit opens a second container for B instead.
        composition = draft([
            cargo("A", length=1000, width=1000, height=300, above=False, below=False),
            cargo("B", length=1000, width=1000, height=300, above=False, below=False),
        ], container=template(height=600))
        result = self.pack(composition)
        placed = {p.piece.cargo_item_id: p for p in self.placed(result)}
        self.assertEqual({"A", "B"}, set(placed))
        self.assertEqual(0, placed["A"].z_mm)
        self.assertEqual(0, placed["B"].z_mm)
        self.assertEqual(2, len(result.containers))
        self.assertEqual((), result.outside)

    def test_restricted_orientation_is_respected(self):
        composition = draft([
            cargo("NARROW", length=100, width=200, height=300,
                  orientations=(Orientation.STANDARD_0,)),
        ])
        result = self.pack(composition)
        (placement,) = self.placed(result)
        self.assertEqual(Orientation.STANDARD_0, placement.orientation)
        self.assertEqual((100, 200, 300), placement.orientation.dimensions(100, 200, 300))

    def test_inside_placements_satisfy_physical_invariants(self):
        composition = draft([
            cargo("BASE", length=500, width=500, height=200, quantity=2, above=True, below=False),
            cargo("TOP", length=500, width=500, height=200, quantity=2, above=False, below=True),
            cargo("SIDE", length=300, width=300, height=300, quantity=1, above=True, below=True),
        ])
        result = self.pack(composition)
        items = self.items_of(composition)
        template_dimensions = (
            composition.container_template.length_mm,
            composition.container_template.width_mm,
            composition.container_template.height_mm,
        )
        for container in result.containers:
            boxes = {}
            for placement in container.placements:
                item = items[placement.piece.cargo_item_id]
                self.assertIn(
                    placement.orientation, item.allowed_orientations, placement.piece
                )
                box = self.box(item, placement)
                boxes[placement.piece] = box
                for axis, (origin, end) in zip(("x", "y", "z"), box):
                    self.assertGreaterEqual(origin, 0, (axis, placement.piece))
                    self.assertLessEqual(end, template_dimensions["xyz".index(axis)],
                                         (axis, placement.piece))
                if placement.z_mm > 0:
                    supporters = [
                        (other, other_box)
                        for other, other_box in boxes.items()
                        if other_box[2][1] == placement.z_mm
                        and self.overlaps(
                            (other_box[0], other_box[1]), (box[0], box[1])
                        )
                        and items[other.cargo_item_id].allow_items_above
                        and item.allow_items_below
                    ]
                    self.assertTrue(supporters, placement.piece)
            pieces = sorted(boxes, key=lambda ref: (ref.cargo_item_id, ref.piece_index))
            for index, piece in enumerate(pieces):
                for other in pieces[index + 1:]:
                    self.assertFalse(
                        self.overlaps(boxes[piece], boxes[other]), (piece, other)
                    )

    def test_optimality_is_not_proven_outside_the_exact_benchmark(self):
        # SPEC 006 extended the 005 contract: loads within the exact benchmark
        # may be proven; only loads outside it (and the empty composition)
        # remain unconditionally not_proven.
        for composition in (
            draft(),
            draft([cargo("A", quantity=50)]),
        ):
            self.assertEqual("not_proven", self.pack(composition).optimality)

    def test_conservation_and_outside_flag_contract(self):
        composition = draft([
            cargo("TOOLONG", length=2000, width=500, height=500, weight=250),
            cargo("A", length=100, width=100, height=100, weight=100, quantity=3),
        ])
        result = self.pack(composition)
        items = self.items_of(composition)
        declared = {
            PieceRef(item.id, index)
            for item in composition.cargo_items
            for index in range(1, item.quantity + 1)
        }
        inside = self.refs(result)
        self.assertEqual(declared, inside)
        self.assertEqual(len(inside), len(self.placed(result)) + len(result.outside))
        for unplaced in result.outside:
            self.assertEqual(0, unplaced.placement.container_index)
            self.assertEqual("piece_outside_container", unplaced.code)
        placed_weight = sum(
            items[p.piece.cargo_item_id].unit_weight_g for p in self.placed(result)
        )
        outside_weight = sum(
            items[u.placement.piece.cargo_item_id].unit_weight_g for u in result.outside
        )
        self.assertEqual(composition.totals.total_weight_g, placed_weight + outside_weight)
        for container in result.containers:
            self.assertLessEqual(
                container.total_weight_g, composition.container_template.max_payload_g
            )

    def test_invalid_inputs_raise_domain_errors(self):
        for invalid in (None, "composition", (), 42):
            with self.subTest(invalid=invalid):
                with self.assertRaises(DomainValidationError):
                    self.pack(invalid)

    def test_result_models_are_frozen_and_inputs_untouched(self):
        composition = draft([cargo("A", quantity=2)])
        before = composition.totals
        result = self.pack(composition)
        self.assertEqual(before, composition.totals)
        with self.assertRaises(FrozenInstanceError):
            result.optimality = "proven"
        with self.assertRaises(FrozenInstanceError):
            result.containers[0].index = 9
        self.assertIsInstance(result, self.PackingResult)
        self.assertIsInstance(result.containers[0], self.PackedContainer)


if __name__ == "__main__":
    unittest.main()
