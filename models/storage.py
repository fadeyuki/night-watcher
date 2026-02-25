"""Storage model schemas for Night-Watcher."""

from pydantic import BaseModel, Field
from datetime import datetime
from typing import Any


class IncidentRecord(BaseModel):
    """Record of an incident in structured storage."""

    id: str = Field(..., description="Unique incident ID")
    event_id: str = Field(..., description="Reference to original event")
    service: str = Field(..., description="Affected service")
    alert_name: str = Field(..., description="Alert rule name")
    severity: str = Field(..., description="Severity level")

    # Timeline
    created_at: datetime = Field(default_factory=datetime.utcnow)
    resolved_at: datetime | None = Field(default=None)

    # Resolution
    root_cause: str | None = Field(default=None)
    fix_plan: str | None = Field(default=None)
    status: str = Field(default="open")  # open, investigating, resolved

    # References
    conversation_id: str | None = Field(default=None)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ConversationRecord(BaseModel):
    """Record of a conversation with a user."""

    id: str = Field(..., description="Unique conversation ID")
    user_id: str = Field(..., description="User ID")
    channel_id: str = Field(..., description="Channel ID")
    source: str = Field(..., description="Source platform")

    # Messages
    messages: list[dict[str, Any]] = Field(default_factory=list)

    # Context
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    context: dict[str, Any] = Field(default_factory=dict)


class SolutionRecord(BaseModel):
    """Record of a known solution."""

    id: str = Field(..., description="Unique solution ID")
    problem_pattern: str = Field(..., description="Pattern description")
    solution: str = Field(..., description="Solution description")

    # Code references
    code_snippets: list[str] = Field(default_factory=list)
    file_paths: list[str] = Field(default_factory=list)

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    tags: list[str] = Field(default_factory=list)
    confidence: float = Field(default=1.0)


class CodebaseIndexRecord(BaseModel):
    """Indexed codebase information."""

    id: str = Field(..., description="Unique record ID")
    file_path: str = Field(..., description="File path")
    content_hash: str = Field(..., description="Content hash for change detection")

    # Code info
    symbols: list[str] = Field(default_factory=list)
    language: str = Field(default="unknown")

    # Embeddings reference
    embedding_id: str | None = Field(default=None)

    # Metadata
    indexed_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict)


class DocumentRecord(BaseModel):
    """Document storage record."""

    id: str = Field(..., description="Unique document ID")
    doc_type: str = Field(..., description="Document type")
    content: str = Field(..., description="Document content")

    # Metadata
    created_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: dict[str, Any] = Field(default_factory=dict)
