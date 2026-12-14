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
