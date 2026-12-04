# PhantomNet Local Deployment Guide

## Scope and readiness

This guide runs the integrated local demonstration: synthetic SQL/filesystem components, SQLite session context and telemetry, heuristic behavior scoring, local HTTP dashboard API, and WebSocket event stream. It is **not** a production deployment guide. The network module currently adapts explicitly supplied synthetic activity labels; it does not capture packets, redirect traffic, or implement eBPF/iptables routing. The dashboard is a lightweight browser JavaScript UI, not a React build.

The local dashboard is the safest submission/demo path. Do not expose it to a public interface.

## Requirements

- Use Python 3.11 for the reproducible environment; this is the version configured in GitHub Actions.
- Git.
- Ollama and Qwen2.5 7B only for LLM-backed generation.
- FUSE requires a supported Linux/macOS FUSE environment. On Windows, use WSL2 with an appropriate FUSE setup for mount demonstrations; the HTTP dashboard/API runs natively on Windows.
- The core requirements file deliberately excludes ChromaDB so a local demo does not fail on unsupported `onnxruntime` wheels. `requirements-vector.txt` is an optional development dependency only; a ChromaDB adapter is not yet integrated.

## 1. Get the latest code

```bash
git clone https://github.com/iamlovelesh24/phantomnet-llm-honeypot.git
cd phantomnet-llm-honeypot
git switch main
git pull --ff-only origin main
```

## 2. Create an isolated Python 3.11 environment

Windows Command Prompt:

```cmd
py -3.11 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pytest
```

Windows PowerShell:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pytest
```

macOS/Linux:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pytest
```

Run each command separately. Do not append `python -m pytest -q` to the pip command. Python 3.15 is not the CI-tested environment; use Python 3.11 for the submission run.

## 3. Verify

```bash
python -m pytest -q
python -m py_compile analysis/behavior.py database/database.py database/models.py database/sql_engine.py context/vector_store.py telemetry/service.py network/interceptor.py integration/websocket.py
```

A successful compile command prints no output and exits with status zero. Run the complete test suite before presenting the demo.

## 4. Start the local dashboard

```bash
python -m integration.websocket
```

Open **http://127.0.0.1:8765**. The API uses port 8765 and WebSocket uses port 8766. Keep the terminal open; stop with Ctrl+C.

The service binds to loopback (`127.0.0.1`) by default. Optional environment variables are `PHANTOMNET_HOST`, `PHANTOMNET_HTTP_PORT`, and `PHANTOMNET_WS_PORT`. Keep the host on loopback for the demo.

## 5. Run the LLM separately (optional)

Install and start Ollama, then run:

```bash
ollama pull qwen2.5:7b
```

The model download is several gigabytes. The dashboard and telemetry demo do not require Ollama or a mounted FUSE filesystem.

## 6. Data and cleanup

Telemetry is stored in `phantomnet.db` in the process working directory. Session context is stored separately by the SQLite context store. Use synthetic data only. Stop the server before removing local demo databases.

## Security boundary and remaining deployment work

The demo API has no authentication and is not designed for public exposure. Do not set `PHANTOMNET_HOST=0.0.0.0` on an internet-connected machine. A real deployment still requires authentication/authorization, TLS, origin validation, rate limiting, secret management, persistent-volume configuration, backups, monitoring, container isolation, and a security review.

Before claiming the full assignment definition of done, the team must still demonstrate lab-only network routing/interception, a React dashboard if React is mandatory, the selected vector-store integration (or document formal approval of SQLite as the replacement), and the end-to-end connection → sandbox → ls/cat → SQL → telemetry → dashboard → behavioral-analysis flow. No real network traffic, credentials, production databases, or customer data should be used.
