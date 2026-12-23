"""FastAPI application factory."""

from __future__ import annotations

from importlib.resources import files
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from log3dloader.domain.errors import DomainValidationError
from log3dloader.domain.importer import LoadPlanImportError

from .errors import domain_error_response, import_error_response, request_error_response
from .routes import router


def create_app() -> FastAPI:
    """Create the Log3DLoader API application."""

    app = FastAPI(
        title="Log3DLoader API",
        version="0.1.0",
        description="Independent API for cargo and container load planning.",
    )
    app.include_router(router)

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
