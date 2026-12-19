from fastapi import APIRouter

router = APIRouter(tags=["health"])


@router.get("/health/live")
async def liveness() -> dict[str, str]:
    return {"status": "alive"}


@router.get("/health/ready")
async def readiness() -> dict[str, str]:
    # Persistence and external-provider readiness checks are added with their adapters.
    return {"status": "ready", "application": "settlein-api"}
