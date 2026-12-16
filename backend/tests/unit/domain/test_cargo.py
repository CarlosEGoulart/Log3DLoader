import unittest

from log3dloader.domain.cargo import CargoItem
from log3dloader.domain.errors import DomainValidationError
from log3dloader.domain.orientation import Orientation


class CargoItemTests(unittest.TestCase):
    def test_domain_error_allows_python_to_attach_traceback(self):
        error = DomainValidationError("quantity", "must be at least one", 0)
        try:
            raise error
        except DomainValidationError as caught:
            self.assertIsNotNone(caught.__traceback__)
            caught.__traceback__ = caught.__traceback__

    def make_item(self, **overrides):
        values = {
            "id": "ITEM-1",
            "length_mm": 1000,
            "width_mm": 200,
            "height_mm": 300,
            "unit_weight_g": 1200,
            "quantity": 3,
            "allowed_orientations": frozenset(Orientation),
            "allow_items_above": False,
            "allow_items_below": False,
            "loading_order": 1,
        }
        values.update(overrides)
        return CargoItem(**values)

    def test_represents_identical_pieces_with_derived_totals(self):
        item = self.make_item()
        self.assertEqual(3, item.quantity)
        self.assertEqual(3600, item.total_weight_g)
        self.assertEqual(60_000_000, item.unit_volume_mm3)
        self.assertEqual(180_000_000, item.total_volume_mm3)

    def test_rejects_empty_or_non_string_identifier(self):
        for identifier in (" ", "", None, 7):
            with self.subTest(identifier=identifier):
                with self.assertRaises(DomainValidationError) as context:
                    self.make_item(id=identifier)
                self.assertEqual("id", context.exception.field)

    def test_rejects_non_integer_dimensions(self):
        for field in ("length_mm", "width_mm", "height_mm"):
            for value in (1000.5, "1000", True):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(DomainValidationError):
                        self.make_item(**{field: value})

    def test_rejects_non_positive_dimensions(self):
        for field in ("length_mm", "width_mm", "height_mm"):
            for value in (0, -1):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(DomainValidationError):
                        self.make_item(**{field: value})

    def test_rejects_invalid_unit_weight(self):
        for value in (1.5, "1200", True, -1):
            with self.subTest(value=value):
                with self.assertRaises(DomainValidationError):
                    self.make_item(unit_weight_g=value)

    def test_rejects_invalid_quantity(self):
        for value in (0, -1, 1.5, "3", True):
            with self.subTest(value=value):
                with self.assertRaises(DomainValidationError):
                    self.make_item(quantity=value)

    def test_rejects_empty_or_invalid_orientations(self):
        for orientations in (frozenset(), ("standard_0",), (object(),)):
            with self.subTest(orientations=orientations):
                with self.assertRaises(DomainValidationError):
                    self.make_item(allowed_orientations=orientations)

    def test_rejects_non_boolean_stacking_controls(self):
        for field in ("allow_items_above", "allow_items_below"):
            for value in (1, "true", None):
                with self.subTest(field=field, value=value):
                    with self.assertRaises(DomainValidationError):
                        self.make_item(**{field: value})

    def test_rejects_invalid_loading_order(self):
        for value in (0, -1, 1.5, "1", True):
            with self.subTest(value=value):
                with self.assertRaises(DomainValidationError):
                    self.make_item(loading_order=value)

    def test_stacking_controls_are_independent(self):
        item = self.make_item(allow_items_above=True, allow_items_below=False)
        self.assertTrue(item.allow_items_above)
        self.assertFalse(item.allow_items_below)

    def test_is_immutable(self):
        item = self.make_item()
        with self.assertRaises((AttributeError, TypeError)):
            item.quantity = 4


if __name__ == "__main__":
    unittest.main()
