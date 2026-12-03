"""Safe activity-to-telemetry adapter for the PhantomNet demo.

This module does not sniff packets, capture credentials, or inspect arbitrary
network traffic. It accepts normalized activity labels from trusted demo
components, classifies them, and stores synthetic telemetry only.
"""
from __future__ import annotations

import re
from typing import Any

from deception.behavior import analyze_behavior
from telemetry.service import record_event


ALLOWED_ACTIVITIES = frozenset({
    "port_scan", "host_discovery", "file_discovery", "service_enumeration",
    "credential_probing", "secret_key_discovery", "ransomware_activity",
})

_ALLOWED_METADATA = {
    "source": str,
    "protocol": str,
    "interface": str,
    "destination_port": int,
    "packet_count": int,
    "synthetic": bool,
}
_SESSION_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:-]{0,79}$")
_SENSITIVE_ACTION = re.compile(
    r"(?:password|passwd|token|api[_ -]?key|secret|authorization)"
    r"\s*[:=]\s*\S+|bearer\s+\S+|"
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    re.IGNORECASE,
)


def _validate_action(action: str | None, fallback: str) -> str:
    """Accept short descriptive labels, never raw payloads or secret values."""
    if action is None or action == "":
        return fallback
    if not isinstance(action, str):
        raise ValueError("action must be a string")
    description = action.strip()
    if not description or len(description) > 160:
        raise ValueError("action must contain 1 to 160 characters")
    if any(ord(character) < 32 or ord(character) == 127 for character in description):
        raise ValueError("action must not contain control characters")
    if _SENSITIVE_ACTION.search(description):
        raise ValueError("action appears to contain sensitive data")
    return description


def _validate_metadata(metadata: dict[str, Any] | None) -> dict[str, Any]:
    """Validate a small allowlist of non-sensitive telemetry attributes."""
    if metadata is None:
        return {}
    if not isinstance(metadata, dict):
        raise ValueError("metadata must be an object")
    if len(metadata) > len(_ALLOWED_METADATA):
        raise ValueError("metadata contains too many fields")

    safe: dict[str, Any] = {}
    for key, value in metadata.items():
        if key not in _ALLOWED_METADATA:
            raise ValueError(f"metadata field is not allowed: {key}")
        expected = _ALLOWED_METADATA[key]
        if not isinstance(value, expected) or (expected is int and isinstance(value, bool)):
            raise ValueError(f"metadata field has an invalid type: {key}")
        if expected is str and (not value.strip() or len(value) > 80):
            raise ValueError(f"metadata field has an invalid length: {key}")
        if key == "destination_port" and not 1 <= value <= 65535:
            raise ValueError("destination_port must be between 1 and 65535")
        if key == "packet_count" and not 0 <= value <= 1_000_000:
            raise ValueError("packet_count must be between 0 and 1000000")
        safe[key] = value
    return safe


def capture_activity(
    activity: str,
    session_id: str,
    action: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Classify and persist one allowlisted, synthetic activity.

    Raw packet payloads, credentials, arbitrary metadata, and unknown activity
    labels are rejected before anything is written to persistent telemetry.
    """
    if not isinstance(activity, str) or activity.strip().lower() not in ALLOWED_ACTIVITIES:
        raise ValueError("activity is not in the PhantomNet demo allowlist")
    if not isinstance(session_id, str) or not _SESSION_ID.fullmatch(session_id.strip()):
        raise ValueError("session_id must be 1 to 80 safe identifier characters")

    normalized = activity.strip().lower()
    description = _validate_action(action, normalized)
    safe_metadata = _validate_metadata(metadata)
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
    """Map bounded demo request shapes to safe activity labels.

    Only the HTTP method and route shape are inspected; query values and bodies
    are never copied into telemetry by this adapter.
    """
    if not isinstance(method, str) or not isinstance(path, str):
        raise ValueError("method and path must be strings")
    if len(method) > 16 or len(path) > 256:
        raise ValueError("method or path exceeds the allowed length")

    verb = method.strip().upper()
    route = path.split("?", 1)[0].lower()
    if verb == "GET" and any(token in route for token in ("secret", "credential", "key")):
        return "secret_key_discovery"
    if verb == "GET" and any(token in route for token in ("employee", "payroll", "database")):
        return "credential_probing"
    if verb == "GET" and any(token in route for token in ("files", "directory", "list")):
        return "file_discovery"
    if verb in {"CONNECT", "OPTIONS"}:
        return "service_enumeration"
    return "host_discovery"
