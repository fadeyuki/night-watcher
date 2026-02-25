"""Event schemas for Night-Watcher."""

from pydantic import BaseModel, Field
from datetime import datetime
from enum import Enum
from typing import Any


class EventType(str, Enum):
    """Types of events that can be processed."""

    USER_QUERY = "user_query"
    ALERT_INCIDENT = "alert_incident"
    SCHEDULED_RETRO = "scheduled_retro"


class EventSource(str, Enum):
    """Sources of events."""

    SLACK = "slack"
    FEISHU = "feishu"
    SENTRY = "sentry"
    PROMETHEUS = "prometheus"
    SCHEDULER = "scheduler"


class Severity(str, Enum):
    """Severity levels for alerts."""

    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class Event(BaseModel):
    """Normalized event schema used throughout the system."""

    id: str = Field(..., description="Unique event ID")
    type: EventType = Field(..., description="Type of event")
    source: EventSource = Field(..., description="Source of the event")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Event timestamp")
    severity: Severity = Field(default=Severity.INFO, description="Event severity")

    # Event data
    title: str = Field(..., description="Event title or summary")
    description: str = Field(default="", description="Event description")
    raw_data: dict[str, Any] = Field(default_factory=dict, description="Original event data")

    # Context
    channel_id: str | None = Field(default=None, description="Communication channel ID")
    user_id: str | None = Field(default=None, description="User ID if from user")
    thread_ts: str | None = Field(default=None, description="Thread timestamp for replies")

    # Metadata
    metadata: dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    class Config:
        use_enum_values = True


class UserQueryEvent(Event):
    """Event for user queries."""

    type: EventType = EventType.USER_QUERY
    query: str = Field(..., description="The user's question")
    context: dict[str, Any] = Field(default_factory=dict, description="Conversation context")


class AlertIncidentEvent(Event):
    """Event for monitoring alerts."""

    type: EventType = EventType.ALERT_INCIDENT
    service: str = Field(..., description="Service name")
    alert_name: str = Field(..., description="Alert rule name")
    severity: Severity = Field(..., description="Alert severity")

    # Alert details
    error_message: str | None = Field(default=None, description="Error message")
    stack_trace: str | None = Field(default=None, description="Stack trace if available")
    affected_endpoints: list[str] = Field(default_factory=list, description="Affected endpoints")
    metric_value: float | None = Field(default=None, description="Metric value that triggered alert")
    threshold: float | None = Field(default=None, description="Threshold that was exceeded")

    # Incident tracking
    incident_id: str | None = Field(default=None, description="External incident ID")
    alert_url: str | None = Field(default=None, description="URL to the alert")


class ScheduledRetroEvent(Event):
    """Event for scheduled retrospectives."""

    type: EventType = EventType.SCHEDULED_RETRO
    period: str = Field(default="monthly", description="Retro period")
    start_date: datetime = Field(..., description="Period start date")
    end_date: datetime = Field(..., description="Period end date")
