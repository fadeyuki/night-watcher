"""Health check routes for Night-Watcher."""

from fastapi import APIRouter, status
from pydantic import BaseModel

router = APIRouter()


class HealthResponse(BaseModel):
    """Health check response."""

    status: str
    version: str


class ReadyResponse(BaseModel):
    """Readiness check response."""

    status: str
    checks: dict[str, bool]


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """Basic health check - is the service running?"""
    return HealthResponse(
        status="healthy",
        version="0.1.0",
    )


@router.get("/health/ready", response_model=ReadyResponse)
async def readiness_check():
    """Readiness check - is the service ready to handle requests?"""
    # Check dependencies
    checks = {
        "database": True,  # TODO: Actually check DB connection
        "vector_store": True,  # TODO: Actually check vector store
        "llm_api": True,  # TODO: Check Anthropic API connectivity
    }

    all_healthy = all(checks.values())

    return ReadyResponse(
        status="ready" if all_healthy else "not_ready",
        checks=checks,
    )


@router.get("/health/live")
async def liveness_check():
    """Liveness check - should Kubernetes restart the pod?"""
    return {"status": "alive"}
