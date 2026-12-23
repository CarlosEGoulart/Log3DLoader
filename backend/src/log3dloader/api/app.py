"""FastAPI application factory."""

from __future__ import annotations

import os
from importlib.resources import files
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from log3dloader.domain.errors import DomainValidationError
from log3dloader.domain.importer import LoadPlanImportError
from log3dloader.storage.plans import PlanConflict, PlanInvalidName, PlanNotFound

from .errors import domain_error_response, import_error_response, request_error_response
from .plans import router as plans_router
from .routes import router


def create_app(*, database_path: str | Path | None = None) -> FastAPI:
    """Create the Log3DLoader API application."""

    data_directory = Path(
        os.environ.get("LOG3DLOADER_DATA_DIR")
        or Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "share")
        / "Log3DLoader"
    )
    app = FastAPI(
        title="Log3DLoader API",
        version="0.1.0",
        description="Independent API for cargo and container load planning.",
    )
    app.state.database_path = Path(database_path) if database_path is not None else (
        data_directory / "plans.sqlite3"
    )
    app.include_router(router)
    app.include_router(plans_router)

    @app.exception_handler(PlanNotFound)
    async def handle_plan_not_found(
        _request: Request, _error: PlanNotFound
    ) -> JSONResponse:
        return JSONResponse(
            status_code=404,
            content={"error": "plan_not_found", "details": [
                {"field": "plan_id", "code": "not_found",
                 "reason": "Plan does not exist.", "value": None}
            ]},
        )

    @app.exception_handler(PlanConflict)
    async def handle_plan_conflict(
        _request: Request, error: PlanConflict
    ) -> JSONResponse:
        return JSONResponse(
            status_code=409,
            content={"error": "plan_conflict", "details": [
                {"field": "plan", "code": "conflict",
                 "reason": str(error), "value": None}
            ]},
        )

    @app.exception_handler(PlanInvalidName)
    async def handle_plan_value_error(
        _request: Request, error: PlanInvalidName
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"error": "plan_validation_failed", "details": [
                {"field": "name", "code": "invalid_name",
                 "reason": str(error), "value": None}
            ]},
        )

    @app.exception_handler(LoadPlanImportError)
    async def handle_import_error(
        _request: Request,
        error: LoadPlanImportError,
    ) -> JSONResponse:
        return import_error_response(error)

    @app.exception_handler(DomainValidationError)
    async def handle_domain_error(
        _request: Request,
        error: DomainValidationError,
    ) -> JSONResponse:
        return domain_error_response(error)

    @app.exception_handler(RequestValidationError)
    async def handle_request_error(
        _request: Request,
        error: RequestValidationError,
    ) -> JSONResponse:
        return request_error_response(error)

    packaged = files("log3dloader").joinpath("web")
    source_dist = Path(__file__).resolve().parents[4] / "frontend" / "dist"
    web = Path(str(packaged)) if packaged.is_dir() else source_dist
    if (web / "index.html").is_file():
        app.mount("/", StaticFiles(directory=web, html=True), name="frontend")

    return app


app = create_app()
