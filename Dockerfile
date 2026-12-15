FROM ghcr.io/astral-sh/uv:0.13.15 AS uv
FROM python:3.12-slim-bookworm
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV PYTHONPATH=/app/src PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH" UV_PYTHON_DOWNLOADS=never HOME=/tmp
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-dev --no-install-project --no-cache
COPY src/ src/
COPY ui/ ui/
COPY knowledge/ knowledge/
COPY scripts/check_stack.py scripts/check_stack.py
RUN chmod -R a+rX /app/src /app/ui /app/knowledge /app/scripts

USER 1000:1000

RUN python -c "from order_assistant.api import app; print('FastAPI import OK')"
