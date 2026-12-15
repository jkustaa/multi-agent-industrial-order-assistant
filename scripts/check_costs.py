if __package__ or not __import__("pathlib").Path(__file__).with_name("costs.py").exists():
    from order_assistant.domain.pricing import totals
else:
    from costs import totals

def quote(city, amount=151715, days=3):
    return totals(dict(currency="EUR", subtotal_cents=amount),
                  dict(city=city, indicative_business_days=days))

t = quote("Tampere")
assert t["taxable_cents"] == 155615
assert t["vat_cents"] == 39682
assert t["total_incl_vat_cents"] == 195297
assert quote("Vaasa")["freight_net_cents"] == 1200
assert quote("Turku")["freight_net_cents"] == 4900
assert quote("Unknown") is None
assert quote("Tampere", days=None) is None
assert totals(None, {}) is None
assert quote("Vaasa",100)["vat_cents"] == 332
print("Freight and VAT checks passed")
