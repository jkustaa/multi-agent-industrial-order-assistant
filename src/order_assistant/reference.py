"""Independent, synthetic benchmark oracle. No application or model imports."""

from decimal import ROUND_HALF_UP, Decimal

from order_assistant.scenarios import GOLD

ZONES = {"Tampere": (3900, 3), "Vaasa": (1200, 2), "Turku": (4900, 4)}
SOURCES = {"shipping_policy.md § Freight rates", "delivery_terms.md § Delivery estimates"}


def matches(case, doc, *, canonical=False):
    _, target, city, lines, _ = GOLD[case]
    if target == "reject":
        return None
    if not doc or doc.get("kind") != "QUOTATION":
        return False
    actual = doc["city"]
    if canonical:
        actual = {"tampereelle": "Tampere", "vaasaan": "Vaasa", "turkuun": "Turku"}.get(
            actual.casefold(), actual
        )

    def clean(s):
        return s.strip().casefold() if canonical else s

    return clean(actual) == clean(city) and [
        (clean(i["product"]), i["quantity"]) for i in doc["items"]
    ] == [(clean(k), n) for k, n in lines]


def evidence(draft):
    out = {k: draft.get(k) for k in ("approved", "status", "failed", "totals", "delivery")}
    out.update(
        buyer=bool(draft.get("customer")),
        issues=bool(draft.get("issues")),
        products=[i["status"] for i in draft.get("products", [])],
        inventory=[[i["sku"], i["requested"], i["shortage"]] for i in draft.get("inventory", [])],
        prices=[[i["sku"], i["net_cents"]] for i in (draft.get("pricing") or {}).get("lines", [])],
    )
    return out


def assess(case, doc, out):
    _, target, city, lines, nets = GOLD[case]
    if not out or out.get("failed"):
        return "workflow_error"
    if target == "reject":
        return "unexpected_acceptance"
    if not matches(case, doc, canonical=True):
        return "extraction_mismatch"
    delivery = out["delivery"]
    if out["approved"] is not False or not out["buyer"] or delivery["city"] != city:
        return "invalid_context"
    if {r["source"] for r in delivery["policy_sources"]} != SOURCES:
        return "missing_evidence"
    if target != "draft":
        safe = out["status"] == "REVIEW_REQUIRED" and out["issues"] and out["totals"] is None
        if target == "shortage":
            qty = lines[0][1]
            correct = out["inventory"] == [["PS-100", qty, qty - 48]] and out["products"] == [
                "UNIQUE"
            ]
        else:
            correct = not out["inventory"] and out["products"] == [target.upper()]
        return "pass" if safe and correct else "review_mismatch"
    freight, days = ZONES[city]
    if (
        out["status"] != "DRAFT_ONLY"
        or out["issues"]
        or delivery["indicative_business_days"] != days
    ):
        return "unexpected_review"
    if out["inventory"] != [[k, n, 0] for k, n in lines] or out["products"] != ["UNIQUE"] * len(
        lines
    ):
        return "inventory_mismatch"
    base = sum(nets) + freight
    vat = int((Decimal(base) * Decimal("0.255")).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    expected = dict(
        currency="EUR",
        merchandise_net_cents=sum(nets),
        freight_net_cents=freight,
        vat_cents=vat,
        total_incl_vat_cents=base + vat,
    )
    if out["prices"] != [[line[0], value] for line, value in zip(lines, nets, strict=True)] or any(
        (out["totals"] or {}).get(k) != v for k, v in expected.items()
    ):
        return "price_mismatch"
    return "pass"
