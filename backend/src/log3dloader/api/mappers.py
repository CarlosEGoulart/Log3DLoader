"""Mapping between HTTP schemas and the domain model."""

from __future__ import annotations

from log3dloader.domain.cargo import CargoItem
from log3dloader.domain.composition import CompositionDraft
from log3dloader.domain.container import ContainerTemplate
from log3dloader.domain.errors import DomainValidationError
from log3dloader.domain.orientation import Orientation
from log3dloader.domain.packing import PackingResult
from log3dloader.domain.physical import (
    PhysicalValidationResult,
    PieceRef,
    Placement,
)
from log3dloader.domain.unloading import (
    UnloadingDependency,
    UnloadingValidationResult,
)
from log3dloader.domain.units import (
    centimeters_to_millimeters,
    cubic_millimeters_to_cubic_centimeters,
    grams_to_kilograms,
    kilograms_to_grams,
    millimeters_to_centimeters,
)

from .schemas import (
    CargoItemRequest,
    CargoItemResponse,
    CompositionRequest,
    CompositionResponse,
    CompositionTotalsResponse,
    ContainerTemplateRequest,
    ContainerTemplateResponse,
    OrientationDimensionsResponse,
    OutsidePieceResponse,
    PackedContainerResponse,
    PackingCompositionResponse,
    PhysicalCompositionResponse,
    PhysicalViolationResponse,
    PieceRefRequest,
    PieceRefResponse,
    PlacementDimensionsResponse,
    PlacementRequest,
    PlacementResponse,
    ProofResponse,
    UnloadingCompositionResponse,
    UnloadingDependencyRequest,
    UnloadingGroupResponse,
    UnloadingViolationResponse,
)


def template_to_domain(request: ContainerTemplateRequest) -> ContainerTemplate:
    """Convert an API container template into a domain entity."""

    return ContainerTemplate(
        id=request.id,
        length_mm=centimeters_to_millimeters(request.length_cm, field="length_cm"),
        width_mm=centimeters_to_millimeters(request.width_cm, field="width_cm"),
        height_mm=centimeters_to_millimeters(request.height_cm, field="height_cm"),
        max_payload_g=kilograms_to_grams(
            request.max_payload_kg,
            field="max_payload_kg",
        ),
    )

def cargo_to_domain(request: CargoItemRequest) -> CargoItem:
    """Convert an API cargo item into a domain entity."""

    return CargoItem(
        id=request.id,
        length_mm=centimeters_to_millimeters(request.length_cm, field="length_cm"),
        width_mm=centimeters_to_millimeters(request.width_cm, field="width_cm"),
        height_mm=centimeters_to_millimeters(request.height_cm, field="height_cm"),
        unit_weight_g=kilograms_to_grams(request.unit_weight_kg, field="unit_weight_kg"),
        quantity=request.quantity,
        allowed_orientations=frozenset(request.allowed_orientations),
        allow_items_above=request.allow_items_above,
        allow_items_below=request.allow_items_below,
        loading_order=request.loading_order,
    )


def composition_to_domain(request: CompositionRequest) -> CompositionDraft:
    """Convert an API composition request into a domain aggregate."""

    try:
        template = template_to_domain(request.container_template)
    except DomainValidationError as error:
        raise DomainValidationError(
            f"container_template.{error.field}", error.reason, error.value, error.code
        ) from error
    items = []
    for index, item in enumerate(request.cargo_items):
        try:
            items.append(cargo_to_domain(item))
        except DomainValidationError as error:
            raise DomainValidationError(
                f"cargo_items.{index}.{error.field}", error.reason, error.value, error.code
            ) from error
    return CompositionDraft(container_template=template, cargo_items=tuple(items))


def template_to_response(template: ContainerTemplate) -> ContainerTemplateResponse:
    """Convert a domain container template into its API representation."""

    return ContainerTemplateResponse(
        id=template.id,
        length_cm=millimeters_to_centimeters(template.length_mm),
        width_cm=millimeters_to_centimeters(template.width_mm),
        height_cm=millimeters_to_centimeters(template.height_mm),
        max_payload_kg=grams_to_kilograms(template.max_payload_g),
    )


def cargo_to_response(item: CargoItem) -> CargoItemResponse:
    """Convert a domain cargo item into its API representation."""

    orientations = [orientation for orientation in Orientation if orientation in item.allowed_orientations]
    return CargoItemResponse(
        id=item.id,
        length_cm=millimeters_to_centimeters(item.length_mm),
        width_cm=millimeters_to_centimeters(item.width_mm),
        height_cm=millimeters_to_centimeters(item.height_mm),
        unit_weight_kg=grams_to_kilograms(item.unit_weight_g),
        quantity=item.quantity,
        allowed_orientations=orientations,
        allow_items_above=item.allow_items_above,
        allow_items_below=item.allow_items_below,
        loading_order=item.loading_order,
        orientation_dimensions=[
            OrientationDimensionsResponse(
                orientation=orientation,
                x_mm=dimensions[0],
                y_mm=dimensions[1],
                z_mm=dimensions[2],
            )
            for orientation in orientations
            for dimensions in (orientation.dimensions(item.length_mm, item.width_mm, item.height_mm),)
        ],
    )


def composition_to_response(composition: CompositionDraft) -> CompositionResponse:
    """Convert a domain composition into its API representation."""

    totals = composition.totals
    return CompositionResponse(
        container_template=template_to_response(composition.container_template),
        cargo_items=[cargo_to_response(item) for item in composition.cargo_items],
        totals=CompositionTotalsResponse(
            cargo_type_count=totals.cargo_type_count,
            piece_count=totals.piece_count,
            total_weight_kg=grams_to_kilograms(totals.total_weight_g),
            total_volume_cm3=cubic_millimeters_to_cubic_centimeters(totals.total_volume_mm3),
        ),
    )


def piece_ref_to_domain(request: PieceRefRequest) -> PieceRef:
    """Convert a structured piece reference into its immutable domain identity."""

    return PieceRef(cargo_item_id=request.cargo_item_id, piece_index=request.piece_index)


def placements_to_domain(requests: list[PlacementRequest]) -> tuple[Placement, ...]:
    """Convert validated HTTP placements, preserving nested error paths."""

    placements = []
    for index, request in enumerate(requests):
        try:
            piece = piece_ref_to_domain(request.piece)
        except DomainValidationError as error:
            raise DomainValidationError(
                f"placements.{index}.piece.{error.field}", error.reason, error.value, error.code
            ) from error
        supports = []
        for support_index, reference in enumerate(request.supports):
            try:
                supports.append(piece_ref_to_domain(reference))
            except DomainValidationError as error:
                raise DomainValidationError(
                    f"placements.{index}.supports.{support_index}.{error.field}",
                    error.reason, error.value, error.code,
                ) from error
        placements.append(
            Placement(
                piece=piece,
                container_index=request.container_index,
                orientation=request.orientation,
                x_mm=request.x_mm,
                y_mm=request.y_mm,
                z_mm=request.z_mm,
                supports=tuple(supports),
            )
        )
    return tuple(placements)


def dependencies_to_domain(
    requests: list[UnloadingDependencyRequest],
) -> tuple[UnloadingDependency, ...]:
    """Convert declared pairs separately from supports, retaining nested paths."""
    dependencies = []
    for index, request in enumerate(requests):
        try:
            source = piece_ref_to_domain(request.piece)
        except DomainValidationError as error:
            raise DomainValidationError(
                f"dependencies.{index}.piece.{error.field}",
                error.reason, error.value, error.code,
            ) from error
        try:
            target = piece_ref_to_domain(request.target)
        except DomainValidationError as error:
            raise DomainValidationError(
                f"dependencies.{index}.target.{error.field}",
                error.reason, error.value, error.code,
            ) from error
        dependencies.append(UnloadingDependency(piece=source, target=target))
    return tuple(dependencies)


def piece_ref_to_response(reference: PieceRef) -> PieceRefResponse:
    return PieceRefResponse(
        cargo_item_id=reference.cargo_item_id, piece_index=reference.piece_index
    )


def physical_to_response(
    composition: CompositionDraft, report: PhysicalValidationResult
) -> PhysicalCompositionResponse:
    """Serialize canonical domain output using the existing exact-unit conversions."""

    base = composition_to_response(composition)
    items = {item.id: item for item in composition.cargo_items}
    placements = []
    for placement in report.placements:
        item = items[placement.piece.cargo_item_id]
        x, y, z = placement.orientation.dimensions(
            item.length_mm, item.width_mm, item.height_mm
        )
        placements.append(
            PlacementResponse(
                piece=piece_ref_to_response(placement.piece),
                container_index=placement.container_index,
                orientation=placement.orientation,
                x_mm=placement.x_mm,
                y_mm=placement.y_mm,
                z_mm=placement.z_mm,
                supports=[
                    piece_ref_to_response(ref)
                    for ref in sorted(
                        placement.supports,
                        key=lambda ref: (ref.cargo_item_id, ref.piece_index),
                    )
                ],
                dimensions=PlacementDimensionsResponse(x_mm=x, y_mm=y, z_mm=z),
            )
        )
    violations = []
    for violation in report.violations:
        prefix = (
            f"placements[{violation.piece.cargo_item_id}:{violation.piece.piece_index}]"
            if violation.piece else ""
        )
        if violation.field == "total_weight_g":
            field = "totals.total_weight_kg"
        elif violation.field == "unit_weight_g" and violation.piece:
            field = f"cargo_items[{violation.piece.cargo_item_id}].unit_weight_kg"
        elif violation.field in ("placements", "piece"):
            field = prefix
        else:
            field = f"{prefix}.{violation.field}" if prefix else violation.field
        violations.append(
            PhysicalViolationResponse(
                code=violation.code,
                reason=violation.reason,
                field=field,
                piece=piece_ref_to_response(violation.piece) if violation.piece else None,
                related_pieces=[piece_ref_to_response(ref) for ref in violation.related_pieces],
            )
        )
    return PhysicalCompositionResponse(
        **base.model_dump(),
        valid=report.valid,
        placements=placements,
        violations=violations,
    )


def unloading_to_response(
    composition: CompositionDraft, report: UnloadingValidationResult
) -> UnloadingCompositionResponse:
    """Serialize the declared group order and only the unloading diagnostics."""
    base = composition_to_response(composition)
    violations = []
    for violation in report.violations:
        field = violation.field
        if violation.piece:
            reference = f"{violation.piece.cargo_item_id}:{violation.piece.piece_index}"
            field = (
                f"placements[{reference}].supports"
                if violation.field == "supports"
                else f"{violation.field}[{reference}]"
            )
        violations.append(
            UnloadingViolationResponse(
                code=violation.code,
                reason=violation.reason,
                field=field,
                piece=piece_ref_to_response(violation.piece) if violation.piece else None,
                related_pieces=[piece_ref_to_response(ref) for ref in violation.related_pieces],
            )
        )
    return UnloadingCompositionResponse(
        **base.model_dump(),
        unloading_groups=[
            UnloadingGroupResponse(
                loading_order=group.loading_order,
                pieces=[piece_ref_to_response(ref) for ref in group.pieces],
            )
            for group in report.unloading_groups
        ],
        coverage=report.coverage,
        valid=report.valid,
        violations=violations,
    )


def packing_placement_to_response(
    item: CargoItem, placement: Placement
) -> PlacementResponse:
    """Serialize one solver placement with exact orientation dimensions."""
    x, y, z = placement.orientation.dimensions(
        item.length_mm, item.width_mm, item.height_mm
    )
    return PlacementResponse(
        piece=piece_ref_to_response(placement.piece),
        container_index=placement.container_index,
        orientation=placement.orientation,
        x_mm=placement.x_mm,
        y_mm=placement.y_mm,
        z_mm=placement.z_mm,
        supports=[
            piece_ref_to_response(ref)
            for ref in sorted(
                placement.supports,
                key=lambda ref: (ref.cargo_item_id, ref.piece_index),
            )
        ],
        dimensions=PlacementDimensionsResponse(x_mm=x, y_mm=y, z_mm=z),
    )


def packing_to_response(
    composition: CompositionDraft, report: PackingResult
) -> PackingCompositionResponse:
    """Serialize the solver distribution and authoritative proof outcome."""
    base = composition_to_response(composition)
    items = {item.id: item for item in composition.cargo_items}
    return PackingCompositionResponse(
        **base.model_dump(),
        containers=[
            PackedContainerResponse(
                index=container.index,
                total_weight_kg=grams_to_kilograms(container.total_weight_g),
                placements=[
                    packing_placement_to_response(
                        items[placement.piece.cargo_item_id], placement
                    )
                    for placement in container.placements
                ],
            )
            for container in report.containers
        ],
        outside=[
            OutsidePieceResponse(
                piece=piece_ref_to_response(unplaced.placement.piece),
                code=unplaced.code,
            )
            for unplaced in report.outside
        ],
        optimality=report.optimality,
        proof=ProofResponse(
            budget=report.proof.budget,
            explored=report.proof.explored,
            completed=report.proof.completed,
        ),
    )
