"""
NLP Service — Document fraud detection using TF-IDF + Logistic Regression.
Loads a trained model and vectorizer to score document text.
Also provides document-level risk scoring.
"""

import os
import pickle
import re

try:
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.linear_model import LogisticRegression
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False


MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "models")
DOC_MODEL_PATH = os.path.join(MODEL_DIR, "fraud_model_doc.pkl")
DOC_VECTORIZER_PATH = os.path.join(MODEL_DIR, "fraud_vectorizer_doc.pkl")

# Cached model & vectorizer
_model = None
_vectorizer = None


def _load_model():
    global _model, _vectorizer
    if _model is not None and _vectorizer is not None:
        return

    if not os.path.exists(DOC_MODEL_PATH) or not os.path.exists(DOC_VECTORIZER_PATH):
        raise FileNotFoundError(
            f"Document fraud model not found at {DOC_MODEL_PATH}. Run training first."
        )

    with open(DOC_MODEL_PATH, "rb") as f:
        _model = pickle.load(f)
    with open(DOC_VECTORIZER_PATH, "rb") as f:
        _vectorizer = pickle.load(f)


def predict_document_fraud(text: str) -> dict:
    """
    Predict fraud probability for a single document's OCR text.

    Returns:
        {
            "fraud_probability": float (0-1),
            "is_fraud": bool,
            "risk_score": float (0-35 scaled),
            "flags": list[str]
        }
    """
    _load_model()

    X = _vectorizer.transform([text])
    prob = _model.predict_proba(X)[0][1]  # probability of fraud class

    # Scale to 0–35 range
    risk_score = round(prob * 35, 2)

    # Flag suspicious phrases
    flags = _detect_red_flags(text)

    return {
        "fraud_probability": round(float(prob), 4),
        "is_fraud": bool(prob >= 0.5), # Ensure bool type
        "risk_score": float(risk_score), # Ensure float type
        "flags": flags,
    }


def score_documents(documents: list[dict]) -> dict:
    """
    Score multiple documents and return aggregated result.

    Args:
        documents: list of dicts with keys "doc_type", "ocr_text"

    Returns:
        {
            "document_score": float (0-35),
            "per_document": list of per-doc results,
            "reasoning": str
        }
    """
    if not documents:
        return {
            "document_score": 0.0,
            "per_document": [],
            "reasoning": "No documents submitted for analysis.",
        }

    per_doc = []
    for doc in documents:
        result = predict_document_fraud(doc.get("ocr_text", ""))
        result["doc_type"] = doc.get("doc_type", "unknown")
        per_doc.append(result)

    # Aggregate: take the max risk score across all documents
    max_score = max(d["risk_score"] for d in per_doc)
    avg_score = sum(d["risk_score"] for d in per_doc) / len(per_doc)

    # Weighted: 60% max + 40% avg
    document_score = round(0.6 * max_score + 0.4 * avg_score, 2)
    document_score = min(document_score, 35.0)

    flagged = [d for d in per_doc if d["is_fraud"]]

    reasoning_parts = []
    if flagged:
        reasoning_parts.append(
            f"{len(flagged)}/{len(per_doc)} documents flagged as potentially fraudulent."
        )
        for d in flagged:
            reasoning_parts.append(
                f"  - {d['doc_type']}: score {d['risk_score']}/35, flags: {', '.join(d['flags'][:3])}"
            )
    else:
        reasoning_parts.append("All documents passed NLP fraud screening.")

    return {
        "document_score": document_score,
        "per_document": per_doc,
        "reasoning": "\n".join(reasoning_parts),
    }


# ─── Red Flag Detection ─────────────────────────────────────────────────────

SUSPICIOUS_PATTERNS = [
    (r"details are unclear|inconsistent|vague", "Vague or inconsistent details"),
    (r"no witnesses?|unable to verify|cannot be verified", "Lack of verification"),
    (r"inflated|overcharged|duplicate charges|duplicate entries", "Inflated or duplicate charges"),
    (r"not registered|not licensed|unverifiable|not authorized", "Unverifiable provider"),
    (r"altered|forged|manipulated|modified|tampered|fabricated", "Evidence of tampering"),
    (r"filed.*(?:30|60|90) days after|filed significantly after", "Late filing"),
    (r"handwritten|no itemization|no letterhead", "Informal documentation"),
    (r"metadata stripped|EXIF.*modified|photo manipulation", "Digital evidence tampering"),
    (r"conflicting statements|mismatch|does not match", "Conflicting information"),
    (r"phantom charges|unbundled|upcoded", "Billing fraud indicators"),
    (r"expired|lapsed|not valid", "Expired or invalid documents"),
    (r"recently (opened|changed|increased|reinstated)", "Suspicious recent changes"),
    (r"chassis.*mismatch|registration.*mismatch|RC.*not match", "Vehicle document mismatch"),
    (r"staged|pre-existing damage", "Staged or pre-existing damage"),
    (r"no record of patient|hospital has no record", "Unverifiable medical records"),
    (r"nominee.*mismatch|nominee.*does not match", "Nominee identity mismatch"),
    (r"account.*flagged|bank.*flagged", "Flagged bank account"),
]


def _detect_red_flags(text: str) -> list[str]:
    """Scan text for suspicious patterns."""
    flags = []
    text_lower = text.lower()
    for pattern, label in SUSPICIOUS_PATTERNS:
        if re.search(pattern, text_lower):
            flags.append(label)
    return flags
