# Phase 9 • Local quotation drafts

Run from the project root with native Ollama and the existing seeded database.

```sh
PYTHONPATH=src uv run python scripts/evaluate_phase9.py
PYTHONPATH=src uv run python -m order_assistant.workflows.quotation --email purchasing@example.com "Please provide a quotation for 10 units of PS-100 and 2 units of EM-150. Delivery to Tampere."
PYTHONPATH=src uv run python -m order_assistant.workflows.quotation "Pyydän tarjouksen tuotteista 15 kpl paineanturia. Toimitus Tampere."
```

The existing Orchestrator delegates to Document (the renamed text intake agent).
The old tool name is retained for compatibility. Python checks the extracted lines
against the two input templates before continuing. Product and Customer use
bound catalog and email lookups. A unique candidate per row enables Inventory
and Pricing. Delivery checks an illustrative policy. Quality Assurance checks
the draft and flags issues. Each of the five new agents has one scoped tool
and a separate advisory response. Only verified tool values feed calculations.
QA can request review but cannot approve. All drafts require human review.

Use synthetic data only. CLI and existing traces contain input text and email.
Contact email is a separate operator input, not authentication. Quotes assume
the current seeded EUR prices. The largest eligible active discount per line
wins, without stacking. Round discounts half up to cents. Freight and tax
are excluded. Delivery estimates for Tampere, Vaasa and Turku are fictional
business days without calendar or carrier validation. No reservation or write.
No PDF, RAG, live carrier, or order submission. Display text is untrusted.

Only the two documented message formats are supported, with up to five
distinct lines and one-word cities. Terms must exactly match a SKU, name
or alias after normalization. An intake rewrite can block a legitimate
request. The evaluation uses the original seed and checks data and routing,
not advisory text quality. Inspect issues even on passing runs.
