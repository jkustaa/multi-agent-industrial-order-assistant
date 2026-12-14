# Local extractive RAG
Fictional Westbay demo terms only. Each Markdown H2 has an English line
and a Finnish translation. Edit both together. Rebuild after edits or
Ollama model changes, including model updates under the same tag.

From the project root export PYTHONPATH=src and run:
```sh
ollama pull qwen3-embedding:0.6b
uv run python scripts/check_rag.py
uv run python -m order_assistant.rag build
uv run python -m order_assistant.rag search "PS-100 warranty"
uv run python -m order_assistant.rag ask --lang fi "Mikä on PS-100:n takuu?"
uv run python scripts/evaluate_rag.py
uv run python -m order_assistant.rag.quotation --email purchasing@example.com "Please quote 10 units of PS-100 for delivery to Tampere."
```
The local Ollama client embeds bilingual sections. SQLite stores normalized
vectors, section keys and the corpus revision. Python ranks by dot product
(cosine) in a linear scan. Strands search_knowledge is called explicitly.
A tool-free Qwen reader selects IDs from four excerpts using native schema.
Only verbatim evidence is returned. Selection can be incomplete or irrelevant.
An empty selection or missing requested SKU requires review. There is no
calibrated similarity threshold. Review the sources, especially compound queries.

Only rag.quotation opts in to shipping context. Delivery receives retrieved
allowlisted excerpts and their references. Missing evidence triggers review.
The draft does not check document consistency automatically. Keep policy
documents synchronized with the Python tariff. SQLite and Python remain
authoritative for prices, inventory, VAT and lead-time calculations.
No remote services after model download. Test data only. No new pip packages.
