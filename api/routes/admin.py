"""Admin routes for Night-Watcher."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Any

from config.settings import get_settings

router = APIRouter()
security = HTTPBearer(auto_error=False)


async def verify_admin(
    credentials: HTTPAuthorizationCredentials | None = Depends(security),
) -> bool:
    """Verify admin authorization.

    In production, implement proper authentication.
    For now, accepts any bearer token or no auth in development.
    """
    settings = get_settings()

    # Skip auth in development
    if settings.is_production is False:
        return True

    # In production, validate token
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authorization required",
        )

    # TODO: Implement actual token validation
    return True


@router.get("/incidents")
async def list_incidents(
    limit: int = 50,
    service: str | None = None,
    authorized: bool = Depends(verify_admin),
):
    """List recent incidents."""
    # TODO: Implement with memory manager
    return {
        "incidents": [],
        "total": 0,
        "limit": limit,
    }


@router.get("/incidents/{incident_id}")
async def get_incident(
    incident_id: str,
    authorized: bool = Depends(verify_admin),
):
    """Get incident details."""
    # TODO: Implement with memory manager
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Incident not found",
    )


@router.get("/memory")
async def inspect_memory(
    authorized: bool = Depends(verify_admin),
):
    """Inspect memory store statistics."""
    # TODO: Implement with memory manager
    return {
        "vector_store": {
            "collections": [],
            "total_documents": 0,
        },
        "structured_store": {
            "incidents": 0,
            "conversations": 0,
            "solutions": 0,
        },
    }


@router.get("/config")
async def get_config(
    authorized: bool = Depends(verify_admin),
):
    """Get current configuration (sanitized)."""
    settings = get_settings()

    # Return non-sensitive config
    return {
        "service_host": settings.service_host,
        "service_port": settings.service_port,
        "log_level": settings.log_level,
        "llm_model": settings.llm_model,
        "vector_db_type": settings.vector_db_type,
        "is_production": settings.is_production,
        # Never return secrets or API keys
    }


@router.post("/memory/clear")
async def clear_memory(
    collection: str | None = None,
    authorized: bool = Depends(verify_admin),
):
    """Clear memory (use with caution)."""
    # TODO: Implement with memory manager
    return {
        "status": "ok",
        "message": f"Memory cleared for collection: {collection or 'all'}",
    }
