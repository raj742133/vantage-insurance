"""
Fraud Scoring Service — Tabular ML fraud detection using XGBoost.
Loads a trained XGBoost model and scores claim metadata.
"""

import os
import pickle
import numpy as np

try:
    import xgboost as xgb
    HAS_XGB = True
except ImportError:
    HAS_XGB = False


MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models")
XGB_MODEL_PATH = os.path.join(MODEL_DIR, "fraud_model_xgb.pkl")

# Feature columns expected by the model (must match training order)
FEATURE_COLUMNS = [
    "claim_amount",
    "claim_ratio",
    "days_to_report",
    "prior_claims_count",
    "policy_age_months",
    "has_witnesses",
    "description_length",
]

# Policy coverage limits by policy code prefix
POLICY_COVERAGE_LIMITS = {
    "H-500": 500000,
    "L-100": 10000000,
    "P-50": 5000000,
    "V-15": 1500000,
}

# Cached model
_model = None


def _load_model():
    global _model
    if _model is not None:
        return

    if not os.path.exists(XGB_MODEL_PATH):
        raise FileNotFoundError(
            f"XGBoost model not found at {XGB_MODEL_PATH}. Run training first."
        )

    with open(XGB_MODEL_PATH, "rb") as f:
        _model = pickle.load(f)
    print(f"  [XGB-DEBUG] Model loaded from {XGB_MODEL_PATH}: {type(_model).__name__}")
    print(f"  [XGB-DEBUG] Model classes: {_model.classes_}")


def predict_tabular_fraud(claim: dict) -> dict:
    """
    Predict fraud probability from claim metadata using XGBoost.

    Args:
        claim: dict with claim metadata fields

    Returns:
        {
            "fraud_probability": float (0-1),
            "is_fraud": bool,
            "tabular_score": float (0-45 scaled),
            "feature_importance": dict of top contributing features
        }
    """
    _load_model()

    # Build feature vector
    features = []
    for col in FEATURE_COLUMNS:
        val = claim.get(col, 0)
        features.append(float(val))

    X = np.array([features])
    
    # Run prediction silently
    raw_proba = _model.predict_proba(X)[0]
    prob = raw_proba[1]  # fraud probability (class=1)

    # Scale to 0–45 range with calibration
    # Apply a minimum floor of 2/45 for any claim with at least one risk signal,
    # ensuring XGBoost always contributes some baseline to the composite score
    raw_tabular = prob * 45

    # Count risk signals present in the claim
    risk_signals = 0
    claim_ratio = claim.get("claim_ratio", 0)
    if claim_ratio and float(claim_ratio) > 0.20:
        risk_signals += 1
    if float(claim.get("prior_claims_count", 0)) >= 2:
        risk_signals += 1
    if float(claim.get("policy_age_months", 99)) < 6:
        risk_signals += 1
    if float(claim.get("days_to_report", 0)) > 14:
        risk_signals += 1
    if not claim.get("has_witnesses", True):
        risk_signals += 1

    # Apply calibrated floor: minimum 2 if any risk signal, minimum 1 if none
    if risk_signals >= 2:
        floor = 4.0  # ~9% of max — multiple signals warrant baseline contribution
    elif risk_signals == 1:
        floor = 2.0  # ~4% of max — single signal gets small baseline
    else:
        floor = 1.0  # ~2% of max — even clean claims get tiny baseline

    tabular_score = round(max(raw_tabular, floor), 2)
    print(f"  [XGB-DEBUG] Scaled tabular_score: {prob} * 45 = {raw_tabular:.2f}, "
          f"risk_signals={risk_signals}, floor={floor}, final={tabular_score}")

    # Feature importance for explainability
    importances = _model.feature_importances_
    feature_contrib = {}
    for i, col in enumerate(FEATURE_COLUMNS):
        feature_contrib[col] = round(float(importances[i]), 4)

    # Sort by importance
    top_features = dict(
        sorted(feature_contrib.items(), key=lambda x: x[1], reverse=True)[:5]
    )

    return {
        "fraud_probability": round(float(prob), 4),
        "is_fraud": bool(prob >= 0.5), # Ensure bool type
        "tabular_score": float(tabular_score), # Ensure float type
        "feature_importance": {k: float(v) for k, v in top_features.items()}, # Ensure float values
    }


def explain_tabular_score(result: dict, claim: dict) -> str:
    """Generate human-readable explanation for tabular fraud score."""
    lines = [f"Tabular ML score: {result['tabular_score']}/45 (fraud probability: {result['fraud_probability']:.1%})"]

    if result["tabular_score"] >= 30:
        lines.append("⚠ HIGH RISK — Multiple metadata indicators suggest fraud.")
    elif result["tabular_score"] >= 15:
        lines.append("⚠ MEDIUM RISK — Some metadata indicators are concerning.")
    else:
        lines.append("✓ LOW RISK — Claim metadata appears normal.")

    lines.append("Top contributing factors:")
    for feat, imp in result["feature_importance"].items():
        val = claim.get(feat, "N/A")
        lines.append(f"  - {feat}: value={val}, importance={imp:.3f}")

    return "\n".join(lines)
