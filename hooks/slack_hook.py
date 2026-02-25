"""Slack webhook handler for Night-Watcher."""

import hmac
import hashlib
import base64
from typing import Any
from datetime import datetime

from hooks.base import BaseHook, HookValidationError
from models.events import (
    Event,
    EventType,
    EventSource,
    Severity,
    UserQueryEvent,
)


class SlackHook(BaseHook):
    """Handle Slack events (mentions, commands, messages)."""

    source = EventSource.SLACK

    def __init__(self, config: dict[str, Any] | None = None):
        """Initialize Slack hook.

        Args:
            config: Configuration containing slack_signing_secret
        """
        super().__init__(config)
        self.signing_secret = self.config.get("slack_signing_secret", "")

    async def validate_request(
        self,
        payload: bytes,
        headers: dict[str, str],
    ) -> bool:
        """Validate Slack request signature.

        For development/testing, returns True if no signing secret is configured.
        """
        if not self.signing_secret:
            # Skip validation in development
            return True

        timestamp = headers.get("X-Slack-Request-Timestamp", "")
        signature = headers.get("X-Slack-Signature", "")

        # Check timestamp freshness (5 minutes)
        try:
            request_time = datetime.fromtimestamp(int(timestamp))
            if abs((datetime.utcnow() - request_time).total_seconds()) > 300:
                return False
        except (ValueError, TypeError):
            return False

        # Verify signature
        sig_basestring = f"v0:{timestamp}:{payload.decode('utf-8')}"
        my_signature = "v0=" + hmac.new(
            self.signing_secret.encode(),
            sig_basestring.encode(),
            hashlib.sha256,
        ).hexdigest()

        return hmac.compare_digest(signature, my_signature)

    async def parse_event(self, payload: dict[str, Any]) -> Event | None:
        """Parse Slack payload into normalized event."""
        # Handle URL verification
        if payload.get("type") == "url_verification":
            # This is a challenge response, not an event
            return None

        # Handle event callback
        if "event" in payload:
            return await self._parse_message_event(payload)

        # Handle interactive actions (block actions, commands)
        if "type" in payload and payload["type"] in ("block_actions", "interactive_message"):
            return await self._parse_action_event(payload)

        # Handle slash commands
        if "command" in payload:
            return await self._parse_command_event(payload)

        raise HookValidationError("Unknown Slack event type")

    async def _parse_message_event(self, payload: dict[str, Any]) -> UserQueryEvent:
        """Parse a Slack message event."""
        event = payload.get("event", {})
        event_type = event.get("type", "")

        # Only handle messages
        if event_type != "message":
            raise HookValidationError(f"Unsupported event type: {event_type}")

        # Check if message mentions the bot
        text = event.get("text", "")
        user = event.get("user", "")
        channel = event.get("channel", "")
        ts = event.get("ts", "")

        # Check for bot mention (simplified - in production, check for bot ID)
        is_mention = "@night-watcher" in text.lower() or "/night-watcher" in text.lower()

        if not is_mention and not text.startswith("/"):
            raise HookValidationError("Message does not mention bot")

        # Create event
        return UserQueryEvent(
            id=self.create_event_id(),
            source=self.source,
            severity=Severity.INFO,
            title="Slack user query",
            description=text[:500],  # Truncate long messages
            query=text,
            channel_id=channel,
            user_id=user,
            thread_ts=ts,
            raw_data=payload,
            metadata={
                "event_type": event_type,
                "is_mention": is_mention,
            },
        )

    async def _parse_action_event(self, payload: dict[str, Any]) -> Event:
        """Parse a Slack interactive action event."""
        # Get user and channel info
        user = payload.get("user", {}).get("id", "")
        channel = payload.get("channel", {}).get("id", "")

        # Get action details
        actions = payload.get("actions", [])
        action_type = actions[0].get("type", "") if actions else "unknown"

        return UserQueryEvent(
            id=self.create_event_id(),
            source=self.source,
            severity=Severity.INFO,
            title=f"Slack action: {action_type}",
            description=f"User triggered action: {action_type}",
            query=f"Action: {action_type}",
            channel_id=channel,
            user_id=user,
            raw_data=payload,
        )

    async def _parse_command_event(self, payload: dict[str, Any]) -> UserQueryEvent:
        """Parse a Slack slash command event."""
        command = payload.get("command", "/night-watcher")
        text = payload.get("text", "")
        user = payload.get("user_id", "")
        channel = payload.get("channel_id", "")
        thread_ts = payload.get("thread_ts")

        return UserQueryEvent(
            id=self.create_event_id(),
            source=self.source,
            severity=Severity.INFO,
            title=f"Slack command: {command}",
            description=text[:500],
            query=text,
            channel_id=channel,
            user_id=user,
            thread_ts=thread_ts,
            raw_data=payload,
            metadata={"command": command},
        )

    async def send_response(
        self,
        channel_id: str,
        message: str,
        thread_ts: str | None = None,
        blocks: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        """Send a response to Slack.

        This method would typically call the Slack API.
        For now, it returns the message that would be sent.

        Args:
            channel_id: Channel to send message to
            message: Message text
            thread_ts: Optional thread timestamp for replies
            blocks: Optional rich formatting blocks

        Returns:
            Response data (would be Slack API response)
        """
        # In production, use slack_sdk.web.async_client.WebClient
        # from config.settings import get_settings
        # client = WebClient(token=get_settings().slack_bot_token)
        #
        # response = await client.chat_postMessage(
        #     channel=channel_id,
        #     text=message,
        #     thread_ts=thread_ts,
        #     blocks=blocks,
        # )

        return {
            "ok": True,
            "channel": channel_id,
            "ts": thread_ts or datetime.utcnow().timestamp(),
            "message": message,
            "blocks": blocks,
        }

    async def send_ephemeral(
        self,
        channel_id: str,
        user_id: str,
        message: str,
        thread_ts: str | None = None,
    ) -> dict[str, Any]:
        """Send an ephemeral message visible only to a user.

        Args:
            channel_id: Channel ID
            user_id: User ID
            message: Message text
            thread_ts: Optional thread timestamp

        Returns:
            Response data
        """
        return {
            "ok": True,
            "channel": channel_id,
            "user": user_id,
            "message": message,
        }
