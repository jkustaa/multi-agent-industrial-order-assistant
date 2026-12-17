"""Shared compact workflow. No benchmark inputs or order writes."""

import re

from order_assistant.agents import document
from order_assistant.observability.activity import observe
from order_assistant.tools.inventory_tools import lookup_stock
from order_assistant.workflows import quotation as flow


class SourceConflict(ValueError):
    """The request cannot be interpreted as a complete literal quote."""


def direct_stock(sku):
    return {"inventory": lookup_stock(sku), "execution": {"method": "python"}}


def run(text, email, *, delivery_context, hybrid=True, doc=None):
    if doc is None:
        doc = observe("document", document.extract, text)
    try:
        if hybrid:
            verified, method = document.reconcile(text, doc, literal=True)
        else:
            verified, method = document.reconcile(text, doc)
        lines, city = document.verify(text, verified)
    except ValueError as exc:
        raise SourceConflict("Check the full quotation request") from exc

    def dispatch(role, action, trace):
        if role == "quality_assurance" and hybrid:
            return flow.specialist(role, action, trace)
        if hybrid:
            return observe(role, action)
        return action()

    def intake(_):
        return lines, city, dict(document=verified.model_dump(), extraction_method=method)

    def pricing_issues(out):
        problems = []
        if method != "model":
            problems.append(
                "Extraction differed from the request. Confirm quantities, codes and destination."
            )
        if not out["customer"]:
            problems.append("Select a known customer before pricing.")
        if any(not re.fullmatch(r"[A-Za-z]+-[0-9]+", sku) for sku, _ in lines):
            problems.append("Use exact catalog codes before pricing.")
        if out["inventory"]:
            if [(r["sku"].casefold(), r["requested"]) for r in out["inventory"]] != [
                (sku.casefold(), qty) for sku, qty in lines
            ]:
                problems.append("Catalog codes differ from the request.")
            if any(r["shortage"] for r in out["inventory"]):
                problems.append("Verify stock before pricing.")
        return problems

    result = flow.run(
        text,
        email,
        structured_intake=intake,
        delivery_context=delivery_context,
        dispatch=dispatch,
        stock_lookup=direct_stock,
        require_qa_advisory=hybrid,
        pricing_guard=pricing_issues if hybrid else None,
    )
    if not hybrid or result.get("failed"):
        return result

    if result["issues"] or result["status"] != "DRAFT_ONLY":
        result.update(status="REVIEW_REQUIRED", pricing=None, totals=None)
        result["audit"].update(
            audit_status="REVIEW_REQUIRED",
            issue_count=len(result["issues"]),
            issues=list(result["issues"]),
        )
    return result
