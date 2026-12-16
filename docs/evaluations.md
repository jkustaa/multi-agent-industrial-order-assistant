# Agent Evaluation Results

This document records observed agent behavior and performance
during development.

## Experiment 001 – Initial Finnish order extraction

Date: 2026-12-14

### Objective

Evaluate the ability of a small local language model to extract
industrial order information from a Finnish quotation request.

### Configuration

| Parameter | Value |
|---|---|
| Framework | Strands Agents SDK 1.69.0 |
| Model | qwen2.5:3b |
| Quantization | Q4_K_M |
| Inference provider | Ollama |
| Hardware | Intel Core i5-8210Y |
| RAM | 8 GiB |
| Execution device | CPU |
| Context window | 2048 |
| Temperature | 0.0 |
| Maximum output tokens | 200 |

### Customer input

> Hei! Tarvitsisimme 15 paineanturia, 3 sähkömoottoria ja
> 10 venttiiliä toimitettuna Tampereelle ensi viikon aikana.
> Voisitteko lähettää meille tarjouksen?

### Performance

| Metric | Run 1 | Run 2 |
|---|---:|---:|
| Elapsed time | 32.19 s | 6.54 s |
| Stop reason | end_turn | end_turn |

### Extraction results

| Expected | Run 1 | Run 2 |
|---|---|---|
| Quotation request | Purchase request | Quotation request |
| 15 pressure sensors | 15 pneumatic tools | 15 pneumatic tools |
| 3 electric motors | 3 electric tools | 3 electric tools |
| 10 valves | 10 ventilators | 10 ventilators |
| Tampere | Tampere | Tampere |
| Next week | Next week | Next week |

### Findings

- All six quantity observations were correct.
- All six product translations were incorrect.
- The request type was correctly identified in one of two runs.
- Missing customer information was not identified.
- Neither response invented prices or product identifiers.
- Both executions completed normally.

### Limitations

Two executions of one customer message are insufficient
to estimate general model accuracy.

### Proposed improvement

Separate source-text extraction from product identification.
Preserve original customer product descriptions and resolve
product identities against a verified product catalog.

Evaluate the revised extraction prompt before introducing
database tools.

## Experiment 002 – Source-preserving order extraction

Date: 2026-12-14

### Objective

Improve Finnish order extraction by restricting the agent
to information extraction and preserving original product
descriptions.

### Changes

- Removed the requirement to translate product descriptions.
- Introduced explicit request type categories.
- Defined required customer information.
- Added explicit missing-field indicators.
- Restricted the responsibility of the agent.

### Configuration

The language model, hardware, temperature, context window
and maximum output token settings remained unchanged.

### Results for the original quotation request

| Metric | Initial prompt | Revised prompt |
|---|---:|---:|
| Correct product meaning | 0/6 | 6/6 |
| Correct quantities | 6/6 | 6/6 |
| Correct request classification | 1/2 | 2/2 |
| Missing customer information detected | 0/2 | 2/2 |
| First execution | 32.19 s | 35.14 s |
| Second execution | 6.54 s | 10.67 s |

### Additional customer request

The agent received a new Finnish quotation request containing
temperature sensors, variable frequency drives and bearings.

Execution time: 15.29 seconds.

### Findings

- All product quantities were correctly extracted.
- Product meanings were preserved.
- Original product descriptions were grammatically modified.
- The customer company and email were correctly extracted.
- The missing delivery address was detected.
- The quotation request was incorrectly classified as an order.
- The requested delivery deadline lost semantic precision.

### Conclusion

Restricting the agent's responsibilities improved product
extraction for the original test case.

The additional test exposed remaining limitations in request
classification and exact source-text preservation.

The sample size is insufficient to establish general accuracy.

### Next steps

- Evaluate few-shot prompting.
- Introduce repeatable evaluation cases.
- Validate extracted information against the source text.
- Compare local language models under equivalent conditions.

## Experiment 003 – Few-shot prompting and automated evaluation

Date: 2026-12-14

### Objective

Evaluate few-shot prompting across Finnish and English
industrial customer requests.

### Evaluation dataset

- Finnish quotation request for Tampere
- Finnish quotation request for Vaasa
- Finnish confirmed order
- English quotation request
- Finnish availability inquiry

### Results

| Metric | Initial parser | Corrected parser |
|---|---:|---:|
| Correct classifications | 3/5 | 4/5 |
| Exact product matches | 8/10 | 8/10 |
| Total execution time | 87.78 s | 86.17 s |
| Average execution time | 17.56 s | 17.23 s |

### Evaluation issue

The initial evaluation parser rejected a correct classification
because the model formatted its response as a bullet point.

The parser was updated to support multiple response layouts
and reject missing or conflicting classifications.

All ten parser regression tests passed.

### Remaining limitations

- One Finnish quotation request repeatedly returned an empty
  request type.
- Two product descriptions were grammatically normalized
  instead of being copied exactly.
- The evaluation dataset is too small to establish general
  model accuracy.
- Exact product matching does not detect every additional
  or hallucinated product.
- Delivery information is not yet automatically validated.

### Engineering lesson

Evaluation software requires independent testing.
A failed evaluation can originate from the model, the prompt,
the response parser or the evaluation criteria.

## Experiment 004 – Verified local tool calling

Date: 2026-12-14

### Objective

Verify that a local Qwen model can request the execution
of a Python inventory tool through Strands Agents SDK.

### Configuration

- Model: qwen2.5:3b
- Framework: Strands Agents SDK 1.69.0
- Provider: Ollama
- Context window: 2048
- Temperature: 0.0
- Maximum output tokens: 150
- Agent turn limit: 4
- Execution device: CPU

### Deterministic inventory tests

All ten inventory lookup tests passed.

The tests included valid identifiers, unknown products,
zero inventory, lowercase identifiers, whitespace and
empty input.

### Customer request

> How many units of product PS-100 are currently available in stock?

### Results

| Metric | Run 1 | Run 2 |
|---|---:|---:|
| Execution time | 44.83 s | 21.03 s |
| Successful tool calls | 1 | 1 |
| Requested product | PS-100 | PS-100 |
| Tool result | 48 | 48 |
| Reported stock | 48 | 48 |
| Stop reason | end_turn | end_turn |

### Verification

Tool execution was confirmed using Python function output
and Strands tool execution metrics.

Both final responses matched the inventory data.

### Limitations

- Inventory data is currently stored in a Python dictionary.
- Only one unique agent request was tested twice.
- Unknown product handling has been tested at the Python
  function level only.
- End-to-end tool selection accuracy requires further testing.
- No persistent database is connected yet.

### Next step

Replace the in-memory inventory data with a SQLite-backed
repository while preserving the existing tool interface.

## Experiment 005 – SQLite-backed inventory agent

Date: 2026-12-14

### Objective

Verify end-to-end integration between a local language model,
Strands Agents SDK, Python tools and a SQLite inventory database.

### Architecture

Customer request
→ Strands Inventory Agent
→ Python inventory tool
→ InventoryRepository
→ Read-only SQLite connection
→ Verified inventory result
→ Agent response

### Deterministic integration tests

| Test category | Result |
|---|---:|
| Product inventory lookups | 30/30 |
| Inventory edge cases | 10/10 |

### Agent evaluation

| Product | Expected result | Time | Result |
|---|---|---:|---|
| PS-100 | 48 units | 15.03 s | PASS |
| HMI-070 | 5 units | 13.16 s | PASS |
| BR-6204 | 180 units | 13.87 s | PASS |
| BV-050 | Out of stock | 10.86 s | PASS |
| XYZ-999 | Product not found | 10.31 s | PASS |

### Summary

- Verified tool executions: 5/5
- Correct product identifiers: 5/5
- Correct database results: 5/5
- Manually verified final answer accuracy: 5/5
- Total agent execution time: 63.22 seconds
- Average execution time: 12.64 seconds

### Observations

The model successfully distinguished an unknown product
from an existing product with zero available inventory.

The Finnish inventory request was answered in Finnish despite
an English response instruction.

### Limitations

The evaluation covers five agent requests and does not
establish general tool-calling accuracy.

The database contains synthetic development data.
Concurrent order reservations have not yet been implemented.

## Experiment 006 – Hierarchical multi-agent orchestration

Date: 2026-12-14

### Objective

Verify that a local Strands orchestrator can delegate an
inventory request to a specialized Strands agent that
retrieves data from SQLite through a Python tool.

### Architecture

Orchestrator Agent
→ Inventory Agent tool wrapper
→ Inventory Agent
→ Inventory lookup tool
→ InventoryRepository
→ SQLite

### Configuration

- Architecture: Agents as Tools
- Model: qwen2.5:3b
- Provider: Ollama
- Context window: 2048
- Temperature: 0.0
- Orchestrator turn limit: 6
- Inventory agent turn limit: 4
- Execution device: CPU

### Results

| Metric | Run 1 | Run 2 |
|---|---:|---:|
| Total execution time | 70.98 s | 24.81 s |
| Inventory agent execution | 27.08 s | 14.98 s |
| Remaining execution time | 43.90 s | 9.83 s |
| Successful delegations | 1 | 1 |
| Successful inventory tool calls | 1 | 1 |
| Database result | 48 | 48 |
| Inventory agent answer | 48 | 48 |
| Orchestrator answer | 48 | 48 |

### Verification

Both executions successfully delegated the inventory request.

The specialized agent called the registered Python tool,
retrieved the correct stock value from SQLite and returned
the information to the orchestrator.

The final responses preserved the verified stock quantity.

### Observations

The hierarchical implementation introduces additional
inference and coordination overhead.

A previous single-agent PS-100 evaluation took 15.03 seconds.
The second hierarchical execution took 24.81 seconds.

These measurements are preliminary and were not collected
under controlled benchmarking conditions.

### Limitations

- One unique customer request was tested twice.
- Only one specialist was registered with the orchestrator.
- Inter-agent communication currently uses natural language.
- Final answer correctness was reviewed manually.
- Multi-specialist routing remains to be evaluated.

## Experiment 007 - Multi-specialist routing and bounded delegation

### Date

2026-12-14

### Objective

Evaluate whether an orchestrator can select the appropriate
specialist for Finnish and English customer requests while
preserving the specialist's output.

### Environment

- Python 3.12.16
- Strands Agents SDK 1.69.0
- Ollama
- Qwen 2.5 3B
- Intel-based Mac
- 8 GiB RAM
- CPU inference
- 2048-token context window
- SQLite inventory database

### Architecture

The orchestrator uses the Agents as Tools pattern with two
registered specialists.

- Order Intake Agent
- Inventory Agent

Each specialist has its own instructions and responsibilities.

### Initial problems

The initial routing implementation exposed three issues.

1. The orchestrator delegated the same Finnish quotation
   request to the Order Intake Agent three times.

2. The orchestrator incorrectly rewrote the inventory
   response, introducing an unrelated Finnish term.

3. The orchestrator discarded extracted product identifiers
   and quantities from an English quotation request.

The original Finnish quotation request took 140.33 seconds.

### Implementation

A custom SingleDelegation hook provider was introduced.

BeforeToolsEvent checks the requested tool batch and rejects
multiple simultaneous calls or unsupported specialist names.

AfterToolsEvent validates the tool result and terminates the
orchestrator loop after tool execution.

Successful specialist text is returned directly to avoid
additional rewriting by the orchestrator.

Invalid tool results produce a controlled failure message.

### Evaluation results

| Test case | Routing | Content | Duration |
|---|---|---|---:|
| Finnish quotation | PASS | PASS | 26.25 s |
| Finnish stock inquiry | PASS | PASS | 33.24 s |
| English quotation | PASS | PASS | 17.77 s |
| Empty input | PASS | PASS | Not measured separately |

Total evaluation duration was 77.41 seconds.

All four evaluated cases passed their defined checks.

An additional Finnish quotation execution completed in
74.45 seconds with one successful specialist delegation.

### Before and after

| Metric | Before | After |
|---|---:|---:|
| Finnish quotation delegations | 3 | 1 |
| Finnish quotation duration | 140.33 s | 74.45 s |
| Finnish quotation repeated execution | N/A | 26.25 s |
| Stock inquiry duration | 27.02 s | 33.24 s |
| English quotation duration | 25.73 s | 17.77 s |
| Preserved English quotation product lines | 0/2 | 2/2 |

### Engineering observations

Prompt instructions alone did not reliably enforce the
intended delegation count.

Runtime hooks provided explicit control over tool execution
and prevented additional orchestrator inference after
specialist completion.

The implementation reduced redundant delegation and
preserved specialist output in the evaluated requests.

### Limitations

- The evaluation contains only four test cases.
- Timing measurements were collected without controlled
  benchmarking conditions.
- Specialist output remains natural language.
- Output formatting varies between executions.
- Content checks use regular expressions.
- Successful tool execution does not guarantee factual accuracy.
- Inventory answers are still generated by a language model.
- Requests requiring multiple specialists are not yet supported
  by this routing policy.
- Missing customer fields are not consistently reported.

### Next steps

- Implement a controlled multi-step order workflow.
- Validate extracted product identifiers and quantities.
- Retrieve inventory information for multiple order lines.
- Introduce typed agent outputs.
- Expand automated regression testing.

## Experiment 008 - Verified inventory tool result retrieval

### Date

2026-12-14

### Objective

Retrieve original SQLite-backed inventory results through a
Strands agent without requiring the language model to rewrite
the returned inventory information.

### Implementation

The inventory workflow uses BeforeToolsEvent to validate the
requested tool name, product identifier and tool call count.

AfterToolsEvent captures the original serialized tool result
and terminates the agent loop.

Python validates the returned inventory record before exposing
it to downstream workflow components.

### Evaluation results

| Product | Expected | Actual | Duration |
|---|---:|---:|---:|
| PS-100 | 48 | 48 | 4.34 s |
| EM-150 | 8 | 8 | 5.25 s |
| BV-050 | 0 | 0 | 4.65 s |
| UNKNOWN-999 | NOT_FOUND | NOT_FOUND | 4.42 s |

All four integration test cases passed.

Total evaluation duration was 18.72 seconds.

An additional initial PS-100 execution took 29.25 seconds.

Each evaluated request completed exactly one successful
inventory tool call.

Every captured inventory record matched the corresponding
direct SQLite lookup.

### Validation tests

The deterministic validation tests covered:

- Product identifier normalization
- Empty and malformed identifiers
- Unexpected input characters
- Product identifier mismatches
- Negative stock quantities
- Invalid stock quantity types
- Unexpected data sources
- Unsupported inventory statuses
- Missing units
- Unknown products

All executed validation checks passed.

### Engineering observations

The workflow separates language model tool selection from
business-critical inventory data processing.

The application distinguishes between an existing product
with zero available stock and an unknown product.

### Limitations

- Only four product lookup cases were evaluated.
- Timing measurements are preliminary.
- Product identifier validation supports a restricted format.
- Inventory data is a read-only snapshot.
- No inventory reservation is performed.
- Input validation tests do not establish comprehensive
  protection against prompt injection.

## Experiment 009 - Deterministic quotation intake validation

### Date

2026-12-14

### Objective

Validate extracted product identifiers, quantities and
delivery cities against the original customer message before
passing information to downstream agents.

### Implementation

The intake validation component supports restricted Finnish
and English quotation formats with explicit product identifiers.

The component compares the original customer message against
the Order Intake Agent response.

Unsupported formats and inconsistent information raise
validation errors.

### Deterministic evaluation

All 14 deterministic test cases passed.

The evaluation included:

- Valid English quotations
- Valid Finnish quotations
- Incorrect quantities
- Incorrect product identifiers
- Incorrect delivery cities
- Missing products
- Invented products
- Negative quantities
- Duplicate products
- Unexpected customer instructions
- Zero quantities
- Incorrect request types
- Empty customer messages
- Empty agent responses

### Multi-agent integration evaluation

| Language | Routing | Products | Quantities | City | Duration |
|---|---|---|---|---|---:|
| English | PASS | PASS | PASS | PASS | 70.53 s |
| Finnish | PASS | PASS | PASS | PASS | 23.26 s |

Both integration cases passed.

Total evaluation duration was 93.92 seconds.

Both requests produced the following verified order lines:

- PS-100: 10 units
- EM-150: 2 units

The verified delivery city was Tampere.

### Engineering observations

The language model produced different response formatting
between Finnish and English requests.

The validation component successfully handled both observed
formats and returned consistent product identifiers and
quantities.

### Limitations

- Only two live language model requests were evaluated.
- Input formats are intentionally restricted.
- Free-form product descriptions are not supported.
- Duplicate product identifiers require manual review.
- Timing measurements are preliminary.
- Structured model output has not yet been implemented.

## Experiment 010 - End-to-end multi-agent quotation workflow

### Date

2026-12-14

### Objective

Combine the orchestrator, order intake agent, inventory agent,
deterministic validation and SQLite inventory repository into
a complete read-only quotation availability workflow.

### Architecture

The workflow uses three specialized agent roles:

- Orchestrator Agent
- Order Intake Agent
- Inventory Agent

The orchestrator delegates customer request interpretation
through the Agents as Tools pattern.

A Python workflow validates extracted order lines and invokes
the inventory agent separately for each verified product.

Strands hooks enforce tool execution constraints and capture
original inventory tool results.

Availability calculations are performed in Python.

### Evaluation environment

- Intel-based Mac
- 8 GiB RAM
- Python 3.12.16
- Strands Agents SDK 1.69.0
- Ollama
- Qwen 2.5 3B
- CPU inference
- 2048-token context window
- SQLite

### Evaluated quotation

The customer requested:

- 10 units of PS-100
- 2 units of EM-150
- Delivery to Tampere

Equivalent Finnish and English requests were evaluated.

### Inventory results

| Product | Requested | Available | Shortage | Status |
|---|---:|---:|---:|---|
| PS-100 | 10 | 48 | 0 | AVAILABLE |
| EM-150 | 2 | 8 | 0 | AVAILABLE |

Both requests produced the expected availability summary.

### Execution metrics

| Stage | English | Finnish |
|---|---:|---:|
| Order intake specialist | 23.91 s | 11.34 s |
| Orchestration including intake | 64.74 s | 23.55 s |
| PS-100 inventory lookup | 19.16 s | 4.24 s |
| EM-150 inventory lookup | 4.25 s | 4.36 s |
| Total workflow duration | 88.20 s | 32.30 s |

The order intake specialist duration is included in the
orchestration duration.

Each workflow execution completed one successful order
intake delegation and two successful inventory tool calls.

### Verification

The English execution was reviewed using the terminal output
and structured JSON result.

The Finnish execution additionally passed automated checks for
classification, product identifiers, requested quantities,
inventory quantities, shortages, delivery city and data sources.

### Engineering observations

The workflow successfully combines language model reasoning,
tool calling, database access and deterministic calculations.

The application preserves original inventory values during
downstream processing.

### Limitations

- Two successful end-to-end requests were evaluated.
- Both requests contained the same product quantities.
- Input formats remain restricted.
- Model output remains natural language during intake.
- Inventory lookups are sequential.
- Timing measurements are preliminary.
- Inventory reservations are not implemented.
- Pricing and delivery commitments are not implemented.
- Human approval and order persistence are not implemented.

## Experiment 011 - End-to-end workflow exception handling

### Date

2026-12-14

### Objective

Evaluate the complete multi-agent quotation workflow under
inventory boundary conditions and business exceptions.

### Evaluation environment

- Intel-based Mac
- 8 GiB RAM
- Python 3.12.16
- Strands Agents SDK 1.69.0
- Ollama
- Qwen 2.5 3B
- CPU inference
- SQLite

### Results

| Scenario | Expected | Actual | Duration |
|---|---|---|---:|
| Exact stock | AVAILABLE | AVAILABLE | 26.04 s |
| One unit short | SHORTAGE | SHORTAGE | 20.35 s |
| Unknown product | REVIEW_REQUIRED | REVIEW_REQUIRED | 21.28 s |
| Mixed availability | SHORTAGE | SHORTAGE | 25.24 s |
| Review priority | REVIEW_REQUIRED | REVIEW_REQUIRED | 31.04 s |

All five evaluated cases passed.

Total execution time was 123.94 seconds.

Mean execution time was approximately 24.79 seconds per request.

Seven successful inventory tool calls were observed.

### Verified behavior

- Exact inventory quantities are accepted.
- Insufficient inventory produces the expected shortage.
- Unknown products require manual review.
- Zero inventory is distinguished from unknown inventory.
- Mixed product availability is preserved per order line.
- Manual review takes priority over inventory shortages.
- Original SQLite inventory values are preserved.

### Engineering observations

The workflow separates language model interpretation from
deterministic inventory calculations and business rules.

A request containing both insufficient inventory and an
unknown product correctly triggered manual review while
preserving the known product's shortage.

### Limitations

- Five English-language exception scenarios were evaluated.
- Each scenario was executed once during this evaluation.
- The evaluation uses restricted quotation formats.
- Inventory lookups remain sequential.
- No inventory reservation or order persistence is performed.
- Performance measurements are preliminary.

### Next steps

- Resolve natural-language product descriptions.
- Detect ambiguous product references.
- Introduce specialized product identification.
- Add customer identification and pricing capabilities.

## Experiment 012 - Eight-agent quotation processing

### Date

2026-12-14

### Architecture

The integrated workflow includes eight Strands agent roles:

- Orchestrator Agent
- Document Agent
- Product Agent
- Customer Agent
- Inventory Agent
- Pricing Agent
- Delivery Agent
- Quality Assurance Agent

### Initial issues

The initial evaluation encountered maximum token exceptions
during pricing.

A Strands AfterToolsEvent hook was introduced to terminate
pricing execution after capturing the calculation result.

The QA agent also interpreted an empty issue list as missing
information.

An explicit audit status and issue count were introduced to
reduce ambiguity.

### Integration results after corrections

| Scenario | Expected status | Duration |
|---|---|---:|
| Normal quotation | DRAFT_ONLY | 109.47 s |
| Ambiguous product | REVIEW_REQUIRED | 79.99 s |
| Insufficient inventory | REVIEW_REQUIRED | 73.71 s |

All three integration scenarios passed.

### Domestic freight and VAT evaluation

A subsequent end-to-end execution included fictional domestic
freight charges and standard-rated Finnish VAT.

| Component | Amount |
|---|---:|
| Merchandise subtotal | EUR 1517.15 |
| Freight | EUR 39.00 |
| Taxable amount | EUR 1556.15 |
| VAT 25.5% | EUR 396.82 |
| Total including VAT | EUR 1952.97 |

Total workflow duration was 94.27 seconds.

The audit returned CLEAR with zero detected issues.
The quotation remained an unapproved draft.

### Limitations

- Restricted quotation input formats
- Text-only document processing
- Fictional freight zones and delivery estimates
- No external carrier integration
- No inventory reservation
- No automatic order approval
- Limited evaluation dataset
- Sequential local CPU inference

## Experiment 013 - Structured document extraction

### Date

2026-12-14

### Objective

Replace the previous natural-language document response
parser with schema-constrained structured extraction.

### Implementation

- Pydantic models with strict field validation
- Native Ollama JSON Schema support
- Strands agent integration
- Original customer message verification
- Restricted source-based recovery
- Explicit extraction method tracking

### Initial issues

The initial structured output integration failed all three
live evaluation cases.

The Ollama provider reported unsupported ToolChoice behavior.

Native Ollama JSON Schema generation was subsequently used
through a custom Strands OllamaModel subclass.

A remaining semantic extraction error incorrectly assigned
a quantity of one to a request for fifteen pressure sensors.

Source verification detected the inconsistency and prevented
incorrect downstream processing.

A restricted recovery mechanism was introduced for ambiguous
single-product Finnish quotation requests.

### Final evaluation

All 12 deterministic validation checks passed.

| Scenario | Extraction method | Duration | Result |
|---|---|---:|---|
| English quotation | Model | 74.58 s | PASS |
| Finnish quotation | Model | 82.25 s | PASS |
| Ambiguous Finnish product | Source recovery | 67.96 s | PASS |

All three live integration scenarios passed.

The ambiguous product request retained the original
quantity and required clarification.

Inventory and pricing were skipped for the ambiguous request.

### Engineering observations

Schema validation ensures structural consistency.

Additional source verification remains necessary to detect
semantically incorrect model output.

### Limitations

- Recovery supports a restricted Finnish request format.
- Only document extraction currently uses Pydantic models.
- The evaluation dataset remains limited.
- The custom Ollama integration depends on the provider API.
- Broader natural-language support requires further evaluation.

## Experiment 014 - Local multilingual retrieval-augmented generation

### Environment

- Qwen 2.5 3B
- Qwen3 Embedding 0.6B
- Native Ollama
- SQLite vector storage
- Python cosine similarity
- Nine bilingual Markdown documents
- Thirteen indexed sections

### Retrieval evaluation

All six evaluated questions retrieved the expected section
at rank one.

- Hit Rate@1: 100%
- Hit Rate@4: 100%
- Mean Reciprocal Rank: 1.00

These metrics describe the six evaluated queries only.

### Citation evaluation

The initial Finnish warranty question retrieved the correct
document but produced no selected citation.

A restricted deterministic warranty evidence selector was
introduced to verify product identifiers and warranty periods.

Nine citation checks passed.

The Finnish warranty question subsequently returned the
correct 24-month warranty evidence through deterministic
source selection.

The English freight question returned the expected citation
through model-based selection.

### Workflow integration

The complete quotation workflow retrieved both freight and
delivery policy references.

- Merchandise subtotal: EUR 854.05
- Freight: EUR 39.00
- VAT: EUR 227.73
- Total including VAT: EUR 1120.78
- Audit status: CLEAR
- Approval: false
- Duration: 155.91 seconds

### Limitations

- Small evaluation dataset
- Linear vector search
- Limited deterministic citation recovery
- Model-generated delivery commentary contradicted the
  structured freight calculation
- No comprehensive prompt injection protection
- No automatic policy consistency verification


## Streamlit quotation interface evaluation

### Objective

Verify end-to-end quotation generation through the
Streamlit interface and FastAPI backend.

### Environment

- macOS
- Intel-based Mac
- 8 GB RAM
- Python 3.12.16
- Streamlit 1.68.0
- Ollama
- Qwen 2.5 3B

### Verified results

| Component | Result |
|---|---|
| Streamlit startup | PASS |
| FastAPI integration | PASS |
| Finnish quotation request | PASS |
| Product identification | PASS |
| Inventory retrieval | PASS |
| Customer discount | PASS |
| Freight calculation | PASS |
| VAT calculation | PASS |
| Draft presentation | PASS |

### Financial verification

| Item | Amount |
|---|---:|
| Pressure sensors (10 pcs) | EUR 854.05 |
| Electric motors (2 pcs) | EUR 663.10 |
| Freight | EUR 39.00 |
| VAT (25.5%) | EUR 396.82 |
| Total | EUR 1,952.97 |

### Limitations

- Human approval and persistent order storage are pending.
- Real-time agent activity visualization is pending.
- PDF quotation export is pending.
- UI verification was performed manually using one
  successful quotation scenario.
- Performance remains constrained by local CPU inference.


## Docker containerization and integration

### Environment

- Intel-based Mac
- 8 GB system memory
- Docker Engine 29.9.3
- Docker Compose 5.7.0
- Python 3.12.16
- Native Ollama on macOS

### Architecture

FastAPI and Streamlit run in separate containers using
a shared application image. Ollama runs natively on the
host. SQLite and the RAG index persist through a bind mount.

### Encountered issue

The initial API container failed during startup because
the non-root application user lacked read permission
for approval.py.

The failure was reproduced through an isolated Python
import inside a temporary container.

### Resolution

Source file permissions were normalized during the
Docker image build. A build-time FastAPI import check
was added to detect similar failures earlier.

The application continues to run as UID 1000.

### Verified integration results

| Check | Result |
|---|---|
| API container health | PASS |
| Streamlit container health | PASS |
| Container networking | PASS |
| Native Ollama connectivity | PASS |
| SQLite access | PASS |
| RAG index verification | PASS |
| Existing order persistence | PASS |

### Observed startup times

- API healthy after 13.3 seconds
- UI healthy after 23.2 seconds

### Observed container memory usage

- API: 68.98 MiB
- UI: 54.80 MiB
- Combined: 123.78 MiB

These measurements represent a single observation
before a full quotation workflow. Native Ollama and
Docker VM overhead are excluded.


## Docker end-to-end quotation evaluation

### Scenario

A Finnish quotation request containing:

- 10 units of PS-100
- 2 units of EM-150
- Delivery to Tampere

### Verified results

| Metric | Result |
|---|---:|
| Completed agent roles | 8 |
| Retrieved policy sources | 2 |
| Merchandise after discounts | EUR 1,517.15 |
| Freight | EUR 39.00 |
| VAT | EUR 396.82 |
| Total | EUR 1,952.97 |
| Workflow duration | 334.93 s |
| HTTP request duration | 335.029 s |

The workflow returned DRAFT_ONLY and preserved the
previous inventory reservation.

### Resource observations

Two snapshots were collected during the same execution.

| Metric | Sample 1 | Sample 2 |
|---|---:|---:|
| API memory | 71.22 MiB | 76.43 MiB |
| UI memory | 73.74 MiB | 74.64 MiB |
| Combined memory | 144.96 MiB | 151.07 MiB |
| API CPU | 0.50% | 12.09% |
| UI CPU | 1.81% | 1.23% |

Native Ollama and Docker VM overhead are excluded.

### Preliminary comparison

A previous native execution of the same quotation
completed in 200.13 seconds. The containerized
execution completed in 334.93 seconds.

The observed difference was approximately 67.4%.

### Limitations

- One execution per deployment configuration.
- Background workloads were not controlled.
- Model loading states may have differed.
- Resource samples do not represent peak usage.
- The observed difference cannot be attributed
  exclusively to containerization.


## Container startup observations

A failed import of approval.py exposed a source permission issue. Normalized permissions and a non-root build-time import check addressed it. One streamed run returned EUR 1,952.97 in approximately 335 seconds. A single run cannot isolate container overhead.
