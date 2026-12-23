"""Versioned API routes."""

from __future__ import annotations

from fastapi import APIRouter, File, UploadFile
from fastapi.responses import Response

from log3dloader import __version__
from log3dloader.domain.errors import DomainValidationError
from log3dloader.domain.export import build_load_plan
from log3dloader.domain.importer import MAX_UPLOAD_BYTES, import_load_plan
from log3dloader.domain.packing import pack
from log3dloader.domain.physical import validate_placements
from log3dloader.domain.unloading import validate_unloading

from .mappers import (
    composition_to_domain,
    composition_to_response,
    dependencies_to_domain,
    packing_to_response,
    physical_to_response,
    placements_to_domain,
    template_to_domain,
    template_to_response,
    unloading_to_response,
)
from .schemas import (
    ApiErrorResponse,
    CompositionRequest,
    CompositionResponse,
    ContainerTemplateRequest,
    ContainerTemplateResponse,
    HealthResponse,
    LoadPlanImportErrorResponse,
    PackingCompositionRequest,
    PackingCompositionResponse,
    PhysicalCompositionRequest,
    PhysicalCompositionResponse,
    UnloadingCompositionRequest,
    UnloadingCompositionResponse,
)


router = APIRouter(prefix="/api/v1")
XLSX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("/health", response_model=HealthResponse, tags=["system"])
def health() -> HealthResponse:
    """Return the API readiness state."""

    return HealthResponse(status="ok", version=__version__)


@router.post(
    "/container-templates/validate",
    response_model=ContainerTemplateResponse,
    responses={422: {"model": ApiErrorResponse}},
    tags=["containers"],
)
def validate_container_template(request: ContainerTemplateRequest) -> ContainerTemplateResponse:
    """Validate and canonicalize one container template."""

    try:
        template = template_to_domain(request)
    except DomainValidationError as error:
        raise error from None
    return template_to_response(template)


@router.post(
    "/compositions/validate",
    response_model=CompositionResponse,
    responses={422: {"model": ApiErrorResponse}},
    tags=["compositions"],
)
def validate_composition(request: CompositionRequest) -> CompositionResponse:
    """Validate and canonicalize an initial composition."""

    try:
        composition = composition_to_domain(request)
    except DomainValidationError as error:
        raise error from None
    return composition_to_response(composition)


@router.post(
    "/compositions/export",
    response_class=Response,
    responses={
        200: {
            "description": "Download the load-plan workbook.",
            "content": {XLSX_MEDIA_TYPE: {"schema": {"type": "string", "format": "binary"}}},
        },
        422: {"model": ApiErrorResponse},
    },
    tags=["compositions"],
)
def export_composition(request: CompositionRequest) -> Response:
    """Export the validated manual composition as a deterministic XLSX attachment."""

    workbook = build_load_plan(composition_to_domain(request))
    return Response(
        content=workbook.content,
        media_type=XLSX_MEDIA_TYPE,
        headers={"Content-Disposition": f'attachment; filename="{workbook.filename}"'},
    )


@router.post(
    "/compositions/import/preview",
    response_model=CompositionResponse,
    responses={
        413: {
            "model": LoadPlanImportErrorResponse,
            "description": "Upload exceeds 5 MiB or XLSX expands beyond 50 MiB.",
        },
        422: {
            "model": LoadPlanImportErrorResponse,
            "description": "Invalid XLSX structure or cells; missing multipart file also returns 422.",
        },
    },
    tags=["compositions"],
)
async def preview_imported_composition(
    file: UploadFile = File(...),
) -> CompositionResponse:
    """Preview a multipart XLSX (5 MiB upload, 50 MiB expanded, 1,000 cargo rows).

    Never persist or apply it: the client explicitly applies the returned
    container and cargo items only after a successful preview.
    """

    try:
        # Read at most one byte beyond the limit; the importer emits the
        # structured file_too_large diagnostic without parsing the archive.
        content = await file.read(MAX_UPLOAD_BYTES + 1)
        return composition_to_response(import_load_plan(content))
    finally:
        await file.close()


@router.post(
    "/compositions/validate-placements",
    response_model=PhysicalCompositionResponse,
    responses={422: {"model": ApiErrorResponse}},
    tags=["compositions"],
)
def validate_physical_composition(
    request: PhysicalCompositionRequest,
) -> PhysicalCompositionResponse:
    """Validate an explicit piece-level placement without solving an arrangement."""

    composition = composition_to_domain(request)
    placements = placements_to_domain(request.placements)
    return physical_to_response(
        composition, validate_placements(composition, placements)
    )


@router.post(
    "/compositions/validate-unloading",
    response_model=UnloadingCompositionResponse,
    responses={422: {"model": ApiErrorResponse}},
    tags=["compositions"],
)
def validate_unloading_composition(
    request: UnloadingCompositionRequest,
) -> UnloadingCompositionResponse:
    """Validate declared unloading precedence, without asserting physical accessibility."""
    composition = composition_to_domain(request)
    placements = placements_to_domain(request.placements)
    dependencies = dependencies_to_domain(request.dependencies)
    return unloading_to_response(
        composition, validate_unloading(composition, placements, dependencies)
    )


@router.post(
    "/compositions/pack",
    response_model=PackingCompositionResponse,
    responses={422: {"model": ApiErrorResponse}},
    tags=["compositions"],
)
def pack_composition(request: PackingCompositionRequest) -> PackingCompositionResponse:
    """Allocate every piece deterministically; optimality is never claimed proven."""
    composition = composition_to_domain(request)
    return packing_to_response(composition, pack(composition))
