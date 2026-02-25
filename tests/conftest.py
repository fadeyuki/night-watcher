"""Pytest configuration and fixtures for Night-Watcher."""

import pytest
from typing import Any, AsyncGenerator

from api.app import create_app
from config.settings import Settings


@pytest.fixture
def test_settings() -> Settings:
    """Create test settings."""
    return Settings(
        service_host="127.0.0.1",
        service_port=8001,  # Different port to avoid conflicts
        log_level="debug",
        database_url="sqlite+aiosqlite:///./data/test-night-watcher.db",
        vector_db_path="./data/test-vectors",
    )


@pytest.fixture
async def app() -> AsyncGenerator:
    """Create test application."""
    app = create_app()
    yield app


@pytest.fixture
async def client(app) -> AsyncGenerator:
    """Create test client."""
    from httpx import AsyncClient

    async with AsyncClient(app=app, base_url="http://test") as ac:
        yield ac


# Test fixtures for hooks

@pytest.fixture
def slack_mention_payload() -> dict[str, Any]:
    """Sample Slack mention payload."""
    return {
        "token": "verification_token",
        "team_id": "T123456",
        "api_app_id": "A123456",
        "event": {
            "type": "message",
            "text": "@night-watcher How do I fix this error?",
            "user": "U123456",
            "channel": "C123456",
            "ts": "1234567890.123456",
        },
        "type": "event_callback",
        "event_id": "Ev123456",
        "event_time": 1234567890,
    }


@pytest.fixture
def sentry_alert_payload() -> dict[str, Any]:
    """Sample Sentry alert payload."""
    return {
        "id": "123456",
        "project": {
            "name": "my-service",
            "slug": "my-service",
        },
        "organization": {
            "slug": "my-org",
        },
        "level": "error",
        "message": "KeyError: 'user_id' in views.py",
        "culprit": "my_service.views.process_request",
        "url": "https://sentry.example.com/org/my-service/issues/123456/",
    }


@pytest.fixture
def prometheus_alert_payload() -> dict[str, Any]:
    """Sample Prometheus Alertmanager payload."""
    return {
        "alerts": [
            {
                "status": "firing",
                "labels": {
                    "alertname": "HighErrorRate",
                    "severity": "critical",
                    "service": "api-gateway",
                    "instance": "api-1.example.com",
                },
                "annotations": {
                    "summary": "High error rate detected",
                    "description": "Error rate is above 5% for the last 5 minutes",
                },
                "startsAt": "2024-01-01T00:00:00Z",
                "fingerprint": "abc123",
            }
        ],
        "groupLabels": {"alertname": "HighErrorRate"},
        "commonLabels": {"severity": "critical"},
    }
