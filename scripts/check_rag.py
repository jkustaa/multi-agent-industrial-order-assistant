"""Offline plumbing test with synthetic vectors and a scripted selector."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from order_assistant.rag import reader, store


class Reply:
    stop_reason = "end_turn"

    def __str__(self):
        return '{"ids":[1]}'


def fake(texts):
    return [[1.0, 0.0] if "24-month" in t or "Query:" in t else [0.0, 1.0] for t in texts]


with (
    TemporaryDirectory() as tmp,
    patch.object(store, "DB", Path(tmp) / "test.db"),
    patch.object(store, "embed", fake),
    patch.object(reader, "Agent") as agent,
):
    assert len(store.sections()) == 13
    store.build()
    agent.return_value.return_value = Reply()
    result = reader.ask("PS-100 takuu?", "fi")
    assert "24 kuukautta" in result["citations"][0]["excerpt"]
    assert result["citations"][0]["source"].startswith("warranty_policy.md")
    assert reader.ask("PS-999?", "en")["status"] == "REVIEW_REQUIRED"
    with patch.object(store, "MODEL", "changed"):
        try:
            store.search("test")
        except ValueError:
            pass
        else:
            raise AssertionError("Stale index accepted")
print("PASS offline: chunks, index, citation, unknown SKU, stale index")
