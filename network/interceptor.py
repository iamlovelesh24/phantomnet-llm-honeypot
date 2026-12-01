"""Safe activity-to-telemetry adapter for the PhantomNet demo.

This module does not sniff packets, capture credentials, or inspect arbitrary
network traffic. It accepts normalized activity labels from trusted demo
components, classifies them, and stores synthetic telemetry only.
"""
from __future__ import annotations

from typing import Any

from deception.behavior import analyze_behavior
from telemetry.service import record_event


ALLOWED_ACTIVITIES = frozenset({
    "port_scan", "host_discovery", "file_discovery", "service_enumeration",
    "credential_probing", "secret_key_discovery", "ransomware_activity",
})


def capture_activity(
    activity: str,
    session_id: str,
    action: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Classify and persist one allowlisted, synthetic activity.

    Raises ValueError for unknown activities or malformed input. Metadata is
    limited to a small JSON-compatible mapping; callers must never pass
    passwords, tokens, packet payloads, or other secrets.
    """
    if not isinstance(activity, str) or activity.strip().lower() not in ALLOWED_ACTIVITIES:
        raise ValueError("activity is not in the PhantomNet demo allowlist")
    if not isinstance(session_id, str) or not session_id.strip() or len(session_id) > 80:
        raise ValueError("session_id must contain 1 to 80 characters")
    normalized = activity.strip().lower()
    description = action.strip() if isinstance(action, str) and action.strip() else normalized
    if len(description) > 160:
        raise ValueError("action must be 160 characters or fewer")
    safe_metadata = metadata if isinstance(metadata, dict) else {}
    if len(safe_metadata) > 12:
        raise ValueError("metadata may contain at most 12 fields")
    behavior = analyze_behavior(normalized)
    return record_event(
        session_id=session_id.strip(),
        event_type="simulated_network_activity",
        action=description,
        module="network-interceptor",
        behavior=behavior,
        scenario=behavior["category"],
        risk_level=behavior["risk_level"],
        risk_score=behavior["score"],
        response={"accepted": True, "synthetic": True, "metadata": safe_metadata},
    )


def normalize_request_activity(method: str, path: str) -> str:
    """Map a small set of demo request shapes to safe activity labels."""
    verb = (method or "").upper()
    route = (path or "").lower()
    if verb == "GET" and any(token in route for token in ("secret", "credential", "key")):
        return "secret_key_discovery"
    if verb == "GET" and any(token in route for token in ("employee", "payroll", "database")):
        return "credential_probing"
    if verb == "GET" and any(token in route for token in ("files", "directory", "list")):
        return "file_discovery"
    if verb in {"CONNECT", "OPTIONS"}:
        return "service_enumeration"
    return "host_discovery"
