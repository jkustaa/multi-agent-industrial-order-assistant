import sqlite3

import pytest

from order_assistant.services.approval import ApprovalConflict, check_snapshot, commit_approval


@pytest.fixture
def draft():
    from order_assistant.domain.pricing import totals

    price = dict(subtotal_cents=85405, currency="EUR")
    delivery = dict(city="Tampere", indicative_business_days=3)
    return dict(
        status="DRAFT_ONLY",
        approved=False,
        issues=[],
        audit=dict(audit_status="CLEAR", issues=[]),
        inventory=[dict(sku="PS-100", requested=10)],
        pricing=price,
        delivery=delivery,
        totals=totals(price, delivery),
    )


@pytest.mark.parametrize(
    "change",
    [
        {"approved": True},
        {"issues": ["Check"]},
        {"audit": None},
        {"status": "REVIEW_REQUIRED"},
        {"inventory": []},
        {"totals": {}},
        {"inventory": [{"sku": "PS-100", "requested": -1}]},
    ],
)
def test_invalid_snapshot(draft, change):
    with pytest.raises(ApprovalConflict):
        check_snapshot(draft | change, draft["pricing"], {"PS-100": 48})


def test_price_change(draft):
    with pytest.raises(ApprovalConflict, match="Pricing"):
        check_snapshot(draft, draft["pricing"] | {"subtotal_cents": 85406}, {"PS-100": 48})


def test_stock_change(draft):
    with pytest.raises(ApprovalConflict, match="stock"):
        check_snapshot(draft, draft["pricing"], {"PS-100": 9})


def test_transaction_and_duplicate(draft):
    db = sqlite3.connect(":memory:")
    db.execute("CREATE TABLE receipts (id INTEGER PRIMARY KEY)")

    def load(conn, key):
        assert conn.in_transaction
        return (
            None if conn.execute("SELECT id FROM receipts WHERE id=?", (key,)).fetchone() else draft
        )

    def recheck(conn, snapshot):
        assert conn.in_transaction
        return snapshot["pricing"], {"PS-100": 10}

    def save(conn, key, snapshot):
        return conn.execute("INSERT INTO receipts VALUES (?)", (key,)).lastrowid

    def fail(conn, key, snapshot):
        save(conn, key, snapshot)
        raise RuntimeError("Line insert failed")

    with pytest.raises(RuntimeError):
        commit_approval(db, 1, load, recheck, fail)
    assert db.execute("SELECT count(*) FROM receipts").fetchone()[0] == 0
    assert commit_approval(db, 1, load, recheck, save) == 1
    with pytest.raises(ApprovalConflict):
        commit_approval(db, 1, load, recheck, save)
    assert db.execute("SELECT count(*) FROM receipts").fetchone()[0] == 1
    db.close()
