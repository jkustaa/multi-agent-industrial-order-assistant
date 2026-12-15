"""Approval transaction for a server-held quote snapshot."""

from order_assistant.domain.pricing import totals


class ApprovalConflict(ValueError):
    pass


def check_snapshot(draft, current_price, available):
    """Reject changed commercial terms or insufficient free stock."""
    audit = draft.get("audit") or {}
    if (
        draft.get("status") != "DRAFT_ONLY"
        or draft.get("approved") is not False
        or draft.get("failed")
        or draft.get("issues") != []
        or audit.get("audit_status") != "CLEAR"
        or audit.get("issues") != []
    ):
        raise ApprovalConflict("Draft requires review")
    rows = draft.get("inventory") or []
    if not rows or len({r["sku"] for r in rows}) != len(rows):
        raise ApprovalConflict("Invalid inventory lines")
    for row in rows:
        qty = row["requested"]
        stock = available.get(row["sku"])
        if type(qty) is not int or qty <= 0 or type(stock) is not int or stock < qty:
            raise ApprovalConflict("Check requested quantity and stock")
    if not current_price or current_price != draft.get("pricing"):
        raise ApprovalConflict("Pricing changed")
    delivery = draft.get("delivery") or {}
    if not delivery.get("indicative_business_days") or not delivery.get("city"):
        raise ApprovalConflict("Delivery requires review")
    expected = totals(current_price, delivery)
    if not expected or expected != draft.get("totals"):
        raise ApprovalConflict("Total changed")


def commit_approval(db, draft_id, load_pending, recheck, save):
    """Use one dedicated connection. Callbacks must never commit independently."""
    db.execute("BEGIN IMMEDIATE")
    try:
        draft = load_pending(db, draft_id)
        if draft is None:
            raise ApprovalConflict("Draft missing or already processed")
        current_price, available = recheck(db, draft)
        check_snapshot(draft, current_price, available)
        order_id = save(db, draft_id, draft)
        db.commit()
        return order_id
    except BaseException:
        db.rollback()
        raise
