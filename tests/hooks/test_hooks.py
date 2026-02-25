"""Tests for hooks module."""

import pytest
from hooks import SlackHook, SentryHook, PrometheusHook


class TestSlackHook:
    """Tests for SlackHook."""

    @pytest.mark.asyncio
    async def test_validate_request_no_secret(self, slack_mention_payload):
        """Test request validation without secret (dev mode)."""
        hook = SlackHook()
        body = b'{"event": {"text": "test"}}'
        headers = {}

        result = await hook.validate_request(body, headers)
        assert result is True

    @pytest.mark.asyncio
    async def test_parse_message_event(self, slack_mention_payload):
        """Test parsing Slack message event."""
        hook = SlackHook()
        event = await hook.parse_event(slack_mention_payload)

        assert event is not None
        assert event.source == "slack"
        assert event.type == "user_query"
        assert "How do I fix this error" in event.query

    @pytest.mark.asyncio
    async def test_parse_non_mention_message(self):
        """Test that non-mention messages are rejected."""
        hook = SlackHook()
        payload = {
            "event": {
                "type": "message",
                "text": "Hello everyone",
                "user": "U123",
                "channel": "C123",
            }
        }

        with pytest.raises(Exception):
            await hook.parse_event(payload)


class TestSentryHook:
    """Tests for SentryHook."""

    @pytest.mark.asyncio
    async def test_parse_alert_payload(self, sentry_alert_payload):
        """Test parsing Sentry alert."""
        hook = SentryHook()
        event = await hook.parse_event(sentry_alert_payload)

        assert event is not None
        assert event.source == "sentry"
        assert event.type == "alert_incident"
        assert event.severity == "high"
        assert event.service == "my-service"

    @pytest.mark.asyncio
    async def test_invalid_payload(self):
        """Test invalid payload rejection."""
        hook = SentryHook()

        with pytest.raises(Exception):
            await hook.parse_event({"invalid": "payload"})


class TestPrometheusHook:
    """Tests for PrometheusHook."""

    @pytest.mark.asyncio
    async def test_parse_alert_payload(self, prometheus_alert_payload):
        """Test parsing Prometheus alert."""
        hook = PrometheusHook()
        event = await hook.parse_event(prometheus_alert_payload)

        assert event is not None
        assert event.source == "prometheus"
        assert event.type == "alert_incident"
        assert event.severity == "critical"
        assert event.alert_name == "HighErrorRate"

    @pytest.mark.asyncio
    async def test_missing_alerts(self):
        """Test missing alerts array."""
        hook = PrometheusHook()

        with pytest.raises(Exception):
            await hook.parse_event({"no": "alerts"})
