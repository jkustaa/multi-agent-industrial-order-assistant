# Continuous integration

Pushes and pull requests trigger a read-only GitHub Actions job on Ubuntu.
The job installs Python 3.12 and syncs dependencies from uv.lock. A stale
lockfile fails the job. Ruff checks source and formatting without modifying
files. Pytest reports skipped tests with their reasons.

CI also replays the [synthetic evidence](evaluation.md), checks the page data
and exercises the offline QA stub. The live test is separate. The local
1.2.0 verification passed 123 tests with --live and Ollama on the host.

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
PYTHONPATH=src uv run --locked python scripts/score_trials.py
PYTHONPATH=src uv run --locked python scripts/score_trials.py --hybrid
PYTHONPATH=src uv run --locked python scripts/claude_probe.py
node --check site/evaluation.js
docker compose config --quiet
docker compose build api
```
