"""Local quotation workspace for the Westbay demo."""

import json
from html import escape

import httpx
import streamlit as st

from order_assistant.exports import quote_data, render_pdf
from order_assistant.settings import ORDER_API_URL

st.set_page_config(
    page_title="Westbay · Quotes", layout="centered", initial_sidebar_state="collapsed"
)
st.markdown(
    """
<style>
header[data-testid="stHeader"] {display:none}
.stApp {background:#f4f6f7;color:#152f38}
.block-container {max-width:760px;padding:clamp(2rem,7vh,5rem) 1.25rem 4rem}
.brand {display:flex;align-items:center;gap:12px;font-size:15px;font-weight:650;margin-bottom:32px}
.mark {width:36px;height:30px;background:repeating-linear-gradient(110deg,#057561 0 7px,transparent 7px 10px);
clip-path:polygon(0 100%,30% 0,100% 0,70% 100%)}
h1 {letter-spacing:-.04em;font-size:2.1rem!important;padding:0!important}
[data-testid="stForm"],[data-testid="stVerticalBlockBorderWrapper"] {border-color:#dbe3e5}
[data-testid="stForm"] {background:white;padding:clamp(1rem,4vw,2rem);border-radius:16px}
textarea,input {font-size:16px!important}
button[kind="primaryFormSubmit"] {background:#066d5c;border:none;min-height:46px}
.summary {padding:24px;border-radius:16px;background:#103d40;color:white;margin:10px 0}
.amount {font-size:36px;font-weight:600;letter-spacing:-1px}
.row {display:flex;justify-content:space-between;align-items:baseline;gap:16px;padding:14px 0;border-bottom:1px solid #dce4e5}
.row small {color:#506871;font-size:14px}
.row strong {white-space:nowrap}
</style>
<div class="brand"><div class="mark"></div>Westbay Industrial Supplies</div>
""",
    unsafe_allow_html=True,
)

state = st.session_state
state.setdefault("email", "purchasing@example.com")
state.setdefault("message", "Hei! Pyydän tarjouksen 10 kpl PS-100 ja 2 kpl EM-150 Tampereelle.")


def money(cents):
    return f"€{cents // 100:,}.{cents % 100:02d}"


def row(title, value, note=""):
    st.markdown(
        f'<div class="row"><div><b>{escape(title)}</b><br><small>{escape(note)}</small></div>'
        f"<strong>{escape(value)}</strong></div>",
        unsafe_allow_html=True,
    )


TASKS = {
    "orchestrator": "Route request",
    "document": "Read request",
    "product": "Match products",
    "customer": "Find customer",
    "inventory": "Check availability",
    "pricing": "Calculate prices",
    "delivery": "Check shipping terms",
    "quality_assurance": "Verify draft",
}


def description(item):
    key = item["event"]
    label = TASKS.get(key, key)
    return f"{label} · {item['status']} · {item['seconds']:.1f} s"


def render_log(slot, events):
    latest = {item["event"]: item["status"] for item in events}
    rows = ["Agent | Task | Latest event", "---|---|---"]
    for key, task in TASKS.items():
        name = key.replace("_", " ").title()
        rows.append(f"{name} | {task} | {latest.get(key, '—')}")
    rows.append("\n**Event log · time from start**\n")
    for item in events:
        label = item["event"]
        name = label.replace("_", " ").title() if label in TASKS else f"`{label}`"
        rows.append(f"{item['seconds']:.2f} s · {name} · {item['status']}  ")
    slot.markdown("\n".join(rows))


if (
    st.radio("Workspace", ["Quote", "Orders"], horizontal=True, label_visibility="collapsed")
    == "Orders"
):
    st.title("Orders")
    st.caption("Latest 50 confirmed orders · UTC")
    try:
        with httpx.Client(timeout=10, trust_env=False) as client:
            response = client.get(ORDER_API_URL + "/v1/orders")
            response.raise_for_status()
            orders = response.json()
    except httpx.HTTPError:
        st.error("Could not load orders. Check FastAPI and the saved totals.")
        st.stop()
    if not orders:
        st.info("No confirmed orders yet.")
    for order in orders:
        number = order["order_number"]
        total = money(order["totals"]["total_incl_vat_cents"])
        with st.expander(
            f"{order['approved_at'][:10]} · {order['company_name']} · {total} · {number[-6:]}"
        ):
            st.text(number)
            st.text(f"{order['street_address']}, {order['postal_code']} {order['city']}")
            for line in order["lines"]:
                row(
                    line["name"],
                    money(line["net_cents"]),
                    f"{line['sku']} · {line['quantity']} pcs",
                )
            row("Shipping", money(order["delivery_cost_cents"]))
            row("VAT", money(order["totals"]["vat_cents"]))
            row("Total incl. VAT", total)
            st.download_button(
                "Download confirmation PDF",
                render_pdf(order),
                number + ".pdf",
                "application/pdf",
                key=number,
            )
    st.stop()

if "draft" not in state:
    st.title("New quote")
    mode = st.radio(
        "Request source",
        ["Paste text", "Choose products", "Upload file"],
        horizontal=True,
        label_visibility="collapsed",
    )
    if mode == "Choose products":
        from order_assistant.database.seed_data import CATEGORIES, PRODUCTS

        st.caption("Browse the demo catalog. Prices and stock are checked when you create a draft.")
        categories = dict(CATEGORIES)
        category = st.selectbox("Product category", [*categories.values(), "All"])
        query = st.text_input(
            "Search in English or Finnish", placeholder="e.g. pressure or paineanturi"
        )
        products = {p[0]: p for p in PRODUCTS}
        matches = [
            sku
            for sku, item in products.items()
            if (category == "All" or categories[item[1]] == category)
            and query.strip().casefold() in " ".join((sku, item[2], *item[6:])).casefold()
        ]
        for sku in matches:
            label, add = st.columns([4, 1])
            label.write(products[sku][2])
            label.caption(sku)
            if add.button(
                "Add",
                key="add_" + sku,
                disabled=sku in state.get("cart", []) or len(state.get("cart", [])) >= 5,
            ):
                state.setdefault("cart", []).append(sku)
                st.rerun()
        if not matches:
            st.info("No matches. Try a broader search.")
        st.subheader("Selected products")
        items = []
        for sku in state.get("cart", []):
            qty, remove = st.columns([4, 1])
            n = qty.number_input(products[sku][2], min_value=1, max_value=999999, key="qty_" + sku)
            if remove.button("Remove", key="remove_" + sku):
                state.cart.remove(sku)
                st.rerun()
            items.append(f"{n} kpl {sku}")
        city = st.selectbox("Delivery city", ["Tampere", "Vaasa", "Turku"])
        dest = {"Tampere": "Tampereelle", "Vaasa": "Vaasaan", "Turku": "Turkuun"}[city]
        message = "Hei! Pyydän tarjouksen " + " ja ".join(items) + " " + dest + "." if items else ""
        st.info(message or "Choose up to five products above.")
        st.caption("Confirm the street address and postal code after reviewing the draft.")
    with st.form("quote"):
        workflow = st.radio(
            "Workflow",
            ["Multi-agent", "Hybrid"],
            index=int(state.get("draft_workflow") == "Hybrid"),
            horizontal=True,
            key="workflow_choice",
        )
        st.caption(
            "Hybrid requires exact codes and one city. Example: Quote 2 PS-100 to Vaasa. Corrections require review and cannot be approved."
        )
        email = st.text_input("Customer email", value=state.email)
        if mode == "Paste text":
            message = st.text_area("Request", value=state.message, height=152, max_chars=800)
        elif mode == "Upload file":
            upload = st.file_uploader(
                "Customer request", type=["pdf", "eml", "txt"], max_upload_size=5
            )
            st.caption("One file up to 5 MB. Use a text-based PDF, email or plain text.")
        submit = st.form_submit_button("Create draft", type="primary", use_container_width=True)
    if submit:
        source = None
        if mode == "Upload file":
            if upload is None:
                st.error("Choose a request file.")
                st.stop()
            from order_assistant.uploads import extract_upload

            try:
                message, source = extract_upload(upload.name, upload.getvalue(), email)
            except ValueError as exc:
                st.error(str(exc))
                st.stop()
        state.email, state.message = email.strip(), message.strip()
        if not state.message or not state.email:
            st.error("Enter the customer email and request.")
        else:
            try:
                events = []
                progress = st.empty()
                with st.expander("Agent activity"):
                    log = st.empty()
                progress.info("Starting the quote…")
                result = {}
                with httpx.Client(timeout=600, trust_env=False) as client:
                    with client.stream(
                        "POST",
                        ORDER_API_URL + "/v1/quotations/stream",
                        json={
                            "message": state.message,
                            "email": state.email,
                            "workflow": "hybrid" if workflow == "Hybrid" else "multi",
                        },
                    ) as response:
                        if response.is_success:
                            for line in response.iter_lines():
                                item = json.loads(line)
                                if "event" in item:
                                    events.append(item)
                                    render_log(log, events)
                                    progress.info(description(item))
                                else:
                                    result = item
                        else:
                            result = {"error": response.status_code}
                progress.empty()
                if "draft" in result:
                    if source:
                        result["draft"]["document_source"] = source
                    state.events = events
                    state.draft_workflow = workflow
                    state.draft = result["draft"]
                    st.rerun()
                else:
                    st.error(
                        {
                            404: "Restart FastAPI to enable activity streaming.",
                            409: "Another quote is running. Try again shortly.",
                            422: (
                                "Check the customer email. Use a complete request such as Quote 2 PS-100 to Vaasa."
                                if workflow == "Hybrid"
                                else "Check the customer email and request."
                            ),
                        }.get(
                            result.get("error"),
                            "Could not verify the draft. Check the request and service.",
                        )
                    )
            except httpx.TimeoutException:
                st.error("The request timed out. The local service may still be working.")
            except httpx.HTTPError:
                st.error(
                    "Cannot reach the quote service. Check that FastAPI is running on port 8000."
                )
    st.stop()

draft = state.draft
delivery = draft.get("delivery") or {}
total = draft.get("totals")
st.title("Decision receipt" if state.get("receipt") else "Quote draft")
st.caption(state.email)
provider = (draft.get("audit") or {}).get("provider")
if provider == "bedrock-stub":
    st.info("QA demo · Simulated Amazon Bedrock responses. No cloud inference.")
elif provider == "bedrock":
    st.caption("QA model provider · Amazon Bedrock")
if draft["status"] == "REVIEW_REQUIRED":
    st.warning("Review required. Check the request before continuing.")
    if state.get("draft_workflow") == "Hybrid":
        for line in draft["inventory"]:
            if line["shortage"]:
                st.text(
                    f"{line['sku']} · Requested {line['requested']} · Available {line['available']} · Short by {line['shortage']}"
                )
    for issue in draft["issues"]:
        st.text(issue)
    for product in draft["products"]:
        if product["status"] != "UNIQUE":
            st.text(
                product["query"]
                + " · "
                + (", ".join(c["sku"] for c in product["candidates"]) or "No match")
            )
elif total:
    st.markdown(
        f'<div class="summary">Total incl. VAT<div class="amount">{money(total["total_incl_vat_cents"])}</div>'
        f"{escape(delivery['city'])} · Estimated delivery in {delivery['indicative_business_days']} business days</div>",
        unsafe_allow_html=True,
    )

stock = {item["sku"]: item for item in draft["inventory"]}
names = {c["sku"]: c["name"] for p in draft["products"] for c in p["candidates"]}
for item in (draft.get("pricing") or {}).get("lines", []):
    sku = item["sku"]
    info = stock[sku]
    row(
        names.get(sku, sku),
        money(item["net_cents"]),
        f"{sku} · {info['requested']} × {money(item['unit_cents'])} · {item['discount_bps'] / 100:g}% off · {info['available']} available at quote time",
    )
if total:
    row("Shipping", money(total["freight_net_cents"]))
    row(f"VAT ({total['vat_bps'] / 100:g}%)", money(total["vat_cents"]))
with st.expander("Agent activity"):
    render_log(st.empty(), state.get("events", []))
with st.expander("Request and sources"):
    if "document_source" in draft:
        source = draft["document_source"]
        st.text(source["filename"])
        st.caption("SHA-256 · " + source["sha256"])
    st.text(state.message)
    for source in delivery.get("policy_sources", []):
        st.text(source["source"])
        st.caption(source["excerpt"])
    st.caption(f"Processing time · {draft['seconds']:.1f} s")
    st.download_button(
        "Download JSON",
        json.dumps(
            {k: v for k, v in draft.items() if k != "decision_id"},
            ensure_ascii=False,
            indent=2,
        ),
        "quote.json",
        "application/json",
    )
if draft["status"] == "DRAFT_ONLY" and not state.get("receipt"):
    st.download_button(
        "Download quotation PDF",
        render_pdf(quote_data(draft, state.email)),
        "quotation.pdf",
        "application/pdf",
    )
key = draft.get("decision_id")
if not key:
    if draft["status"] == "REVIEW_REQUIRED":
        st.info("Edit the request to resolve the review. This result cannot be approved.")
    else:
        st.warning("Restart FastAPI and create a fresh draft to enable decisions.")
if state.get("receipt"):
    receipt = state.receipt
    if receipt["status"] == "CLOSED":
        st.warning(
            "This draft is closed or expired. If you tried to approve it, "
            "check Orders before creating another quote."
        )
        if st.button("Return to request"):
            del state.receipt
            del state.draft
            st.rerun()
        st.stop()
    if receipt["status"] == "COMMITTED":
        st.success("Order saved · " + receipt["order_number"])
    else:
        st.info("Draft rejected.")
    if st.button("New quote"):
        state.pop("receipt")
        state.pop("cart", None)
        del state.draft
        state.message = ""
        st.rerun()
    st.stop()


def decide(payload):
    try:
        with httpx.Client(timeout=15, trust_env=False) as client:
            response = client.post(ORDER_API_URL + f"/v1/decisions/{key}", json=payload)
    except httpx.HTTPError:
        st.error("Decision unconfirmed. Check saved orders before submitting again.")
        st.stop()
    # A missing key may also mean an approval succeeded but its response was lost.
    if response.status_code == 409 and payload["action"] == "reject":
        state.receipt = {"status": "CLOSED"}
        st.rerun()
    if response.status_code != 200:
        st.error(
            "Check the street and five-digit postal code."
            if response.status_code == 422
            else "Decision unconfirmed. Check Orders before retrying. "
            "Use Edit request to review the request."
        )
        st.stop()
    return response.json()


if key and draft["status"] == "DRAFT_ONLY":
    with st.expander("Confirm customer order"):
        st.caption("Saving an order reserves stock. Use only after customer acceptance.")
        with st.form("approval-" + key):
            street = st.text_input("Delivery street address")
            postal = st.text_input("Postal code", max_chars=5)
            st.text(delivery["city"] + ", Finland")
            confirmed = st.checkbox("The customer accepted this quote and confirmed the address.")
            if st.form_submit_button("Approve and reserve stock", type="primary"):
                if not confirmed:
                    st.error("Confirm customer acceptance first.")
                else:
                    state.receipt = decide(
                        dict(
                            action="approve",
                            confirmed=True,
                            street=street,
                            postal=postal,
                        )
                    )
                    st.rerun()
left, right = st.columns(2)
if left.button("Edit request"):
    if key:
        decide({"action": "reject"})
    del state.draft
    st.rerun()
if right.button("Reject draft", disabled=not key):
    state.receipt = decide({"action": "reject"})
    st.rerun()
