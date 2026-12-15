from order_assistant.rag.reader import ask
from order_assistant.rag.store import search

cases = [
    ("Kuinka pitkä on PS-100:n takuu?", "Pressure sensor warranty"),
    ("What is the standard freight charge to Tampere?", "Freight rates"),
    ("Mikä on palautusaika?", "Return period"),
    ("How much power does EM-150 have?", "Motor power"),
    ("Mikä on PS-200:n mittausalue?", "Pressure ranges"),
    ("Can I combine two discounts?", "Discount selection"),
]
errors = []
for q, title in cases:
    refs = [r["source"].split(" § ")[1] for r in search(q)]
    print(q, refs, flush=True)
    if title not in refs:
        errors.append(title)
print("Retrieval hits at 4:", len(cases) - len(errors), "/", len(cases))
for q, title in cases[:2]:
    answer = ask(q, "fi" if q == cases[0][0] else "en")
    print(answer, flush=True)
    if not any(r["source"].endswith(" § " + title) for r in answer["citations"]):
        errors.append("citation: " + title)
print("Failures:", errors)
raise SystemExit(bool(errors))
