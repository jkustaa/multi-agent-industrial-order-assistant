# Windows setup with PowerShell

These instructions target Windows 11 x64. Native Windows execution has
not yet been verified. Use fictional data and keep the services on loopback.

For a quick look, [open the browser demo](https://jkustaa.github.io/multi-agent-industrial-order-assistant/).
The catalog and recorded results work without installation. To process new
requests with local agents, follow the steps below.

## 1. Install the prerequisites

Use existing installations where available. Install [Git for Windows](https://git-scm.com/download/win),
[uv](https://docs.astral.sh/uv/getting-started/installation/) and
[Ollama for Windows](https://ollama.com/download/windows). Start Ollama
from the Start menu and open a new PowerShell window. Docker, AWS and
paid API keys are optional for other workflows and unnecessary here.

~~~powershell
git --version
uv --version
ollama --version
Invoke-RestMethod -Uri 'http://127.0.0.1:11434/api/tags'
~~~

If the last command fails, check that Ollama is running. If the desktop
app already serves this port, do not start a second server.

## 2. Prepare a local checkout

Run the clone command once. If you already have the project, change to its
root folder instead. Substitute your actual path in each terminal.

~~~powershell
Set-Location $HOME
git clone https://github.com/jkustaa/multi-agent-industrial-order-assistant.git
Set-Location "$HOME\multi-agent-industrial-order-assistant"
$env:PYTHONPATH = "src"
$env:PYTHONUTF8 = "1"
uv python install 3.12
uv sync --locked
uv run --locked python --version
ollama pull qwen2.5:3b
ollama pull qwen3-embedding:0.6b
ollama list
~~~

The first setup requires internet access and several GB of disk space.
The Python version should be 3.12.x. uv manages the virtual environment.
No activation script or PowerShell execution policy change is required.
Stop at any error and resolve it before continuing.

## 3. Create sample data and index the documents

Use the same terminal. Run initialization and seeding once on a fresh checkout.
If you have an existing database, preserve it and check its contents before
attempting to seed. Rebuild the index when the knowledge files change.

~~~powershell
if (-not (Test-Path 'data/runtime/industrial.db')) {
    uv run --locked python scripts/init_db.py
    if ($LASTEXITCODE -ne 0) { throw "Database initialization failed" }
    uv run --locked python scripts/seed_db.py
    if ($LASTEXITCODE -ne 0) { throw "Seeding failed" }
} else {
    Write-Output "Existing database detected. Skipping initialization and seeding."
}
uv run --locked python -m order_assistant.rag build
~~~

The original seed contains 30 products and 10 customers. The original
knowledge base contains 13 sections.

## 4. Start the API

Keep this terminal open.

~~~powershell
uv run --locked python -m uvicorn order_assistant.api:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
~~~

## 5. Start the interface

Open a second PowerShell window. Environment variables are per session.

~~~powershell
Set-Location "$HOME\multi-agent-industrial-order-assistant"
$env:PYTHONPATH = "src"
$env:PYTHONUTF8 = "1"
Invoke-RestMethod -Uri 'http://127.0.0.1:8000/health'
uv run --locked streamlit run ui/quotes.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false --theme.base light
~~~

Expect status `ok` from the health endpoint. Open [Westbay](http://127.0.0.1:8501).
Use **Paste text** with `purchasing@example.com` and the following request.

> Please quote 10 units of PS-100 and 2 units of EM-150 for delivery to Tampere.

With the original prices, eligible discount and sufficient stock, the expected
draft total is **EUR 1,952.97**. CPU inference can take several minutes.
Reject the draft after testing to avoid reserving demo stock. Use Ctrl+C
in each terminal to stop the UI and API.

## Troubleshooting and tests

- If Python cannot find order_assistant, verify the current directory and set
  PYTHONPATH again in that terminal.
- If a port is busy, check for another local instance or running Compose services.
- For a targeted offline check, stop the UI and run the following in its terminal.

~~~powershell
uv run --locked python -m pytest -q tests/test_api.py tests/test_intake.py
~~~

The benchmark imports Python's Unix-only [resource module](https://docs.python.org/3/library/resource.html).
Native Windows cannot currently collect tests/test_benchmark.py or run the
benchmark script. Use Linux or macOS for the complete benchmark suite.
The application and these targeted tests use a separate import path.
