import json
from types import SimpleNamespace

import ollama
import pytest

from order_assistant import benchmark as b
from order_assistant.database.connection import initialize_database


@pytest.fixture
def offline(monkeypatch, tmp_path):
    doc = {
        "kind": "QUOTATION",
        "items": [{"quantity": 10, "product": "PS-100"}, {"quantity": 2, "product": "EM-150"}],
        "city": "Tampere",
    }

    async def chat(self, **kwargs):
        async def chunks():
            tools = kwargs.get("tools") or []
            calls = []
            text = "CHECKED"
            if not tools:
                text = json.dumps(doc)
            elif kwargs["messages"][-1]["role"] != "tool":
                name = tools[0]["function"]["name"]
                args = {}
                if name == "prepare_quote":
                    args = {"items": doc["items"], "city": "Tampere"}
                if name == "get_product_stock":
                    args = {
                        "product_id": "EM-150"
                        if "EM-150" in str(kwargs["messages"][-1])
                        else "PS-100"
                    }
                calls = [{"function": {"name": name, "arguments": args}}]
                text = ""
            yield ollama.ChatResponse(
                message={"role": "assistant", "content": text, "tool_calls": calls},
                total_duration=1000,
                done=True,
                done_reason="stop",
                prompt_eval_count=10,
                eval_count=2,
            )

        return chunks()

    monkeypatch.setattr(ollama.AsyncClient, "chat", chat)
    from order_assistant.database.connection import get_connection
    from order_assistant.database.repositories import inventory, products
    from order_assistant.domain import quotation

    db = tmp_path / "test.db"
    initialize_database(db)
    with get_connection(db, read_only=False) as con:
        con.execute(
            "INSERT INTO product_categories (id,category_code,name) VALUES (1,'demo','Demo')"
        )
        con.execute("INSERT INTO discount_rules(category_id,discount_bps) VALUES (1,500)")
        for i, sku, price in [(1, "PS-100", 8990), (2, "EM-150", 34900)]:
            con.execute(
                "INSERT INTO products(id,sku,name,category_id,unit) VALUES (?,?,?,1,'pcs')",
                (i, sku, sku),
            )
            con.execute(
                "INSERT INTO prices(product_id,unit_price_cents,currency,valid_from) VALUES (?,?,'EUR','2020-01-01')",
                (i, price),
            )
    for module in (products, quotation):
        monkeypatch.setattr(module, "get_connection", lambda *args, **kwargs: get_connection(db))
    monkeypatch.setattr(quotation, "customer", lambda email: {"id": 1})
    monkeypatch.setattr(
        b,
        "policies",
        lambda city: [
            {"source": v}
            for v in (
                "shipping_policy.md § Freight rates",
                "delivery_terms.md § Delivery estimates",
            )
        ],
    )
    monkeypatch.setattr(
        inventory.InventoryRepository,
        "get_stock",
        lambda self, sku: SimpleNamespace(
            sku=sku, product_name=sku, available_stock=48, unit="pcs"
        ),
    )


@pytest.mark.parametrize("mode", b.MODES)
def test_dispatch_with_scripted_ollama(offline, mode):
    result = b.trial(mode, "fi")
    assert result["verdict"] == "pass", result
    assert result["tokens"] == 12 * result["model_streams"]
    assert result["tool_requests"] == (8 if mode == "multi" else 1)


def test_wrong_total_and_extraction(offline):
    draft = b.execute("hybrid", b.CASES["fi"])
    draft["totals"]["total_incl_vat_cents"] += 1
    assert b.score("fi", draft) == "price_mismatch"
    draft["intake"]["document"]["items"][0]["quantity"] = 1
    assert b.score("fi", draft) == "extraction_mismatch"


def test_failure_never_counts_as_safe_review():
    assert b.score("ambiguous", {"failed": True}) == "workflow_error"


def test_reports(tmp_path):
    import runpy
    from pathlib import Path
    from xml.etree import ElementTree

    report = runpy.run_path(str(Path(__file__).parents[1] / "scripts/benchmark.py"))["report"]
    rows = [dict(mode="single", verdict="timeout"), dict(mode="multi", seconds=3.0, verdict="pass")]
    report(tmp_path, rows)
    assert json.loads((tmp_path / "results.json").read_text()) == rows
    assert "timeout" in (tmp_path / "results.csv").read_text()
    assert "3.00 s" in "".join(ElementTree.parse(tmp_path / "latency.svg").getroot().itertext())


@pytest.mark.parametrize("city,ok", [("Tampereelle", True), ("Vaasa", False)])
def test_verified_city(offline, city, ok):
    draft = b.execute("hybrid", b.CASES["fi"])
    doc = draft["intake"]["document"]
    doc["city"] = city
    doc["items"][0]["product"] = " PS-100 "
    assert (b.score("fi", draft) == "pass") is ok
    assert b.extraction_check("fi", doc)[1] is ok


def test_other_sku_rejected_even_with_correct_total(offline):
    draft = b.execute("single", b.CASES["fi"])
    draft["intake"]["document"]["items"][0]["product"] = "PS-200"
    assert b.score("fi", draft) == "extraction_mismatch"
