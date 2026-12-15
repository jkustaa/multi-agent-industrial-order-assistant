"""Single-page PDF for the supported one-to-five line Finnish demo."""

from io import BytesIO

from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen.canvas import Canvas


def amount(cents):
    return f"{cents // 100:,}.{cents % 100:02d}"


def quote_data(draft, email):
    names = {c["sku"]: c["name"] for p in draft["products"] for c in p["candidates"]}
    qty = {i["sku"]: i["requested"] for i in draft["inventory"]}
    lines = [
        dict(line, name=names[line["sku"]], quantity=qty[line["sku"]])
        for line in draft["pricing"]["lines"]
    ]
    return dict(lines=lines, totals=draft["totals"], email=email, city=draft["delivery"]["city"])


def render_pdf(data):
    buf = BytesIO()
    canvas = Canvas(buf, pagesize=A4)
    green, ink, muted = "#086D60", "#14393D", "#496266"
    order = data.get("order_number")
    title = "Order confirmation" if order else "Quotation draft"
    canvas.setTitle(title)
    canvas.setAuthor("Westbay Industrial Supplies Oy")

    def label(x, y, value, size=10, color=ink, bold=False, right=False, width=490):
        font = "Helvetica-Bold" if bold else "Helvetica"
        text = " ".join(str(value).split())
        while text and canvas.stringWidth(text, font, size) > width:
            text = text[:-2].rstrip() + "…"
        canvas.setFont(font, size)
        canvas.setFillColor(HexColor(color))
        draw = canvas.drawRightString if right else canvas.drawString
        draw(x, y, text)

    def bar(y, height, color):
        canvas.setFillColor(HexColor(color))
        canvas.rect(40, y, 515, height, fill=1, stroke=0)

    bar(794, 5, green)
    label(40, 765, "Westbay Industrial Supplies Oy", 14, green, True)
    label(555, 765, "VAASA  /  FINLAND", 9, muted, right=True)
    label(40, 708, title, 26, ink, True)
    label(40, 684, order or "For review only", 10, muted)
    if order:
        label(555, 684, data["approved_at"] + " UTC", 9, muted, right=True)
    label(40, 636, "CUSTOMER", 9, green, True)
    label(309, 636, "DELIVERY", 9, green, True)
    label(40, 615, data.get("company_name") or data["email"], 11, bold=True, width=250)
    if order:
        label(40, 596, data["email"], 10, muted, width=250)
    label(309, 615, data.get("street_address", data["city"]), 11, bold=True, width=244)
    label(
        309,
        596,
        (data["postal_code"] + " " + data["city"] + ", FI")
        if order
        else "Finland · Address pending",
        width=244,
    )
    bar(531, 30, "#E4F2EF")
    label(48, 542, "PRODUCT", 9, green, True)
    for x, header in [(261, "QTY"), (347, "UNIT"), (442, "DISCOUNT"), (547, "NET EUR")]:
        label(x, 542, header, 9, green, True, True)
    if not 1 <= len(data["lines"]) <= 5:
        raise ValueError("Expected 1–5 lines")
    y = 507
    for line in data["lines"]:
        label(48, y, line["name"], 10, bold=True, width=184)
        label(48, y - 14, line["sku"], 8, muted)
        for x, key in [
            (261, "quantity"),
            (347, "unit_cents"),
            (442, "discount_cents"),
            (547, "net_cents"),
        ]:
            label(x, y, line[key] if key == "quantity" else amount(line[key]), right=True)
        bar(y - 24, 0.6, "#CADBD9")
        y -= 42
    t = data["totals"]
    for caption, key in [
        ("Goods after discounts", "merchandise_net_cents"),
        ("Standard freight", "freight_net_cents"),
        ("Taxable amount", "taxable_cents"),
        (f"VAT ({t['vat_bps'] / 100:g}%)", "vat_cents"),
    ]:
        label(304, y, caption, color=muted)
        label(547, y, amount(t[key]), right=True)
        y -= 21
    bar(y - 28, 42, ink)
    label(52, y - 12, "Total including VAT", 12, "#FFFFFF", True)
    label(543, y - 12, "EUR " + amount(t["total_incl_vat_cents"]), 16, "#FFFFFF", True, True)
    label(40, 103, "Delivery dates require separate confirmation.", 10, muted)
    bar(79, 1, "#CADBD9")
    label(40, 56, "FICTIONAL DEMO   /   NOT AN INVOICE", 8, muted, True)
    canvas.save()
    return buf.getvalue()
