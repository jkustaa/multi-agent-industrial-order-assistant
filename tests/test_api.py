import tomllib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from order_assistant import api

client = TestClient(api.app, base_url="http://127.0.0.1")
url = "/v1/quotations"
body = {
    "message": "Please quote 10 units of PS-100 for delivery to Tampere.",
    "email": "purchasing@example.com",
}


@pytest.mark.parametrize(
    "change",
    [
        {"approved": True},
        {"price": 0},
        {"message": " "},
        {"message": "x" * 801},
        {"email": "invalid"},
    ],
)
def test_invalid_input(change, monkeypatch):
    monkeypatch.setattr(api, "run", lambda *a, **kw: pytest.fail("Unexpected call"))
    assert client.post(url, json=body | change).status_code == 422


def test_busy():
    with api.busy:
        assert client.get("/health").json()["busy"] is True
        assert client.post(url, json=body).status_code == 409


@pytest.mark.parametrize("status", ["DRAFT_ONLY", "REVIEW_REQUIRED"])
def test_draft(monkeypatch, status):
    def runner(message, email, delivery_context):
        assert (message, email) == (body["message"], body["email"])
        assert delivery_context is api.policies
        clear = status == "DRAFT_ONLY"
        return dict(
            status=status,
            approved=False,
            issues=[] if clear else ["Check stock"],
            inventory=[],
            pricing=None,
            seconds=1,
            trace=["private"],
            audit={"audit_status": "CLEAR" if clear else status},
            totals={"total_incl_vat_cents": 112078} if clear else None,
        )

    monkeypatch.setattr(api, "run", runner)
    response = client.post(url, json=body)
    assert response.status_code == 200
    assert response.json()["status"] == status
    assert response.json()["approved"] is False
    assert "trace" not in response.json()


@pytest.mark.parametrize("result", [{"failed": True}, {"approved": True}, {}])
def test_failure_releases_worker(monkeypatch, result):
    monkeypatch.setattr(api, "run", lambda *a, **kw: result)
    assert client.post(url, json=body).status_code == 503
    assert not api.busy.locked()


def test_openapi_version_matches_project():
    config = Path(__file__).resolve().parents[1] / "pyproject.toml"
    project = tomllib.loads(config.read_text(encoding="utf-8"))["project"]
    assert api.app.openapi()["info"]["version"] == project["version"]
