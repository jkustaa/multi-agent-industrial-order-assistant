"""Read-only decisions. Monetary amounts are integer EUR cents."""

import re

from order_assistant.database.connection import get_connection
from order_assistant.database.repositories.products import ProductRepository


def parse(message):
    """Recognize the two supported templates before spending model tokens."""
    for start, unit, join, end in [
        ("Please provide a quotation for ", " units of ", " and ", "Delivery to"),
        ("Pyydän tarjouksen tuotteista ", " kpl ", " ja ", "Toimitus"),
    ]:
        match = re.fullmatch(
            start + r"([^\n]+)\. " + end + r" ([A-Za-zÄÖÅäöå-]+)\.", message.strip()
        )
        if match:
            break
    else:
        raise ValueError("Unsupported quotation template")
    lines = []
    for item in match[1].split(join):
        qty, _, term = item.partition(unit)
        if not re.fullmatch(r"[1-9][0-9]{0,5}", qty) or not re.fullmatch(r"[\w./ -]{1,80}", term):
            raise ValueError("Check quantity and product reference")
        lines.append((term, int(qty)))
    if len(lines) > 5 or len({t.casefold() for t, _ in lines}) != len(lines):
        raise ValueError("Use one to five distinct references")
    return lines, match[2]


def verify_document(reply, lines, city):
    header = re.fullmatch(
        r"Request type:\s*-?\s*QUOTATION\s+Products:\s*(.*?)\s+Delivery city:\s*-?\s*"
        + re.escape(city)
        + r"(?:\s+(?:Delivery time|Customer company|Contact email|Complete delivery address):\s*-?\s*MISSING)*",
        reply.strip(),
        re.S,
    )
    if not header:
        raise ValueError("Check document type, city or extraction format")
    rows = []
    for line in header[1].splitlines():
        if line.strip():
            m = re.fullmatch(r"-\s*([1-9][0-9]{0,5})\s*\|\s*(.+)", line.strip())
            if not m:
                raise ValueError("Unexpected product line")
            rows.append((m[2].casefold(), int(m[1])))
    if rows != [(t.casefold(), q) for t, q in lines]:
        raise ValueError("Extracted items differ from source")


def customer(email):
    if not email:
        return None
    with get_connection() as db:
        rows = db.execute(
            "SELECT * FROM customers WHERE lower(email)=lower(?)", (email.strip(),)
        ).fetchall()
    if len(rows) != 1 or not dict(rows[0]).get("is_active", 1):
        return None
    return {k: rows[0][k] for k in ("id", "customer_code", "company_name", "email", "city")}


def products(lines):
    repo = ProductRepository()
    return [dict(repo.search(term), requested=q) for term, q in lines]


def price(rows, buyer, *, connection=None):
    from datetime import date

    today = date.today().isoformat()
    from contextlib import nullcontext

    amounts = []
    with get_connection() if connection is None else nullcontext(connection) as db:
        for row in rows:
            qty = row["requested"]
            prices = db.execute(
                """
                SELECT pr.*, p.category_id FROM prices pr JOIN products p ON p.id=pr.product_id
                WHERE p.sku=? AND p.is_active=1
                  AND date(pr.valid_from) <= ?
                  AND (pr.valid_until IS NULL OR date(pr.valid_until) >= ?)
            """,
                (row["sku"], today, today),
            ).fetchall()
            active = [dict(p) for p in prices if dict(p).get("is_active", 1)]
            if len(active) != 1 or active[0].get("currency", "EUR") != "EUR":
                raise ValueError("Check price or currency")
            p = active[0]
            unit = p["unit_price_cents"]
            rules = db.execute(
                """
                SELECT discount_bps FROM discount_rules
                WHERE is_active=1 AND minimum_quantity<=?
                AND (customer_id IS NULL OR customer_id=?)
                AND (category_id IS NULL OR category_id=?)
            """,
                (qty, buyer["id"] if buyer else None, p["category_id"]),
            ).fetchall()
            bps = max((r[0] for r in rules), default=0)
            if type(unit) is not int or unit <= 0 or not 0 <= bps <= 10000:
                raise ValueError("Invalid price or discount")
            gross = qty * unit
            discount = (gross * bps + 5000) // 10000
            amounts.append(
                dict(
                    sku=row["sku"],
                    unit_cents=unit,
                    discount_bps=bps,
                    discount_cents=discount,
                    net_cents=gross - discount,
                )
            )
    return dict(
        currency="EUR",
        lines=amounts,
        subtotal_cents=sum(a["net_cents"] for a in amounts),
        source="prices,discount_rules",
        excludes=["tax", "freight"],
    )


def delivery(city, rows):
    days = {"Tampere": 3, "Vaasa": 2, "Turku": 4}.get(city)
    if not rows or any(r["shortage"] for r in rows):
        days = None
    return dict(
        city=city,
        indicative_business_days=days,
        source="fictional-local-policy-v1",
        confirmed=False,
    )


def audit(draft):
    issues = []
    if not draft["customer"]:
        issues.append("Verify customer email")
    if not draft["delivery"]["indicative_business_days"]:
        issues.append("Confirm lead time")
    for item in draft["products"]:
        if item["status"] != "UNIQUE":
            issues.append(f"{item['status']}: clarify {item['query']}")
    if not draft["inventory"]:
        issues.append("Inventory and pricing pending")
    else:
        if any(r["shortage"] for r in draft["inventory"]):
            issues.append("Insufficient stock")
        if draft["pricing"] is None:
            issues.append("Pricing pending")
        elif price(draft["inventory"], draft["customer"]) != draft["pricing"]:
            issues.append("Price mismatch")
    return issues
