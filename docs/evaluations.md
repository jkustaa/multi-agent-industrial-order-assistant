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
