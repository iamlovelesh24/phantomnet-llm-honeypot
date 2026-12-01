# PhantomNet Local Deployment Guide

## Scope and status

This guide deploys the dashboard and telemetry API as a local demonstration. It does not claim production readiness or a public hosted deployment. The dashboard uses synthetic events and the Member 3 SQLite service. Ollama is optional for this dashboard path; the model-backed deception features require Ollama separately.

## Requirements

- Python 3.10 or later (CI currently tests Python 3.11).
- Git.
- Ollama only when running LLM-backed features.
- Windows, macOS, or Linux for the dashboard/API. FUSE filesystem mounting has additional operating-system requirements.

## 1. Get the latest code

```bash
git clone https://github.com/iamlovelesh24/phantomnet-llm-honeypot.git
cd phantomnet-llm-honeypot
git switch main
git pull --ff-only origin main
```

## 2. Create an isolated environment

Windows Command Prompt:

```cmd
py -3 -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pytest
```

Windows PowerShell:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pytest
```

macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pytest
```

Run each command separately. Do not append `python -m pytest -q` to the pip command.

## 3. Verify before starting

```bash
python -m pytest -q
python -m py_compile database/database.py database/models.py database/sql_engine.py context/vector_store.py telemetry/service.py network/interceptor.py integration/websocket.py
```

A successful compile command prints no output and returns exit code zero. Tests are authoritative: if a test fails, resolve it before presenting the system as verified.

## 4. Start the dashboard

```bash
python -m integration.websocket
```

Open **http://127.0.0.1:8765** in a browser. The API uses port 8765 and the live WebSocket uses port 8766. Keep the terminal open while using the dashboard. Stop the service with Ctrl+C.

The default bind address is loopback (`127.0.0.1`). Optional environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `PHANTOMNET_HOST` | `127.0.0.1` | Bind address; keep loopback for local demos |
| `PHANTOMNET_HTTP_PORT` | `8765` | HTTP/API port |
| `PHANTOMNET_WS_PORT` | `8766` | WebSocket port |

## 5. Run the LLM separately (optional)

Install and start Ollama, then:

```bash
ollama pull qwen2.5:7b
```

The model download can take several gigabytes. The dashboard and telemetry demonstration do not require the model to be downloaded or running.

## 6. Data and cleanup

Telemetry is stored in `phantomnet.db` in the process working directory by default. Context facts are stored separately by the existing context store. Use synthetic demo data only. Stop the server before removing local demo databases.

## Network and production safety

The demo API has no authentication and is not designed for public exposure. Do not set `PHANTOMNET_HOST=0.0.0.0` on an internet-connected machine. A real deployment requires authentication/authorization, TLS, origin validation, rate limiting, secure secret management, persistent-volume configuration, backups, monitoring, and a security review. No real network packet capture, production database, or real credentials are part of this implementation.
