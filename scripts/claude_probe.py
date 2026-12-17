"""One synthetic QA check. No catalog, documents, order or UI access."""

import argparse
import os
import re
from unittest.mock import patch

from order_assistant.agents.bedrock_qa import qa_model, summary
from order_assistant.workflows.quotation import execute_specialist


def probe(live=False):
    if live and (
        os.getenv("ORDER_ALLOW_PAID_AWS") != "yes"
        or not re.fullmatch(
            r"(?:(?:us|eu|apac|global)\.)?anthropic\.claude-[a-zA-Z0-9.:-]+",
            os.getenv("ORDER_BEDROCK_MODEL", ""),
        )
    ):
        raise ValueError("Explicit paid authorization and a Claude model are required")
    audit = summary(dict(audit_status="REVIEW_REQUIRED", issue_count=1, issues=["synthetic"]))
    trace = []
    with qa_model("bedrock" if live else "bedrock-stub", audit["audit_status"]) as model:
        client = model.client
        original = client.converse
        calls = 0

        def bounded(**kwargs):
            nonlocal calls
            if calls >= 2:
                raise RuntimeError("QA call budget exhausted")
            calls += 1
            return original(**kwargs)

        with patch.object(client, "converse", bounded):
            execute_specialist("quality_assurance", lambda: audit, trace, model=model)
    return dict(live=live, calls=calls, correct=trace[0]["advisory"].strip() == "REVIEW")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--paid-claude", action="store_true")
    result = probe(parser.parse_args().paid_claude)
    print(result)
    raise SystemExit(int(not result["correct"]))
