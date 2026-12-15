"""Opt-in policy context for the existing delivery agent."""

import argparse
import json

from order_assistant.workflows.structured_quote import run

from .store import search


def policies(city):
    hits = search(f"Standard freight rates and estimated delivery time to {city}")
    allowed = {"shipping_policy.md § Freight rates", "delivery_terms.md § Delivery estimates"}
    return [
        dict(source=h["source"], revision=h["revision"], excerpt=h["text"].splitlines()[0])
        for h in hits
        if h["source"] in allowed
    ]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("message")
    p.add_argument("--email", default="")
    args = p.parse_args()
    draft = run(args.message, args.email, delivery_context=policies)
    print(json.dumps(draft, ensure_ascii=False, indent=2))
    raise SystemExit(int(draft.get("failed", False)))
