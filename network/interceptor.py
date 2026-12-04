import ipaddress
import re
from datetime import datetime, timezone
from urllib.parse import urlsplit

from deception.behavior import analyze_behavior
from telemetry import service


SAFE_LAB_NETWORKS = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
]

COMMAND_PATTERNS = [
    r"\b(whoami|id|uname|cat|ls|pwd|wget|curl|chmod|sudo|nc|bash|sh)\b",
]

SQL_PATTERNS = [
    r"\b(SELECT|UNION|INSERT|UPDATE|DELETE|DROP|SLEEP|BENCHMARK)\b",
]

ALLOWED_METADATA = {
    "source": str,
    "destination_port": int,
    "synthetic": bool,
}

SECRET_PATTERN = re.compile(
    r"\b(password|passwd|token|secret|api[_-]?key|"
    r"access[_-]?key|authorization|cookie|ssn)\b\s*[:=]",
    re.IGNORECASE,
)

SESSION_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$")


def is_lab_safe_ip(ip_str: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip_str.strip())
        return any(addr in net for net in SAFE_LAB_NETWORKS)
    except (ValueError, AttributeError):
        return False


def classify_payload(payload: str) -> str:
    text = payload.strip()

    if re.search("|".join(SQL_PATTERNS), text, re.IGNORECASE):
        return "sql_probe"

    if re.search("|".join(COMMAND_PATTERNS), text):
        return "shell_command"

    return "recon_event"


def intercept_event(
    source_ip: str,
    payload: str,
    session_id: str = "LAB-SES-01",
) -> dict:
    safe_route = is_lab_safe_ip(source_ip)
    event_type = classify_payload(payload)
    sanitized_payload = payload.strip()[:300]

    return {
        "timestamp": datetime.now(timezone.utc).strftime("%H:%M:%S UTC"),
        "session_id": session_id,
        "source_ip": source_ip,
        "lab_safe": safe_route,
        "route_target": (
            "honeypot-sandbox-01" if safe_route else "blocked-external-ip"
        ),
        "event_type": event_type,
        "payload": sanitized_payload,
    }


def _validate_metadata(metadata: dict | None) -> dict:
    if metadata is None:
        return {}

    if not isinstance(metadata, dict):
        raise ValueError("metadata must be a dictionary")

    validated = {}

    for key, value in metadata.items():
        if key not in ALLOWED_METADATA:
            raise ValueError(f"Unsupported metadata field: {key}")

        expected_type = ALLOWED_METADATA[key]

        if isinstance(value, bool) and expected_type is int:
            raise ValueError(f"Invalid type for metadata field: {key}")

        if not isinstance(value, expected_type):
            raise ValueError(f"Invalid type for metadata field: {key}")

        if key == "source":
            if not value or len(value) > 64:
                raise ValueError("Invalid metadata source")

            if not re.fullmatch(r"[A-Za-z0-9_.:-]+", value):
                raise ValueError("Invalid metadata source")

        elif key == "destination_port":
            if not 1 <= value <= 65535:
                raise ValueError("Invalid destination port")

        validated[key] = value

    return validated


def capture_activity(
    activity: str,
    session_id: str,
    action: str | None = None,
    metadata: dict | None = None,
) -> dict:
    """Validate, classify, and persist synthetic honeypot activity."""

    if not isinstance(activity, str):
        raise ValueError("Invalid activity")

    activity = activity.strip().lower()
    behavior = analyze_behavior(activity)

    if behavior["risk_level"] == "unknown":
        raise ValueError("Unknown activity")

    if (
        not isinstance(session_id, str)
        or not SESSION_PATTERN.fullmatch(session_id)
    ):
        raise ValueError("Invalid session identifier")

    if action is None:
        action = activity

    if not isinstance(action, str) or not action.strip():
        raise ValueError("Invalid action")

    action = action.strip()

    if len(action) > 160:
        raise ValueError("Action exceeds maximum length")

    if SECRET_PATTERN.search(action):
        raise ValueError("Actions containing secret values are not allowed")

    safe_metadata = _validate_metadata(metadata)

    return service.record_event(
        session_id=session_id,
        event_type=activity,
        action=action,
        response={"metadata": safe_metadata},
        module="network_interceptor",
        behavior=behavior,
        risk_level=behavior["risk_level"],
        risk_score=behavior["score"],
    )


def normalize_request_activity(method: str, path: str) -> str:
    """Convert a safe HTTP request path into a synthetic activity type."""

    if not isinstance(method, str) or method.strip().upper() != "GET":
        raise ValueError("Unsupported HTTP method")

    if not isinstance(path, str) or not path or len(path) > 256:
        raise ValueError("Invalid or oversized request path")

    if any(ord(char) < 32 or ord(char) == 127 for char in path):
        raise ValueError("Invalid request path")

    try:
        normalized_path = urlsplit(path).path.rstrip("/") or "/"
    except ValueError as exc:
        raise ValueError("Invalid request path") from exc

    routes = {
        "/secret_keys": "secret_key_discovery",
        "/files": "file_discovery",
    }

    activity = routes.get(normalized_path)

    if activity is None:
        raise ValueError("Unknown request path")

    return activity


if __name__ == "__main__":
    sample = intercept_event(
        "192.168.1.50",
        "SELECT * FROM users WHERE 1=1;--",
    )
    print(sample)