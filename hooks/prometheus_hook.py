"""Prometheus Alertmanager webhook handler for Night-Watcher."""

from typing import Any
from datetime import datetime

from hooks.base import BaseHook, HookValidationError
from models.events import (
    Event,
    EventType,
    EventSource,
    Severity,
    AlertIncidentEvent,
)


class PrometheusHook(BaseHook):
    """Handle Prometheus Alertmanager webhooks."""

    source = EventSource.PROMETHEUS

    def __init__(self, config: dict[str, Any] | None = None):
        """Initialize Prometheus hook."""
        super().__init__(config)

    async def validate_request(
        self,
        payload: bytes,
        headers: dict[str, str],
    ) -> bool:
        """Validate Prometheus webhook request.

        Prometheus Alertmanager doesn't sign requests by default,
        so we just check for valid payload structure.
        """
        return True  # Validation can be added via ingress/proxy

    async def parse_event(self, payload: dict[str, Any]) -> AlertIncidentEvent | None:
        """Parse Prometheus Alertmanager webhook payload.

        Alertmanager sends a JSON payload with alerts array.
        """
        if "alerts" not in payload:
            raise HookValidationError("Invalid Alertmanager payload: missing 'alerts'")

        alerts = payload.get("alerts", [])
        if not alerts:
            return None

        # Process the first alert (or combine multiple)
        alert = alerts[0]
        status = alert.get("status", "firing")

        # Skip resolved alerts
        if status == "resolved":
            return None

        # Extract alert details
        labels = alert.get("labels", {})
        annotations = alert.get("annotations", {})

        alert_name = labels.get("alertname", "Unknown")
        severity_label = labels.get("severity", "warning").lower()

        # Map to our Severity
        severity_map = {
            "critical": Severity.CRITICAL,
            "error": Severity.HIGH,
            "warning": Severity.MEDIUM,
            "info": Severity.LOW,
        }
        severity = severity_map.get(severity_label, Severity.MEDIUM)

        # Get additional info
        instance = labels.get("instance", "")
        job = labels.get("job", "")
        service = labels.get("service", job or "unknown")

        summary = annotations.get("summary", annotations.get("description", ""))
        description = annotations.get("description", summary)

        return AlertIncidentEvent(
            id=self.create_event_id(),
            type=EventType.ALERT_INCIDENT,
            source=self.source,
            severity=severity,
            title=f"{alert_name}: {summary[:100]}" if summary else alert_name,
            description=description[:500],
            service=service,
            alert_name=alert_name,
            affected_endpoints=[instance] if instance else [],
            raw_data=payload,
            metadata={
                "labels": labels,
                "annotations": annotations,
                "status": status,
                "starts_at": alert.get("startsAt"),
                "fingerprint": alert.get("fingerprint"),
            },
        )
