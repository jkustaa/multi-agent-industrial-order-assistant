"""Per-request event stream. Only fixed labels and elapsed time enter the log."""
from contextvars import ContextVar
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
    queue = SimpleQueue()

    def worker():
        start = monotonic()

        def emit(label, status):
            queue.put(dict(event=label, status=status, seconds=round(monotonic()-start, 2)))

        token = _sink.set(emit)
        try:
            draft = handler(request)
            queue.put({"draft": draft.model_dump(mode="json")})
        except HTTPException as error:
            queue.put({"error": error.status_code})
        except Exception:
            queue.put({"error": 503})
        finally:
            _sink.reset(token)
            queue.put(None)

    def lines():
        Thread(target=worker, daemon=True).start()
        for item in iter(queue.get, None):
            yield json.dumps(item) + "\n"

    return StreamingResponse(lines(), media_type="application/x-ndjson",
                             headers={"Cache-Control": "no-store"})
