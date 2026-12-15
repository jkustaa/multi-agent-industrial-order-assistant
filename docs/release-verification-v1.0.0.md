# v1.0.0 release verification

On 15 December 2026 the local release candidate passed the checks below on an
Intel-based Mac with 8 GB RAM, macOS Sonoma 14.8.9 and Python 3.12.16.
The working tree included uncommitted changes on top of `11ff022`.
No AWS services were used. The public Pages deployment was pending at the time of this local check.

## Local checks

| Check | Observed result |
| --- | --- |
| Locked environment, Ruff lint and format, Compose configuration | Passed, 75 Python files already formatted |
| Offline pytest suite | 100 passed in 14.76 s, one opt-in live test skipped |
| Separate Finnish email live test | 1 passed in 465.20 s, 10 deselected |
| Native Ollama | Used qwen2.5:3b and qwen3-embedding:0.6b |
| SQLite and RAG | 30 products, all 13 index references and revisions matched the knowledge base |
| Docker build and startup | API and UI healthy on loopback ports 18000 and 18501, OpenAPI version 1.0.0 |
| Container connectivity | UI reached API, API reached native Ollama and found both models |

The live test produced an unapproved draft with a clear audit, two delivery
citations and a total of EUR 1,952.97. Docker was building during part of
the native run. These timings are unsuitable for comparing environments.

## Browser and transaction checks

The isolated Compose stack used a newly seeded database and a copy of the
verified index. The Streamlit example requested 10 PS-100 and 2 EM-150 units
for Tampere. Agent activity was visible. The draft took 241.7 seconds and
cited freight rates and delivery estimates. The displayed three business days
were indicative. Goods after discount were EUR 1,517.15, freight EUR 39.00
and VAT EUR 396.82, giving EUR 1,952.97.

Submitting without confirmation displayed a warning. A simulated confirmation
then created one committed order and one audit event. The order history showed
the same total. Available stock fell from 48 to 38 for PS-100 and from 8 to 6
for EM-150. SQLite integrity and foreign key checks passed. The original
database retained its available quantities of 47 and 8. The test containers
were removed and both original containers remained healthy.

The local static catalog calculated EUR 1,952.97 for delivery and EUR 1,904.02
for Vaasa pickup. The benchmark explorer opened successfully.

## Why the public catalog was older

The public index matched the Git blob from [successful run 49605331884](https://github.com/jkustaa/multi-agent-industrial-order-assistant/actions/runs/49605331884)
at `774f922`. It lacked pickup and the estimate. The next
[run 49606308887](https://github.com/jkustaa/multi-agent-industrial-order-assistant/actions/runs/49606308887)
at `11ff022` uploaded artifact `16911107839` at 17:45:22.654 UTC. At
17:45:23.095 UTC the deployment action reported zero artifacts. Both HTML
files downloaded later from that artifact were byte-identical to the local
files. The timing suggests a visibility delay, but the service-side cause
is unknown.

The revised workflow separates packaging and deployment, uses the v5 Pages
actions and checks the current run for the exact unexpired artifact ID.
It makes up to six checks with 31 seconds of scheduled backoff. The REST
check and the deployment action use different interfaces, so the check
cannot guarantee that deployment will succeed.

Local follow-up checks passed for YAML parsing, staging exactly two pages,
immediate visibility, delayed visibility and rejection of a different ID.
The read-only query returned the expected ID for the failed run. The offline
suite passed again in 5.33 s with one live test skipped. No application code
changed during this follow-up.

After an authorized deployment, verify the Actions result, compare the public
HTML with the deployed revision and repeat both price checks. No workflow
was dispatched or rerun during the investigation.
