"""FastAPI application factory."""

from __future__ import annotations

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from log3dloader.domain.errors import DomainValidationError

from .errors import domain_error_response, request_error_response
from .routes import router


def create_app() -> FastAPI:
    """Create the Log3DLoader API application."""

    app = FastAPI(
        title="Log3DLoader API",
        version="0.1.0",
        description="Independent API for cargo and container load planning.",
    )
    app.include_router(router)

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

    return app


app = create_app()
