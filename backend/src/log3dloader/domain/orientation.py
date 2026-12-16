"""Canonical orthogonal orientation model."""

from __future__ import annotations

from enum import StrEnum


class Orientation(StrEnum):
    """One of the six canonical orthogonal orientations."""

    STANDARD_0 = "standard_0"
    STANDARD_90 = "standard_90"
    TURN_UP_0 = "turn_up_0"
    TURN_UP_90 = "turn_up_90"
    TURN_SIDE_0 = "turn_side_0"
    TURN_SIDE_90 = "turn_side_90"

    def dimensions(
        self,
        length_mm: int,
        width_mm: int,
        height_mm: int,
    ) -> tuple[int, int, int]:
        """Return the X, Y and Z extents for intrinsic cargo dimensions."""

        dimensions = {
            Orientation.STANDARD_0: (length_mm, width_mm, height_mm),
            Orientation.STANDARD_90: (width_mm, length_mm, height_mm),
            Orientation.TURN_UP_0: (length_mm, height_mm, width_mm),
            Orientation.TURN_UP_90: (height_mm, length_mm, width_mm),
            Orientation.TURN_SIDE_0: (width_mm, height_mm, length_mm),
            Orientation.TURN_SIDE_90: (height_mm, width_mm, length_mm),
        }
        return dimensions[self]
