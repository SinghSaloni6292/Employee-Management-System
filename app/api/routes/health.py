import logging

from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.api.deps import get_db
from app.schemas.employee import HealthResponse

logger = logging.getLogger(__name__)

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="Check application and database health",
    responses={
        200: {"description": "Application and database are healthy"},
        503: {"description": "Database connection unavailable"},
    },
)
def health_check(db: Session = Depends(get_db)) -> HealthResponse | JSONResponse:
    """Verify application responsiveness and PostgreSQL database connectivity."""
    try:
        db.execute(text("SELECT 1"))
        return HealthResponse(status="healthy", database="connected")
    except SQLAlchemyError as exc:
        logger.error("Health check failed due to database error: %s", exc)
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content=HealthResponse(
                status="unhealthy",
                database="disconnected",
                detail="Database connection check failed.",
            ).model_dump(),
        )
