# Typed document extraction
The phase10 CLI and evaluate_phase10.py opt into a quotation-only router and
a Strands Document agent with structured_output_model=Document. The phase9
CLI keeps the previous template parser. Both share catalog, customer,
inventory, pricing, delivery, audit and freight logic. Email remains an
operator argument. No order approval or write. Use synthetic data only.

Run PYTHONPATH=src uv run python scripts/check_phase10.py first, then
PYTHONPATH=src uv run python scripts/evaluate_phase10.py with local Ollama.

Pydantic validates types, bounds and fields. Source checks use regex on
the original message to check explicit integer quantities preceding literal
product references, one supported destination and basic quotation intent.
These checks cannot establish semantic completeness or detect all malicious
instructions. Extra numbers such as dates may block processing. Deadlines,
multiword cities, corrections and unsupported terms require manual review.
Only extraction is typed. Downstream outputs remain dictionaries. The
orchestrator and document agent use the same local model. Tests assume
the original seed, discount rules and demo shipping rates.
https://strandsagents.com/docs/user-guide/sdk/agents/structured-output/
