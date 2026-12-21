"""RED contract for the exact minimum-container proof (SPEC 006).

Approved decisions covered here:
- automatic exact mode for loads with at most BENCHMARK_MAX_PIECES pieces;
- deterministic budget of explored configurations is authoritative (duration
  is informational only);
- ``optimality`` is ``"proven"`` only when the minimum container count is
  demonstrated, otherwise ``"not_proven"``;
- the technical ``proof`` object exposes ``budget``, ``explored`` and
  ``completed``;
- proven results come from the exact search using the demonstrated minimum;
  an exhausted budget falls back to the SPEC 005 first-fit result;
- conservation and physical feasibility hold in every case, and pieces that
  cannot fit stay outside the containers.
"""

import unittest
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


class PackingProofTests(unittest.TestCase):
    def setUp(self):
        # RED tests must be discovered even before the proof lands in the domain.
        packing = import_module("log3dloader.domain.packing")
        self.pack = packing.pack
        self.BENCHMARK_MAX_PIECES = packing.BENCHMARK_MAX_PIECES
        self.EXACT_PROOF_BUDGET = packing.EXACT_PROOF_BUDGET
        self.ProofInfo = packing.ProofInfo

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

    def test_benchmark_constant_is_named_and_fixed(self):
        self.assertEqual(12, self.BENCHMARK_MAX_PIECES)

    def test_proof_budget_constant_is_a_positive_integer(self):
        self.assertIsInstance(self.EXACT_PROOF_BUDGET, int)
        self.assertGreater(self.EXACT_PROOF_BUDGET, 0)

    def test_proof_info_exposes_budget_explored_and_completed(self):
        result = self.pack(draft([cargo("A")]))
        self.assertIsInstance(result.proof, self.ProofInfo)
        self.assertEqual(self.EXACT_PROOF_BUDGET, result.proof.budget)
        self.assertIsInstance(result.proof.explored, int)
        self.assertIsInstance(result.proof.completed, bool)

    def test_small_single_piece_load_is_proven_with_one_container(self):
        result = self.pack(draft([cargo("A")]))
        self.assertEqual("proven", result.optimality)
        self.assertTrue(result.proof.completed)
        self.assertGreaterEqual(result.proof.explored, 1)
        self.assertLessEqual(result.proof.explored, result.proof.budget)
        self.assertEqual(1, len(result.containers))
        self.assertEqual((), result.outside)
        self.assertEqual([1], [container.index for container in result.containers])

    def test_two_full_size_pieces_are_proven_with_the_minimum_two(self):
        composition = draft([cargo("FULL", length=1000, width=1000, height=1000, quantity=2)])
        result = self.pack(composition)
        self.assertEqual("proven", result.optimality)
        self.assertTrue(result.proof.completed)
        self.assertEqual(2, len(result.containers))
        self.assertEqual((), result.outside)

    def test_larger_top_can_be_placed_after_smaller_supports(self):
        composition = draft([
            cargo("TOP", length=100, width=100, height=50, below=True,
                  orientations=(Orientation.STANDARD_0,)),
            cargo("BASE", length=50, width=100, height=50, quantity=2, above=True,
                  orientations=(Orientation.STANDARD_0,)),
        ], container=template(length=100, width=100, height=100))
        result = self.pack(composition)
        self.assertEqual("proven", result.optimality)
        self.assertEqual(1, len(result.containers))
        self.assertEqual((), result.outside)
        top = next(p for p in result.containers[0].placements if p.piece.cargo_item_id == "TOP")
        self.assertEqual(50, top.z_mm)
        self.assertEqual(2, len(top.supports))

    def test_proven_result_is_reproducible(self):
        composition = draft([
            cargo("A", length=100, width=100, height=100, quantity=2),
            cargo("B", length=50, width=50, height=50, quantity=2, above=True, below=True),
        ])
        self.assertEqual(self.pack(composition), self.pack(composition))

    def test_proven_result_is_invariant_under_item_permutation(self):
        first = draft([
            cargo("A", length=100, width=80, height=60, quantity=2),
            cargo("B", length=60, width=40, height=40, quantity=3, above=True, below=True),
        ])
        second = draft([
            cargo("B", length=60, width=40, height=40, quantity=3, above=True, below=True),
            cargo("A", length=100, width=80, height=60, quantity=2),
        ])
        self.assertEqual(self.pack(first), self.pack(second))
        self.assertEqual("proven", self.pack(first).optimality)

    def test_load_beyond_benchmark_stays_first_fit_not_proven(self):
        composition = draft([cargo("SMALL", length=100, width=100, height=100, quantity=13)])
        result = self.pack(composition)
        self.assertEqual("not_proven", result.optimality)
        self.assertFalse(result.proof.completed)
        self.assertEqual(0, result.proof.explored)
        self.assertEqual((), result.outside)

    def test_zero_budget_exhausts_the_proof_without_failing(self):
        result = self.pack(draft([cargo("A")]), proof_budget=0)
        self.assertEqual("not_proven", result.optimality)
        self.assertFalse(result.proof.completed)
        self.assertEqual(0, result.proof.budget)
        self.assertLessEqual(result.proof.explored, 0)
        # The SPEC 005 first-fit fallback still produces a feasible result.
        self.assertEqual(1, len(result.containers))
        self.assertEqual((), result.outside)

    def test_invalid_budget_is_rejected_in_the_domain(self):
        for invalid in (-1, True, 1.5, "1"):
            with self.subTest(invalid=invalid):
                with self.assertRaises(DomainValidationError):
                    self.pack(draft([cargo("A")]), proof_budget=invalid)

    def test_explored_never_exceeds_the_budget(self):
        for composition in (
            draft([cargo("A")]),
            draft([cargo("FULL", length=1000, width=1000, height=1000, quantity=2)]),
            draft([cargo("A", quantity=5)]),
        ):
            with self.subTest(composition=composition):
                result = self.pack(composition)
                self.assertLessEqual(result.proof.explored, result.proof.budget)

    def test_oversize_piece_stays_outside_and_the_rest_is_proven(self):
        composition = draft([
            cargo("TOOLONG", length=2000, width=500, height=500),
            cargo("SMALL", length=100, width=100, height=100),
        ])
        result = self.pack(composition)
        self.assertEqual({"SMALL"}, {p.piece.cargo_item_id for p in self.placed(result)})
        self.assertEqual(
            [PieceRef("TOOLONG", 1)],
            [u.placement.piece for u in result.outside],
        )
        self.assertEqual("piece_outside_container", result.outside[0].code)
        self.assertEqual("proven", result.optimality)
        self.assertTrue(result.proof.completed)

    def test_payload_overflow_stays_outside_and_the_rest_is_proven(self):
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
        self.assertEqual("proven", result.optimality)

    def test_proven_result_satisfies_physical_invariants(self):
        composition = draft([
            cargo("BASE", length=500, width=500, height=200, quantity=2, above=True, below=False),
            cargo("TOP", length=500, width=500, height=200, quantity=2, above=False, below=True),
            cargo("SIDE", length=300, width=300, height=300, quantity=1, above=True, below=True),
            cargo("NARROW", length=100, width=200, height=300,
                  orientations=(Orientation.STANDARD_0,)),
        ])
        result = self.pack(composition)
        self.assertEqual("proven", result.optimality)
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

    def test_conservation_holds_for_proven_results(self):
        composition = draft([
            cargo("TOOLONG", length=2000, width=500, height=500, weight=250),
            cargo("A", length=100, width=100, height=100, weight=100, quantity=3),
        ])
        result = self.pack(composition)
        self.assertEqual("proven", result.optimality)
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

    def test_empty_composition_remains_not_proven(self):
        result = self.pack(draft())
        self.assertEqual((), result.containers)
        self.assertEqual((), result.outside)
        self.assertEqual("not_proven", result.optimality)
        self.assertFalse(result.proof.completed)

    def test_benchmark_boundary_is_twelve_pieces(self):
        twelve = draft([cargo("A", length=100, width=100, height=100, quantity=12)])
        thirteen = draft([cargo("A", length=100, width=100, height=100, quantity=13)])
        self.assertEqual("proven", self.pack(twelve).optimality)
        self.assertEqual("not_proven", self.pack(thirteen).optimality)

    def test_invalid_inputs_raise_domain_errors(self):
        for invalid in (None, "composition", (), 42):
            with self.subTest(invalid=invalid):
                with self.assertRaises(DomainValidationError):
                    self.pack(invalid)


if __name__ == "__main__":
    unittest.main()
