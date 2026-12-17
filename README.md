# Multi-Agent Industrial Order Assistant

**[Try the product catalog](https://jkustaa.github.io/multi-agent-industrial-order-assistant/)** · [Explore 90 recorded trials](https://jkustaa.github.io/multi-agent-industrial-order-assistant/benchmarks.html)

The browser demo estimates prices and delivery times using sample data.
Stock checks, agent processing and order confirmation require the local application.

[Architecture and measured examples](docs/architecture.md) · [Continuous integration](docs/ci.md) · [Telemetry](docs/telemetry.md)

A local quotation and order demo for Westbay Industrial Supplies Oy, a fictional
Finnish supplier. Enter a Finnish or English request, review the extracted items,
watch agent and tool events, then explicitly confirm or reject the draft.
The demo uses Python 3.12, Strands Agents, Ollama, SQLite, FastAPI and Streamlit.
The optional [Amazon Bedrock integration](#amazon-bedrock-qa) uses the AWS SDK
with simulated responses for local testing. No AWS account or paid service is required.

## Browser demo and local application

| Feature | Browser demo | Local application |
| --- | --- | --- |
| Catalog and request builder | Sample catalog | Seeded catalog |
| Pricing | Estimate with sample discount option | Customer pricing and stock checks in SQLite |
| Fulfilment | Delivery estimate or pickup in Vaasa | Standard delivery to Vaasa, Tampere or Turku |
| Agents and policy citations | No | Local Ollama and RAG |
| Order approval and stock reservation | No | Explicit operator confirmation |

## Try a quote

Use `purchasing@example.com` with the seeded catalog.

> Hei! Pyydän tarjouksen 10 kpl PS-100 ja 2 kpl EM-150 Tampereelle.

Expected with the original seed data and adequate stock: EUR 1,517.15 in goods
after discount, EUR 39 freight and EUR 396.82 VAT, totaling **EUR 1,952.97**.
Open **Agent activity** to inspect tool calls. Download the draft PDF or
reject the draft. Approving a customer order reserves real units in the local
demo database. **Orders** lists committed orders and confirmation PDFs.

## Application views

<img src="docs/images/quote.png" alt="Quote draft with two products, shipping and VAT" width="620">

<details>
<summary>Agent activity</summary>

![Agent activity](docs/images/activity.png)

</details>

## Setup on macOS or Linux
Using Windows? Follow the [Windows PowerShell guide](docs/windows.md).

Install Git, uv and native Ollama. Run the following in a fresh checkout with
Ollama running. On Linux, start the Ollama service or run `ollama serve`.
Initial dependency and model downloads require network access.

```sh
uv python install 3.12
uv sync --locked
ollama pull qwen2.5:3b
ollama pull qwen3-embedding:0.6b
PYTHONPATH=src uv run python scripts/init_db.py
PYTHONPATH=src uv run python scripts/seed_db.py
PYTHONPATH=src uv run python -m order_assistant.rag build
```

Initialize and seed once on an empty database. Rebuild the index after editing
knowledge documents. Keep runtime data under data/runtime out of Git.
Intel macOS may require Rust and OpenSSL development files for cryptography.

Start each process in a separate terminal at the project root.

```sh
PYTHONPATH=src uv run python -m uvicorn order_assistant.api:app \
    --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

```sh
PYTHONPATH=src uv run streamlit run ui/quotes.py \
    --server.address 127.0.0.1 --server.port 8501 \
    --browser.gatherUsageStats false --theme.base light
```

Open [the workspace](http://127.0.0.1:8501) or [API documentation](http://127.0.0.1:8000/docs).
For Docker Desktop on macOS, follow [the Compose guide](docs/docker.md) after
preparing the data. Keep Ollama on the host. Stop native API and UI processes
before starting containers.

## Architecture

```mermaid
flowchart TD
    UI[Streamlit] --> API[FastAPI]
    API --> R[Orchestrator]
    R -->|tool delegation| D[Document]
    D --> V[Python source verification]
    V --> P[Product] --> C[Customer]
    C -->|unique SKU matches| I[Inventory per SKU] --> B[Pricing]
    C -->|unresolved| L[Delivery]
    B --> L --> Q[Quality assurance]
    K[Markdown and SQLite embeddings] --> L
    Q --> H[Human review]
    H -->|explicit confirmation| T[Recheck and reserve in SQLite]
```

The orchestrator delegates extraction. Python controls subsequent specialist
calls. Product tools resolve aliases, customer tools retrieve discount eligibility,
and inventory tools check availability. Pricing uses integer cents and basis
points. Delivery combines fixed demo freight rates with retrieved policy evidence.
QA checks consistency. A single API worker handles one quotation at a time.
[Activity](docs/activity.md) describes the NDJSON stream.
[Decisions](docs/decisions.md) explains transaction boundaries.

## Verification

```sh
PYTHONPATH=src uv run python -m pytest -q tests
PYTHONPATH=src uv run python -m pytest -q tests/test_quotation.py -k live --live
```

The first command skips the model test. The second requires both models,
a populated database, a matching index and sufficient stock.

See [observations and limitations](docs/evaluations.md).

## Scope and limits

Use synthetic data on loopback. Local callers are trusted. A sender match
does not authenticate a customer. Pending decisions expire or disappear on
restart. Input checks cover a limited quotation vocabulary and three cities.
Text-based PDF, EML and TXT uploads are supported within [document limits](docs/uploads.md).
Generated documents use [stored amounts and current labels](docs/exports.md).
Model responses may vary. CPU inference can take several minutes.

## Optional hybrid workflow · v1.3.0

Choose **Hybrid** in the local quote form. Multi-agent remains the default.
Use exact product codes and one destination. When the source and extraction
disagree, the hybrid workflow can explain a stock or catalog issue without
issuing a price or approval key. Explicit confirmation is still required.

[Four failures, safeguards and replay](docs/hybrid.md) · 30/30 regression
targets, including 15 deliberate stops. Raw model accuracy remained 9/15.

## Local benchmark · v1.2.0

[Explore the 90 trials](https://jkustaa.github.io/multi-agent-industrial-order-assistant/benchmarks.html)
or [review the reference cases, metrics and limitations](docs/evaluation.md).
Across 30 synthetic requests, hybrid met 26 targets, single and multi each
met 24. All three priced seven of seven quotable requests correctly.
Hybrid missed four of eight review cases. It remains experimental.

Replay the recorded evidence with Strands Evals without AWS or Ollama.

```sh
uv sync --locked
PYTHONPATH=src uv run --locked python scripts/score_trials.py
```

[Previous four-case study](docs/benchmark-results.md) · [Changelog](CHANGELOG.md)

## Amazon Bedrock QA

**Tested locally with the AWS SDK and simulated Bedrock responses.** This
feature is available from v1.1.0. Ollama remains the default for all roles.
Selecting `bedrock-stub` changes only the quality assurance (QA) agent.


### How it works

1. Python checks the draft locally. The [QA adapter](src/order_assistant/agents/bedrock_qa.py)
   connects Strands `BedrockModel` to a Boto3 Bedrock Runtime client.
2. Botocore `Stubber` intercepts two `Converse` calls before HTTP transport.
   The first scripted response requests the read-only `check_draft` tool.
   Its result contains only `audit_status` and `issue_count`. Customer details,
   source documents and individual issues stay local.
3. The second scripted response returns `CHECKED` or `REVIEW` based on the
   Python verdict. The [workflow](src/order_assistant/workflows/quotation.py)
   retains the original issues. Only explicit human confirmation followed
   by a successful stock and price recheck can commit an order.

### Reproduce the local checks

After `uv sync --locked`, run the [SDK tests](tests/test_bedrock_qa.py) without
Ollama or AWS. The tests block the SDK's HTTP transport and inspect both
requests for private test data.

```sh
PYTHONPATH=src uv run --locked python -m pytest -q tests/test_bedrock_qa.py
```

For the full workflow, complete the [local setup](#setup-on-macos-or-linux)
with Ollama, a seeded database and a matching RAG index. Here `--live` runs
the other roles and embeddings locally. Bedrock responses remain simulated.

```sh
ORDER_QA_PROVIDER=bedrock-stub PYTHONPATH=src uv run --locked python -m pytest -q tests/test_quotation.py -k live --live
```

On an Intel-based Mac, the Finnish email test returned an unapproved
**EUR 1,952.97** draft with two delivery citations. Separate offline tests
verified that a stock shortage requires review and that simulated timeouts
and permission errors prevent approval.

For Streamlit, set `ORDER_QA_PROVIDER=bedrock-stub` in the API environment
before starting Uvicorn. The draft identifies the simulation. The hosted
adapter is disabled by default and was only tested with a mock. No requests
were sent to AWS and no cloud charges were incurred during these tests.
See [configuration and limits](docs/aws-plan.md).
