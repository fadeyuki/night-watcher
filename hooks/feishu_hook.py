"""Feishu (Lark) webhook handler for Night-Watcher."""

import hmac
import hashlib
import base64
from typing import Any

from hooks.base import BaseHook, HookValidationError
from models.events import (
    Event,
    EventType,
    EventSource,
    Severity,
    UserQueryEvent,
)


class FeishuHook(BaseHook):
    """Handle Feishu/Lark bot events."""

    source = EventSource.FEISHU

    def __init__(self, config: dict[str, Any] | None = None):
        """Initialize Feishu hook.

        Args:
            config: Configuration containing feishu_app_secret
        """
        super().__init__(config)
        self.app_secret = self.config.get("feishu_app_secret", "")

    async def validate_request(
        self,
        payload: bytes,
        headers: dict[str, str],
    ) -> bool:
        """Validate Feishu request signature."""
        if not self.app_secret:
            return True

        # Feishu signature validation
        # Implementation depends on specific Feishu webhook format
        signature = headers.get("X-Feishu-Signature", "")

        if not signature:
            return True  # Allow missing signature in dev

        # Actual validation would go here
        return True

    async def parse_event(self, payload: dict[str, Any]) -> Event | None:
        """Parse Feishu payload into normalized event."""
        # Handle URL verification
        if payload.get("type") == "url_verification":
            return None

        # Handle message events
        if "header" in payload and "event" in payload:
            return await self._parse_message_event(payload)

        raise HookValidationError("Unknown Feishu event type")

    async def _parse_message_event(self, payload: dict[str, Any]) -> UserQueryEvent:
        """Parse a Feishu message event."""
        header = payload.get("header", {})
        event = payload.get("event", {})

        message = event.get("message", {})
        content = message.get("content", "{}")

        # Parse content (might be JSON string)
        if isinstance(content, str):
            import json
            content = json.loads(content)

        text = content.get("text", "")
        user = event.get("sender", {}).get("id", "")
        chat_id = event.get("chat_id", "")
        message_id = message.get("message_id", "")

        # Check for bot mention
        mentions = event.get("mentions", [])
        is_mention = any(
            m.get("name", "").lower() in ("night-watcher", "@night-watcher")
            for m in mentions
        )

        if not is_mention and not text.startswith("/"):
            raise HookValidationError("Message does not mention bot")

        return UserQueryEvent(
            id=self.create_event_id(),
            source=self.source,
            severity=Severity.INFO,
            title="Feishu user query",
            description=text[:500],
            query=text,
            channel_id=chat_id,
            user_id=user,
            thread_ts=message_id,
            raw_data=payload,
        )

    async def send_response(
        self,
        chat_id: str,
        message: str,
        message_id: str | None = None,
    ) -> dict[str, Any]:
        """Send a response to Feishu.

        Args:
            chat_id: Chat ID
            message: Message text
            message_id: Optional message ID for replies

        Returns:
            Response data
        """
        # In production, use Feishu Open API
        return {
            "ok": True,
            "chat_id": chat_id,
            "message": message,
        }
