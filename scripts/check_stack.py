"""Read-only smoke checks for the local Compose stack."""

import json
import os
from urllib.request import ProxyHandler, build_opener

opener = build_opener(ProxyHandler({}))


def fetch(url):
    with opener.open(url, timeout=10) as response:
        return json.load(response)


if "ORDER_API_URL" in os.environ:
    api = os.environ["ORDER_API_URL"]
    assert fetch(api + "/health")["status"] == "ok"
    print("UI to API OK. Committed orders:", len(fetch(api + "/v1/orders")))
else:
    from order_assistant.database.connection import get_connection
    from order_assistant.rag.store import DB, MODEL, digest, sections

    with get_connection() as db:
        assert db.execute("PRAGMA quick_check").fetchone()[0] == "ok"
        print("SQLite OK. Products:", db.execute("SELECT COUNT(*) FROM products").fetchone()[0])
    data = sections()
    with get_connection(DB) as db:
        rows = db.execute("SELECT ref, rev FROM chunks").fetchall()
    assert dict(rows) == dict.fromkeys(data, digest(data)), "Check RAG index"
    print("RAG index OK. Sections:", len(data))
    models = fetch(os.environ["ORDER_OLLAMA_URL"] + "/api/tags")["models"]
    missing = {"qwen2.5:3b", MODEL} - {row["name"] for row in models}
    if missing:
        raise SystemExit(f"Missing local models: {missing}")
    print("Ollama reachable. Both model tags found.")
