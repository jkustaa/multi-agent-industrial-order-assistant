"""Single-worker local demo. Keep pending snapshots outside client control."""

import json
import sqlite3
from collections import OrderedDict
from datetime import date
from secrets import token_hex
from threading import Lock
from time import monotonic
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from order_assistant.database.connection import DATABASE_PATH, get_connection
from order_assistant.domain.quotation import price
from order_assistant.services.approval import ApprovalConflict, commit_approval

router = APIRouter()
pending = OrderedDict()
guard = Lock()


class Approval(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    action: Literal["approve"]
    confirmed: bool
    street: str = Field(min_length=3, max_length=120)
    postal: str = Field(pattern=r"^[0-9]{5}$")


class Rejection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Literal["reject"]


def remember(draft, customer):
    key = token_hex(16)
    with guard:
        pending[key] = (monotonic(), draft.model_dump(), customer)
        if len(pending) > 100:
            pending.popitem(last=False)
    return key


def recheck(db, draft):
    buyer = draft["buyer"]
    fresh = db.execute(
        "SELECT id FROM customers WHERE id=? AND email=? AND is_active=1 AND country='FI'",
        (buyer["id"], buyer["email"]),
    ).fetchone()
    if not fresh:
        raise ApprovalConflict("Customer changed")
    available = {}
    today = date.today().isoformat()
    for item in draft["inventory"]:
        sku = item["sku"]
        result = db.execute(
            """
            SELECT i.available_stock FROM inventory i JOIN products p ON p.id=i.product_id
            JOIN prices pr ON pr.product_id=p.id
            WHERE p.sku=? AND p.is_active=1 AND date(pr.valid_from)<=?
            AND (pr.valid_until IS NULL OR date(pr.valid_until)>=?)
        """,
            (sku, today, today),
        ).fetchall()
        if len(result) != 1:
            raise ApprovalConflict("Check stock and price validity")
        available[sku] = result[0][0]
    return price(draft["inventory"], buyer, connection=db), available


def save(db, key, draft):
    totals = draft["totals"]
    lines = draft["pricing"]["lines"]
    discount = sum(line["discount_cents"] for line in lines)
    net = totals["merchandise_net_cents"]
    number = "ORD-" + key.upper()
    order = db.execute(
        """
        INSERT INTO orders(order_number,customer_id,request_type,status,subtotal_cents,
                           discount_cents,total_cents,approved_at,approved_by)
        VALUES (?,?,'ORDER','COMMITTED',?,?,?,CURRENT_TIMESTAMP,'local_operator')
    """,
        (number, draft["buyer"]["id"], net + discount, discount, net),
    ).lastrowid
    for item, line in zip(draft["inventory"], lines, strict=True):
        qty = item["requested"]
        product = db.execute("SELECT id FROM products WHERE sku=?", (item["sku"],)).fetchone()[0]
        changed = db.execute(
            """
            UPDATE inventory SET quantity_reserved=quantity_reserved+?, updated_at=CURRENT_TIMESTAMP
            WHERE product_id=? AND available_stock>=?
        """,
            (qty, product, qty),
        ).rowcount
        if changed != 1:
            raise ApprovalConflict("Stock changed")
        db.execute(
            """INSERT INTO order_items(order_id,product_id,quantity,unit_price_cents,
                      discount_cents,line_total_cents) VALUES(?,?,?,?,?,?)""",
            (order, product, qty, line["unit_cents"], line["discount_cents"], line["net_cents"]),
        )
    address = draft["address"]
    db.execute(
        """INSERT INTO deliveries(order_id,street_address,postal_code,city,
                  delivery_method,delivery_cost_cents) VALUES(?,?,?,?,'STANDARD',?)""",
        (order, address.street, address.postal, totals["destination"], totals["freight_net_cents"]),
    )
    db.execute(
        """INSERT INTO audit_events(request_id,order_id,actor,event_type,details)
                  VALUES(?,?,'local_operator','ORDER_COMMITTED',?)""",
        (key, order, json.dumps(totals)),
    )
    return number


@router.post("/v1/decisions/{key}")
def decide(key: str, decision: Approval | Rejection):
    with guard:
        entry = pending.get(key)
        if not entry or monotonic() - entry[0] > 1800:
            raise HTTPException(409, "Draft closed or expired")
        _, snapshot, customer = entry
        if isinstance(decision, Rejection):
            del pending[key]
            return {"status": "REJECTED"}
        if not decision.confirmed or not customer or snapshot["status"] != "DRAFT_ONLY":
            raise HTTPException(409, "Check draft and customer confirmation")
        draft = dict(snapshot, buyer=customer, address=decision)
        try:
            with get_connection(DATABASE_PATH, read_only=False) as db:
                number = commit_approval(db, key, lambda conn, token: draft, recheck, save)
        except (ValueError, sqlite3.IntegrityError) as exc:
            raise HTTPException(
                409, "Check stock, prices and customer. Create a fresh draft."
            ) from exc
        except sqlite3.Error as exc:
            raise HTTPException(503, "Database unavailable") from exc
        del pending[key]
        return {"status": "COMMITTED", "order_number": number}
