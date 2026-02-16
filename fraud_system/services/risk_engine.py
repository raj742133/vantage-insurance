"""
Rule-Based Risk Engine — Scores claims 0–20 based on configurable business rules.
Each rule contributes a weighted score. Rules are evaluated independently.
"""

from datetime import datetime, timedelta
from typing import Any

# ─── Required Documents Per Policy Type ──────────────────────────────────────

REQUIRED_DOCS = {
    "auto": ["vehicle_rc", "damage_photos", "repair_estimate", "driving_license", "fir_police_report"],
    "home": ["damage_photographs", "repair_estimate_contractor", "ownership_proof", "incident_report"],
    "health": ["medical_report", "hospital_bill", "prescription"],
    "life": ["death_certificate", "nominee_id_proof", "policy_document", "medical_records", "cancelled_cheque_bank_proof"],
}

# ─── Rule Definitions ────────────────────────────────────────────────────────
# Each rule returns (score: float, reason: str | None)
# Total max across all rules is capped at 20


def _rule_late_reporting(claim: dict) -> tuple[float, str | None]:
    """Penalize claims reported long after the incident."""
    days = claim.get("days_to_report", 0)
    if days > 60:
        return 4.0, f"Claim reported {days} days after incident (>60 days is highly suspicious)."
    elif days > 30:
        return 2.5, f"Claim reported {days} days after incident (>30 days is suspicious)."
    elif days > 14:
        return 1.0, f"Claim reported {days} days after incident (slightly delayed)."
    return 0.0, None


def _rule_new_policy(claim: dict) -> tuple[float, str | None]:
    """Penalize claims on very new policies."""
    age = claim.get("policy_age_months", 999)
    if age <= 2:
        return 3.5, f"Policy is only {age} months old — very new policy claim."
    elif age <= 6:
        return 2.0, f"Policy is {age} months old — relatively new policy."
    return 0.0, None


def _rule_high_prior_claims(claim: dict) -> tuple[float, str | None]:
    """Penalize claimants with many prior claims."""
    count = claim.get("prior_claims_count", 0)
    if count >= 6:
        return 3.5, f"Claimant has {count} prior claims — pattern of frequent claims."
    elif count >= 3:
        return 2.0, f"Claimant has {count} prior claims — above average."
    return 0.0, None


def _rule_missing_documents(claim: dict) -> tuple[float, str | None]:
    """Penalize claims with missing required documents."""
    policy_type = claim.get("policy_type", "auto")
    required = REQUIRED_DOCS.get(policy_type, [])
    submitted_docs = claim.get("submitted_doc_types", [])
    submitted_count = claim.get("docs_submitted_count", len(submitted_docs))
    required_count = len(required)

    if required_count == 0:
        return 0.0, None

    missing_ratio = 1 - (submitted_count / required_count)

    if missing_ratio >= 0.5:
        return 3.0, f"Missing {int(missing_ratio * 100)}% of required documents — major red flag."
    elif missing_ratio > 0:
        return 1.5, f"Missing {int(missing_ratio * 100)}% of required documents."
    return 0.0, None


def _rule_amount_anomaly(claim: dict) -> tuple[float, str | None]:
    """Flag abnormally high claim amounts."""
    amount = claim.get("claim_amount", 0)
    policy_type = claim.get("policy_type", "auto")

    # Thresholds per policy type (high-end of normal)
    thresholds = {
        "auto": 30000,
        "home": 120000,
        "health": 60000,
        "life": 600000,
    }
    thr = thresholds.get(policy_type, 50000)

    if amount > thr * 2:
        return 3.0, f"Claim amount ${amount:,.2f} is extremely high for {policy_type} policy."
    elif amount > thr:
        return 1.5, f"Claim amount ${amount:,.2f} is above normal range for {policy_type} policy."
    return 0.0, None


def _rule_no_witnesses(claim: dict) -> tuple[float, str | None]:
    """Flag claims with no witnesses."""
    has_witnesses = claim.get("has_witnesses", 1)
    if not has_witnesses:
        return 1.5, "No witnesses reported for the incident."
    return 0.0, None


def _rule_vague_description(claim: dict) -> tuple[float, str | None]:
    """Flag claims with very short/vague descriptions."""
    length = claim.get("description_length", 100)
    if length < 20:
        return 2.0, "Claim description is extremely short/vague."
    elif length < 40:
        return 1.0, "Claim description lacks detail."
    return 0.0, None


# ─── Rule Registry ───────────────────────────────────────────────────────────

ALL_RULES = [
    ("Late Reporting", _rule_late_reporting),
    ("New Policy", _rule_new_policy),
    ("Prior Claims History", _rule_high_prior_claims),
    ("Missing Documents", _rule_missing_documents),
    ("Amount Anomaly", _rule_amount_anomaly),
    ("No Witnesses", _rule_no_witnesses),
    ("Vague Description", _rule_vague_description),
]

MAX_RULES_SCORE = 20.0


# ─── Public API ──────────────────────────────────────────────────────────────

def evaluate_rules(claim: dict) -> dict:
    """
    Evaluate all rules against a claim.

    Args:
        claim: dict with claim metadata fields

    Returns:
        {
            "rules_score": float (0-20),
            "triggered_rules": list of {"rule": str, "score": float, "reason": str},
            "reasoning": str
        }
    """
    triggered = []
    total_score = 0.0

    for rule_name, rule_fn in ALL_RULES:
        score, reason = rule_fn(claim)
        if score > 0 and reason:
            triggered.append({
                "rule": rule_name,
                "score": round(score, 2),
                "reason": reason,
            })
            total_score += score

    # Cap at MAX_RULES_SCORE
    total_score = min(round(total_score, 2), MAX_RULES_SCORE)

    # Build reasoning
    if triggered:
        reasoning_lines = [f"Rules engine flagged {len(triggered)} risk indicators:"]
        for t in triggered:
            reasoning_lines.append(f"  [{t['rule']} +{t['score']}] {t['reason']}")
        reasoning_lines.append(f"Total rules score: {total_score}/{MAX_RULES_SCORE}")
        reasoning = "\n".join(reasoning_lines)
    else:
        reasoning = "No rule-based risk indicators triggered."

    return {
        "rules_score": total_score,
        "triggered_rules": triggered,
        "reasoning": reasoning,
    }


def get_required_documents(policy_type: str) -> list[str]:
    """Return the list of required documents for a given policy type."""
    return REQUIRED_DOCS.get(policy_type.lower(), [])
