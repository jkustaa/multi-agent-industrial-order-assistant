import pytest


def pytest_addoption(parser):
    parser.addoption("--live", action="store_true", help="Run the local Ollama evaluation")


@pytest.fixture
def live_enabled(request):
    if not request.config.getoption("--live"):
        pytest.skip("Enable with --live after seeding SQLite and indexing RAG")
