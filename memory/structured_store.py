"""Structured store for Night-Watcher memory layer."""

from datetime import datetime
from typing import Any, TypeVar

from sqlalchemy import (
    create_engine,
    Column,
    String,
    Text,
    DateTime,
    Integer,
    Float,
    ForeignKey,
    Index,
    select,
    delete,
)
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
    AsyncEngine,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    sessionmaker,
    relationship,
)
from sqlalchemy.sql import func

from config.logging_config import get_logger


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy models."""

    pass


# SQLAlchemy Models


class IncidentModel(Base):
    """SQLAlchemy model for incidents."""

    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    event_id: Mapped[str] = mapped_column(String(36), unique=True, index=True)
    service: Mapped[str] = mapped_column(String(255), index=True)
    alert_name: Mapped[str] = mapped_column(String(255))
    severity: Mapped[str] = mapped_column(String(50), index=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True
    )
    resolved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    root_cause: Mapped[str | None] = mapped_column(Text, nullable=True)
    fix_plan: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(50), default="open", index=True)

    conversation_id: Mapped[str | None] = mapped_column(String(36), nullable=True)
    metadata_json: Mapped[dict] = mapped_column(
        String, default=dict
    )  # Stored as JSON string

    __table_args__ = (
        Index("idx_incident_service_created", "service", "created_at"),
    )


class ConversationModel(Base):
    """SQLAlchemy model for conversations."""

    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(255), index=True)
    channel_id: Mapped[str] = mapped_column(String(255), index=True)
    source: Mapped[str] = mapped_column(String(50))

    messages: Mapped[dict] = mapped_column(String, default=dict)  # JSON string
    context: Mapped[dict] = mapped_column(String, default=dict)  # JSON string

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )


class SolutionModel(Base):
    """SQLAlchemy model for known solutions."""

    __tablename__ = "solutions"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    problem_pattern: Mapped[str] = mapped_column(Text)
    solution: Mapped[str] = mapped_column(Text)

    code_snippets: Mapped[dict] = mapped_column(String, default=dict)  # JSON string
    file_paths: Mapped[dict] = mapped_column(String, default=dict)  # JSON string

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True
    )
    tags: Mapped[dict] = mapped_column(String, default=dict)  # JSON string
    confidence: Mapped[float] = mapped_column(Float, default=1.0)

    __table_args__ = (
        Index("idx_solutions_pattern", "problem_pattern", postgresql_using="gin"),
    )


class CodebaseIndexModel(Base):
    """SQLAlchemy model for indexed codebase."""

    __tablename__ = "codebase_index"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    file_path: Mapped[str] = mapped_column(String(1024), unique=True, index=True)
    content_hash: Mapped[str] = mapped_column(String(64), index=True)

    symbols: Mapped[dict] = mapped_column(String, default=dict)  # JSON string
    language: Mapped[str] = mapped_column(String(50), default="unknown")

    embedding_id: Mapped[str | None] = mapped_column(String(36), nullable=True)

    indexed_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, index=True
    )
    metadata_json: Mapped[dict] = mapped_column(String, default=dict)


# Store and Manager


class StructuredStore:
    """Structured storage using SQLite/PostgreSQL."""

    def __init__(self, database_url: str = "sqlite+aiosqlite:///./data/night-watcher.db"):
        """Initialize the structured store.

        Args:
            database_url: Database connection URL
        """
        self.database_url = database_url
        self._engine: AsyncEngine | None = None
        self._session_maker: async_sessionmaker[AsyncSession] | None = None

        self.logger = get_logger("StructuredStore")

    @property
    def engine(self) -> AsyncEngine:
        """Get or create async engine."""
        if self._engine is None:
            self._engine = create_async_engine(
                self.database_url,
                echo=False,
                future=True,
            )
        return self._engine

    @property
    def session_maker(self) -> async_sessionmaker[AsyncSession]:
        """Get or create session maker."""
        if self._session_maker is None:
            self._session_maker = async_sessionmaker(
                self.engine,
                class_=AsyncSession,
                expire_on_commit=False,
            )
        return self._session_maker

    async def init_db(self) -> None:
        """Initialize database tables."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        self.logger.info("Database initialized")

    async def close(self) -> None:
        """Close database connections."""
        if self._engine:
            await self._engine.dispose()

    # Incident operations

    async def add_incident(self, incident: dict[str, Any]) -> str:
        """Add an incident record.

        Args:
            incident: Incident data dictionary

        Returns:
            Incident ID
        """
        async with self.session_maker() as session:
            model = IncidentModel(**incident)
            session.add(model)
            await session.commit()
            self.logger.debug("Added incident", incident_id=incident["id"])
            return incident["id"]

    async def get_incident(self, incident_id: str) -> dict[str, Any] | None:
        """Get an incident by ID.

        Args:
            incident_id: Incident ID

        Returns:
            Incident data or None
        """
        async with self.session_maker() as session:
            result = await session.execute(
                select(IncidentModel).where(IncidentModel.id == incident_id)
            )
            model = result.scalar_one_or_none()
            if model:
                return self._model_to_dict(model)
            return None

    async def update_incident_status(
        self, incident_id: str, status: str, **updates: Any
    ) -> None:
        """Update incident status and other fields.

        Args:
            incident_id: Incident ID
            status: New status
            **updates: Additional fields to update
        """
        async with self.session_maker() as session:
            await session.execute(
                IncidentModel.update()
                .where(IncidentModel.id == incident_id)
                .values(status=status, **updates)
            )
            await session.commit()

    async def get_recent_incidents(
        self, limit: int = 10, service: str | None = None
    ) -> list[dict[str, Any]]:
        """Get recent incidents.

        Args:
            limit: Maximum number to return
            service: Optional service filter

        Returns:
            List of incident data
        """
        async with self.session_maker() as session:
            query = select(IncidentModel).order_by(IncidentModel.created_at.desc()).limit(limit)
            if service:
                query = query.where(IncidentModel.service == service)
            result = await session.execute(query)
            models = result.scalars().all()
            return [self._model_to_dict(m) for m in models]

    # Conversation operations

    async def add_conversation(self, conversation: dict[str, Any]) -> str:
        """Add a conversation record.

        Args:
            conversation: Conversation data dictionary

        Returns:
            Conversation ID
        """
        async with self.session_maker() as session:
            model = ConversationModel(**conversation)
            session.add(model)
            await session.commit()
            self.logger.debug("Added conversation", conversation_id=conversation["id"])
            return conversation["id"]

    async def get_conversation(self, conversation_id: str) -> dict[str, Any] | None:
        """Get a conversation by ID."""
        async with self.session_maker() as session:
            result = await session.execute(
                select(ConversationModel).where(ConversationModel.id == conversation_id)
            )
            model = result.scalar_one_or_none()
            if model:
                return self._model_to_dict(model)
            return None

    # Solution operations

    async def add_solution(self, solution: dict[str, Any]) -> str:
        """Add a solution record."""
        async with self.session_maker() as session:
            model = SolutionModel(**solution)
            session.add(model)
            await session.commit()
            return solution["id"]

    async def search_solutions(
        self, pattern: str, limit: int = 5
    ) -> list[dict[str, Any]]:
        """Search for solutions matching a pattern."""
        async with self.session_maker() as session:
            # Simple LIKE search - could be enhanced with full-text search
            query = (
                select(SolutionModel)
                .where(SolutionModel.problem_pattern.like(f"%{pattern}%"))
                .limit(limit)
            )
            result = await session.execute(query)
            models = result.scalars().all()
            return [self._model_to_dict(m) for m in models]

    # Helper methods

    def _model_to_dict(self, model: Base) -> dict[str, Any]:
        """Convert a SQLAlchemy model to dictionary."""
        return {
            c.key: getattr(model, c.key)
            for c in model.__table__.columns
        }
