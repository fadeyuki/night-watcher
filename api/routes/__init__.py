"""API routes module for Night-Watcher."""

from api.routes.hooks import router as hooks_router
from api.routes.health import router as health_router
from api.routes.admin import router as admin_router

__all__ = [
    "hooks_router",
    "health_router",
    "admin_router",
]
