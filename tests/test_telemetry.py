import json

from fastapi.testclient import TestClient

from order_assistant import api
from order_assistant.observability import telemetry
from order_assistant.observability.activity import observe

client = TestClient(api.app, base_url="http://127.0.0.1")


def test_headers():
    a, b = client.get("/health"), client.get("/health")
    assert a.headers["x-request-id"] != b.headers["x-request-id"]
    assert a.headers["cache-control"] == "no-store"
    assert a.headers["x-content-type-options"] == "nosniff"


def test_invalid_input_is_private():
    response = client.post("/v1/quotations", json={"email": "sensitive_value"})
    assert response.status_code == 422
    assert "sensitive_value" not in response.text


def test_decision_route_redaction(monkeypatch):
    logs = []
    monkeypatch.setattr(telemetry.logger, "info", logs.append)
    client.post("/v1/decisions/private_token", json={"action": "reject"})
    assert json.loads(logs[-1])["route"] == "/v1/decisions/{key}"
    assert "private_token" not in str(logs)


def test_failed_stream_has_matching_id(monkeypatch):
    logs = []
    monkeypatch.setattr(telemetry.logger, "info", logs.append)

    def fail(*args, **kwargs):
        observe("document", int, "private_text")

    monkeypatch.setattr(api, "run", fail)
    response = client.post(
        "/v1/quotations/stream", json={"message": "private_text", "email": "test@example.com"}
    )
    assert response.status_code == 200
    assert json.loads(response.text.splitlines()[-1]) == {"error": 503}
    events = [json.loads(line) for line in logs]
    assert {e["request_id"] for e in events} == {response.headers["x-request-id"]}
    assert {e["event"] for e in events} >= {"stream_error", "activity", "http_finished"}
    assert "private_text" not in str(logs)
    assert "test@example.com" not in str(logs)
