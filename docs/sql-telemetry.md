# PhantomNet Member 3 — SQL, Context & Telemetry

## Scope

Member 3 provides the controlled synthetic SQL deception layer, persistent session context, and telemetry handoff service.

## SQL Engine

Supported synthetic schemas:

- employees
- payroll
- departments
- projects
- tickets

Only read-only SELECT queries are accepted. Destructive operations such as DROP, DELETE, UPDATE, INSERT, ALTER, and TRUNCATE are blocked. No real corporate or production database is contacted.

## Context Store

The currently integrated `ContextStore` implementation uses SQLite for session-scoped fact persistence with a 600-second (10-minute) TTL. Retrieval is deterministic and supports substring filtering. It is not a vector embedding/search implementation.

ChromaDB is listed separately as an optional development dependency in `requirements-vector.txt`, but a ChromaDB-backed adapter is not currently integrated or verified. Do not describe semantic vector retrieval as complete until that adapter is implemented and tested, or the team formally accepts SQLite as the replacement for this deliverable.

## Telemetry

Telemetry records include:

- event ID
- session ID
- timestamp
- event type
- action/query
- response metadata
- module
- behavior indicators
- scenario
- risk level
- risk score

The persistent SQLite service exposes `record_event()`, `get_events()`, and `health()` for downstream dashboard integration.

## Testing

Run:

```bash
python -m pytest -q
```

The test suite covers synthetic SQL validation, session isolation, ten-minute context expiry, telemetry persistence, and the dashboard adapter. Report the result from the latest run; do not reuse historical test counts.

## Safety Boundary

This implementation is for authorized defensive research and isolated demonstration environments only. All data is synthetic. No real employee, customer, corporate, or production database should be connected to this component.
