from collections.abc import AsyncIterator, Awaitable, Callable, Iterator, Mapping, Sequence
from contextlib import asynccontextmanager
from enum import StrEnum

from fastapi import APIRouter, FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from prometheus_fastapi_instrumentator import Instrumentator

from shared.application.exceptions import ApplicationError, ApplicationErrorCode
from shared.domain.exceptions import DomainError, DomainErrorCode
from shared.infrastructure.config import get_config
from shared.infrastructure.db import get_engine
from shared.infrastructure.observability import configure_tracing

ERROR_STATUS: dict[StrEnum, int] = {
    ApplicationErrorCode.APPLICATION_ERROR: status.HTTP_400_BAD_REQUEST,
    ApplicationErrorCode.NOT_FOUND: status.HTTP_404_NOT_FOUND,
    ApplicationErrorCode.FORBIDDEN: status.HTTP_403_FORBIDDEN,
    ApplicationErrorCode.CONFLICT: status.HTTP_409_CONFLICT,
    ApplicationErrorCode.UNAUTHORIZED: status.HTTP_401_UNAUTHORIZED,
    ApplicationErrorCode.TOO_MANY_REQUESTS: status.HTTP_429_TOO_MANY_REQUESTS,
    ApplicationErrorCode.UNAVAILABLE: status.HTTP_502_BAD_GATEWAY,
    DomainErrorCode.DOMAIN_ERROR: status.HTTP_400_BAD_REQUEST,
    DomainErrorCode.VALIDATION_ERROR: status.HTTP_422_UNPROCESSABLE_ENTITY,
}


def _subclasses(cls: type) -> Iterator[type]:
    yield cls
    for sub in cls.__subclasses__():
        yield from _subclasses(sub)


def _check_complete(statuses: Mapping[StrEnum, int]) -> None:
    """Every error code must map to an HTTP status, or the app refuses to boot."""
    codes = {cls.code for base in (ApplicationError, DomainError) for cls in _subclasses(base)}
    if unmapped := codes - statuses.keys():
        raise RuntimeError(f"Unmapped error codes: {unmapped}")


def create_app(
    *,
    api_routers: Sequence[APIRouter],
    root_routers: Sequence[APIRouter] = (),
    error_statuses: Sequence[Mapping[StrEnum, int]] = (),
    on_startup: Sequence[Callable[[], Awaitable[None]]] = (),
) -> FastAPI:
    """Build the app from module parts. Module wiring lives in main.py."""

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        for start in on_startup:
            await start()
        yield
        await get_engine().dispose()

    app = FastAPI(title="MedVoice", debug=get_config().DEBUG, lifespan=lifespan)
    for router in api_routers:
        app.include_router(router, prefix="/api/v1")
    for router in root_routers:
        app.include_router(router)

    @app.get("/api/health")
    async def health() -> dict[str, str]:
        return {"status": "online"}

    statuses = dict(ERROR_STATUS)
    for module_status in error_statuses:
        statuses.update(module_status)
    _check_complete(statuses)

    async def render(request: Request, exc: ApplicationError | DomainError) -> JSONResponse:
        return JSONResponse({"error": {"code": exc.code, "extra": exc.extra}}, statuses[exc.code])

    app.add_exception_handler(ApplicationError, render)  # type: ignore[arg-type]
    app.add_exception_handler(DomainError, render)  # type: ignore[arg-type]

    # The desktop app has its own origin. Safe with "*": the token is a header, not a cookie.
    app.add_middleware(
        CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"]
    )
    # A summary takes a minute on purpose and would look like a slow server; its failures are logged.
    Instrumentator(excluded_handlers=["/api/v1/asr/summary"]).instrument(app)
    configure_tracing(app, get_engine())
    return app
