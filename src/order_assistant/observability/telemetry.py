"""Operational JSON events for the local API."""

import json
import logging
from contextvars import ContextVar
from time import monotonic
from uuid import uuid4

from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.datastructures import MutableHeaders

request_id = ContextVar("request_id", default=None)
logger = logging.getLogger("uvicorn.error.order_assistant")


def record(event, **fields):
    logger.info(json.dumps(dict(event=event, request_id=request_id.get(), **fields)))


async def invalid_request(request, error: RequestValidationError):
    return JSONResponse(
        {"detail": "Invalid request. Check required fields and values."}, status_code=422
    )


class RequestLog:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        started = monotonic()
        token = request_id.set(uuid4().hex)
        status = 500
        complete = False

        async def forward(message):
            nonlocal status, complete
            if message["type"] == "http.response.start":
                status = message["status"]
                headers = MutableHeaders(scope=message)
                headers["X-Request-ID"] = request_id.get()
                headers["Cache-Control"] = "no-store"
                headers["X-Content-Type-Options"] = "nosniff"
            await send(message)
            if message["type"] == "http.response.body" and not message.get("more_body"):
                complete = True

        try:
            await self.app(scope, receive, forward)
        finally:
            route = getattr(scope.get("route"), "path", "unmatched")
            record(
                "http_finished",
                route=route,
                status=status,
                complete=complete,
                elapsed_ms=round((monotonic() - started) * 1000),
            )
            request_id.reset(token)
