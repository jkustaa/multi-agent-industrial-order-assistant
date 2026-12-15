from order_assistant.agents.document import Document, verify

text = "Hei! Pyydän tarjouksen 10 kpl PS-100 ja 2 kpl EM-150 Tampereelle."
data = dict(
    kind="QUOTATION",
    city="Tampere",
    items=[dict(quantity=10, product="PS-100"), dict(quantity=2, product="EM-150")],
)
assert verify(text, Document(**data)) == ([("PS-100", 10), ("EM-150", 2)], "Tampere")
for bad in [
    dict(city="Vaasa"),
    dict(kind="ORDER"),
    dict(price=12),
    dict(items=data["items"][:1]),
    dict(items=[]),
    *[
        dict(items=[dict(quantity=q, product="PS-100"), data["items"][1]])
        for q in (0, -1, True, "10", 11)
    ],
    dict(items=[dict(quantity=10, product="PS-200"), data["items"][1]]),
]:
    try:
        verify(text, Document.model_validate(data | bad))
    except ValueError:
        continue
    raise AssertionError(bad)
print("PASS: 12 offline checks")
