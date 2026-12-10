from contextlib import asynccontextmanager
import logging
from pathlib import Path
import time
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from app.api.routes import employees, health
from app.core.config import get_settings
from app.core.exceptions import DuplicateEmailError, EmployeeNotFoundError
from app.core.logging_config import configure_logging
from app.db.base import Base
from app.db.session import engine
import app.models  # noqa: F401 - ensures ORM models are registered on Base.metadata

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()


def init_db() -> None:
    """Create database tables if they do not yet exist."""
    Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize database schema on startup and log lifecycle events."""
    logger.info("Starting %s v%s (%s)", settings.app_name, settings.app_version, settings.app_env)
    try:
        init_db()
        logger.info("Database tables verified/created successfully.")
    except SQLAlchemyError as exc:
        logger.error("Failed to initialize database on startup: %s", exc)
    yield
    logger.info("Shutting down %s", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="REST API for managing employee records backed by PostgreSQL and SQLAlchemy.",
    lifespan=lifespan,
)


@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log incoming HTTP requests, response status codes, and latency."""
    start_time = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start_time) * 1000
    logger.info(
        "%s %s -> %s (%.2f ms)",
        request.method,
        request.url.path,
        response.status_code,
        duration_ms,
    )
    return response


@app.exception_handler(EmployeeNotFoundError)
async def employee_not_found_handler(_: Request, exc: EmployeeNotFoundError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={"detail": str(exc)},
    )


@app.exception_handler(DuplicateEmailError)
async def duplicate_email_handler(_: Request, exc: DuplicateEmailError) -> JSONResponse:
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": str(exc)},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    sanitized_errors: list[dict[str, Any]] = []
    for err in exc.errors():
        cleaned = dict(err)
        if "ctx" in cleaned and isinstance(cleaned["ctx"], dict):
            cleaned["ctx"] = {k: str(v) for k, v in cleaned["ctx"].items()}
        sanitized_errors.append(cleaned)

    logger.warning("Request validation error: %s", sanitized_errors)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=jsonable_encoder(
            {
                "detail": "Request validation failed.",
                "errors": sanitized_errors,
            }
        ),
    )


@app.exception_handler(OperationalError)
async def db_operational_error_handler(_: Request, exc: OperationalError) -> JSONResponse:
    logger.error("Database operational error: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"detail": "Database service is currently unavailable. Please try again later."},
    )


@app.exception_handler(SQLAlchemyError)
async def sqlalchemy_error_handler(_: Request, exc: SQLAlchemyError) -> JSONResponse:
    logger.error("Unexpected SQLAlchemy error: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal database error occurred."},
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
    logger.exception("Unhandled application exception: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected internal server error occurred."},
    )


STATIC_DIR = Path(__file__).resolve().parent / "static"

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/", include_in_schema=False)
def serve_dashboard() -> FileResponse:
    """Serve the user-friendly Employee Management System web dashboard."""
    return FileResponse(STATIC_DIR / "index.html")


app.include_router(health.router)
app.include_router(employees.router)
