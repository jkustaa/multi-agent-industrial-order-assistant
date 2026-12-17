from pathlib import Path

import httpx
import pytest
from streamlit.testing.v1 import AppTest

UI = Path(__file__).resolve().parents[1] / "ui" / "quotes.py"


@pytest.mark.parametrize("button", ["Edit request", "Reject draft"])
def test_closed_draft_returns_to_request(monkeypatch, button):
    def closed(self, url, *, json):
        assert json == {"action": "reject"}
        return httpx.Response(409)

    monkeypatch.setattr(httpx.Client, "post", closed)
    app = AppTest.from_file(str(UI))
    app.session_state["message"] = "Example request"
    app.session_state["draft"] = dict(
        status="REVIEW_REQUIRED",
        decision_id="expired",
        inventory=[],
        products=[],
        issues=[],
        seconds=1,
    )
    app.run()
    next(b for b in app.button if b.label == button).click().run()
    assert not app.exception
    assert any("check Orders" in w.value for w in app.warning)
    assert not app.success
    next(b for b in app.button if b.label == "Return to request").click().run()
    assert not app.exception
    assert app.text_area[0].value == "Example request"
    assert "draft" not in app.session_state
    assert "receipt" not in app.session_state


def test_approval_conflict_preserves_draft(monkeypatch):
    from order_assistant import exports

    calls = []

    def conflict(self, url, *, json):
        calls.append(json["action"])
        return httpx.Response(409, json={"detail": "private error"})

    monkeypatch.setattr(httpx.Client, "post", conflict)
    monkeypatch.setattr(exports, "quote_data", lambda *_: {})
    monkeypatch.setattr(exports, "render_pdf", lambda _: b"test")
    app = AppTest.from_file(str(UI))
    app.session_state["draft"] = dict(
        status="DRAFT_ONLY",
        decision_id="pending",
        inventory=[],
        products=[],
        delivery={"city": "Tampere"},
        seconds=1,
    )
    app.run()
    app.text_input[0].set_value("Example street 1")
    app.text_input[1].set_value("33100")
    app.checkbox[0].check()
    next(b for b in app.button if b.label == "Approve and reserve stock").click().run()
    assert not app.exception
    assert calls == ["approve"]
    assert "Check Orders" in app.error[0].value
    assert "private" not in app.error[0].value
    assert app.session_state["draft"]["decision_id"] == "pending"
    assert "receipt" not in app.session_state


def test_offline_bedrock_is_labelled():
    app = AppTest.from_file(str(UI))
    app.session_state["draft"] = dict(
        status="REVIEW_REQUIRED",
        audit={"provider": "bedrock-stub"},
        inventory=[],
        products=[],
        issues=[],
        seconds=1,
    )
    app.run()
    assert not app.exception
    assert any("Simulated Amazon Bedrock" in item.value for item in app.info)


def test_hybrid_selection_and_uncertain_draft(monkeypatch):
    import json
    from contextlib import contextmanager

    sent = []

    @contextmanager
    def stream(self, method, url, **kwargs):
        sent.append(kwargs["json"])
        review = dict(
            status="REVIEW_REQUIRED",
            decision_id=None,
            products=[],
            issues=["Check stock"],
            seconds=1,
            inventory=[dict(sku="PS-100", requested=65, available=48, shortage=17)],
        )
        yield httpx.Response(200, text=json.dumps({"draft": review}) + "\n")

    monkeypatch.setattr(httpx.Client, "stream", stream)
    app = AppTest.from_file(str(UI)).run()
    choice = next(r for r in app.radio if r.label == "Workflow")
    assert choice.value == "Multi-agent"
    choice.set_value("Hybrid")
    next(b for b in app.button if b.label == "Create draft").click().run()
    assert not app.exception
    assert sent[0]["workflow"] == "hybrid"
    assert not any(b.label == "Approve and reserve stock" for b in app.button)
    assert any("Short by 17" in t.value for t in app.text)
    assert not any("Restart FastAPI" in w.value for w in app.warning)
    next(b for b in app.button if b.label == "Edit request").click().run()
    assert not app.exception
    assert next(r for r in app.radio if r.label == "Workflow").value == "Hybrid"
