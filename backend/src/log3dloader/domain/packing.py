"""Deterministic packing: first-fit decreasing with an exact minimum proof.

Small loads (at most ``BENCHMARK_MAX_PIECES`` pieces) trigger an automatic
exact search that decides the minimum number of identical containers within a
deterministic budget of explored configurations. ``optimality`` is ``"proven"``
only when that minimum is demonstrated; every other case stays ``"not_proven"``
and keeps the SPEC 005 first-fit result. Duration is informational only.
"""

from __future__ import annotations

from dataclasses import dataclass

from .cargo import CargoItem
from .composition import CompositionDraft
from .errors import DomainValidationError
from .orientation import Orientation
from .physical import PieceRef, Placement, _covered, _overlap

OUTSIDE_CODE = "piece_outside_container"

#: Loads with at most this many total pieces enter the automatic exact mode.
BENCHMARK_MAX_PIECES = 12

#: Deterministic authoritative budget: maximum explored placements per proof.
EXACT_PROOF_BUDGET = 200_000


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
class ProofInfo:
    """Deterministic record of the exact minimum-container proof attempt.

    ``budget`` is the authoritative explored-configuration limit; ``explored``
    counts the configurations actually examined; ``completed`` is true only
    when the search demonstrated the minimum container count.
    """

    budget: int
    explored: int
    completed: bool


@dataclass(frozen=True, slots=True)
class PackingResult:
    """Deterministic packing outcome with an explicit optimality status."""

    containers: tuple[PackedContainer, ...]
    outside: tuple[UnplacedPiece, ...]
    optimality: str
    proof: ProofInfo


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


def _all_slots(boxes: tuple[_Box, ...], weight_g: int, item, piece: PieceRef,
               template, *, complete: bool = False):
    """Yield every feasible slot in canonical order.

    Each yield is one explored placement configuration for the exact search;
    the iteration order (orientations, then z0, x0 and y0 corners) is fully
    deterministic so repeated runs and permuted inputs agree.
    """
    length = template.length_mm
    width = template.width_mm
    height = template.height_mm
    if weight_g + item.unit_weight_g > template.max_payload_g:
        return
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
            # A supported piece may need to align with the *start* of a
            # support, not just the right edge of another box.
            x_origins = {0} | {box.x1 for box in boxes}
            if complete:
                x_origins.update(box.x0 for box in boxes)
            for x0 in sorted(x_origins):
                if x0 + dx > length:
                    continue
                y_origins = {0} | {box.y1 for box in boxes}
                if complete:
                    y_origins.update(box.y0 for box in boxes)
                for y0 in sorted(y_origins):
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
                    yield (x0, y0, z0, dx, dy, dz, orientation, supports)


def _slot(boxes: tuple[_Box, ...], weight_g: int, item, piece: PieceRef, template):
    """Return the first feasible (x, y, z, dx, dy, dz, orientation, supports)."""
    return next(_all_slots(boxes, weight_g, item, piece, template), None)


class _ProofBudgetExhausted(Exception):
    """Internal signal: the proof exceeded its explored-configuration budget."""


def _feasible(pieces, states: list[dict], template, budget: int,
              explored: list[int]) -> bool:
    """Backtracking feasibility of ``pieces`` inside the given containers.

    Containers are identical, so a piece may only enter container ``j`` when
    every container before it already holds a piece; relabelling any solution
    into that canonical order keeps the search complete. Each consumed slot is
    one explored configuration; exceeding ``budget`` aborts the whole proof.
    """
    if not pieces:
        return True
    # A valid supported placement can require smaller supports to be placed
    # before a larger piece. Enumerate every remaining next piece; fixed
    # volume order alone cannot establish infeasibility.
    for piece_index, (item, piece) in enumerate(pieces):
        for position, state in enumerate(states):
            if position > 0 and not states[position - 1]["boxes"]:
                break
            for slot in _all_slots(
                state["boxes"], state["weight_g"], item, piece, template,
                complete=True,
            ):
                if explored[0] >= budget:
                    raise _ProofBudgetExhausted
                explored[0] += 1
                x0, y0, z0, dx, dy, dz, orientation, supports = slot
                state["boxes"].append(_Box(
                    piece=piece,
                    orientation=orientation,
                    x0=x0, y0=y0, z0=z0,
                    x1=x0 + dx, y1=y0 + dy, z1=z0 + dz,
                    weight_g=item.unit_weight_g,
                    allows_above=item.allow_items_above,
                    supports=supports,
                ))
                state["weight_g"] += item.unit_weight_g
                remaining = pieces[:piece_index] + pieces[piece_index + 1:]
                if _feasible(remaining, states, template, budget, explored):
                    return True
                state["boxes"].pop()
                state["weight_g"] -= item.unit_weight_g
    return False


def _exact_minimum(pieces, template, upper_bound: int, budget: int):
    """Decide the smallest feasible container count within the budget.

    Returns ``(count, states, explored)``; ``count`` is ``None`` when the
    budget ran out before the minimum was demonstrated. Iterating upwards and
    stopping at the first feasible ``count`` proves every smaller count
    infeasible, because each earlier search completed without a solution.
    """
    explored = [0]
    total_volume = sum(item.unit_volume_mm3 for item, _ in pieces)
    total_weight = sum(item.unit_weight_g for item, _ in pieces)
    container_volume = template.length_mm * template.width_mm * template.height_mm
    try:
        for count in range(1, upper_bound + 1):
            # These necessary bounds prove infeasibility without enumerating
            # placements or spending any of the configuration budget.
            if (total_volume > count * container_volume
                    or total_weight > count * template.max_payload_g):
                continue
            states = [{"boxes": [], "weight_g": 0} for _ in range(count)]
            if _feasible(pieces, states, template, budget, explored):
                return count, states, explored[0]
    except _ProofBudgetExhausted:
        return None, None, explored[0]
    return None, None, explored[0]


def pack(composition: CompositionDraft, *, proof_budget: int | None = None) -> PackingResult:
    """Allocate every piece canonically and prove the minimum for small loads.

    The SPEC 005 first-fit decreasing result is always computed. Loads with at
    most ``BENCHMARK_MAX_PIECES`` pieces additionally run an automatic exact
    search within ``proof_budget`` (default ``EXACT_PROOF_BUDGET``) explored
    configurations; ``optimality`` is ``"proven"`` only when that search
    demonstrates the minimum container count, and the returned distribution
    then comes from the exact search. Every other case keeps the first-fit
    result with ``"not_proven"``; duration is never a decision criterion.
    """
    if not isinstance(composition, CompositionDraft):
        raise DomainValidationError("composition", "must be a CompositionDraft", composition)
    template = composition.container_template
    budget = EXACT_PROOF_BUDGET if proof_budget is None else proof_budget
    if type(budget) is not int or budget < 0:
        raise DomainValidationError(
            "proof_budget", "must be a non-negative integer", budget
        )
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
    def containers_from(entries: list[dict]) -> tuple[PackedContainer, ...]:
        return tuple(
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
            for index, entry in enumerate(entries)
            if entry["boxes"]
        )

    first_fit = containers_from(state)
    total_pieces = sum(item.quantity for item in composition.cargo_items)
    if not 0 < total_pieces <= BENCHMARK_MAX_PIECES or not first_fit:
        return PackingResult(
            containers=first_fit,
            outside=tuple(outside),
            optimality="not_proven",
            proof=ProofInfo(budget=budget, explored=0, completed=False),
        )
    outside_refs = {unplaced.placement.piece for unplaced in outside}
    placeable = [
        (item, piece)
        for item, piece in _pieces(composition)
        if piece not in outside_refs
    ]
    if not placeable:
        return PackingResult(
            containers=first_fit,
            outside=tuple(outside),
            optimality="not_proven",
            proof=ProofInfo(budget=budget, explored=0, completed=False),
        )
    count, states, explored = _exact_minimum(
        placeable, template, len(first_fit), budget
    )
    if count is None:
        # The budget ran out: keep the feasible first-fit result and report
        # the explicit, incomplete proof attempt.
        return PackingResult(
            containers=first_fit,
            outside=tuple(outside),
            optimality="not_proven",
            proof=ProofInfo(budget=budget, explored=explored, completed=False),
        )
    return PackingResult(
        containers=containers_from(states),
        outside=tuple(outside),
        optimality="proven",
        proof=ProofInfo(budget=budget, explored=explored, completed=True),
    )
