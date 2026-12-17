> Historical four-case run. See [the expanded evaluation](evaluation.md) for v1.2.0.

# How much work should agents do?

The hybrid workflow had the lowest median latency in all four cases. Its
overall median was **13.25 seconds**, 85.6% below the eight-role workflow.
All 36 trials met the case-specific checks. Six needed source-based recovery.

![Trial times and medians for three strategies](images/benchmark.svg)

## Results

Medians across 12 trials per strategy. Tokens include chat input and output.
The last column counts trials using the ambiguity recovery path.

| Strategy | Seconds | Model streams | Tool requests | Tokens | Passed | Recovered |
|---|---:|---:|---:|---:|---:|---:|
| single | 18.882 | 2.0 | 1.0 | 647.5 | 12/12 | 0 |
| hybrid | 13.248 | 3.0 | 1.0 | 648.5 | 12/12 | 3 |
| multi | 92.063 | 12.5 | 7.5 | 3244.5 | 12/12 | 3 |

### Median seconds by case

| Case (three trials per cell) | Single | Hybrid | Eight roles |
|---|---:|---:|---:|
| fi | 19.955 | 11.484 | 102.309 |
| en | 19.387 | 13.589 | 91.536 |
| ambiguous | 13.913 | 12.907 | 92.590 |
| shortage | 17.555 | 14.954 | 78.544 |

## What passed?

* All 18 ordinary FI and EN requests produced drafts for EUR 1,952.97.
* All 18 ambiguous and shortage requests required review with no total.
* On every ambiguous request in hybrid and multi, the application's existing
  recovery rule reconstructed the literal line from the Finnish source and
  checked catalog ambiguity. It left product selection to a human. The
  single-agent path did not use this recovery. Nine single-agent trials
  required field normalization, which is tracked separately.
* During an earlier pilot, the evaluator compared raw city names even though
  the application accepts Finnish inflections such as Tampereelle. The revised
  evaluator verifies source text before comparing canonical fields. The
  pilot is excluded. Shared validation can hide common implementation errors.

## Interpretation and reproduction

For these requests I would start with the hybrid design. Document extraction
and QA use agents while Python performs lookups and calculations. The single
agent invoked one composite tool. The eight-role system used narrower tools.
Tool request counts therefore measure delegation granularity as well as work.

Intel-based Mac, 8 GB RAM, macOS, CPU inference, native Ollama, Qwen2.5 3B,
qwen3-embedding:0.6b, Python 3.12 and Strands Agents 1.69.0. Three rounds
rotated the starting strategy. Workers were isolated but shared the model
server. Timing excludes process startup and imports. Worker RSS excludes
Ollama. Prompt differences, cache state and the small set of repeated inputs
limit generalization. These checks do not establish production reliability,
security or the independent effect of adding an agent.

[Trial data](benchmark-trials.csv) · [Run instructions and metrics](benchmark.md)
