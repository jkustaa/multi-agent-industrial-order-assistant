# Local quotation API

Run from the repository root with the seeded database, indexed knowledge base
and local Ollama models available.

```sh
uv add fastapi uvicorn
uv add --dev httpx
PYTHONPATH=src uv run python -m uvicorn order_assistant.api:app --host 127.0.0.1 --port 8000 --workers 1
```

GET /health reports process status and local worker usage. It does not probe Ollama.
POST /v1/quotations accepts JSON with message and email. Use the synthetic customer
purchasing@example.com. A 200 response contains a draft or review result.
Amounts use integer EUR cents. Approval is always false.

A process-local lock limits execution to one request. A concurrent submission
returns 409. Invalid input returns 422. Workflow failures return 503, including
unsupported extraction failures that the current workflow groups with runtime errors.
Client timeouts do not cancel the underlying work. Inspect /openapi.json for schemas.

This unauthenticated development API is for loopback and synthetic data only.
It supports text input. File parsing is available via the documents CLI.
The HTTP tests substitute the workflow to exercise API behavior independently.
