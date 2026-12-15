"""Illustrative mainland Finnish domestic sales, one shipment, one VAT rate."""

ORIGIN = "Westbay Industrial Supplies Oy, Vaasa, Finland"
# Fictional zones: net flat freight cents per consignment.
FREIGHT = {"vaasa": 1200, "tampere": 3900, "turku": 4900}
VAT_BPS = 2550


def totals(pricing, delivery):
    if not pricing or not delivery["indicative_business_days"]:
        return None
    freight = FREIGHT.get(delivery["city"].strip().casefold())
    if freight is None:
        return None
    amount = pricing["subtotal_cents"]
    if pricing["currency"] != "EUR" or type(amount) is not int or amount < 0:
        raise ValueError("Invalid merchandise subtotal")
    base = amount + freight
    vat = (base * VAT_BPS + 5000) // 10000
    return dict(
        currency="EUR",
        origin=ORIGIN,
        destination=delivery["city"],
        merchandise_net_cents=amount,
        freight_net_cents=freight,
        taxable_cents=base,
        vat_bps=VAT_BPS,
        vat_cents=vat,
        total_incl_vat_cents=base + vat,
        policy="FI-demo-v1",
    )
