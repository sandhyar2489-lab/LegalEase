"""Compute a 0–100 risk score from findings list."""

from typing import List, Dict

WEIGHTS = {"high": 25, "medium": 10, "low": 3}


def compute_risk_score(findings: List[Dict]) -> int:
    return min(sum(WEIGHTS.get(f.get("severity", "low"), 0) for f in findings), 100)


def get_risk_label(score: int) -> str:
    if score >= 70: return "HIGH RISK"
    if score >= 40: return "MEDIUM RISK"
    return "LOW RISK"


def get_risk_color(score: int) -> str:
    if score >= 70: return "#e05c5c"
    if score >= 40: return "#e09c4a"
    return "#5cb8a0"
