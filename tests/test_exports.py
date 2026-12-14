from io import BytesIO

from pypdf import PdfReader
from order_assistant import history
from order_assistant.database.connection import get_connection
from order_assistant.exports import render_pdf
from test_decisions import case, client, approve


def test_history_pdf(case, monkeypatch):
    path, url = case
    monkeypatch.setattr(history, "DATABASE_PATH", path)
    assert client.get("/v1/orders").json() == []
    receipt = client.post(url, json=approve).json()
    with get_connection(path, read_only=False) as db:
        db.execute("UPDATE prices SET unit_price_cents=5")
    order, = client.get("/v1/orders").json()
    assert order["order_number"] == receipt["order_number"]
    pdf = PdfReader(BytesIO(render_pdf(order)))
    assert len(pdf.pages) == 1
    text = pdf.pages[0].extract_text()
    for part in ["Order confirmation", "PS-100", "1,120.78", "89.90", receipt["order_number"]]:
        assert part in text


def test_inconsistent_totals(case, monkeypatch):
    path, url = case
    monkeypatch.setattr(history, "DATABASE_PATH", path)
    client.post(url, json=approve)
    with get_connection(path, read_only=False) as db:
        db.execute("UPDATE audit_events SET details='{}'")
    assert client.get("/v1/orders").status_code == 409
