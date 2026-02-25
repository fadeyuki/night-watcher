"""FastAPI application initialization for Night-Watcher."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import get_settings
from config.logging_config import setup_logging, get_logger


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()

    # Setup logging
    setup_logging(settings.log_level)
    logger = get_logger("NightWatcher")

    # Create application
    app = FastAPI(
        title="Night-Watcher",
        description="Intelligent on-call AI agent for automated incident response",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
    )

    # Add CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # Configure appropriately for production
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Register routes
    from api.routes import hooks, health, admin

    app.include_router(hooks.router, prefix="/hooks", tags=["Hooks"])
    app.include_router(health.router, tags=["Health"])
    app.include_router(admin.router, prefix="/admin", tags=["Admin"])

    # Startup event
    @app.on_event("startup")
    async def startup():
        """Initialize application on startup."""
        logger.info("Night-Watcher starting up")
        logger.info("Settings loaded", host=settings.service_host, port=settings.service_port)

        # Initialize memory manager
        from memory.memory_manager import MemoryManager
        app.state.memory = MemoryManager(
            vector_db_path=settings.vector_db_path,
            database_url=settings.database_url,
        )
        await app.state.memory.initialize()
        logger.info("Memory manager initialized")

    # Shutdown event
    @app.on_event("shutdown")
    async def shutdown():
        """Cleanup on shutdown."""
        logger.info("Night-Watcher shutting down")
        if hasattr(app.state, "memory"):
            await app.state.memory.close()

    # Root endpoint
    @app.get("/")
    async def root():
        """Root endpoint with service info."""
        return {
            "service": "Night-Watcher",
            "version": "0.1.0",
            "status": "running",
            "docs": "/docs",
        }

    return app


# Create application instance
app = create_app()
