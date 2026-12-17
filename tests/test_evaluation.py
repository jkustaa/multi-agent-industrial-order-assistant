import pytest
from scripts.score_trials import evaluate, replay

from order_assistant.scenarios import GOLD


def test_block_and_crash_are_distinct():
    row = dict(case="no_qty", mode="hybrid", model_streams=1)
    assert evaluate(row)["actual"] == "technical"
    assert not evaluate(row)["correct"]
    block = row | dict(source_error=True)
    assert evaluate(block)["correct"]
    assert evaluate(block)["raw"] is None
    assert not evaluate(block | dict(case="local"))["correct"]
    assert not evaluate(block | dict(evidence={"approved": True, "failed": True}))["correct"]


def test_recovery_does_not_inflate_raw_accuracy():
    doc = dict(kind="QUOTATION", items=[dict(product="paineanturi", quantity=15)], city="Tampere")
    result = evaluate(dict(case="ambiguous", mode="multi", raw=doc | dict(city="Vaasa"), fixed=doc))
    assert not result["raw"] and result["repaired"] and not result["correct"]


def test_replay_rejects_missing_or_duplicate_pairs():
    assert 30 <= len(GOLD) <= 50
    with pytest.raises(ValueError):
        replay([{"case": "fi", "mode": "multi"}] * len(GOLD) * 3)


def test_wrong_shortage_cannot_pass_even_with_review():
    from order_assistant.reference import SOURCES, assess

    doc = dict(kind="QUOTATION", items=[dict(product="PS-100", quantity=49)], city="Vaasa")
    out = dict(
        approved=False,
        buyer=True,
        issues=True,
        totals=None,
        status="REVIEW_REQUIRED",
        products=["UNIQUE"],
        inventory=[["PS-100", 49, 2]],
        delivery=dict(city="Vaasa", policy_sources=[{"source": s} for s in SOURCES]),
    )
    assert assess("over", doc, out) == "review_mismatch"
    out["inventory"][0][-1] = 1
    assert assess("over", doc, out) == "pass"
