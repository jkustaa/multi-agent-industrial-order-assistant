from pathlib import Path

import pytest

from order_assistant.agents.document import Document, verify
from order_assistant.database.connection import get_connection
from order_assistant.database.repositories import products
from order_assistant.documents import process
from order_assistant.domain import quotation as domain
from order_assistant.workflows import quotation as specialists
from order_assistant.workflows import structured_quote as workflow

EMAIL = "purchasing@example.com"
EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "phase12" / "request.eml"


@pytest.fixture
def catalog(tmp_path, monkeypatch):
    path = tmp_path / "catalog.sqlite3"
    with get_connection(path, read_only=False) as db:
        db.executescript("""
            CREATE TABLE products (id, sku, name, unit, description, is_active, category_id);
            CREATE TABLE product_aliases (product_id, alias);
            CREATE TABLE customers (id, customer_code, company_name, email, city, is_active);
            CREATE TABLE prices (product_id, unit_price_cents, currency, is_active, valid_from, valid_until);
            CREATE TABLE discount_rules (discount_bps, minimum_quantity, customer_id, category_id, is_active);
            INSERT INTO products VALUES
                (1, 'PS-100', 'Pressure Sensor', 'pcs', NULL, 1, 1),
                (2, 'EM-150', 'Electric Motor', 'pcs', NULL, 1, 2),
                (3, 'PS-200', 'Pressure Sensor 200', 'pcs', NULL, 1, 1);
            INSERT INTO product_aliases VALUES (1, 'paineanturi'), (3, 'paineanturi');
            INSERT INTO customers VALUES
                (1, 'CUST-001', 'Arctic Manufacturing Oy', 'purchasing@example.com', 'Vaasa', 1);
            INSERT INTO prices VALUES (1, 8990, 'EUR', 1, '2020-01-01', NULL), (2, 34900, 'EUR', 1, '2020-01-01', NULL);
            INSERT INTO discount_rules VALUES (500, 1, 1, NULL, 1), (300, 10, NULL, 1, 1);
        """)

    def test_connection(*_args, **_kwargs):
        return get_connection(path)

    monkeypatch.setattr(products, "get_connection", test_connection)
    monkeypatch.setattr(domain, "get_connection", test_connection)
    return path


@pytest.fixture
def workflow_without_model(catalog, monkeypatch):
    real_specialist = specialists.specialist

    def invoke_tool(role, action, trace):
        result = action()
        trace.append(
            {
                "agent": role,
                "advisory": "REVIEW"
                if role == "quality_assurance" and result["issues"]
                else "CHECKED",
            }
        )
        return result

    def inventory(sku):
        return {
            "inventory": {
                "status": "FOUND",
                "product_id": sku,
                "available_stock": {"PS-100": 48, "EM-150": 8}[sku],
                "source": "test_snapshot",
            },
            "execution": {},
        }

    monkeypatch.setattr(specialists, "specialist", invoke_tool)
    monkeypatch.setattr(specialists, "retrieve_inventory", inventory)

    def quote(lines, email=EMAIL, *, bedrock=False):
        def dispatch(role, action, trace):
            if bedrock and role == "quality_assurance":
                return real_specialist(role, action, trace)
            return invoke_tool(role, action, trace)

        if bedrock:
            monkeypatch.setattr(specialists, "specialist", dispatch)
        text = "Please quote " + " and ".join(f"{n} units of {sku}" for sku, n in lines)
        text += " for delivery to Tampere."

        def intake(message):
            document = Document(
                kind="QUOTATION",
                city="Tampere",
                items=[{"product": sku, "quantity": n} for sku, n in lines],
            )
            verified, city = verify(message, document)
            return verified, city, {"document": document.model_dump()}

        monkeypatch.setattr(workflow, "intake", intake)
        return workflow.run(text, email)

    return quote


def test_quote_uses_database_price_and_rounds_vat(workflow_without_model, catalog):
    before = catalog.read_bytes()
    quote = workflow_without_model([("PS-100", 10), ("EM-150", 2)])
    assert quote["status"] == "DRAFT_ONLY"
    assert quote["approved"] is False
    assert quote["issues"] == []
    assert [row["unit_cents"] for row in quote["pricing"]["lines"]] == [8990, 34900]
    assert quote["pricing"]["subtotal_cents"] == 151715
    assert quote["totals"]["freight_net_cents"] == 3900
    assert quote["totals"]["vat_cents"] == 39682
    assert quote["totals"]["total_incl_vat_cents"] == 195297
    assert catalog.read_bytes() == before


@pytest.mark.parametrize(
    ("product", "status"),
    [
        ("NO-999", "NOT_FOUND"),
        ("paineanturi", "AMBIGUOUS"),
    ],
)
def test_unresolved_product_skips_inventory_and_pricing(workflow_without_model, product, status):
    quote = workflow_without_model([(product, 1)])
    assert quote["products"][0]["status"] == status
    assert quote["status"] == "REVIEW_REQUIRED"
    assert quote["inventory"] == []
    assert quote["pricing"] is None
    assert quote["totals"] is None
    assert quote["approved"] is False


def test_missing_customer_requires_review(workflow_without_model):
    quote = workflow_without_model([("PS-100", 10)], email="")
    assert quote["status"] == "REVIEW_REQUIRED"
    assert quote["customer"] is None
    assert quote["approved"] is False


def test_shortage_blocks_total(workflow_without_model):
    quote = workflow_without_model([("PS-100", 49)])
    assert quote["status"] == "REVIEW_REQUIRED"
    assert quote["inventory"][0]["shortage"] == 1
    assert quote["totals"] is None
    assert quote["approved"] is False


def test_audit_catches_modified_subtotal(workflow_without_model, monkeypatch):
    execute_tool = specialists.specialist

    def invoke_tool(role, action, trace):
        result = execute_tool(role, action, trace)
        if role == "pricing":
            result["subtotal_cents"] -= 1
        return result

    monkeypatch.setattr(specialists, "specialist", invoke_tool)
    quote = workflow_without_model([("PS-100", 10)])
    assert quote["status"] == "REVIEW_REQUIRED"
    assert "Price mismatch" in quote["issues"]
    assert quote["approved"] is False


def test_live_finnish_email(live_enabled):
    from order_assistant.rag.quotation import policies

    def runner(text, email):
        return workflow.run(text, email, delivery_context=policies)

    draft = process(EXAMPLE, EMAIL, runner)
    assert draft["status"] == "DRAFT_ONLY", draft["issues"]
    assert draft["approved"] is False
    assert draft["audit"]["audit_status"] == "CLEAR"
    assert draft["totals"]["total_incl_vat_cents"] == 195297
    assert len(draft["delivery"]["policy_sources"]) == 2


@pytest.mark.parametrize(
    "start,end",
    [
        ("2020-01-01", "2020-12-31"),
        ("2999-01-01", None),
    ],
)
def test_price_outside_validity_period(catalog, start, end):
    with get_connection(catalog, read_only=False) as db:
        db.execute("UPDATE prices SET valid_from=?, valid_until=?", (start, end))
    with pytest.raises(ValueError, match="price"):
        domain.price([{"sku": "PS-100", "requested": 1}], None)


def test_historical_price_does_not_block_current_quote(catalog):
    with get_connection(catalog, read_only=False) as db:
        db.execute("INSERT INTO prices VALUES (1, 1, 'EUR', 1, '2010-01-01', '2011-01-01')")
    result = domain.price([{"sku": "PS-100", "requested": 1}], None)
    assert result["lines"][0]["unit_cents"] == 8990


def test_failure_discards_partial_data_and_exception_text():
    def intake(message):
        return [], "Tampere", {"document": message}

    def dispatch(role, action, trace):
        trace.append({"advisory": "private model output"})
        raise ValueError("private exception")

    result = specialists.run("private message", structured_intake=intake, dispatch=dispatch)
    assert result["failed"] and not result["approved"]
    assert result["status"] == "REVIEW_REQUIRED"
    assert "private" not in str(result)


@pytest.mark.parametrize("failure", [None, TimeoutError, PermissionError])
def test_bedrock_workflow(workflow_without_model, monkeypatch, failure):
    from order_assistant.agents import bedrock_qa

    quote = workflow_without_model
    monkeypatch.setenv("ORDER_QA_PROVIDER", "bedrock-stub")
    if failure:

        def fail(*args):
            raise failure("private provider error")

        monkeypatch.setattr(bedrock_qa, "qa_model", fail)
    result = quote([("PS-100", 10), ("EM-150", 2)], bedrock=True)
    assert result["approved"] is False
    if failure:
        assert result["failed"] and result["status"] == "REVIEW_REQUIRED"
        assert "private" not in str(result)
    else:
        assert result["audit"]["provider"] == "bedrock-stub"
        assert result["status"] == "DRAFT_ONLY"
        assert result["totals"]["total_incl_vat_cents"] == 195297
        assert quote([("PS-100", 99)], bedrock=True)["status"] == "REVIEW_REQUIRED"
