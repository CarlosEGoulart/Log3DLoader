"""Mapping between HTTP schemas and the domain model."""

from __future__ import annotations

from log3dloader.domain.cargo import CargoItem
from log3dloader.domain.composition import CompositionDraft
from log3dloader.domain.container import ContainerTemplate
from log3dloader.domain.errors import DomainValidationError
from log3dloader.domain.orientation import Orientation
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
