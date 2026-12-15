# Docker Desktop on macOS

Use the existing seeded SQLite database and knowledge index. Stop native
Uvicorn and Streamlit first. Keep native Ollama running on the Mac.
The first build needs registry and package network access.

    docker compose config --quiet
    docker compose build api
    docker compose up -d --wait --wait-timeout 180
    docker compose exec -T api python scripts/check_stack.py
    docker compose exec -T ui python scripts/check_stack.py

Open http://127.0.0.1:8501. Use docker compose logs --tail 50 api ui to
diagnose startup. Stop with docker compose down. Both services use the
same image. Only the API mounts data/runtime. Approval writes affect the
same local test database as native runs. Avoid concurrent native writers.
Use one API worker. Restarts clear pending decisions. Published ports are
loopback-only. The health checks cover HTTP readiness. The smoke checks
inspect existing data and model tags. Exercise an actual draft separately.

## Verification before containerization

On macOS, 79 offline tests passed and one live test was skipped.
Two health probes had separate request IDs matching server logs.
A malformed quotation returned a generic 422. Order history returned 200.
