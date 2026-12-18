"""Health-check route."""

from fastapi import APIRouter

from app.core.config import get_settings
from app.database import check_database_connection

router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict[str, str]:
    """Verify API and database availability."""
    settings = get_settings()
    check_database_connection()
    return {
        "status": "ok",
        "service": settings.app_name,
        "environment": settings.environment,
        "database": "connected",
        "ai_mode": settings.ai_mode,
    }
