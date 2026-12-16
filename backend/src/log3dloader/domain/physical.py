"""Deterministic physical validation of explicitly positioned cargo pieces."""

from __future__ import annotations

from dataclasses import dataclass
from heapq import heappop, heappush

from .composition import CompositionDraft, CompositionTotals
from .errors import DomainValidationError
from .orientation import Orientation
from .validation import require_text


def _integer(value: object, field: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise DomainValidationError(field, "must be an integer", value)
    return value


@dataclass(frozen=True, slots=True)
class PieceRef:
    cargo_item_id: str
    piece_index: int

    def __post_init__(self) -> None:
        object.__setattr__(self, "cargo_item_id", require_text(self.cargo_item_id, "cargo_item_id"))
        _integer(self.piece_index, "piece_index")


@dataclass(frozen=True, slots=True)
class Placement:
    piece: PieceRef
    container_index: int
    orientation: Orientation
    x_mm: int
    y_mm: int
    z_mm: int
    supports: tuple[PieceRef, ...] = ()

    def __post_init__(self) -> None:
        if not isinstance(self.piece, PieceRef):
            raise DomainValidationError("piece", "must be a PieceRef", self.piece)
        _integer(self.container_index, "container_index")
        if not isinstance(self.orientation, Orientation):
            raise DomainValidationError(
                "orientation", "must be an Orientation", self.orientation
            )
        for field in ("x_mm", "y_mm", "z_mm"):
            _integer(getattr(self, field), field)
        if not isinstance(self.supports, tuple) or not all(
            isinstance(support, PieceRef) for support in self.supports
        ):
            raise DomainValidationError("supports", "must be a tuple of PieceRef", self.supports)


@dataclass(frozen=True, slots=True)
class PhysicalViolation:
    code: str
    reason: str
    field: str
    piece: PieceRef | None = None
    related_pieces: tuple[PieceRef, ...] = ()


@dataclass(frozen=True, slots=True)
class PhysicalValidationResult:
    valid: bool
    totals: CompositionTotals
    placements: tuple[Placement, ...]
    violations: tuple[PhysicalViolation, ...]


def _ref_key(ref: PieceRef) -> tuple[str, int]:
    return ref.cargo_item_id, ref.piece_index


def _placement_key(placement: Placement) -> tuple[object, ...]:
    return (
        *_ref_key(placement.piece),
        placement.container_index,
        placement.orientation.value,
        placement.x_mm,
        placement.y_mm,
        placement.z_mm,
        tuple(sorted(_ref_key(ref) for ref in placement.supports)),
    )


def _violation_key(violation: PhysicalViolation) -> tuple[object, ...]:
    return (
        _ref_key(violation.piece) if violation.piece else ("", 0),
        violation.code,
        violation.field,
        tuple(_ref_key(ref) for ref in violation.related_pieces),
        violation.reason,
    )


def _box(placement: Placement, dimensions: tuple[int, int, int]) -> tuple[tuple[int, int], ...]:
    return tuple(
        (origin, origin + extent)
        for origin, extent in zip(
            (placement.x_mm, placement.y_mm, placement.z_mm),
            dimensions,
        )
    )


def _overlap(first: tuple[int, int], second: tuple[int, int]) -> bool:
    return max(first[0], second[0]) < min(first[1], second[1])


def _covered(
    base: tuple[tuple[int, int], tuple[int, int]],
    contacts: list[tuple[tuple[int, int], tuple[int, int]]],
) -> bool:
    """Test exact union coverage of a rectangle using integral X/Y intervals."""
    (left, right), (bottom, top) = base
    boundaries = sorted(
        {left, right}
        | {max(left, x[0]) for x, _ in contacts}
        | {min(right, x[1]) for x, _ in contacts}
    )
    for x0, x1 in zip(boundaries, boundaries[1:]):
        if x0 >= x1 or x1 <= left or x0 >= right:
            continue
        reach = bottom
        for y0, y1 in sorted(
            (max(bottom, y[0]), min(top, y[1]))
            for x, y in contacts
            if x[0] <= x0 and x[1] >= x1
        ):
            if y0 > reach:
                break
            reach = max(reach, y1)
            if reach >= top:
                break
        if reach < top:
            return False
    return True


def _cycles(graph: dict[PieceRef, set[PieceRef]]) -> list[tuple[PieceRef, ...]]:
    """Iterative strongly connected components, including explicit self edges."""
    visited: set[PieceRef] = set()
    finished: list[PieceRef] = []
    for start in sorted(graph, key=_ref_key):
        if start in visited:
            continue
        visited.add(start)
        stack = [(start, iter(sorted(graph[start], key=_ref_key)))]
        while stack:
            node, edges = stack[-1]
            next_ref = next(edges, None)
            if next_ref is None:
                finished.append(node)
                stack.pop()
            elif next_ref not in visited:
                visited.add(next_ref)
                stack.append((next_ref, iter(sorted(graph[next_ref], key=_ref_key))))

    reversed_graph: dict[PieceRef, set[PieceRef]] = {ref: set() for ref in graph}
    for source, targets in graph.items():
        for target in targets:
            reversed_graph[target].add(source)
    visited.clear()
    cycles = []
    for start in reversed(finished):
        if start in visited:
            continue
        component: list[PieceRef] = []
        pending = [start]
        visited.add(start)
        while pending:
            node = pending.pop()
            component.append(node)
            for source in sorted(reversed_graph[node], key=_ref_key):
                if source not in visited:
                    visited.add(source)
                    pending.append(source)
        if len(component) > 1 or start in graph[start]:
            cycles.append(tuple(sorted(component, key=_ref_key)))
    return cycles


def validate_placements(
    composition: CompositionDraft, placements: tuple[Placement, ...]
) -> PhysicalValidationResult:
    """Report all safely assessable physical violations without changing the draft."""
    if not isinstance(composition, CompositionDraft):
        raise DomainValidationError("composition", "must be a CompositionDraft", composition)
    if not isinstance(placements, tuple) or not all(
        isinstance(placement, Placement) for placement in placements
    ):
        raise DomainValidationError("placements", "must be a tuple of Placement", placements)

    items = {item.id: item for item in composition.cargo_items}
    declared = {
        PieceRef(item.id, index)
        for item in composition.cargo_items
        for index in range(1, item.quantity + 1)
    }
    ordered = tuple(sorted(placements, key=_placement_key))
    by_ref: dict[PieceRef, Placement] = {}
    violations: list[PhysicalViolation] = []

    def add(
        code: str,
        reason: str,
        field: str,
        piece: PieceRef | None = None,
        related: tuple[PieceRef, ...] = (),
    ) -> None:
        violations.append(PhysicalViolation(code, reason, field, piece, related))

    for placement in ordered:
        piece = placement.piece
        if piece not in declared:
            add("unknown_piece", "Piece is not declared by the cargo types.", "piece", piece)
            continue
        if piece in by_ref:
            add("duplicate_placement", "Piece has more than one placement.", "piece", piece)
            continue
        by_ref[piece] = placement
        if placement.container_index != 1:
            add("unknown_container", "Only container 1 is available.", "container_index", piece)

    for piece in sorted(declared - by_ref.keys(), key=_ref_key):
        add("piece_unplaced", "Piece has no placement.", "placements", piece)

    maximum = composition.container_template.max_payload_g
    for piece in sorted(declared, key=_ref_key):
        if items[piece.cargo_item_id].unit_weight_g > maximum:
            add("piece_over_payload", "Piece exceeds container payload.", "unit_weight_g", piece)
    if composition.totals.total_weight_g > maximum:
        add("total_over_payload", "Declared pieces exceed container payload.", "total_weight_g")

    boxes: dict[PieceRef, tuple[tuple[int, int], ...]] = {}
    for piece, placement in by_ref.items():
        item = items[piece.cargo_item_id]
        if placement.orientation not in item.allowed_orientations:
            add("orientation_not_allowed", "Orientation is not allowed for this cargo.", "orientation", piece)
        dimensions = placement.orientation.dimensions(
            item.length_mm, item.width_mm, item.height_mm
        )
        box = _box(placement, dimensions)
        boxes[piece] = box
        for axis, extent, limit in zip(
            ("x_mm", "y_mm", "z_mm"),
            box,
            (
                composition.container_template.length_mm,
                composition.container_template.width_mm,
                composition.container_template.height_mm,
            ),
        ):
            if extent[0] < 0 or extent[1] > limit:
                add("out_of_bounds", "Piece is outside the container.", axis, piece)

    active: dict[PieceRef, tuple[tuple[int, int], ...]] = {}
    expiry: list[tuple[int, tuple[str, int], PieceRef]] = []
    for current in sorted(boxes, key=lambda ref: (boxes[ref][0][0], _ref_key(ref))):
        box = boxes[current]
        while expiry and expiry[0][0] <= box[0][0]:
            _, _, expired = heappop(expiry)
            del active[expired]
        for other, other_box in active.items():
            if (
                by_ref[other].container_index == by_ref[current].container_index
                and _overlap(other_box[1], box[1])
                and _overlap(other_box[2], box[2])
            ):
                first, second = sorted((other, current), key=_ref_key)
                add("collision", "Pieces overlap in three dimensions.", "placements", first, (second,))
        active[current] = box
        heappush(expiry, (box[0][1], _ref_key(current), current))

    graph: dict[PieceRef, set[PieceRef]] = {ref: set() for ref in by_ref}
    for piece, placement in by_ref.items():
        contacts: list[tuple[tuple[int, int], tuple[int, int]]] = []
        seen: set[PieceRef] = set()
        base = boxes[piece]
        for support in placement.supports:
            if support in seen:
                add("duplicate_support", "Support is listed more than once.", "supports", piece, (support,))
                continue
            seen.add(support)
            if support == piece:
                add("self_support", "Piece cannot support itself.", "supports", piece)
                graph[piece].add(piece)
                continue
            if support not in declared:
                add("unknown_support", "Support piece is not declared.", "supports", piece, (support,))
                continue
            if support not in by_ref:
                add("support_unplaced", "Support piece has no placement.", "supports", piece, (support,))
                continue
            graph[piece].add(support)
            below = by_ref[support]
            below_box = boxes[support]
            if (
                below.container_index != placement.container_index
                or below_box[2][1] != base[2][0]
                or not _overlap(below_box[0], base[0])
                or not _overlap(below_box[1], base[1])
            ):
                add("support_not_in_contact", "Support does not touch the piece base.", "supports", piece, (support,))
                continue
            lower_item = items[support.cargo_item_id]
            upper_item = items[piece.cargo_item_id]
            if not lower_item.allow_items_above or not upper_item.allow_items_below:
                add("stacking_forbidden", "Direct stacking is not allowed.", "supports", piece, (support,))
            contacts.append((below_box[0], below_box[1]))

        if placement.z_mm > 0 and not _covered((base[0], base[1]), contacts):
            add("insufficient_support", "Piece base is not fully supported.", "supports", piece)

    for component in _cycles(graph):
        add("support_cycle", "Support references contain a cycle.", "supports", component[0], component[1:])

    report = tuple(sorted(violations, key=_violation_key))
    return PhysicalValidationResult(
        valid=not report,
        totals=composition.totals,
        placements=tuple(by_ref[ref] for ref in sorted(by_ref, key=_ref_key)),
        violations=report,
    )
