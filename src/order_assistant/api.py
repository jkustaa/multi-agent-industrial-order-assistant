"""Local quotation API. Run one worker on loopback."""

import logging
from threading import Lock
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from order_assistant import decisions, history
from order_assistant.observability.activity import stream_quote
from order_assistant.observability.telemetry import RequestLog, invalid_request, record
from order_assistant.rag.quotation import policies
from order_assistant.workflows import compact
from order_assistant.workflows.structured_quote import run

app = FastAPI(title="Industrial Order Assistant", version="1.3.0")
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "api"])
app.add_middleware(RequestLog)
app.add_exception_handler(RequestValidationError, invalid_request)
app.include_router(decisions.router)
app.include_router(history.router)
busy = Lock()


class QuoteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)
    workflow: Literal["multi", "hybrid"] = "multi"
    message: str = Field(min_length=1, max_length=800)
    email: str = Field(max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class Draft(BaseModel):
    decision_id: str | None = None
    status: Literal["DRAFT_ONLY", "REVIEW_REQUIRED"]
    approved: Literal[False]
    issues: list[str]
    products: list[dict] = Field(default_factory=list)
    inventory: list[dict]
    pricing: dict | None
    delivery: dict | None = None
    totals: dict | None = None
    audit: dict | None = None
    seconds: float


@app.get("/health")
async def health():
    """Report process availability and local worker usage."""
    return {"status": "ok", "busy": busy.locked()}


@app.post(
    "/v1/quotations",
    responses={
        409: {"description": "Worker busy"},
        503: {"description": "Workflow failed"},
    },
)
def quote(request: QuoteRequest) -> Draft:
    """Generate an unsigned draft using local agents and indexed policies."""
    if not busy.acquire(blocking=False):
        record("quote_result", outcome="BUSY")
        raise HTTPException(409, "Quotation already running")
    try:
        runner = compact.run if request.workflow == "hybrid" else run
        result = runner(request.message, request.email, delivery_context=policies)
        if result.get("failed") or result.get("approved") is not False:
            raise ValueError("Invalid workflow outcome")
        draft = Draft.model_validate(result)
        if draft.status == "DRAFT_ONLY" and (
            draft.issues or not draft.totals or (draft.audit or {}).get("audit_status") != "CLEAR"
        ):
            raise ValueError("Inconsistent draft")
        if request.workflow == "hybrid" and draft.status == "REVIEW_REQUIRED":
            draft.pricing = draft.totals = None
        else:
            if request.workflow == "hybrid" and (
                result.get("intake", {}).get("extraction_method") != "model"
                or not result.get("customer")
                or not draft.pricing
            ):
                raise ValueError("Unverified hybrid draft")
            draft.decision_id = decisions.remember(draft, result.get("customer"))
        record("quote_result", outcome=draft.status)
        return draft
    except compact.SourceConflict:
        record("quote_result", outcome="INVALID_SOURCE")
        raise HTTPException(
            422, "Use a complete quote with quantities, product codes and one delivery city."
        ) from None
    except Exception as exc:
        record("quote_result", outcome="FAILED")
        logging.getLogger(__name__).error("Quotation failed (%s)", type(exc).__name__)
        raise HTTPException(503, "Quotation processing failed") from None
    finally:
        busy.release()


@app.post("/v1/quotations/stream", response_class=StreamingResponse)
def stream(request: QuoteRequest):
    """Stream NDJSON progress followed by one draft or error record."""
    return stream_quote(quote, request)
