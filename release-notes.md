# v1.0.0 · Multi-Agent Industrial Order Assistant

Turn a Finnish or English request into a priced quotation, inspect the evidence behind it and decide whether to reserve stock. This project uses fictional data from Westbay Industrial Supplies Oy.

[Try the browser demo](https://jkustaa.github.io/multi-agent-industrial-order-assistant/) for a price estimate with delivery or pickup in Vaasa. The demo uses sample data and never sends an order. [Run the application locally](https://github.com/jkustaa/multi-agent-industrial-order-assistant#setup-on-macos-or-linux) to use the agents and check stock.

## What happens before stock is reserved?

- Eight Strands agent roles process text, email or text-based PDF requests with local Ollama models. The operator can inspect tool activity and delivery policy citations.
- Python checks extracted items against the request and calculates discounts, freight and VAT in integer cents. Ambiguous requests need review.
- After explicit human confirmation, the application rechecks customer details, prices and stock. SQLite saves the order and reserves stock in one transaction.

## What did the comparison show?

Across [36 recorded local trials](https://jkustaa.github.io/multi-agent-industrial-order-assistant/benchmarks.html), two agents working with Python had the lowest median latency in each of four cases. Overall medians were 13.25 seconds for the hybrid workflow, 18.88 seconds for one agent and 92.06 seconds for eight roles. All trials passed their case checks. Six needed recovery from the original message. These results cover a small sample on one machine.

## Scope

Run one API worker on localhost with synthetic data. Local callers are trusted. Pending drafts expire after 30 minutes and disappear on restart. Check saved orders after an uncertain approval. Delivery times are estimates.

The application runs locally without AWS credentials. An optional Amazon Bedrock comparison is planned after v1.0.0.
