"""
Score Aggregation Service — Combines tabular, document, and rules scores.
Generates final fraud decision with human-readable reasoning.

Score Ranges:
  - Tabular (XGBoost):    0–45
  - Documents (NLP):      0–35
  - Rules Engine:         0–20
  - TOTAL:                0–100
"""

from datetime import datetime


# ─── Decision Thresholds ─────────────────────────────────────────────────────

THRESHOLD_HIGH = 65      # Auto-reject
THRESHOLD_MEDIUM = 40    # Manual review required
THRESHOLD_LOW = 20       # Auto-approve with note

DECISIONS = {
    "REJECTED": "Claim rejected due to high fraud risk.",
    "MANUAL_REVIEW": "Claim flagged for manual review by fraud analyst.",
    "APPROVED_WITH_NOTE": "Claim approved with minor risk notes for auditor.",
    "APPROVED": "Claim approved — no significant fraud indicators detected.",
}


def aggregate_scores(
    tabular_result: dict,
    document_result: dict,
    rules_result: dict,
    claim: dict = None,
) -> dict:
    """
    Aggregate all fraud scores into a final decision.

    Args:
        tabular_result: output of fraud_scoring.predict_tabular_fraud()
        document_result: output of nlp_service.score_documents()
        rules_result: output of risk_engine.evaluate_rules()
        claim: original claim metadata (optional, for enriched reasoning)

    Returns:
        {
            "final_score": float (0-100),
            "tabular_score": float (0-45),
            "document_score": float (0-35),
            "rules_score": float (0-20),
            "decision": str,
            "decision_label": str,
            "reasoning": str,
            "timestamp": str
        }
    """
    tabular_score = tabular_result.get("tabular_score", 0.0)
    document_score = document_result.get("document_score", 0.0)
    rules_score = rules_result.get("rules_score", 0.0)

    final_score = round(tabular_score + document_score + rules_score, 2)
    final_score = min(final_score, 100.0)

    # Determine decision
    if final_score >= THRESHOLD_HIGH:
        decision_label = "REJECTED"
    elif final_score >= THRESHOLD_MEDIUM:
        decision_label = "MANUAL_REVIEW"
    elif final_score >= THRESHOLD_LOW:
        decision_label = "APPROVED_WITH_NOTE"
    else:
        decision_label = "APPROVED"

    decision = DECISIONS[decision_label]

    # Build comprehensive reasoning
    reasoning = _build_reasoning(
        tabular_score, document_score, rules_score, final_score,
        tabular_result, document_result, rules_result,
        decision_label, decision, claim,
    )

    return {
        "final_score": final_score,
        "tabular_score": tabular_score,
        "document_score": document_score,
        "rules_score": rules_score,
        "decision": decision,
        "decision_label": decision_label,
        "reasoning": reasoning,
        "timestamp": datetime.utcnow().isoformat(),
    }


def _build_reasoning(
    tabular_score, document_score, rules_score, final_score,
    tabular_result, document_result, rules_result,
    decision_label, decision, claim,
) -> str:
    """Generate detailed human-readable fraud reasoning."""
    lines = []

    # Header
    lines.append("=" * 60)
    lines.append("        FRAUD ANALYSIS REPORT")
    lines.append("=" * 60)

    if claim:
        lines.append(f"Claim ID:     {claim.get('claim_id', 'N/A')}")
        lines.append(f"Policy Type:  {claim.get('policy_type', 'N/A').upper()}")
        lines.append(f"Amount:       ${claim.get('claim_amount', 0):,.2f}")
        lines.append(f"Claimant:     {claim.get('claimant_name', 'N/A')}")

    lines.append(f"Analysis Date: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}")
    lines.append("")

    # Score breakdown
    lines.append("─── SCORE BREAKDOWN ───────────────────────────────────────")
    lines.append(f"  Tabular ML Score:     {tabular_score:5.1f} / 45")
    lines.append(f"  Document NLP Score:   {document_score:5.1f} / 35")
    lines.append(f"  Rules Engine Score:   {rules_score:5.1f} / 20")
    lines.append(f"                       ──────────")
    lines.append(f"  FINAL SCORE:          {final_score:5.1f} / 100")
    lines.append("")

    # Decision
    risk_bar = _risk_bar(final_score)
    lines.append(f"  Risk Level: {risk_bar}")
    lines.append(f"  Decision:   [{decision_label}] {decision}")
    lines.append("")

    # Tabular analysis
    lines.append("─── TABULAR ANALYSIS (Claim Metadata) ────────────────────")
    if tabular_result.get("feature_importance"):
        lines.append("  Top risk factors:")
        for feat, imp in tabular_result["feature_importance"].items():
            val = claim.get(feat, "N/A") if claim else "N/A"
            lines.append(f"    • {feat}: {val} (weight: {imp:.3f})")
    lines.append(f"  Fraud probability: {tabular_result.get('fraud_probability', 0):.1%}")
    lines.append("")

    # Document analysis
    lines.append("─── DOCUMENT ANALYSIS (OCR + NLP) ──────────────────────")
    lines.append(f"  {document_result.get('reasoning', 'No document analysis available.')}")
    lines.append("")

    # Rules analysis
    lines.append("─── RULES ENGINE ─────────────────────────────────────────")
    lines.append(f"  {rules_result.get('reasoning', 'No rules analysis available.')}")
    lines.append("")

    # Rejection explanation (if applicable)
    if decision_label == "REJECTED":
        lines.append("─── REJECTION EXPLANATION ────────────────────────────────")
        lines.append("  This claim has been automatically rejected due to a")
        lines.append(f"  combined fraud risk score of {final_score}/100, exceeding")
        lines.append(f"  the rejection threshold of {THRESHOLD_HIGH}.")
        lines.append("")
        lines.append("  Key reasons for rejection:")
        reasons = _gather_rejection_reasons(tabular_result, document_result, rules_result)
        for i, reason in enumerate(reasons, 1):
            lines.append(f"    {i}. {reason}")
        lines.append("")
        lines.append("  The claimant may appeal this decision within 30 days")
        lines.append("  by contacting the fraud review department.")

    elif decision_label == "MANUAL_REVIEW":
        lines.append("─── REVIEW NOTES ─────────────────────────────────────────")
        lines.append("  This claim requires manual review by a fraud analyst.")
        lines.append(f"  Score {final_score}/100 falls in the review range ({THRESHOLD_MEDIUM}-{THRESHOLD_HIGH}).")
        lines.append("  Analyst should verify documents and contact claimant.")

    lines.append("")
    lines.append("=" * 60)

    return "\n".join(lines)


def _risk_bar(score: float) -> str:
    """Visual risk level indicator."""
    if score >= THRESHOLD_HIGH:
        return "████████████████████ CRITICAL"
    elif score >= THRESHOLD_MEDIUM:
        return "█████████████░░░░░░░ HIGH"
    elif score >= THRESHOLD_LOW:
        return "████████░░░░░░░░░░░░ MEDIUM"
    else:
        return "████░░░░░░░░░░░░░░░░ LOW"


def _gather_rejection_reasons(tabular_result, document_result, rules_result) -> list[str]:
    """Gather the most important reasons for rejection."""
    reasons = []

    # From tabular
    if tabular_result.get("tabular_score", 0) >= 25:
        reasons.append(
            f"ML model detected high fraud probability ({tabular_result.get('fraud_probability', 0):.1%}) "
            f"based on claim metadata patterns."
        )

    # From documents
    per_doc = document_result.get("per_document", [])
    flagged_docs = [d for d in per_doc if d.get("is_fraud")]
    if flagged_docs:
        doc_types = ", ".join(d.get("doc_type", "unknown") for d in flagged_docs)
        reasons.append(f"NLP analysis flagged suspicious documents: {doc_types}.")

    # From rules
    triggered = rules_result.get("triggered_rules", [])
    for t in triggered[:3]:  # top 3 rules
        reasons.append(f"Rule '{t['rule']}': {t['reason']}")

    if not reasons:
        reasons.append("Combined risk indicators exceeded the rejection threshold.")

    return reasons
