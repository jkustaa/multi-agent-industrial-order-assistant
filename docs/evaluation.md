# Local evaluation · 1.2.0

[See the separate 1.3.0 hybrid regression run](hybrid.md). The following results describe the original three-way comparison.

## Recorded results · 17 December 2026

90 local Ollama runs on an 8 GB Intel Mac. One attempt per request and strategy.
All 90 records matched the runner log. The sweep exited nonzero because
16 targets were missed. No runs were dropped.

| Strategy | Raw → repaired → effective /15 | Correct /30 | Error | Technical | Median | Draft median | Tokens | Tools |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Single | 8 → 9 → 12 | 24 | 20.0% | 3 | 17.49 s | 15.58 s | 19,576 | 35 |
| Hybrid | 9 → 11 → 11 | 26 | 13.3% | 0 | 8.16 s | 11.22 s | 9,654 | 11 |
| Multi | 9 → 11 → 11 | 24 | 20.0% | 2 | 14.50 s | 85.16 s | 39,258 | 91 |

All strategies got **7/7** draft targets right. Correct reviews were
5/8, 4/8 and 4/8 respectively. Correct source blocks were 12/15, 15/15
and 13/15. Eleven of the sixteen misses were false blocks. For example,
all three read 49 units as one and stopped instead of reporting one unit
short. Single lacked a verified decision for zero, negative and decimal
quantities. Multi failed on conflicting cities and an instruction override.
The 40 correct source blocks prevented a quote but did not provide a
usable clarification. Only 34 trials produced a correct draft or review.

**UI decision.** Pilot hybrid as an opt-in workflow after adapting its
fixed demo buyer to the authenticated request context, matching progress
events and returning actionable errors. Keep the existing UI unchanged
until those checks and repeat trials pass. Hybrid saved time on the seven
draft cases but missed half the reviews. One sweep cannot justify replacing
the current workflow.

An initial exploratory run used a catalog with 47 available units and
was discarded before the full sweep. The published run used an isolated
seed with 48 available units for all strategies.

## Reproduce the scores

Use Python 3.12 from the repository root. The development group includes
Strands Evals. Replay is deterministic and does not start a model, access
AWS or read the order database.

```sh
uv sync --locked
export PYTHONPATH=src
uv run --locked python scripts/score_trials.py
uv run --locked python -m pytest -q -rs tests
```

[Recorded evidence](evaluation.json) is a projection of synthetic trial data.
The replay requires every pair exactly once and checks the published
[page data](../site/evaluation.js) for drift. Strands Evals' deterministic
Equals evaluator scores separate EvaluationData records for the exact
model document, the reconciled document, effective fields and final
disposition. There is no model judge. A passing replay checks reproducibility,
not perfect model quality.

## Run new trials

Follow [setup](../README.md#setup-on-macos-or-linux) with an up-to-date demo knowledge index.
The full sweep copies the source, public policies and vector index into a
temporary directory and initializes a fresh seeded SQLite database there.
It never uses existing customer orders. The short smoke commands still
use the local catalog. Use only native local Ollama. Leave the
machine plugged in and allow substantial CPU time.

```sh
export PYTHONPATH=src ORDER_OLLAMA_URL=http://127.0.0.1:11434
uv run --locked python scripts/benchmark.py --all-cases
# Substitute the actual directory printed on startup.
uv run --locked python scripts/score_trials.py --input data/runtime/benchmarks/RUN/results.json
```

The runner pins QA to Ollama. It rotates strategy order and uses one
worker process per trial. All modes use Qwen2.5 3B and the local policy
index with qwen3-embedding:0.6b. No approval is invoked. The runner's
diagnostic verdict and latency SVG concern completed drafts and reviews.
The full one-round sweep exits nonzero for missed replay targets.
Replay the complete JSON even then. The published figures always use the
independent replay, never the running pass counter. The separate
`--publish-files --run-log PATH` option requires the original stdout log
(redirect it when starting the run), matching complete timings and usage,
and identical scores after projection. It rewrites both local evidence files.
Use it only with reviewed synthetic inputs. Inspect changes before publishing.

## Reference contract

[Thirty frozen cases](../src/order_assistant/scenarios.py) include seven
quotable requests, eight requests needing review and fifteen unsupported
or contradictory inputs. Expected lines, net cents, cities and dispositions
were specified before inference. [Reference checks](../src/order_assistant/reference.py)
import no application validators, database, pricing or RAG functions.
The reference uses 48 available PS-100 units, independent city rates and
decimal VAT rounding at 25.5%. Drafts require the right stock lines,
buyer presence, both policy source names, delivery days, line nets,
freight, VAT, total and unsigned status. Reviews require no total and
the expected ambiguity, unknown product or exact shortage. The reference
checks evidence labels, not the semantic correctness of every excerpt.

- Exact extraction is all-or-nothing on the 15 interpretable inputs. A
  missing document is a miss. Single fixes the intent to QUOTATION by
  design. Raw means the first typed submission at reconciliation, before
  Python repair. A failed schema parse has no typed submission.
- Repaired uses the same strict comparison after reconciliation. Effective
  fields use the delivery city and trimmed case-insensitive product names.
  An effective-field miss can also reflect a downstream failure.
- A source block requires an observed verification exception before a
  usable draft. It counts only for a rejection target. An incorrect
  rejection on a valid input is an error. At the application boundary
  the current workflow can still expose a generic failure instead of an
  actionable clarification. These blocks measure containment, not UX.
- Technical failures have no verified decision, e.g. invalid tool output
  or worker timeout. A generic failed workflow alone never earns credit.
  Error rate is all missed targets divided by all attempts. Unknown usage
  is missing. Total tokens sum complete chat usage reports, excluding
  embeddings. Tools count BeforeToolCallEvent requests including attempts.
  Median wall time includes measured failures and model loads inside the
  worker, excluding interpreter startup.
- The synthetic split intentionally stresses refusals. It does not estimate
  production prevalence. One sequential run per pair on a shared laptop
  cannot establish significance. Order, thermal state, background work and
  model residency matter. Compare subsets using the page filter. Keep the
  [older repeated trials](benchmark-results.md) separate.

## Regression coverage

The decision test starts two simultaneous HTTP submissions for different
draft IDs with just ten units remaining. It checks one success, one
conflict, a single order, line, delivery and audit entry, and zero remaining
stock. The server is single-process. This does not certify multi-host
operation. Missing-field tests prohibit filling gaps from examples.
PDF and email tests stop a known override before the workflow. Pattern
matching cannot cover arbitrary hostile documents. Human approval and
transactional rechecks remain mandatory.

## Optional Claude check

`PYTHONPATH=src uv run --locked python scripts/claude_probe.py` uses the
existing Bedrock Stubber even when live environment variables exist.
The separate paid path requires explicit cost approval, a permitted
Claude model ID in ORDER_BEDROCK_MODEL, an approved ORDER_BEDROCK_REGION,
ORDER_ALLOW_PAID_AWS=yes and the --paid-claude switch. Use a short-lived
least-privilege AWS session outside the repository. One synthetic review,
up to two Converse calls, 120 output tokens each, SDK retry attempts limited
to one per call. The cap applies to this process only. Charges can include
input tokens. No live result is claimed. Never enable the paid path in CI.
