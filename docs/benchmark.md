> See [the 30-case Strands Evals protocol](evaluation.md) for the current comparison. The four-case commands below are retained for repeatability.

# Local quotation benchmark

Run from the root with a seeded catalog, current RAG index and native Ollama.
Use qwen2.5:3b and qwen3-embedding:0.6b. Keep the system idle and do not
approve orders during the experiment. No web server is required.

    PYTHONPATH=src uv run --locked python scripts/benchmark.py
    PYTHONPATH=src uv run --locked python scripts/benchmark.py --cases fi en ambiguous shortage --repeat 3

The first command is a smoke test. The second runs 36 sequential trials.
Each case rotates the first strategy across rounds. Each trial starts a fresh
Python worker. Ollama is shared, so model residency and system load can vary.
The default worker deadline is 900 seconds. A timeout ends the client worker.
The script saves results after each trial in data/runtime/benchmarks and
returns a failure status if any trial fails. Never commit local runtime data.

* Single: one Strands agent submits literal items and city to one composite
  prepare_quote tool. The input class is fixed to quotation. Python verifies
  the source and runs the business rules and audit.
* Hybrid: schema-based Document agent, Python operations, QA specialist.
* Multi: existing router, Document and downstream specialists. Inventory runs
  once per SKU. Eight roles do not imply eight model calls.

All three reuse the same SQLite lookups, pricing, delivery evidence and
deterministic audit. They never call approval. Different prompts and tool
granularity are part of each strategy. This is a comparison of complete
strategies, not a causal estimate of the cost of one additional agent.

## Reading the reports

JSON and CSV contain per-trial outcomes. The SVG shows medians for passed
trials and pass counts. Compare the same cases across modes, including
failures. For repeatability compare verdict, status, extraction method and
total across rounds. Report sample sizes and failures alongside timings.

* seconds excludes process launch and imports. python_peak_mib covers worker
  lifetime RSS including imports, excluding Ollama, Docker and other processes.
* model_streams counts OllamaModel stream starts. tool_requests counts Strands
  BeforeToolCallEvent events, including delegation, not successful operations.
  embedding_batches counts separate RAG calls. tokens sums provider input and
  output counts, excluding embeddings, or is null for incomplete coverage.
* The FI and EN fixtures require matching products, quantities, availability,
  line amounts, shipping, VAT, total and sources. The other cases require
  review for the correct reason without a total. A crash never earns credit.
  These checks catch specific discrepancies, not every hallucination in prose.
  An ambiguous line can be recovered by existing source reconciliation.
* A failed trial is diagnostic. Confirm stock, seeded prices and index freshness
  before attributing failures to a model. See the [recorded results](benchmark-results.md).

[Strands hooks](https://strandsagents.com/latest/documentation/docs/user-guide/concepts/agents/hooks/)
