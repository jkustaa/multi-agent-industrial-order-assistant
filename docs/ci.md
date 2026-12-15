# Continuous integration

Pushes and pull requests trigger a read-only GitHub Actions job on Ubuntu.
The job installs Python 3.12 and syncs dependencies from uv.lock. A stale
lockfile fails the job. Ruff checks source and formatting without modifying
files. Pytest reports skipped tests with their reasons.

Compose validates the configuration and builds the shared API and UI image.
The job does not start services, publish images or run live Ollama evaluations.
Dependencies and base images require network access.

## Local verification

From the repository root with Docker running:

```sh
uv sync --locked --python 3.12
uv run --locked ruff check src scripts tests ui
uv run --locked ruff format --check src scripts tests ui
PYTHONPATH=src uv run --locked python -m pytest -q -rs tests
docker compose config --quiet
docker compose build api
```
