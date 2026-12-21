from fastapi import APIRouter, Response, status
from motor.motor_asyncio import AsyncIOMotorClient

from backend.core.config import settings
from backend.db.database import get_client

router = APIRouter(tags=["health"])


@router.get("/health/liveness")
async def liveness() -> dict:
    """Is the process alive? Never checks external dependencies."""
    return {"status": "up"}


@router.get("/health/readiness")
async def readiness(response: Response) -> dict:
    """Can the app serve traffic? Checks MongoDB and Redis."""
    checks = {}

    try:
        client = get_client()
        await client.admin.command("ping")
        checks["mongodb"] = "healthy"
    except Exception as e:
        checks["mongodb"] = f"error: {e}"

    try:
        from backend.services.wallet_service import get_redis
        r = get_redis()
        await r.ping()
        checks["redis"] = "healthy"
    except Exception as e:
        checks["redis"] = f"error: {e}"

    healthy = all(v == "healthy" for v in checks.values())
    if not healthy:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE

    return {"status": "ready" if healthy else "unhealthy", "checks": checks}