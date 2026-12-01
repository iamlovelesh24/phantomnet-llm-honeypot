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
