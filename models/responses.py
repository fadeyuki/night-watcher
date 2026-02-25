"""Response schemas for Night-Watcher."""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Any


class QueryResponse(BaseModel):
    """Response to a user query."""

    answer: str = Field(..., description="The answer to the query")
    sources: list[str] = Field(default_factory=list, description="Source references")
    confidence: float = Field(default=1.0, description="Confidence score")
    follow_up: list[str] = Field(default_factory=list, description="Suggested follow-up questions")


class DebugStep(BaseModel):
    """A step in a debugging plan."""

    step: int = Field(..., description="Step number")
    action: str = Field(..., description="Action to take")
    description: str = Field(..., description="Detailed description")
    command: str | None = Field(default=None, description="Command to run if applicable")


class IncidentPlan(BaseModel):
    """Debug and fix plan for an incident."""

    summary: str = Field(..., description="Summary of the issue")
    root_cause: str | None = Field(default=None, description="Identified root cause")

    # Debug steps
    debug_steps: list[DebugStep] = Field(default_factory=list)

    # Fix plan
    fix_description: str | None = Field(default=None, description="Description of the fix")
    code_changes: list[dict[str, Any]] = Field(default_factory=list, description="Suggested code changes")

    # Metadata
    confidence: float = Field(default=1.0, description="Confidence in the analysis")
    created_at: datetime = Field(default_factory=datetime.utcnow)


class RetroItem(BaseModel):
    """An item in a retrospective report."""

    category: str = Field(..., description="Category (e.g., 'frequent_errors', 'performance')")
    description: str = Field(..., description="Description")
    count: int | None = Field(default=None, description="Occurrence count")
    recommendation: str = Field(..., description="Recommendation")


class RetroReport(BaseModel):
    """Retrospective report."""

    period: str = Field(..., description="Period covered")
    start_date: datetime = Field(..., description="Period start")
    end_date: datetime = Field(..., description="Period end")

    # Statistics
    total_incidents: int = Field(default=0)
    total_conversations: int = Field(default=0)

    # Analysis
    items: list[RetroItem] = Field(default_factory=list)
    summary: str = Field(default="", description="Executive summary")

    # Generated at
    generated_at: datetime = Field(default_factory=datetime.utcnow)
