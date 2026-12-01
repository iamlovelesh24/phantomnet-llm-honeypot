"""
Persistent telemetry service for PhantomNet Member 3.

Stores normalized, synthetic activity events in SQLite and exposes
stable record_event(), get_events(), and health() functions for
downstream dashboard integration.
"""

from __future__ import annotations

import json
import sqlite3
import uuid

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional


DATABASE_PATH = Path("phantomnet.db")


def _connect() -> sqlite3.Connection:
    """Open a short-lived SQLite connection with row access by name."""
    connection = sqlite3.connect(str(DATABASE_PATH), timeout=5)
    connection.row_factory = sqlite3.Row
    return connection


def _timestamp() -> str:
    """Return an ISO-8601 UTC timestamp."""
    return datetime.now(timezone.utc).isoformat()


def initialize_telemetry_db() -> None:
    """Create the telemetry table and its session/time lookup index."""
    connection = _connect()
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS telemetry_events (
                event_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                event_type TEXT NOT NULL,
                action TEXT NOT NULL,
                scenario TEXT,
                risk_level TEXT,
                risk_score REAL,
                metadata TEXT
            )
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_telemetry_session_timestamp
            ON telemetry_events(session_id, timestamp)
            """
        )
        connection.commit()
    finally:
        connection.close()


def record_event(
    session_id: str,
    event_type: str,
    action: str,
    response: Optional[Any] = None,
    module: str = "member3",
    behavior: Optional[Dict[str, Any]] = None,
    scenario: Optional[str] = None,
    risk_level: Optional[str] = None,
    risk_score: Optional[float] = None,
) -> Dict[str, Any]:
    """Persist one structured event and return the stored event payload."""
    for field_name, value in (
        ("session_id", session_id),
        ("event_type", event_type),
        ("action", action),
    ):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} must be a non-empty string")

    if risk_score is not None and (
        isinstance(risk_score, bool) or not isinstance(risk_score, (int, float))
    ):
        raise ValueError("risk_score must be a number or None")

    event_id = str(uuid.uuid4())
    timestamp = _timestamp()
    metadata = {
        "response": response,
        "module": module,
        "behavior": behavior or {},
    }
    metadata_json = json.dumps(metadata)

    initialize_telemetry_db()
    connection = _connect()
    try:
        connection.execute(
            """
            INSERT INTO telemetry_events (
                event_id, session_id, timestamp, event_type, action,
                scenario, risk_level, risk_score, metadata
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event_id,
                session_id,
                timestamp,
                event_type,
                action,
                scenario,
                risk_level,
                risk_score,
                metadata_json,
            ),
        )
        connection.commit()
    finally:
        connection.close()

    return {
        "event_id": event_id,
        "session_id": session_id,
        "timestamp": timestamp,
        "event_type": event_type,
        "action": action,
        "scenario": scenario,
        "risk_level": risk_level,
        "risk_score": risk_score,
        "metadata": metadata,
    }


def get_events(
    session_id: Optional[str] = None,
    limit: int = 100,
) -> List[Dict[str, Any]]:
    """Return newest events, optionally restricted to one session."""
    if isinstance(limit, bool) or not isinstance(limit, int) or limit < 1:
        raise ValueError("limit must be a positive integer")
    if session_id is not None and (
        not isinstance(session_id, str) or not session_id.strip()
    ):
        raise ValueError("session_id must be a non-empty string or None")

    initialize_telemetry_db()
    connection = _connect()
    try:
        if session_id is None:
            rows = connection.execute(
                """
                SELECT * FROM telemetry_events
                ORDER BY timestamp DESC, event_id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT * FROM telemetry_events
                WHERE session_id = ?
                ORDER BY timestamp DESC, event_id DESC
                LIMIT ?
                """,
                (session_id, limit),
            ).fetchall()
    finally:
        connection.close()

    events = []
    for row in rows:
        item = dict(row)
        try:
            item["metadata"] = json.loads(item.get("metadata") or "{}")
        except (TypeError, json.JSONDecodeError):
            item["metadata"] = {}
        events.append(item)
    return events


def health() -> Dict[str, Any]:
    """Return telemetry database health and the persisted event count."""
    initialize_telemetry_db()
    connection = _connect()
    try:
        count = connection.execute(
            "SELECT COUNT(*) FROM telemetry_events"
        ).fetchone()[0]
    finally:
        connection.close()

    return {
        "service": "member3-telemetry",
        "database": str(DATABASE_PATH),
        "event_count": count,
        "status": "ready",
    }
