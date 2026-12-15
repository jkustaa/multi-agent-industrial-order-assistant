"""Service endpoints for native and container deployments."""

from os import getenv

ORDER_OLLAMA_URL = getenv("ORDER_OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
ORDER_API_URL = getenv("ORDER_API_URL", "http://127.0.0.1:8000").rstrip("/")
