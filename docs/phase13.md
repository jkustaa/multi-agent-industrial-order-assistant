# Automated tests and local agent evaluation

Install the development dependency with `uv add --dev pytest`.
Run the suite from the repository root.

```sh
PYTHONPATH=src uv run python -m pytest -q tests
```

The unit tests cover PDF and email evidence, invalid quantities, conflicting
source data and known suspicious instruction patterns. File rejection tests
assert that the quotation workflow is never called.

Integration tests run the quotation workflow with a temporary SQLite catalog
and deterministic replacements for model calls. The fixtures exercise product
resolution, pricing, VAT on freight, shortages and price mismatch detection.
The successful case also checks that the catalog file remains unchanged.
The SQLite fixture uses a reduced schema for the queries under test.

The live evaluation uses the seeded demo database, the indexed RAG knowledge
base and the existing Qwen model served by Ollama. It checks the Finnish email
fixture against its expected total, delivery evidence and approval state.

```sh
PYTHONPATH=src uv run python -m pytest -q tests/test_quotation.py -k live --live
```

Keep the live result separate from the offline results. One live example
provides a regression check for this fixture. Prompt injection tests cover
specific inputs. Maintain broader evaluation cases in the existing scripts.

## Phase 12 verification on macOS

The offline document checks passed. The PDF, plain-text email and email with
a PDF attachment produced the expected extracted text. The PDF attachment
and standalone PDF had the same SHA-256 digest.

| Quotation source | Total incl. VAT | Draft status | Workflow time |
| --- | ---: | --- | ---: |
| Synthetic email with PDF attachment | EUR 1,120.78 | DRAFT_ONLY | 154.32 s |
| Synthetic Finnish email | EUR 1,952.97 | DRAFT_ONLY | 120.38 s |

Both quoted cases reported QA CLEAR. Timings are single observations.
