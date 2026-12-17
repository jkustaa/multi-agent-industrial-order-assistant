# Changelog

## 1.3.0 · 2026-12-17

- Added optional hybrid processing to the local form with the same customer and approval path.
- Require complete source agreement for pricing. Preserve review details without a price or decision key.
- [Rechecked the four missed reviews](docs/hybrid.md) and all 30 hybrid cases with local Ollama.

## 1.2.0 · 2026-12-17

- Compare 30 synthetic requests across three existing strategies using an independent reference and Strands Evals.
- Report source stops separately from technical failures and expose extraction corrections, timing and usage on the public page.
- Isolate the full sweep, add offline replay to CI and bound the optional Claude QA experiment.
- Exercise competing approvals, incomplete fields and document instructions. See [measurements](docs/evaluation.md).


## 1.1.0 - 2026-12-15

[Release overview](release-notes.md)

- Added optional Amazon Bedrock QA with an offline Converse simulation and a disabled-by-default hosted adapter. The local demo requires no AWS account.
- Restricted QA tool output to the verdict and issue count for Bedrock.
- Added Streamlit provider labels, Compose configuration and offline tests for privacy and provider failures.

## 1.0.0 - 2026-12-15

[Release overview](https://github.com/jkustaa/multi-agent-industrial-order-assistant/releases/tag/v1.0.0)

### Versioning

- Aligned project and OpenAPI versions at 1.0.0 and added a regression test for version drift.

### Fixed

- Separated Pages packaging and deployment and added bounded checks for the uploaded artifact.
- Streamlit lets operators return to the original request when a draft has expired or closed. It warns operators to check saved orders after an uncertain approval.
- Failed quotation and document commands omit raw exception messages, partial drafts and document metadata from their JSON error output.

### Added

- Offline regression tests for draft expiry, Streamlit recovery and error privacy.
- A comparison of browser and local features in the README.

### Documentation

- Corrected the active Strands routing path and documented recovery after a lost decision response.
- Added a [proposed Amazon Bedrock comparison](docs/aws-plan.md) for the quality assurance role.
