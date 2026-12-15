"""Per-request event stream. Only fixed labels and elapsed time enter the log."""
from contextvars import ContextVar, copy_context
from order_assistant.observability.telemetry import record
from queue import SimpleQueue
from threading import Thread
from time import monotonic
import json

from fastapi import HTTPException
from fastapi.responses import StreamingResponse

_sink = ContextVar("quotation_events", default=None)


def observe(label, function, *args, **kwargs):
    send = _sink.get()
    if send is None:
        return function(*args, **kwargs)
    send(label, "Started")
    try:
        value = function(*args, **kwargs)
    except Exception:
        send(label, "Failed")
        raise
    send(label, "Finished")
    return value


def stream_quote(handler, request):
    context = copy_context()
    queue = SimpleQueue()

    def worker():
        start = monotonic()

        def emit(label, status):
            elapsed = round(monotonic()-start, 2)
            record("activity", operation=label, status=status, seconds=elapsed)
            queue.put(dict(event=label, status=status, seconds=elapsed))

        token = _sink.set(emit)
        try:
            draft = handler(request)
            queue.put({"draft": draft.model_dump(mode="json")})
        except HTTPException as error:
            record("stream_error", code=error.status_code)
            queue.put({"error": error.status_code})
        except Exception:
            record("stream_error", code=503)
            queue.put({"error": 503})
        finally:
            _sink.reset(token)
            queue.put(None)

    def lines():
        Thread(target=context.run, args=(worker,), daemon=True).start()
        for item in iter(queue.get, None):
            yield json.dumps(item) + "\n"

    return StreamingResponse(lines(), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-store"})
