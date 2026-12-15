import json

from fastapi.testclient import TestClient

from order_assistant import api
from order_assistant.observability.activity import observe

client = TestClient(api.app, base_url="http://127.0.0.1")


def events():
    response = client.post(
        "/v1/quotations/stream", json={"message": "Test", "email": "buyer@example.com"}
    )
    assert response.headers["content-type"].startswith("application/x-ndjson")
    return [json.loads(line) for line in response.iter_lines()]


def test_stream(monkeypatch):
    def run(*args, **kwargs):
        observe("inventory", observe, "get_product_stock", lambda: 48)
        return dict(
            status="REVIEW_REQUIRED",
            approved=False,
            issues=["Review"],
            inventory=[],
            pricing=None,
            seconds=1,
        )

    monkeypatch.setattr(api, "run", run)
    records = events()
    assert [r["event"] for r in records[:-1]] == [
        "inventory",
        "get_product_stock",
        "get_product_stock",
        "inventory",
    ]
    assert records[-1]["draft"]["approved"] is False


def test_busy_stream():
    with api.busy:
        assert events() == [{"error": 409}]


def test_stream_failure(monkeypatch):
    def run(*args, **kwargs):
        observe("document", int, "private")

    monkeypatch.setattr(api, "run", run)
    records = events()
    assert records[1]["status"] == "Failed"
    assert records[-1] == {"error": 503}
    assert "private" not in str(records)
    assert not api.busy.locked()
