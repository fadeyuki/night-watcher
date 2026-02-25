"""Night-Watcher: Intelligent On-Call AI Agent.

Entry point for the Night-Watcher service.
"""

import uvicorn

from config.settings import get_settings


def main():
    """Run the Night-Watcher service."""
    settings = get_settings()

    uvicorn.run(
        "main:app",
        host=settings.service_host,
        port=settings.service_port,
        reload=not settings.is_production,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
