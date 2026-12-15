"""Live local integration evaluation. Run from the repository root."""

import json

from order_assistant.database.connection import get_connection
from order_assistant.workflows.quotation import run

cases = [
    (
        "Please provide a quotation for 10 units of PS-100 and 2 units of EM-150. Delivery to Tampere.",
        "full",
    ),
    ("Pyydän tarjouksen tuotteista 15 kpl paineanturia. Toimitus Tampere.", "ambiguous"),
    ("Please provide a quotation for 49 units of PS-100. Delivery to Tampere.", "short"),
]
failures = []
for message, case in cases:
    r = run(message, "purchasing@example.com")
    print(json.dumps(r, indent=2, ensure_ascii=False))
    try:
        assert not r.get("failed") and not r["approved"]
        assert r["customer"]["customer_code"] == "CUST-001"
        roles = [t["agent"] for t in r["trace"]]
        assert roles == ["product", "customer"] + ([] if case == "ambiguous" else ["pricing"]) + [
            "delivery",
            "quality_assurance",
        ]
        if case == "ambiguous":
            assert r["products"][0]["status"] == "AMBIGUOUS"
            assert not r["inventory"] and not r["pricing"] and r["status"] == "REVIEW_REQUIRED"
        elif case == "short":
            assert r["inventory"][0]["shortage"] == 1 and "Insufficient stock" in r["issues"]
        else:
            assert r["audit"]["audit_status"] == "CLEAR"
            assert r["audit"]["issue_count"] == 0
            assert r["status"] == "DRAFT_ONLY"
            assert r["issues"] == []
            assert [i["available"] for i in r["inventory"]] == [48, 8]
            assert r["delivery"]["indicative_business_days"] == 3
            with get_connection() as db:
                base = dict(
                    db.execute(
                        "SELECT p.sku, pr.unit_price_cents FROM products p JOIN prices pr ON pr.product_id=p.id"
                    )
                )
            amounts = [10 * base["PS-100"], 2 * base["EM-150"]]
            assert r["pricing"]["subtotal_cents"] == sum(x - (x + 10) // 20 for x in amounts)
            assert all(i["discount_bps"] == 500 for i in r["pricing"]["lines"])
        print("PASS", case)
    except Exception as exc:
        failures.append(case)
        print("FAIL", case, repr(exc))
print("Failed cases", failures)
raise SystemExit(bool(failures))
