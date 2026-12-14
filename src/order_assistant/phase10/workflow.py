import argparse
import json
from order_assistant.phase9.workflow import run as previous
from .intake import intake


def run(message, email="", *, delivery_context=None):
    return previous(message, email, structured_intake=intake, delivery_context=delivery_context)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("message")
    parser.add_argument("--email", default="")
    args = parser.parse_args()
    draft = run(args.message, args.email)
    print(json.dumps(draft, indent=2, ensure_ascii=False))
    raise SystemExit(int(draft.get("failed", False)))
