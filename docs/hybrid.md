# Hybrid quotation review · v1.3.0

## What broke

The v1.2.0 [recording](evaluation.json) showed four hybrid source blocks on
requests that called for a specific stock or catalog review.

| Case | Source | Typed model output | Correct review in the seeded catalog |
| --- | --- | --- | --- |
| over | 49 PS-100 | 1 PS-100 | One unit short |
| wholesale | 5000 PS-100 | 5 PS-100 | 4952 units short |
| missing_sku | 8 XX-100 | 1 XX-100 | Unknown code, preserve quantity 8 |
| plural | 3 pressure sensors | Three invented A/B/C lines of three each | Ask which sensor |

Schema validation permits a positive integer even when the source has
a different number. A list of invented names can also satisfy the schema.
The old source verifier stopped all four before pricing. Its recovery rule
only covered a narrow Finnish phrase with an ambiguous one-word product.
That restriction lost the reason for review. The logs do not establish why
the model chose those particular tokens.

## Boundaries

Select **Hybrid** in the local Streamlit quote form or send
`"workflow": "hybrid"` in the same quote request. Omission retains
`multi`. The stream and ordinary API share the handler, supplied customer
email, processing lock and server-side decisions. The static site only
shows recorded results.

Use one to five lines, positive integer quantities, explicit codes and one
supported city. Examples include “Quote 2 BR-6204 and 6 PLC-200 to Turku.”
and “Tarjouspyyntö: 7 kpl TS-300 Vaasaan.” Free-form prose, additional
numbers, mixed destinations and conflicting instructions may require
rewriting. Invalid source requests return 422 or an in-stream error code.
A model or service failure can still return 503.

- The full request must match a bounded English or Finnish quotation grammar.
  Literal fields are compared with the typed extraction in sequence.
  Case and supported city suffixes can be normalized.
- A disagreement can feed catalog and availability checks only. The pricing
  guard requires agreement, a recognized buyer, exact catalog codes, matching
  inventory lines and adequate stock. A name alone cannot authorize pricing.
- A review returns neither price nor total nor a pending decision ID. A
  verified draft still requires explicit confirmation. The existing
  transaction rechecks the buyer, prices, total and stock. The browser
  cannot submit a replacement price or an approval flag to quote creation.
- This remains a single-user local demo. The pending key is a bearer
  capability. Do not expose it or the unauthenticated API to a shared network.
  The UI toggle is not an access-control boundary. Multi-agent intake retains
  its existing behavior. Verify customer identity and request before approval.

## Evidence and limits

A fresh isolated Ollama run of the same 30 synthetic requests met 30/30
targets, up from 26/30. Seven drafts, eight reviews and fifteen source
blocks were expected. Every review had zero priced lines. The raw exact
score remained 9/15. Six source-based corrections raised effective field
agreement to 15/15. Every corrected result was held for review.
The 30 trials consumed 11,787 reported chat tokens and 15 tool requests.
Median worker time was 11.55 seconds. Single and multi were not rerun.

The first version of the single-strategy runner exited nonzero on the 15
expected SourceConflict exceptions. All 30 log rows matched the JSON and
the independent Strands Evals replay. The runner now uses the same decision
scoring for a complete hybrid sweep. [Recorded evidence](hybrid.json)
is separate from the [1.2.0 three-way comparison](evaluation.md).

These are regression cases known during development. One run does not
estimate reliability on unseen mail. The opt-in decision also required
negative tests for new quantities, reordered and omitted lines, wrong
cities, document instructions, client overrides, unavailable approval
keys and competing approvals. The current scope is structured local use.

## Reproduce

After [local setup](../README.md#setup-on-macos-or-linux), run from the root.

```sh
export PYTHONPATH=src
uv run --locked python scripts/score_trials.py --hybrid
uv run --locked python -m pytest -q tests
# Fresh local Ollama run using a temporary seeded catalog and the local policy index
uv run --locked python scripts/benchmark.py --all-cases --modes hybrid
# Use the actual directory printed on startup
uv run --locked python scripts/score_trials.py --hybrid --input data/runtime/benchmarks/RUN/results.json
```

Local release verification passed all 148 tests with Ollama enabled.
The offline run passed 147 and skipped the single live test.
