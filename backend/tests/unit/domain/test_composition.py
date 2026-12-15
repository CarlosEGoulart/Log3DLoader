import unittest

from log3dloader.domain.cargo import CargoItem
from log3dloader.domain.composition import CompositionDraft
from log3dloader.domain.container import ContainerTemplate
from log3dloader.domain.errors import DomainValidationError


class CompositionDraftTests(unittest.TestCase):
    def setUp(self):
        self.template = ContainerTemplate(
            id="CT-1",
            length_mm=12000,
            width_mm=2400,
            height_mm=2600,
            max_payload_g=20_000_000,
        )

    def make_item(self, identifier="ITEM-1", quantity=2):
        return CargoItem(
            id=identifier,
            length_mm=1000,
            width_mm=200,
            height_mm=300,
            unit_weight_g=1200,
            quantity=quantity,
        )

    def test_calculates_canonical_totals(self):
        composition = CompositionDraft(
            container_template=self.template,
            cargo_items=(self.make_item(quantity=2), self.make_item("ITEM-2", 3)),
        )
        totals = composition.totals
        self.assertEqual(2, totals.cargo_type_count)
        self.assertEqual(5, totals.piece_count)
        self.assertEqual(6000, totals.total_weight_g)
        self.assertEqual(300_000_000, totals.total_volume_mm3)

    def test_empty_composition_has_zero_totals(self):
        composition = CompositionDraft(
            container_template=self.template,
            cargo_items=(),
        )
        totals = composition.totals
        self.assertEqual(0, totals.cargo_type_count)
        self.assertEqual(0, totals.piece_count)
        self.assertEqual(0, totals.total_weight_g)
        self.assertEqual(0, totals.total_volume_mm3)

    def test_rejects_duplicate_cargo_identifiers(self):
        with self.assertRaises(DomainValidationError):
            CompositionDraft(
                container_template=self.template,
                cargo_items=(self.make_item(), self.make_item()),
            )

    def test_rejects_invalid_aggregate_members(self):
        with self.assertRaises(DomainValidationError):
            CompositionDraft(container_template=object(), cargo_items=())
        with self.assertRaises(DomainValidationError):
            CompositionDraft(container_template=self.template, cargo_items=[])
        with self.assertRaises(DomainValidationError):
            CompositionDraft(container_template=self.template, cargo_items=(object(),))

    def test_is_immutable(self):
        composition = CompositionDraft(
            container_template=self.template,
            cargo_items=(self.make_item(),),
        )
        with self.assertRaises((AttributeError, TypeError)):
            composition.cargo_items = ()


if __name__ == "__main__":
    unittest.main()
