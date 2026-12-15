# Changelog

## Unreleased

- Added optional Amazon Bedrock QA with an offline Converse simulation and a disabled-by-default hosted adapter. The local demo requires no AWS account.

## 1.0.0 - 2026-12-15

[Release overview](release-notes.md)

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
