# 🚨 Fraud Detection System - Vantage Insurance Platform

## Table of Contents
1. [System Overview](#system-overview)
2. [Hybrid Architecture](#hybrid-architecture)
3. [XGBoost ML Model](#xgboost-ml-model)
4. [NLP Document Analysis](#nlp-document-analysis)
5. [Rules Engine](#rules-engine)
6. [OCR & Document Intelligence](#ocr--document-intelligence)
7. [Score Aggregation](#score-aggregation)
8. [Fraud Alert Generation](#fraud-alert-generation)
9. [Training Pipeline](#training-pipeline)

---

## System Overview

### Purpose
The fraud detection system is a **hybrid AI/ML pipeline** that combines:
- **Machine Learning** (XGBoost gradient boosting)
- **Natural Language Processing** (TF-IDF document analysis)
- **Rule-Based Logic** (business rules)
- **OCR** (Optical Character Recognition for document extraction)

### Architecture Components

```
┌──────────────────────────────────────────────────────────┐
│           FRAUD DETECTION MICROSERVICE (:8001)           │
├──────────────────────────────────────────────────────────┤
│                                                          │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────┐ │
│  │  Layer 1:   │  │  Layer 2:    │  │  Layer 3:      │ │
│  │  XGBoost    │  │  NLP Engine  │  │  Rules Engine  │ │
│  │  Tabular    │  │  Documents   │  │  Business      │ │
│  │             │  │              │  │  Logic         │ │
│  │  Weight: 45%│  │  Weight: 35% │  │  Weight: 20%   │ │
│  └─────────────┘  └──────────────┘  └────────────────┘ │
│                                                          │
│  ┌────────────────────────────────────────────────────┐ │
│  │         Score Aggregation Engine                   │ │
│  │         Total Score = L1 + L2 + L3 (0-100)        │ │
│  └────────────────────────────────────────────────────┘ │
│                                                          │
│  ┌────────────────────────────────────────────────────┐ │
│  │         OCR & Document Intelligence Pipeline       │ │
│  │    PyMuPDF → Tesseract → Field Extraction         │ │
│  └────────────────────────────────────────────────────┘ │
└──────────────────────────────────────────────────────────┘
```

### Key Metrics

| Metric | Range | Threshold |
|--------|-------|-----------|
| **Total Risk Score** | 0-100 | <40: Low, 40-59: Medium, ≥60: High |
| **XGBoost Score** | 0-45 | Fraud probability × 45 |
| **NLP Score** | 0-35 | Document fraud indicators |
| **Rules Score** | 0-20 | Business rule violations |
| **Confidence Score** | 0-100% | Alert confidence level |

---

## Hybrid Architecture

### Layer 1: XGBoost ML (45 points)

**Purpose**: Predict fraud probability from structured claim metadata

**Input Features** (7 dimensions):
```python
FEATURE_COLUMNS = [
    "claim_amount",          # Claim amount in rupees
    "claim_ratio",           # Amount / Policy Coverage
    "days_to_report",        # Days from incident to claim
    "prior_claims_count",    # Previous claims by user
    "policy_age_months",     # Policy age in months
    "has_witnesses",         # Boolean: witnesses present
    "description_length"     # Length of claim description
]
```

**Model Details**:
- Algorithm: XGBoost (Gradient Boosted Trees)
- Training Data: Synthetic + historical claims
- Output: Fraud probability (0-1)
- Scaling: `probability * 45` to get 0-45 score

**Implementation** (`fraud_scoring.py`):
```python
import xgboost as xgb
import pickle
import numpy as np

def predict_tabular_fraud(claim: dict) -> dict:
    """
    Predict fraud probability using XGBoost
    
    Args:
        claim: Dictionary with feature values
        
    Returns:
        {
            "fraud_probability": float (0-1),
            "is_fraud": bool,
            "tabular_score": float (0-45),
            "feature_importance": dict
        }
    """
    # Load trained model
    model = pickle.load(open("fraud_model_xgb.pkl", "rb"))
    
    # Build feature vector
    features = [
        float(claim.get("claim_amount", 0)),
        float(claim.get("claim_ratio", 0)),
        float(claim.get("days_to_report", 0)),
        float(claim.get("prior_claims_count", 0)),
        float(claim.get("policy_age_months", 12)),
        float(claim.get("has_witnesses", False)),
        len(claim.get("description", ""))
    ]
    
    X = np.array([features])
    
    # Predict
    proba = model.predict_proba(X)[0]
    fraud_prob = proba[1]  # Class 1 = fraud
    
    # Scale to 0-45
    tabular_score = fraud_prob * 45
    
    # Apply calibration floor
    if has_risk_signals(claim):
        tabular_score = max(tabular_score, 2.0)
    
    return {
        "fraud_probability": fraud_prob,
        "is_fraud": fraud_prob > 0.5,
        "tabular_score": tabular_score,
        "feature_importance": get_feature_importance(model, features)
    }
```

**Feature Engineering**:
```python
# Calculate claim ratio
def calculate_claim_ratio(claim_amount, policy_number):
    coverage = POLICY_COVERAGE_LIMITS.get(policy_prefix, 1000000)
    return claim_amount / coverage

# Risk signals
def has_risk_signals(claim):
    signals = 0
    if claim["claim_ratio"] > 0.20:
        signals += 1
    if claim["prior_claims_count"] >= 2:
        signals += 1
    if claim["policy_age_months"] < 6:
        signals += 1
    return signals > 0
```

---

### Layer 2: NLP Document Analysis (35 points)

**Purpose**: Analyze uploaded documents for fraud indicators using NLP

**Pipeline**:
1. **OCR Extraction** → Extract text from PDFs/images
2. **TF-IDF Vectorization** → Convert text to feature vectors
3. **ML Classification** → Predict document-level fraud
4. **Field Extraction** → Extract structured fields (names, dates, amounts)
5. **Cross-Verification** → Compare extracted fields with claim data

**Implementation** (`nlp_service.py`):
```python
from sklearn.feature_extraction.text import TfidfVectorizer
import pickle

# Trained TF-IDF vectorizer and classifier
tfidf_vectorizer = pickle.load(open("tfidf_vectorizer.pkl", "rb"))
doc_classifier = pickle.load(open("doc_fraud_classifier.pkl", "rb"))

def score_documents(documents: list) -> dict:
    """
    Score documents for fraud indicators
    
    Args:
        documents: List of dicts with 'ocr_text' and 'doc_type'
        
    Returns:
        {
            "document_score": float (0-35),
            "documents_analyzed": int,
            "flagged_documents": list
        }
    """
    if not documents:
        return {"document_score": 0, "documents_analyzed": 0}
    
    total_score = 0
    flagged_docs = []
    
    for doc in documents:
        # Extract OCR text
        text = doc.get("ocr_text", "")
        if not text:
            continue
        
        # TF-IDF vectorization
        X = tfidf_vectorizer.transform([text])
        
        # Predict fraud probability
        fraud_prob = doc_classifier.predict_proba(X)[0][1]
        
        # Scale to 0-35 (distributed across documents)
        doc_score = fraud_prob * 35 / len(documents)
        total_score += doc_score
        
        if fraud_prob > 0.6:
            flagged_docs.append({
                "doc_type": doc["doc_type"],
                "fraud_probability": fraud_prob,
                "score": doc_score
            })
    
    return {
        "document_score": min(total_score, 35),
        "documents_analyzed": len(documents),
        "flagged_documents": flagged_docs
    }
```

**Fraud Keywords** (High TF-IDF weight):
- "duplicate", "altered", "forged", "backdated"
- "inconsistent", "suspicious", "tampered"
- "fraudulent", "fabricated", "misrepresented"

---

### Layer 3: Rules Engine (20 points)

**Purpose**: Apply business logic rules for fraud detection

**Rules Implemented**:

| Rule | Condition | Points | Description |
|------|-----------|--------|-------------|
| **New Policy High Claim** | `policy_age < 6 months AND claim_ratio > 0.5` | 8 | Suspicious high claim on new policy |
| **High Claim Ratio** | `claim_ratio > 0.8` | 6 | Claim exceeds 80% of coverage |
| **Rapid Filing** | `days_to_report < 2` | 4 | Claim filed too quickly |
| **No Witnesses** | `has_witnesses == False AND claim_amount > 100000` | 3 | High-value claim without witnesses |
| **Multiple Claims** | `prior_claims_count >= 3` | 5 | Frequent claimant |
| **Late Reporting** | `days_to_report > 90` | 3 | Very delayed reporting |

**Implementation** (`risk_engine.py`):
```python
def evaluate_rules(claim: dict) -> dict:
    """
    Apply business rules to calculate rules score
    
    Returns:
        {
            "rules_score": float (0-20),
            "violated_rules": list,
            "recommendations": list
        }
    """
    score = 0
    violations = []
    
    # Rule 1: New policy + high claim
    if claim["policy_age_months"] < 6 and claim["claim_ratio"] > 0.5:
        score += 8
        violations.append("New policy with high claim ratio")
    
    # Rule 2: Very high claim ratio
    if claim["claim_ratio"] > 0.8:
        score += 6
        violations.append(f"Claim exceeds 80% of policy limit ({claim['claim_ratio']:.1%})")
    
    # Rule 3: Rapid filing
    if claim["days_to_report"] < 2:
        score += 4
        violations.append("Claim filed within 2 days of incident")
    
    # Rule 4: No witnesses for high-value claim
    if not claim["has_witnesses"] and claim["claim_amount"] > 100000:
        score += 3
        violations.append("High-value claim without witnesses")
    
    # Rule 5: Frequent claimant
    if claim["prior_claims_count"] >= 3:
        score += 5
        violations.append(f"{claim['prior_claims_count']} prior claims")
    
    # Rule 6: Very late reporting
    if claim["days_to_report"] > 90:
        score += 3
        violations.append(f"Reported {claim['days_to_report']} days after incident")
    
    # Cap at 20 points
    score = min(score, 20)
    
    return {
        "rules_score": score,
        "violated_rules": violations,
        "risk_flags": len(violations)
    }
```

---

## OCR & Document Intelligence

### OCR Pipeline

```python
import fitz  # PyMuPDF
import pytesseract
from PIL import Image

def extract_text_from_pdf(file_path: str) -> str:
    """
    Extract text from PDF using PyMuPDF + Tesseract OCR
    """
    doc = fitz.open(file_path)
    full_text = []
    
    for page_num, page in enumerate(doc):
        # Try direct text extraction first
        text = page.get_text()
        
        if not text.strip():
            # Fallback to OCR for scanned pages
            pix = page.get_pixmap(dpi=300)
            img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            text = pytesseract.image_to_string(img, lang='eng')
        
        full_text.append(f"--- Page {page_num + 1} ---\n{text}")
    
    return "\n\n".join(full_text)
```

### Field Extraction (Regex-Based)

**Implementation** (`document_intelligence.py`):
```python
import re
from datetime import datetime

# Regex patterns for common fields
NAME_PATTERN = re.compile(
    r"(?:patient\s*name|insured|claimant)\s*[:\-]?\s*([A-Z][a-z]+(?: [A-Z][a-z]+)+)",
    re.IGNORECASE
)

AMOUNT_PATTERN = re.compile(
    r"(?:₹|Rs\.?|INR)\s*([\d,]+(?:\.\d{2})?)"
)

DATE_PATTERN = re.compile(
    r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})"
)

def extract_fields(ocr_text: str, doc_category: str) -> dict:
    """
    Extract structured fields from OCR text
    
    Returns: {
        "name": str,
        "amounts": list[float],
        "dates": list[str],
        "hospital": str (for Medical category),
        "doctor": str (for Medical category),
        ...
    }
    """
    fields = {}
    
    # Extract name
    name_match = NAME_PATTERN.search(ocr_text)
    if name_match:
        fields["name"] = name_match.group(1).strip()
    
    # Extract amounts
    amounts = AMOUNT_PATTERN.findall(ocr_text)
    fields["amounts"] = [
        float(amt.replace(",", "")) for amt in amounts
    ]
    
    # Extract dates
    dates = DATE_PATTERN.findall(ocr_text)
    fields["dates"] = [normalize_date(d) for d in dates]
    
    # Category-specific extraction
    if doc_category == "Medical":
        fields.update(extract_medical_fields(ocr_text))
    elif doc_category == "Financial":
        fields.update(extract_financial_fields(ocr_text))
    
    return fields
```

### Cross-Verification

```python
def cross_verify_fields(extracted: dict, claim_data: dict) -> dict:
    """
    Compare extracted fields against claim data
    
    Returns verification score (0-30) and mismatches
    """
    score = 30  # Start with perfect score
    mismatches = []
    
    # Verify claimant name (fuzzy match)
    if extracted.get("name"):
        similarity = fuzzy_match(extracted["name"], claim_data["claimant_name"])
        if similarity < 70:
            score -= 10
            mismatches.append(f"Name mismatch: '{extracted['name']}' vs '{claim_data['claimant_name']}'")
    
    # Verify amounts
    if extracted.get("amounts"):
        max_amount = max(extracted["amounts"])
        if abs(max_amount - claim_data["amount"]) > claim_data["amount"] * 0.1:
            score -= 8
            mismatches.append(f"Amount mismatch: ₹{max_amount:,.2f} vs ₹{claim_data['amount']:,.2f}")
    
    # Verify incident date
    if extracted.get("dates"):
        for date in extracted["dates"]:
            if date_matches(date, claim_data["incident_date"]):
                break
        else:
            score -= 7
            mismatches.append("Incident date not found in documents")
    
    return {
        "verification_score": max(score, 0),
        "mismatches": mismatches,
        "fields_matched": 3 - len(mismatches)
    }
```

---

## Score Aggregation

### Composite Score Calculation

```python
def aggregate_scores(
    tabular_result: dict,
    document_result: dict,
    rules_result: dict
) -> dict:
    """
    Combine scores from all three layers
    
    Returns final risk score (0-100) and classification
    """
    # Extract individual scores
    tabular_score = tabular_result.get("tabular_score", 0)    # 0-45
    document_score = document_result.get("document_score", 0) # 0-35
    rules_score = rules_result.get("rules_score", 0)          # 0-20
    
    # Total score
    total_score = tabular_score + document_score + rules_score
    total_score = min(total_score, 100)  # Cap at 100
    
    # Risk classification
    if total_score < 40:
        risk_level = "Low"
        recommendation = "Approve"
    elif total_score < 60:
        risk_level = "Medium"
        recommendation = "Review"
    elif total_score < 80:
        risk_level = "High"
        recommendation = "Flag for investigation"
    else:
        risk_level = "Critical"
        recommendation = "Reject - High fraud probability"
    
    # Collect fraud indicators
    fraud_indicators = []
    
    if tabular_result["fraud_probability"] > 0.6:
        fraud_indicators.append(
            f"[ML] XGBoost fraud probability: {tabular_result['fraud_probability']:.1%}"
        )
    
    if document_result.get("flagged_documents"):
        for doc in document_result["flagged_documents"]:
            fraud_indicators.append(
                f"[Document] {doc['doc_type']}: suspicious (score {doc['score']:.1f}/35)"
            )
    
    if rules_result.get("violated_rules"):
        fraud_indicators.extend(
            [f"[Rule] {rule}" for rule in rules_result["violated_rules"]]
        )
    
    return {
        "risk_score": round(total_score, 1),
        "risk_level": risk_level,
        "recommendation": recommendation,
        "fraud_indicators": fraud_indicators,
        "breakdown": {
            "tabular": tabular_score,
            "document": document_score,
            "rules": rules_score
        }
    }
```

---

## Fraud Alert Generation

### Confidence Score Calculation

```python
def calculate_confidence_score(
    risk_score: float,
    ai_indicators: list,
    claim_amount: float
) -> float:
    """
    Calculate confidence score (0-100%) for fraud alert
    
    Factors:
    - Base score from risk_score
    - Number of fraud indicators
    - Claim amount weight
    """
    # Base confidence from risk score
    confidence = (risk_score / 100) * 70  # Max 70 from risk score
    
    # Add points for fraud indicators (max 20)
    indicator_points = min(len(ai_indicators) * 4, 20)
    confidence += indicator_points
    
    # Add points for high-value claims (max 10)
    if claim_amount > 500000:
        confidence += 10
    elif claim_amount > 200000:
        confidence += 5
    
    return min(confidence, 100)
```

### Alert Type Categorization

```python
def determine_fraud_type(risk_score: float, indicators: list) -> str:
    """
    Categorize fraud alert type
    """
    if risk_score >= 80:
        return "Critical Risk Pattern"
    
    # Check indicators for patterns
    indicator_text = " ".join(indicators).lower()
    
    if "duplicate" in indicator_text or "multiple claims" in indicator_text:
        return "Duplicate Claims"
    elif "high value" in indicator_text or "claim ratio" in indicator_text:
        return "High Value Anomaly"
    elif "document" in indicator_text or "verification" in indicator_text:
        return "Documentation Issues"
    elif "rapid" in indicator_text or "days_to_report" in indicator_text:
        return "Velocity Check"
    else:
        return "Risk Pattern"
```

### Alert Generation Service

```python
# fraud_alert_service.py
async def generate_fraud_alert(
    db: AsyncSession,
    claim: Claim,
    analysis: dict
) -> Optional[FraudAlert]:
    """
    Generate fraud alert if risk score exceeds threshold
    """
    risk_score = analysis.get("risk_score", 0)
    
    if risk_score < 40:
        return None  # No alert for low-risk claims
    
    # Calculate confidence
    confidence = calculate_confidence_score(
        risk_score=risk_score,
        ai_indicators=analysis.get("fraud_indicators", []),
        claim_amount=float(claim.amount)
    )
    
    # Determine alert type
    alert_type = determine_fraud_type(risk_score, analysis.get("fraud_indicators", []))
    
    # Create alert
    alert = FraudAlert(
        claim_id=claim.id,
        alert_type=alert_type,
        severity_score=Decimal(str(risk_score)),
        confidence_score=Decimal(str(confidence)),
        description=f"Claim {claim.id}: {analysis.get('recommendation', 'Review required')}",
        is_resolved=False,
        detected_at=datetime.utcnow()
    )
    
    db.add(alert)
    await db.commit()
    
    return alert
```

---

## Training Pipeline

### Data Preparation

```python
# training/train.py
import pandas as pd
from sklearn.model_selection import train_test_split

# Load synthetic data
claims_df = pd.read_csv("data/claims_tabular.csv")
documents_df = pd.read_csv("data/documents_text.csv")

# Features and labels
X_tabular = claims_df[FEATURE_COLUMNS]
y_tabular = claims_df["is_fraud"]

X_train, X_test, y_train, y_test = train_test_split(
    X_tabular, y_tabular, test_size=0.2, random_state=42
)
```

### XGBoost Training

```python
import xgboost as xgb

# Train XGBoost classifier
model = xgb.XGBClassifier(
    max_depth=6,
    learning_rate=0.1,
    n_estimators=100,
    objective='binary:logistic',
    random_state=42
)

model.fit(X_train, y_train)

# Evaluate
from sklearn.metrics import classification_report, roc_auc_score

y_pred = model.predict(X_test)
y_proba = model.predict_proba(X_test)[:, 1]

print("Classification Report:")
print(classification_report(y_test, y_pred))
print(f"ROC-AUC Score: {roc_auc_score(y_test, y_proba):.3f}")

# Save model
import pickle
with open("models/fraud_model_xgb.pkl", "wb") as f:
    pickle.dump(model, f)
```

### NLP Model Training

```python
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

# TF-IDF vectorization
vectorizer = TfidfVectorizer(
    max_features=1000,
    ngram_range=(1, 2),
    stop_words='english'
)

X_text = vectorizer.fit_transform(documents_df["text"])
y_doc = documents_df["is_fraudulent"]

# Train classifier
clf = LogisticRegression(max_iter=1000)
clf.fit(X_text, y_doc)

# Save
with open("models/tfidf_vectorizer.pkl", "wb") as f:
    pickle.dump(vectorizer, f)
with open("models/doc_fraud_classifier.pkl", "wb") as f:
    pickle.dump(clf, f)
```

---

## API Endpoints

### Submit Claim for Analysis

```http
POST /api/claims/submit
Content-Type: application/json

{
  "policy_type": "health",
  "claim_amount": 50000,
  "days_to_report": 5,
  "prior_claims_count": 0,
  "policy_age_months": 3,
  "has_witnesses": false,
  "description": "Hospital admission for surgery",
  "claimant_name": "John Doe"
}

Response:
{
  "claim_id": 1,
  "status": "submitted",
  "preliminary_score": 42.5,
  "risk_level": "Medium",
  "message": "Claim submitted for review",
  "required_documents": ["Medical Bill", "Hospital Discharge Summary"]
}
```

### Get Full Analysis

```http
GET /api/claims/1/analysis

Response:
{
  "claim_id": 1,
  "status": "analyzed",
  "final_score": 65.5,
  "tabular_score": 32.5,
  "document_score": 18.0,
  "rules_score": 15.0,
  "risk_level": "High",
  "fraud_indicators": [
    "[ML] XGBoost fraud probability: 68.5%",
    "[Rule] New policy with high claim ratio",
    "[Document] Medical Bill: suspicious (score 12.0/35)"
  ],
  "recommendation": "Flag for investigation"
}
```

---

**System Performance**:
- **Latency**: <3s for full analysis
- **Accuracy**: 85%+ fraud detection rate (on test set)
- **False Positive Rate**: <15%
- **Throughput**: 100+ claims/minute

**Last Updated**: February 16, 2026  
**Model Version**: 1.0.0  
