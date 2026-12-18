"""Deterministic first-fit decreasing packing without optimality claims."""

from __future__ import annotations

from dataclasses import dataclass

from .cargo import CargoItem
from .composition import CompositionDraft
from .errors import DomainValidationError
from .orientation import Orientation
from .physical import PieceRef, Placement, _covered, _overlap

OUTSIDE_CODE = "piece_outside_container"


@dataclass(frozen=True, slots=True)
class PackedContainer:
    """One packed container copy with canonical placements and weight total."""

    index: int
    placements: tuple[Placement, ...]
    total_weight_g: int


@dataclass(frozen=True, slots=True)
class UnplacedPiece:
    """A declared piece that no container could accept, flagged explicitly."""

    placement: Placement
    code: str


@dataclass(frozen=True, slots=True)
class PackingResult:
    """Deterministic packing outcome; optimality is never claimed proven."""

    containers: tuple[PackedContainer, ...]
    outside: tuple[UnplacedPiece, ...]
    optimality: str = "not_proven"


@dataclass(frozen=True, slots=True)
class _Box:
    piece: PieceRef
    orientation: Orientation
    x0: int
    y0: int
    z0: int
    x1: int
    y1: int
    z1: int
    weight_g: int
    allows_above: bool
    supports: tuple[PieceRef, ...]


def _ref_key(ref: PieceRef) -> tuple[str, int]:
    return ref.cargo_item_id, ref.piece_index


def _pieces(composition: CompositionDraft) -> list[tuple[CargoItem, PieceRef]]:
    pieces: list[tuple[CargoItem, PieceRef]] = []
    for item in composition.cargo_items:
        for index in range(1, item.quantity + 1):
            pieces.append((item, PieceRef(item.id, index)))
    pieces.sort(key=lambda pair: (-pair[0].unit_volume_mm3, _ref_key(pair[1])))
    return pieces


def _collides(boxes: tuple[_Box, ...], x0: int, y0: int, z0: int,
              x1: int, y1: int, z1: int) -> bool:
    for other in boxes:
        if (
            _overlap((x0, x1), (other.x0, other.x1))
            and _overlap((y0, y1), (other.y0, other.y1))
            and _overlap((z0, z1), (other.z0, other.z1))
        ):
            return True
    return False


def _slot(boxes: tuple[_Box, ...], weight_g: int, item, piece: PieceRef, template):
    """Return the first feasible (x, y, z, dx, dy, dz, orientation, supports)."""
    length = template.length_mm
    width = template.width_mm
    height = template.height_mm
    if weight_g + item.unit_weight_g > template.max_payload_g:
        return None
    for orientation in Orientation:
        if orientation not in item.allowed_orientations:
            continue
        dx, dy, dz = orientation.dimensions(
            item.length_mm, item.width_mm, item.height_mm
        )
        if dx > length or dy > width or dz > height:
            continue
        for z0 in sorted({0} | {box.z1 for box in boxes}):
            if z0 + dz > height:
                continue
            for x0 in sorted({0} | {box.x1 for box in boxes}):
                if x0 + dx > length:
                    continue
                for y0 in sorted({0} | {box.y1 for box in boxes}):
                    if y0 + dy > width:
                        continue
                    if _collides(boxes, x0, y0, z0, x0 + dx, y0 + dy, z0 + dz):
                        continue
                    supports: tuple[PieceRef, ...] = ()
                    if z0 > 0:
                        if not item.allow_items_below:
                            continue
                        eligible = [
                            box for box in boxes
                            if box.z1 == z0
                            and box.allows_above
                            and _overlap((x0, x0 + dx), (box.x0, box.x1))
                            and _overlap((y0, y0 + dy), (box.y0, box.y1))
                        ]
                        if not eligible:
                            continue
                        if not _covered(
                            ((x0, x0 + dx), (y0, y0 + dy)),
                            [((box.x0, box.x1), (box.y0, box.y1)) for box in eligible],
                        ):
                            continue
                        supports = tuple(
                            sorted((box.piece for box in eligible), key=_ref_key)
                        )
                    return (x0, y0, z0, dx, dy, dz, orientation, supports)
    return None


def pack(composition: CompositionDraft) -> PackingResult:
    """Allocate every piece by first-fit decreasing volume, canonically."""
    if not isinstance(composition, CompositionDraft):
        raise DomainValidationError("composition", "must be a CompositionDraft", composition)
    template = composition.container_template
    state: list[dict] = []
    outside: list[UnplacedPiece] = []
    for item, piece in _pieces(composition):
        found = None
        target = None
        for index, entry in enumerate(state):
            found = _slot(entry["boxes"], entry["weight_g"], item, piece, template)
            if found is not None:
                target = index
                break
        if found is None:
            found = _slot((), 0, item, piece, template)
            if found is None:
                outside.append(UnplacedPiece(
                    placement=Placement(
                        piece=piece,
                        container_index=0,
                        orientation=next(
                            orientation for orientation in Orientation
                            if orientation in item.allowed_orientations
                        ),
                        x_mm=0,
                        y_mm=0,
                        z_mm=0,
                    ),
                    code=OUTSIDE_CODE,
                ))
                continue
            state.append({"boxes": [], "weight_g": 0})
            target = len(state) - 1
        x0, y0, z0, dx, dy, dz, orientation, supports = found
        state[target]["boxes"].append(_Box(
            piece=piece,
            orientation=orientation,
            x0=x0, y0=y0, z0=z0,
            x1=x0 + dx, y1=y0 + dy, z1=z0 + dz,
            weight_g=item.unit_weight_g,
            allows_above=item.allow_items_above,
            supports=supports,
        ))
        state[target]["weight_g"] += item.unit_weight_g
    containers = tuple(
        PackedContainer(
            index=index + 1,
            placements=tuple(
                Placement(
                    piece=box.piece,
                    container_index=index + 1,
                    orientation=box.orientation,
                    x_mm=box.x0,
                    y_mm=box.y0,
                    z_mm=box.z0,
                    supports=box.supports,
                )
                for box in sorted(entry["boxes"], key=lambda box: _ref_key(box.piece))
            ),
            total_weight_g=entry["weight_g"],
        )
        for index, entry in enumerate(state)
    )
    return PackingResult(containers=containers, outside=tuple(outside), optimality="not_proven")
