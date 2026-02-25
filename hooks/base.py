"""Base hook abstraction for Night-Watcher."""

from abc import ABC, abstractmethod
from typing import Any
import uuid

from models.events import Event, EventType, EventSource, Severity


class HookError(Exception):
    """Base exception for hook errors."""

    pass


class HookValidationError(HookError):
    """Exception for hook validation errors."""

    pass


class BaseHook(ABC):
    """Abstract base class for all webhook handlers.

    All webhook handlers should inherit from this class and implement
    the required methods.
    """

    # Override in subclass
    source: EventSource = EventSource.SLACK

    def __init__(self, config: dict[str, Any] | None = None):
        """Initialize the hook.

        Args:
            config: Optional configuration dictionary
        """
        self.config = config or {}
        self._initialized = True

    @abstractmethod
    async def validate_request(self, payload: bytes, headers: dict[str, str]) -> bool:
        """Validate the incoming request.

        Args:
            payload: Raw request body
            headers: Request headers

        Returns:
            True if request is valid, False otherwise

        Note:
            Can be overridden to return True for development/testing
        """
        pass

    @abstractmethod
    async def parse_event(self, payload: dict[str, Any]) -> Event | None:
        """Parse incoming payload into a normalized Event.

        Args:
            payload: Parsed JSON payload

        Returns:
            Normalized Event or None if parsing fails

        Raises:
            HookValidationError: If payload is invalid
        """
        pass

    async def preprocess(self, event: Event) -> Event:
        """Preprocess event before routing.

        Override this method to add custom preprocessing logic.

        Args:
            event: The parsed event

        Returns:
            Modified event
        """
        return event

    async def postprocess(self, event: Event, response: Any) -> Any:
        """Postprocess after handler completes.

        Override this method to add custom post-processing logic.

        Args:
            event: The processed event
            response: The handler's response

        Returns:
            Modified response
        """
        return response

    def create_event_id(self) -> str:
        """Generate a unique event ID."""
        return f"{self.source.value}_{uuid.uuid4().hex[:12]}"

    def get_logger_context(self, event: Event | None = None) -> dict[str, Any]:
        """Get logger context for this hook.

        Args:
            event: Optional event for additional context

        Returns:
            Context dictionary for structured logging
        """
        context = {
            "hook": self.__class__.__name__,
            "source": self.source.value,
        }
        if event:
            context["event_id"] = event.id
            context["event_type"] = event.type
        return context

    async def handle(self, payload: bytes, headers: dict[str, str]) -> tuple[Event | None, Any]:
        """Handle an incoming webhook request.

        This is the main entry point that orchestrates the hook workflow.

        Args:
            payload: Raw request body
            headers: Request headers

        Returns:
            Tuple of (Event, response) or (None, error_response)
        """
        import json
        from config.logging_config import get_logger

        logger = get_logger(self.__class__.__name__)

        # Validate request
        is_valid = await self.validate_request(payload, headers)
        if not is_valid:
            logger.warning("Request validation failed")
            return None, {"error": "Invalid request"}

        # Parse payload
        try:
            data = json.loads(payload.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as e:
            logger.warning("Failed to parse payload", error=str(e))
            return None, {"error": "Invalid payload format"}

        # Parse event
        try:
            event = await self.parse_event(data)
            if event is None:
                logger.warning("Parser returned None")
                return None, {"error": "Could not parse event"}
        except HookValidationError as e:
            logger.warning("Event validation failed", error=str(e))
            return None, {"error": str(e)}

        # Preprocess
        event = await self.preprocess(event)

        logger.info("Event parsed successfully", event_id=event.id, event_type=event.type)

        # Return event for routing (response will be set by handler)
        return event, None
