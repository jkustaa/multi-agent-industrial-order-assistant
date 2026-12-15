import json

import pytest
from fastapi.testclient import TestClient
from order_assistant import api, decisions
from order_assistant.database.connection import initialize_database, get_connection
from order_assistant.domain.pricing import totals

client = TestClient(api.app, base_url="http://127.0.0.1")
approve = dict(action="approve", confirmed=True, street="Example street 1", postal="33100")


@pytest.fixture
def case(tmp_path, monkeypatch):
    path = tmp_path/"test.db"
    initialize_database(path)
    monkeypatch.setattr(decisions, "DATABASE_PATH", path)
    monkeypatch.setattr(decisions, "pending", decisions.OrderedDict())
    buyer = dict(id=1, email="buyer@example.com")
    rows = [dict(sku="PS-100", requested=10)]
    with get_connection(path, read_only=False) as db:
        db.executescript("""
        INSERT INTO customers(customer_code,company_name,email) VALUES('A','Example','buyer@example.com');
        INSERT INTO product_categories(category_code,name) VALUES('S','Sensors');
        INSERT INTO products(sku,category_id,name) VALUES('PS-100',1,'Sensor');
        INSERT INTO inventory(product_id,quantity_on_hand) VALUES(1,48);
        INSERT INTO prices(product_id,unit_price_cents,valid_from) VALUES(1,8990,'2020-01-01');
        INSERT INTO discount_rules(customer_id,discount_bps) VALUES(1,500);
        """)
        price = decisions.price(rows, buyer, connection=db)
    delivery = dict(city="Tampere", indicative_business_days=3)
    result = dict(status="DRAFT_ONLY", approved=False, issues=[], seconds=1,
                  audit=dict(audit_status="CLEAR", issues=[]), customer=buyer, inventory=rows,
                  delivery=delivery, pricing=price, totals=totals(price, delivery))
    monkeypatch.setattr(api, "run", lambda *a, **k: result)
    response = client.post("/v1/quotations", json=dict(message="Example", email=buyer["email"]))
    return path, "/v1/decisions/" + response.json()["decision_id"]


def test_commit_once(case):
    path, url = case
    assert client.post(url, json=approve).json()["status"] == "COMMITTED"
    assert client.post(url, json=approve).status_code == 409
    with get_connection(path) as db:
        assert db.execute("SELECT available_stock FROM inventory").fetchone()[0] == 38
        assert db.execute("SELECT total_cents FROM orders").fetchone()[0] == 85405
        assert db.execute("SELECT line_total_cents FROM order_items").fetchone()[0] == 85405
        assert db.execute("SELECT delivery_cost_cents FROM deliveries").fetchone()[0] == 3900
        assert json.loads(db.execute("SELECT details FROM audit_events").fetchone()[0])["total_incl_vat_cents"] == 112078


def test_rejection(case):
    path, url = case
    assert client.post(url, json={"action":"reject"}).json()["status"] == "REJECTED"
    assert client.post(url, json=approve).status_code == 409
    with get_connection(path) as db:
        assert db.execute("SELECT count(*) FROM orders").fetchone()[0] == 0


@pytest.mark.parametrize("sql", [
    "UPDATE prices SET unit_price_cents=1",
    "UPDATE prices SET valid_until='2021-01-01'",
    "UPDATE inventory SET quantity_on_hand=9",
    "UPDATE customers SET is_active=0",
    "CREATE TRIGGER fail BEFORE INSERT ON audit_events BEGIN SELECT RAISE(ABORT,'test'); END",
])
def test_conflict(case, sql):
    path, url = case
    with get_connection(path, read_only=False) as db:
        db.execute(sql)
    assert client.post(url, json=approve).status_code == 409
    with get_connection(path) as db:
        for table in ("orders", "deliveries", "order_items", "audit_events"):
            assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0
        assert db.execute("SELECT quantity_reserved FROM inventory").fetchone()[0] == 0


@pytest.mark.parametrize("change", [{"price":1}, {"postal":"abc"}, {"confirmed":False}])
def test_invalid(case, change):
    assert client.post(case[1], json=approve | change).status_code in (409,422)
