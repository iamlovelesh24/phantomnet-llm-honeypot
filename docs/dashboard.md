# PhantomNet Dashboard and Live Telemetry

## Purpose

The dashboard is a lightweight local demonstration interface for the Member 3 SQLite telemetry service. It displays recent synthetic events, risk classification, heuristic skill estimates, likely objectives, session identifiers, and service health. The browser receives live event updates over WebSocket.

## Components

- `frontend/index.html`: dashboard document and accessible form/table structure.
- `frontend/styles.css`: responsive dark operations-console styling.
- `frontend/src/App.js`: browser-side API client, event rendering, demo-event form, and WebSocket reconnect logic.
- `integration/websocket.py`: standard-library HTTP API plus WebSocket event stream.
- `network/interceptor.py`: allowlisted synthetic activity adapter and telemetry persistence.
- `analysis/behavior.py`: rule-based skill/objective estimate. This is a heuristic, not identity attribution or a validated model.

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | SQLite telemetry readiness and event count |
| GET | `/api/events?limit=100` | Recent persisted events (limit 1–500) |
| POST | `/api/demo/event` | Record one allowlisted synthetic activity |
| GET | `/` | Serve dashboard |
| WS | `ws://127.0.0.1:8766/ws` | Initial snapshot and new event messages |

POST body example:

```json
{
  "activity": "secret_key_discovery",
  "session_id": "demo-session-01",
  "action": "Synthetic secret-store discovery"
}
```

The response contains the persisted event. WebSocket clients receive a `snapshot` message on connect and an `event` message for each newly stored event. Behavior assessment is included under `metadata.behavior` in event payloads.

## Run

From the repository root:

```bash
python -m pip install -r requirements.txt
python -m integration.websocket
```

Open `http://127.0.0.1:8765`. The dashboard can generate test events without Ollama or a mounted FUSE filesystem.

## Security boundary and limitations

This is an unauthenticated, local-only demonstration service. It binds to `127.0.0.1` by default. Do not bind it to a public interface or expose it to the internet without adding authentication, TLS, origin checks, rate limiting, and deployment-specific hardening. The event generator accepts only predefined synthetic activity labels. It does not sniff packets or collect credentials, payloads, or real user traffic. The current UI is browser JavaScript, not a React application. All activity and sample data are for authorized defensive demonstrations.
