"""HTTP request and response schemas for the Log3DLoader API."""

from __future__ import annotations

from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PlainSerializer, StrictInt, field_validator

from log3dloader.domain.orientation import Orientation


ExactDecimal = Annotated[
    Decimal,
    PlainSerializer(lambda value: format(value, "f"), return_type=str, when_used="json"),
]


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ContainerTemplateRequest(ApiModel):
    id: str = Field(min_length=1, max_length=100)
    length_cm: Decimal = Field(gt=0, le=1_000_000)
    width_cm: Decimal = Field(gt=0, le=1_000_000)
    height_cm: Decimal = Field(gt=0, le=1_000_000)
    max_payload_kg: Decimal = Field(ge=0, le=10_000_000)


class CargoItemRequest(ApiModel):
    id: str = Field(min_length=1, max_length=100)
    length_cm: Decimal = Field(gt=0, le=1_000_000)
    width_cm: Decimal = Field(gt=0, le=1_000_000)
    height_cm: Decimal = Field(gt=0, le=1_000_000)
    unit_weight_kg: Decimal = Field(ge=0, le=10_000_000)
    quantity: int = Field(ge=1, le=1_000_000)
    allowed_orientations: list[Orientation] = Field(min_length=1, max_length=6)
    allow_items_above: bool = False
    allow_items_below: bool = False
    loading_order: int = Field(ge=1, le=1_000_000)


class CompositionRequest(ApiModel):
    container_template: ContainerTemplateRequest
    cargo_items: list[CargoItemRequest] = Field(max_length=1000)

    @field_validator("cargo_items")
    @classmethod
    def require_unique_identifiers(
        cls,
        cargo_items: list[CargoItemRequest],
    ) -> list[CargoItemRequest]:
        identifiers = [item.id for item in cargo_items]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("cargo item identifiers must be unique")
        return cargo_items


class PlanCreateRequest(ApiModel):
    name: str = Field(min_length=1, max_length=100)
    composition: CompositionRequest


class PlanSaveRequest(ApiModel):
    composition: CompositionRequest
    expected_revision: int = Field(ge=1)


class PlanNameRequest(ApiModel):
    name: str = Field(min_length=1, max_length=100)


class PlanRenameRequest(PlanNameRequest):
    expected_revision: int = Field(ge=1)


class PieceRefRequest(ApiModel):
    cargo_item_id: str = Field(min_length=1, max_length=100)
    piece_index: StrictInt


class PlacementRequest(ApiModel):
    piece: PieceRefRequest
    container_index: StrictInt
    orientation: Orientation
    x_mm: StrictInt
    y_mm: StrictInt
    z_mm: StrictInt
    supports: list[PieceRefRequest] = Field(default_factory=list)


class PhysicalCompositionRequest(CompositionRequest):
    placements: list[PlacementRequest]


class UnloadingDependencyRequest(ApiModel):
    """Unload `piece` before `target`, independently of placement supports."""

    piece: PieceRefRequest
    target: PieceRefRequest


class UnloadingCompositionRequest(PhysicalCompositionRequest):
    dependencies: list[UnloadingDependencyRequest] = Field(
        description="Declared piece-to-piece unloading precedence, separate from placement supports."
    )


class ContainerTemplateResponse(ApiModel):
    id: str
    length_cm: ExactDecimal
    width_cm: ExactDecimal
    height_cm: ExactDecimal
    max_payload_kg: ExactDecimal


class OrientationDimensionsResponse(ApiModel):
    orientation: Orientation
    x_mm: int
    y_mm: int
    z_mm: int


class CargoItemResponse(ApiModel):
    id: str
    length_cm: ExactDecimal
    width_cm: ExactDecimal
    height_cm: ExactDecimal
    unit_weight_kg: ExactDecimal
    quantity: int
    allowed_orientations: list[Orientation]
    allow_items_above: bool
    allow_items_below: bool
    loading_order: int
    orientation_dimensions: list[OrientationDimensionsResponse]


class CompositionTotalsResponse(ApiModel):
    cargo_type_count: int
    piece_count: int
    total_weight_kg: ExactDecimal
    total_volume_cm3: ExactDecimal


class CompositionResponse(ApiModel):
    container_template: ContainerTemplateResponse
    cargo_items: list[CargoItemResponse]
    totals: CompositionTotalsResponse


class PlanResponse(ApiModel):
    id: str
    name: str
    composition: CompositionResponse
    revision: int
    created_at: str
    updated_at: str


class PieceRefResponse(ApiModel):
    cargo_item_id: str
    piece_index: int


class PlacementDimensionsResponse(ApiModel):
    x_mm: int
    y_mm: int
    z_mm: int


class PlacementResponse(ApiModel):
    piece: PieceRefResponse
    container_index: int
    orientation: Orientation
    x_mm: int
    y_mm: int
    z_mm: int
    supports: list[PieceRefResponse]
    dimensions: PlacementDimensionsResponse


class PhysicalViolationResponse(ApiModel):
    code: str
    reason: str
    field: str
    piece: PieceRefResponse | None
    related_pieces: list[PieceRefResponse]


class PhysicalCompositionResponse(CompositionResponse):
    valid: bool
    placements: list[PlacementResponse]
    violations: list[PhysicalViolationResponse]


class UnloadingGroupResponse(ApiModel):
    loading_order: int = Field(
        description="Stop group as declared; higher groups unload first, not a loading sequence."
    )
    pieces: list[PieceRefResponse]


class UnloadingViolationResponse(ApiModel):
    code: str
    reason: str
    field: str
    piece: PieceRefResponse | None
    related_pieces: list[PieceRefResponse]


class UnloadingCompositionResponse(CompositionResponse):
    """Stop-group precedence only; physical feasibility remains on validate-placements."""

    unloading_groups: list[UnloadingGroupResponse]
    coverage: Literal["complete", "partial"] = Field(
        description="Partial if any declared piece has no placement; no physical access is inferred."
    )
    valid: bool = Field(description="False when coverage is partial or an unloading violation exists.")
    violations: list[UnloadingViolationResponse]


class PackingCompositionRequest(CompositionRequest):
    """Composition input for the deterministic solver; no placements are sent."""


class PackedContainerResponse(ApiModel):
    index: int = Field(description="1-based copy of the container template.")
    total_weight_kg: ExactDecimal
    placements: list[PlacementResponse]


class OutsidePieceResponse(ApiModel):
    piece: PieceRefResponse
    code: str = Field(description="Stable diagnostic code, e.g. piece_outside_container.")


class ProofResponse(ApiModel):
    """Technical outcome of the deterministic exact-search attempt."""

    budget: StrictInt = Field(ge=0, description="Maximum explored configurations.")
    explored: StrictInt = Field(ge=0, description="Configurations explored by the search.")
    completed: bool = Field(description="True only when the minimum was demonstrated.")


class PackingCompositionResponse(CompositionResponse):
    """Deterministic packing result with an explicit optimality status."""

    containers: list[PackedContainerResponse]
    outside: list[OutsidePieceResponse]
    optimality: Literal["not_proven", "proven"] = Field(
        description=(
            '"proven" only when the exact search demonstrated the minimum '
            "container count within its deterministic budget; otherwise "
            '"not_proven", which never promises a minimum.'
        )
    )
    proof: ProofResponse


class HealthResponse(ApiModel):
    status: str
    version: str


class ApiErrorDetail(ApiModel):
    field: str
    code: str
    reason: str
    value: object | None = None


class ApiErrorResponse(ApiModel):
    error: str
    details: list[ApiErrorDetail]


class LoadPlanImportIssueResponse(ApiModel):
    sheet: str | None
    cell: str | None
    code: str
    reason: str


class LoadPlanImportErrorResponse(ApiModel):
    error: Literal["load_plan_import_failed"]
    details: list[LoadPlanImportIssueResponse]
