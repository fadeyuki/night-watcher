"""Sentry webhook handler for Night-Watcher."""

import hmac
import hashlib
from typing import Any

from hooks.base import BaseHook, HookValidationError
from models.events import (
    Event,
    EventType,
    EventSource,
    Severity,
    AlertIncidentEvent,
)


class SentryHook(BaseHook):
    """Handle Sentry alert webhooks."""

    source = EventSource.SENTRY

    def __init__(self, config: dict[str, Any] | None = None):
        """Initialize Sentry hook.

        Args:
            config: Configuration containing sentry_webhook_secret
        """
        super().__init__(config)
        self.webhook_secret = self.config.get("sentry_webhook_secret", "")

    async def validate_request(
        self,
        payload: bytes,
        headers: dict[str, str],
    ) -> bool:
        """Validate Sentry webhook signature."""
        if not self.webhook_secret:
            return True

        # Sentry signature validation
        signature = headers.get("X-Sentry-Signature", "")

        if not signature:
            return True

        # Verify signature
        expected = hmac.new(
            self.webhook_secret.encode(),
            payload,
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(signature, expected)

    async def parse_event(self, payload: dict[str, Any]) -> AlertIncidentEvent | None:
        """Parse Sentry webhook payload."""
        # Sentry webhooks contain alert data
        if "id" not in payload and "eventId" not in payload:
            raise HookValidationError("Invalid Sentry webhook payload")

        # Extract alert information
        alert_id = payload.get("id") or payload.get("eventId", "unknown")
        project = payload.get("project", {})
        organization = payload.get("organization", {})

        # Get error details
        level = payload.get("level", "error")
        message = payload.get("message", "")
        culprit = payload.get("culprit", "")
        stacktrace = payload.get("stacktrace", "")

        # Map Sentry level to our Severity
        severity_map = {
            "fatal": Severity.CRITICAL,
            "error": Severity.HIGH,
            "warning": Severity.MEDIUM,
            "info": Severity.INFO,
        }
        severity = severity_map.get(level.lower(), Severity.MEDIUM)

        return AlertIncidentEvent(
            id=self.create_event_id(),
            type=EventType.ALERT_INCIDENT,
            source=self.source,
            severity=severity,
            title=message[:200] if message else f"Sentry Alert: {alert_id}",
            description=message[:500],
            service=project.get("name", "unknown"),
            alert_name=culprit or "Unknown error",
            error_message=message,
            stack_trace=stacktrace[:2000] if stacktrace else None,  # Truncate long traces
            incident_id=str(alert_id),
            alert_url=payload.get("url", ""),
            raw_data=payload,
            metadata={
                "project_slug": project.get("slug", ""),
                "organization_slug": organization.get("slug", ""),
                "level": level,
            },
        )
