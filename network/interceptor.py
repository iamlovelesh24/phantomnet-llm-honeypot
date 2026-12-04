import ipaddress
import re
from datetime import datetime, timezone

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


def is_lab_safe_ip(ip_str: str) -> bool:
    try:
        addr = ipaddress.ip_address(ip_str.strip())
        return any(addr in net for net in SAFE_LAB_NETWORKS)
    except ValueError:
        return False


def classify_payload(payload: str) -> str:
    text = payload.strip()
    if re.search("|".join(SQL_PATTERNS), text, re.IGNORECASE):
        return "sql_probe"
    if re.search("|".join(COMMAND_PATTERNS), text):
        return "shell_command"
    return "recon_event"


def intercept_event(source_ip: str, payload: str, session_id: str = "LAB-SES-01") -> dict:
    safe_route = is_lab_safe_ip(source_ip)
    event_type = classify_payload(payload)
    sanitized_payload = payload.strip()[:300]

    return {
        "timestamp": datetime.now(timezone.utc).strftime("%H:%M:%S UTC"),
        "session_id": session_id,
        "source_ip": source_ip,
        "lab_safe": safe_route,
        "route_target": "honeypot-sandbox-01" if safe_route else "blocked-external-ip",
        "event_type": event_type,
        "payload": sanitized_payload,
    }


if __name__ == "__main__":
    sample = intercept_event("192.168.1.50", "SELECT * FROM users WHERE 1=1;--")
    print(sample)