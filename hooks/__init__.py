"""Hooks module for Night-Watcher."""

from hooks.base import BaseHook, HookError, HookValidationError
from hooks.slack_hook import SlackHook
from hooks.feishu_hook import FeishuHook
from hooks.sentry_hook import SentryHook
from hooks.prometheus_hook import PrometheusHook

__all__ = [
    "BaseHook",
    "HookError",
    "HookValidationError",
    "SlackHook",
    "FeishuHook",
    "SentryHook",
    "PrometheusHook",
]
