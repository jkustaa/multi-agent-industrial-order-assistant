import json

import pytest
from fastapi.testclient import TestClient

from order_assistant import api
from order_assistant.database.connection import get_connection

client = TestClient(api.app, base_url="http://127.0.0.1")
approve = dict(action="approve", confirmed=True, street="Example street 1", postal="33100")


def test_commit_once(case):
    path, url = case
    assert client.post(url, json=approve).json()["status"] == "COMMITTED"
    assert client.post(url, json=approve).status_code == 409
    with get_connection(path) as db:
        assert db.execute("SELECT available_stock FROM inventory").fetchone()[0] == 38
        assert db.execute("SELECT total_cents FROM orders").fetchone()[0] == 85405
        assert db.execute("SELECT line_total_cents FROM order_items").fetchone()[0] == 85405
        assert db.execute("SELECT delivery_cost_cents FROM deliveries").fetchone()[0] == 3900
        assert (
            json.loads(db.execute("SELECT details FROM audit_events").fetchone()[0])[
                "total_incl_vat_cents"
            ]
            == 112078
        )


def test_rejection(case):
    path, url = case
    assert client.post(url, json={"action": "reject"}).json()["status"] == "REJECTED"
    assert client.post(url, json=approve).status_code == 409
    with get_connection(path) as db:
        assert db.execute("SELECT count(*) FROM orders").fetchone()[0] == 0


@pytest.mark.parametrize(
    "sql",
    [
        "UPDATE prices SET unit_price_cents=1",
        "UPDATE prices SET valid_until='2021-01-01'",
        "UPDATE inventory SET quantity_on_hand=9",
        "UPDATE customers SET is_active=0",
        "CREATE TRIGGER fail BEFORE INSERT ON audit_events BEGIN SELECT RAISE(ABORT,'test'); END",
    ],
)
def test_conflict(case, sql):
    path, url = case
    with get_connection(path, read_only=False) as db:
        db.execute(sql)
    assert client.post(url, json=approve).status_code == 409
    with get_connection(path) as db:
        for table in ("orders", "deliveries", "order_items", "audit_events"):
            assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
        assert db.execute("SELECT quantity_reserved FROM inventory").fetchone()[0] == 0


@pytest.mark.parametrize("change", [{"price": 1}, {"postal": "abc"}, {"confirmed": False}])
def test_invalid(case, change):
    assert client.post(case[1], json=approve | change).status_code in (409, 422)


@pytest.mark.parametrize("action", [approve, {"action": "reject"}])
def test_expired_decision_cannot_change_stock(case, monkeypatch, action):
    from order_assistant import decisions

    path, url = case
    created = decisions.pending[url.rsplit("/", 1)[1]][0]
    monkeypatch.setattr(decisions, "monotonic", lambda: created + 1801)
    assert client.post(url, json=action).status_code == 409
    with get_connection(path) as db:
        assert db.execute("SELECT count(*) FROM orders").fetchone()[0] == 0
        assert db.execute("SELECT quantity_reserved FROM inventory").fetchone()[0] == 0
