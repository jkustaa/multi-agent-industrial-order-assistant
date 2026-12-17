# v1.2.0 · Independent quotation evaluation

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

- Replay the recorded evidence with Strands Evals and explore individual requests on the [benchmark page](https://jkustaa.github.io/multi-agent-industrial-order-assistant/benchmarks.html).
- Added coverage for competing approvals, missing source fields and hostile document instructions.
- Added a bounded, opt-in Claude QA probe using the existing adapter. Only the offline stub was exercised.
- [Method and reproduction instructions](https://github.com/jkustaa/multi-agent-industrial-order-assistant/blob/v1.2.0/docs/evaluation.md)
