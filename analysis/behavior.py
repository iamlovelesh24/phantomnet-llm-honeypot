<<<<<<< HEAD
import re

HIGH_RISK_TOKENS = [
    r"\bDROP\s+TABLE\b",
    r"\bUNION\s+SELECT\b",
    r"\bSLEEP\(\d+\)",
    r"\b(wget|curl|nc|bash\s+-c|chmod\s+777|sudo)\b",
    r"/etc/(passwd|shadow)",
]

MEDIUM_RISK_TOKENS = [
    r"\bSELECT\b",
    r"\b(whoami|id|uname|cat\s+/|ls\s+-la|pwd)\b",
    r"OR\s+1=1",
]


def assess_behavior(event: dict) -> dict:
    payload = event.get("payload", "")
    event_type = event.get("event_type", "recon_event")
    lab_safe = event.get("lab_safe", True)

    score = 15
    reasons = []

    if not lab_safe:
        score += 40
        reasons.append("non-lab source IP flagged")

    if re.search("|".join(HIGH_RISK_TOKENS), payload, re.IGNORECASE):
        score += 55
        reasons.append("high-severity exploit/exfiltration pattern")
    elif re.search("|".join(MEDIUM_RISK_TOKENS), payload, re.IGNORECASE):
        score += 30
        reasons.append("enumeration or query probing pattern")
    else:
        reasons.append("baseline honeypot interaction")

    score = min(score, 100)

    if score >= 70:
        risk_level = "HIGH"
        indicator = "Suspicious / Aggressive Probe"
    elif score >= 40:
        risk_level = "MEDIUM"
        indicator = "Anomalous Activity"
    else:
        risk_level = "LOW"
        indicator = "Low-Risk Recon"

    assessment = (
        f"[{risk_level} | Score {score}/100] Type={event_type}, "
        f"Route={event.get('route_target', 'unknown')}. "
        f"Indicators: {', '.join(reasons)}."
    )

    return {
        **event,
        "risk_score": score,
        "risk_level": risk_level,
        "suspicious_indicator": indicator,
        "behavioral_assessment": assessment,
    }


if __name__ == "__main__":
    sample_event = {
        "timestamp": "10:30:00 UTC",
        "session_id": "LAB-SES-01",
        "source_ip": "10.0.0.24",
        "lab_safe": True,
        "route_target": "honeypot-sandbox-01",
        "event_type": "shell_command",
        "payload": "cat /etc/passwd",
    }
    print(assess_behavior(sample_event))
=======
"""Heuristic behavior assessment for synthetic PhantomNet activity.

This module only classifies allowlisted demo events. It is not an attribution
engine and must not be used to identify real people or infer real-world intent.
"""
from __future__ import annotations

from deception.behavior import analyze_behavior as _classify_activity


_ASSESSMENTS = {
    "port_scan": ("low", "network and service discovery"),
    "host_discovery": ("low", "network and host discovery"),
    "file_discovery": ("low", "filesystem reconnaissance"),
    "service_enumeration": ("intermediate", "service and attack-surface mapping"),
    "credential_probing": ("intermediate", "credential access"),
    "secret_key_discovery": ("high", "discovery of sensitive-looking resources"),
    "ransomware_activity": ("high", "simulated data-impact activity"),
}


def analyze_behavior(activity: str) -> dict:
    """Return a rule-based risk, skill and objective estimate for a demo event."""
    result = _classify_activity(activity)
    skill, objective = _ASSESSMENTS.get(
        result["activity"], ("unknown", "unknown")
    )
    return {
        **result,
        "skill_level": skill,
        "likely_objective": objective,
        "assessment_type": "heuristic",
        "attribution": "not assessed",
    }


def list_behaviors() -> list[str]:
    """Return supported synthetic activity labels."""
    return sorted(_ASSESSMENTS)
>>>>>>> origin/main
