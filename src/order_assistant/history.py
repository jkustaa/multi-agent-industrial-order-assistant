"""Read committed orders using stored monetary amounts."""

import json

from fastapi import APIRouter, HTTPException

from order_assistant.database.connection import DATABASE_PATH, get_connection

router = APIRouter()


@router.get("/v1/orders")
def orders(limit: int = 50):
    with get_connection(DATABASE_PATH) as db:
        records = db.execute(
            """
            SELECT o.id, o.order_number, o.approved_at, o.total_cents,
                   c.company_name, c.email, d.street_address, d.postal_code,
                   d.city, d.delivery_cost_cents, a.details
            FROM orders o JOIN customers c ON c.id=o.customer_id
            JOIN deliveries d ON d.order_id=o.id
            LEFT JOIN audit_events a ON a.id=(
                SELECT max(id) FROM audit_events
                WHERE order_id=o.id AND event_type='ORDER_COMMITTED')
            WHERE o.status='COMMITTED' ORDER BY o.id DESC LIMIT ?
        """,
            (max(1, min(100, limit)),),
        ).fetchall()
        output = []
        for record in records:
            order = dict(record)
            lines = [
                dict(row)
                for row in db.execute(
                    """
                SELECT p.sku, p.name, i.quantity, i.unit_price_cents AS unit_cents,
                       i.discount_cents, i.line_total_cents AS net_cents
                FROM order_items i JOIN products p ON p.id=i.product_id
                WHERE i.order_id=? ORDER BY i.id
            """,
                    (order["id"],),
                )
            ]
            try:
                totals = json.loads(order.pop("details"))
                goods = sum(line["net_cents"] for line in lines)
                base = goods + order["delivery_cost_cents"]
                if not (
                    lines
                    and goods == order["total_cents"] == totals["merchandise_net_cents"]
                    and order["delivery_cost_cents"] == totals["freight_net_cents"]
                    and totals["currency"] == "EUR"
                    and totals["destination"] == order["city"]
                    and base == totals["taxable_cents"]
                    and (base * totals["vat_bps"] + 5000) // 10000 == totals["vat_cents"]
                    and base + totals["vat_cents"] == totals["total_incl_vat_cents"]
                ):
                    raise ValueError
            except (TypeError, KeyError, ValueError):
                raise HTTPException(409, f"Check order {order['id']} totals") from None
            output.append(dict(order, lines=lines, totals=totals))
        return output
