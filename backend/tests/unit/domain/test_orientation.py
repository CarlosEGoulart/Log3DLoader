import unittest

from log3dloader.domain.orientation import Orientation


class OrientationTests(unittest.TestCase):
    def test_has_exactly_six_canonical_members(self):
        self.assertEqual(
            [
                "standard_0",
                "standard_90",
                "turn_up_0",
                "turn_up_90",
                "turn_side_0",
                "turn_side_90",
            ],
            [orientation.value for orientation in Orientation],
        )

    def test_dimension_matrix_is_canonical(self):
        dimensions = {
            orientation: orientation.dimensions(1000, 200, 30)
            for orientation in Orientation
        }
        self.assertEqual(
            {
                Orientation.STANDARD_0: (1000, 200, 30),
                Orientation.STANDARD_90: (200, 1000, 30),
                Orientation.TURN_UP_0: (1000, 30, 200),
                Orientation.TURN_UP_90: (30, 1000, 200),
                Orientation.TURN_SIDE_0: (200, 30, 1000),
                Orientation.TURN_SIDE_90: (30, 200, 1000),
            },
            dimensions,
        )

    def test_members_are_immutable(self):
        with self.assertRaises((AttributeError, TypeError)):
            Orientation.STANDARD_0.value = "changed"


if __name__ == "__main__":
    unittest.main()
