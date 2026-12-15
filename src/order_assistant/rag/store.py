"""Small exact cosine index over company Markdown sections."""

import hashlib
import json
import math
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from ollama import Client

from order_assistant.settings import ORDER_OLLAMA_URL

ROOT = Path(__file__).resolve().parents[3]
DB = ROOT / "data/runtime/knowledge11.sqlite3"
MODEL = "qwen3-embedding:0.6b"


def sections():
    result = {}
    for path in sorted((ROOT / "knowledge").glob("*.md")):
        for section in re.split("^## ", path.read_text(encoding="utf-8"), flags=re.M):
            if not section.strip():
                continue
            title, *body = section.strip().splitlines()
            key = f"{path.name} § {title}"
            if key in result or len(body) != 2 or len(section) > 700:
                raise ValueError(f"Expected a unique heading and two short EN/FI lines: {key}")
            result[key] = "\n".join(body)
    if not result:
        raise ValueError("No sections found")
    return result


def embed(texts):
    client = Client(host=ORDER_OLLAMA_URL, timeout=180, trust_env=False)
    vectors = client.embed(model=MODEL, input=texts, truncate=False, keep_alive="30s").embeddings
    if len(vectors) != len(texts):
        raise ValueError("Incomplete embedding batch")
    return [[x / norm for x in v] for v in vectors for norm in [math.hypot(*v)]]


def digest(data):
    return hashlib.sha256(json.dumps([MODEL, data]).encode()).hexdigest()


def build():
    data = sections()
    texts = [f"{key}\n{body}" for key, body in data.items()]
    vectors = []
    for i in range(0, len(texts), 4):
        vectors.extend(embed(texts[i : i + 4]))
    DB.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(DB)) as db, db:
        db.execute("CREATE TABLE IF NOT EXISTS chunks(ref TEXT PRIMARY KEY, rev TEXT, vec TEXT)")
        db.execute("DELETE FROM chunks")
        rev = digest(data)
        db.executemany(
            "INSERT INTO chunks VALUES(?,?,?)",
            [(k, rev, json.dumps(v)) for k, v in zip(data, vectors, strict=True)],
        )
    print("Indexed", len(data), "sections", rev[:12])


def search(question):
    if not question.strip() or len(question) > 350:
        raise ValueError("Expected a short question")
    data = sections()
    if not DB.exists():
        raise ValueError("Run build first")
    with closing(sqlite3.connect(DB.as_uri() + "?mode=ro", uri=True)) as db:
        records = db.execute("SELECT ref,rev,vec FROM chunks").fetchall()
    rev = digest(data)
    if len(records) != len(data) or any(r != rev for _, r, _ in records):
        raise ValueError("Knowledge changed. Rebuild index.")
    q = embed(["Instruct: Retrieve passages answering this customer question\nQuery: " + question])[
        0
    ]
    hits = []
    for ref, _, raw in records:
        score = sum(a * b for a, b in zip(q, json.loads(raw), strict=True))
        hits.append(dict(source=ref, text=data[ref], cosine=round(score, 5), revision=rev[:12]))
    return sorted(hits, key=lambda h: -h["cosine"])[:4]
