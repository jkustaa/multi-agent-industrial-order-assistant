from order_assistant.workflows.structured_quote import run

failed = []
for case, text in [
    ("en", "Hello! Please quote 10 units of PS-100 and 2 units of EM-150 for delivery to Tampere."),
    ("fi", "Hei! Pyydän tarjouksen 10 kpl PS-100 ja 2 kpl EM-150 Tampereelle."),
    ("ambiguous", "Pyydän tarjouksen 15 paineanturia Tampereelle."),
]:
    r = run(text, "purchasing@example.com")
    print(case, r.get("intake"), r["issues"], r["seconds"])
    try:
        assert not r.get("failed") and not r["approved"]
        if case == "ambiguous":
            assert r["status"] == "REVIEW_REQUIRED" and r["products"][0]["status"] == "AMBIGUOUS"
            assert r["intake"]["document"]["items"] == [{"quantity": 15, "product": "paineanturia"}]
            assert {c["sku"] for c in r["products"][0]["candidates"]} == {
                "PS-100",
                "PS-200",
                "PS-300",
            }
            assert not r["approved"] and r["pricing"] is None
            assert not r["inventory"] and r["totals"] is None
        else:
            assert r["status"] == "DRAFT_ONLY" and r["audit"]["audit_status"] == "CLEAR"
            assert r["totals"]["total_incl_vat_cents"] == 195297
            assert [(i["sku"], i["requested"]) for i in r["inventory"]] == [
                ("PS-100", 10),
                ("EM-150", 2),
            ]
    except (AssertionError, KeyError, TypeError):
        failed.append(case)
print("Failed cases:", failed)
raise SystemExit(bool(failed))
