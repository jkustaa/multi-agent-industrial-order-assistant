import pytest
from fastapi.testclient import TestClient

from order_assistant import api, decisions
from order_assistant.database.connection import get_connection, initialize_database
from order_assistant.domain.pricing import totals


def pytest_addoption(parser):
    parser.addoption("--live", action="store_true", help="Run the local Ollama evaluation")


@pytest.fixture
def live_enabled(request):
    if not request.config.getoption("--live"):
        pytest.skip("Enable with --live after seeding SQLite and indexing RAG")


@pytest.fixture
def case(tmp_path, monkeypatch):
    client = TestClient(api.app, base_url="http://127.0.0.1")
    path = tmp_path / "test.db"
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
    result = dict(
        status="DRAFT_ONLY",
        approved=False,
        issues=[],
        seconds=1,
        audit=dict(audit_status="CLEAR", issues=[]),
        customer=buyer,
        inventory=rows,
        delivery=delivery,
        pricing=price,
        totals=totals(price, delivery),
    )
    monkeypatch.setattr(api, "run", lambda *a, **k: result)
    response = client.post("/v1/quotations", json=dict(message="Example", email=buyer["email"]))
    return path, "/v1/decisions/" + response.json()["decision_id"]
