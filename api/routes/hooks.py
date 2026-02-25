"""Hook routes for Night-Watcher."""

from fastapi import APIRouter, Request, HTTPException
from fastapi.responses import JSONResponse

from config.logging_config import get_logger
from hooks import SlackHook, FeishuHook, SentryHook, PrometheusHook
from config.settings import get_settings

logger = get_logger("HooksRouter")
router = APIRouter()


def get_hook_configs():
    """Get hook configurations from settings."""
    settings = get_settings()
    return {
        "slack": {"slack_signing_secret": settings.slack_signing_secret},
        "feishu": {"feishu_app_secret": settings.feishu_app_secret},
        "sentry": {"sentry_webhook_secret": settings.sentry_webhook_secret},
        "prometheus": {},
    }


@router.post("/slack")
async def slack_webhook(request: Request):
    """Handle Slack webhook events."""
    body = await request.body()
    headers = dict(request.headers)

    hook = SlackHook(get_hook_configs()["slack"])
    event, error = await hook.handle(body, headers)

    if error:
        if "Invalid request" in str(error):
            raise HTTPException(status_code=401, detail="Invalid signature")
        raise HTTPException(status_code=400, detail=str(error))

    if event is None:
        # URL verification or other non-event
        return JSONResponse({"status": "ok"})

    # Queue event for processing
    # For now, log and return
    logger.info("Slack event received", event_id=event.id, event_type=event.type)

    # TODO: Send to event processor
    # response = await process_event(event)

    return JSONResponse({
        "status": "ok",
        "event_id": event.id,
        "message": "Event received, processing...",
    })


@router.post("/feishu")
async def feishu_webhook(request: Request):
    """Handle Feishu webhook events."""
    body = await request.body()
    headers = dict(request.headers)

    hook = FeishuHook(get_hook_configs()["feishu"])
    event, error = await hook.handle(body, headers)

    if error:
        raise HTTPException(status_code=400, detail=str(error))

    if event is None:
        return JSONResponse({"status": "ok"})

    logger.info("Feishu event received", event_id=event.id, event_type=event.type)

    return JSONResponse({
        "status": "ok",
        "event_id": event.id,
    })


@router.post("/sentry")
async def sentry_webhook(request: Request):
    """Handle Sentry alert webhooks."""
    body = await request.body()
    headers = dict(request.headers)

    hook = SentryHook(get_hook_configs()["sentry"])
    event, error = await hook.handle(body, headers)

    if error:
        raise HTTPException(status_code=400, detail=str(error))

    if event is None:
        return JSONResponse({"status": "ok"})

    logger.info(
        "Sentry alert received",
        event_id=event.id,
        service=event.metadata.get("service", "unknown"),
        severity=event.severity,
    )

    # TODO: Process alert immediately for critical issues
    # response = await process_alert(event)

    return JSONResponse({
        "status": "ok",
        "event_id": event.id,
        "message": "Alert received, analyzing...",
    })


@router.post("/prometheus")
async def prometheus_webhook(request: Request):
    """Handle Prometheus Alertmanager webhooks."""
    body = await request.body()
    headers = dict(request.headers)

    hook = PrometheusHook(get_hook_configs()["prometheus"])
    event, error = await hook.handle(body, headers)

    if error:
        raise HTTPException(status_code=400, detail=str(error))

    if event is None:
        return JSONResponse({"status": "ok"})

    logger.info(
        "Prometheus alert received",
        event_id=event.id,
        alert_name=event.alert_name,
        severity=event.severity,
    )

    return JSONResponse({
        "status": "ok",
        "event_id": event.id,
    })
