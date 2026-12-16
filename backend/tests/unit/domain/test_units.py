import unittest
from decimal import Decimal

from log3dloader.domain.errors import DomainValidationError
from log3dloader.domain.units import (
    centimeters_to_millimeters,
    cubic_millimeters_to_cubic_centimeters,
    grams_to_kilograms,
    kilograms_to_grams,
    millimeters_to_centimeters,
)


class UnitTests(unittest.TestCase):
    def test_converts_centimeters_to_whole_millimeters(self):
        self.assertEqual(775, centimeters_to_millimeters(77.5))
        self.assertEqual(1000, centimeters_to_millimeters("100"))
        self.assertEqual(125, centimeters_to_millimeters(Decimal("12.5")))

    def test_rejects_fractional_millimeter(self):
        for value in (1.001, "1.001", Decimal("1.001")):
            with self.subTest(value=value):
                with self.assertRaises(DomainValidationError):
                    centimeters_to_millimeters(value)

    def test_converts_kilograms_to_whole_grams(self):
        self.assertEqual(120000, kilograms_to_grams(120))
        self.assertEqual(125, kilograms_to_grams("0.125"))
        self.assertEqual(125, kilograms_to_grams(Decimal("0.125")))

    def test_rejects_fractional_gram(self):
        for value in (0.0001, "0.0001", Decimal("0.0001")):
            with self.subTest(value=value):
                with self.assertRaises(DomainValidationError):
                    kilograms_to_grams(value)

    def test_rejects_non_finite_and_invalid_values(self):
        for value in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(value=value):
                with self.assertRaises(DomainValidationError):
                    centimeters_to_millimeters(value)

        for value in (True, False, [], {}, object()):
            with self.subTest(value=value):
                with self.assertRaises(DomainValidationError):
                    centimeters_to_millimeters(value)
                with self.assertRaises(DomainValidationError):
                    kilograms_to_grams(value)

    def test_reverse_conversions_are_exact(self):
        self.assertEqual(Decimal("77.5"), millimeters_to_centimeters(775))
        self.assertEqual(Decimal("0.125"), grams_to_kilograms(125))

    def test_cubic_conversion_is_exact(self):
        self.assertEqual(
            Decimal("1.925"),
            cubic_millimeters_to_cubic_centimeters(1925),
        )


if __name__ == "__main__":
    unittest.main()
