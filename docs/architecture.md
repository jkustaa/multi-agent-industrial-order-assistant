# From request to reserved order

Both quotation endpoints in `api.py` call `workflows/structured_quote.py`.
This wrapper passes `agents.document.intake` into `workflows/quotation.run`.
Inside intake, a Strands router delegates to the document agent through
`ask_order_intake_agent`. Python checks the result against the request,
then controls the specialist calls and the final write boundary.

The eight roles describe responsibilities. The inventory agent can run once
per SKU, and unresolved products skip inventory and pricing. The older
`agents/orchestrator.py` path runs when no structured intake function is
supplied, for example when running `workflows/quotation.py` directly.

| Role | Code under src/order_assistant | Responsibility |
|---|---|---|
| Orchestrator | agents/document.py (intake) | Delegate intake |
| Document | agents/document.py | Extract fields for verification |
| Product | database/repositories/products.py | Resolve multilingual aliases |
| Customer | domain/quotation.py | Match the supplied contact |
| Inventory | workflows/inventory_workflow.py | Capture original tool results per SKU |
| Pricing | domain/quotation.py and domain/pricing.py | Calculate line discounts, freight and VAT in Python |
| Delivery | rag/quotation.py | Retrieve shipping policy evidence |
| Quality assurance | domain/quotation.py and workflows/quotation.py | Check the assembled draft |

## The write boundary

```mermaid
sequenceDiagram
    actor User
    participant UI as Streamlit
    participant API as FastAPI
    participant Flow as Quotation workflow
    participant DB as SQLite
    User->>UI: Submit request
    UI->>API: POST /v1/quotations/stream
    API->>Flow: Start quotation
    Flow->>DB: Read catalog and stock
    Flow-->>API: Activity events and result
    API-->>UI: NDJSON stream
    UI-->>User: Show draft, amounts and sources
    User->>UI: Review decision
    UI->>API: POST /v1/decisions/{key}
    alt Approved and checks pass
        API->>DB: Reserve stock and persist order in one transaction
        API-->>UI: Order receipt
    else Rejected or checks fail
        API-->>UI: No new order
    end
```

Stock displayed on a draft is a snapshot. Another order may consume stock
before approval. See [decision handling](decisions.md) for transaction checks.
A checkbox records an operator's assertion of acceptance and cannot prove identity.

## Evidence and limits

In one Finnish trial the model returned a quantity of 1 and included the
requested 15 in the product description. Source verification stopped that
request before pricing. This caught an error but left the product unresolved.

Two observed runs of the two-line Tampere example took 200.1 s and 334.9 s.
Both displayed EUR 1,952.97. Conditions differed, so these observations
cannot isolate Docker overhead. In the latter run pricing took 21.55 s
while the logged calculation tool took about 0.02 s. The remaining time
includes work outside the tool. See the [three-strategy comparison](benchmark-results.md).

During the local CI rehearsal on macOS, 82 tests passed and the live evaluation
was skipped. Ruff reported 71 formatted files. Compose configuration and image
build passed. This run did not verify hosted CI, container startup or inference.
