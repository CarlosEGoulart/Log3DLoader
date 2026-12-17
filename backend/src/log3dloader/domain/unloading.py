"""Deterministic unloading dependencies by stop group, without physical simulation."""

from __future__ import annotations

from dataclasses import dataclass

from .composition import CompositionDraft
from .errors import DomainValidationError
from .physical import PieceRef, Placement, _cycles


@dataclass(frozen=True, slots=True)
class UnloadingDependency:
    """The first piece must be unloaded before the target piece."""

    piece: PieceRef
    target: PieceRef

    def __post_init__(self) -> None:
        if not isinstance(self.piece, PieceRef):
            raise DomainValidationError("piece", "must be a PieceRef", self.piece)
        if not isinstance(self.target, PieceRef):
            raise DomainValidationError("target", "must be a PieceRef", self.target)


@dataclass(frozen=True, slots=True)
class UnloadingGroup:
    loading_order: int
    pieces: tuple[PieceRef, ...]


@dataclass(frozen=True, slots=True)
class UnloadingViolation:
    code: str
    reason: str
    field: str
    piece: PieceRef | None = None
    related_pieces: tuple[PieceRef, ...] = ()


@dataclass(frozen=True, slots=True)
class UnloadingValidationResult:
    unloading_groups: tuple[UnloadingGroup, ...]
    coverage: str
    valid: bool
    violations: tuple[UnloadingViolation, ...]


def _ref_key(ref: PieceRef) -> tuple[str, int]:
    return ref.cargo_item_id, ref.piece_index


def _violation_key(violation: UnloadingViolation) -> tuple[object, ...]:
    return (
        _ref_key(violation.piece) if violation.piece else ("", 0),
        violation.code,
        violation.field,
        tuple(map(_ref_key, violation.related_pieces)),
        violation.reason,
    )


def validate_unloading(
    composition: CompositionDraft,
    placements: tuple[Placement, ...],
    dependencies: tuple[UnloadingDependency, ...] = (),
) -> UnloadingValidationResult:
    """Evaluate known precedence edges; missing placements limit physical coverage."""
    if not isinstance(composition, CompositionDraft):
        raise DomainValidationError("composition", "must be a CompositionDraft", composition)
    if not isinstance(placements, tuple) or not all(
        isinstance(placement, Placement) for placement in placements
    ):
        raise DomainValidationError("placements", "must be a tuple of Placement", placements)
    if not isinstance(dependencies, tuple) or not all(
        isinstance(dependency, UnloadingDependency) for dependency in dependencies
    ):
        raise DomainValidationError(
            "dependencies", "must be a tuple of UnloadingDependency", dependencies
        )

    groups: dict[int, list[PieceRef]] = {}
    orders: dict[PieceRef, int] = {}
    for item in composition.cargo_items:
        for index in range(1, item.quantity + 1):
            piece = PieceRef(item.id, index)
            orders[piece] = item.loading_order
            groups.setdefault(item.loading_order, []).append(piece)

    unloading_groups = tuple(
        UnloadingGroup(order, tuple(sorted(groups[order], key=_ref_key)))
        for order in sorted(groups, reverse=True)
    )
    violations: list[UnloadingViolation] = []
    graph: dict[PieceRef, set[PieceRef]] = {piece: set() for piece in orders}
    # The same edge can arise from both sources. Track each source for diagnostics,
    # while storing the precedence only once in the cycle graph.
    known_edges: set[tuple[PieceRef, PieceRef, str]] = set()

    def add(
        code: str,
        reason: str,
        field: str,
        piece: PieceRef,
        related: tuple[PieceRef, ...] = (),
    ) -> None:
        violations.append(UnloadingViolation(code, reason, field, piece, related))

    def edge(piece: PieceRef, target: PieceRef, field: str) -> None:
        key = piece, target, field
        if key in known_edges:
            return
        known_edges.add(key)
        if piece not in orders or target not in orders:
            code = "unknown_support" if field == "supports" else "unknown_dependency_piece"
            add(code, "Referenced piece is not declared.", field, piece, (target,))
            return
        if piece == target:
            code = "self_support" if field == "supports" else "self_dependency"
            add(code, "Piece cannot depend on itself.", field, piece, (target,))
            return
        graph[piece].add(target)
        if orders[piece] < orders[target]:
            add(
                "group_order_conflict",
                "Source group must be at least the target group to unload first.",
                field,
                piece,
                (target,),
            )

    seen_placements: set[PieceRef] = set()
    for placement in sorted(
        placements, key=lambda value: (
            _ref_key(value.piece),
            value.container_index,
            value.orientation.value,
            value.x_mm,
            value.y_mm,
            value.z_mm,
            tuple(sorted(map(_ref_key, value.supports))),
        ),
    ):
        piece = placement.piece
        if piece not in orders:
            add("unknown_placement_piece", "Placement piece is not declared.", "placements", piece)
            continue
        if piece in seen_placements:
            add("duplicate_placement", "Piece has more than one placement.", "placements", piece)
        seen_placements.add(piece)
        for support in placement.supports:
            edge(piece, support, "supports")

    for dependency in sorted(
        dependencies, key=lambda value: (_ref_key(value.piece), _ref_key(value.target))
    ):
        edge(dependency.piece, dependency.target, "dependencies")

    for cycle in _cycles(graph):
        members = set(cycle)
        has_declared_edge = any(
            (source, target, "dependencies") in known_edges
            for source in cycle
            for target in graph[source] & members
        )
        add(
            "unloading_cycle",
            "Unloading dependencies contain a cycle.",
            "dependencies" if has_declared_edge else "supports",
            cycle[0],
            cycle[1:],
        )

    coverage = "complete" if len(seen_placements) == len(orders) else "partial"
    report = tuple(sorted(violations, key=_violation_key))
    return UnloadingValidationResult(
        unloading_groups=unloading_groups,
        coverage=coverage,
        valid=coverage == "complete" and not report,
        violations=report,
    )
