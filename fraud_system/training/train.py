"""
Model Training Script — Trains both fraud detection models:
  1. XGBoost for tabular claim metadata fraud detection
  2. TF-IDF + Logistic Regression for document text fraud detection

Saves trained models to fraud_system/models/
"""

import os
import sys
import pickle
import csv
import numpy as np

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
import xgboost as xgb

from data.synthetic_generator import generate_tabular_dataset, generate_document_dataset


# ─── Paths ───────────────────────────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.path.join(BASE_DIR, "..", "models")
DATA_DIR = os.path.join(BASE_DIR, "..", "data")


# ─── Feature Columns (must match fraud_scoring.py) ──────────────────────────

TABULAR_FEATURES = [
    "claim_amount",
    "claim_ratio",
    "days_to_report",
    "prior_claims_count",
    "policy_age_months",
    "has_witnesses",
    "description_length",
]


def train_tabular_model(n_samples: int = 3000, fraud_ratio: float = 0.3):
    """Train XGBoost model on tabular claim metadata."""
    print("\n" + "=" * 60)
    print("  TRAINING: XGBoost Tabular Fraud Model")
    print("=" * 60)

    # Generate data
    print(f"[1/4] Generating {n_samples} synthetic claims...")
    records = generate_tabular_dataset(n_samples=n_samples, fraud_ratio=fraud_ratio)

    # Build feature matrix
    print("[2/4] Building feature matrix...")
    X = np.array([[float(r[col]) for col in TABULAR_FEATURES] for r in records])
    y = np.array([int(r["is_fraud"]) for r in records])

    # Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # Train
    print("[3/4] Training XGBoost...")
    model = xgb.XGBClassifier(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        scale_pos_weight=len(y_train[y_train == 0]) / max(len(y_train[y_train == 1]), 1),
        random_state=42,
        eval_metric="logloss",
        use_label_encoder=False,
    )
    model.fit(X_train, y_train, eval_set=[(X_test, y_test)], verbose=False)

    # Evaluate
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]

    print("[4/4] Evaluation Results:")
    print(classification_report(y_test, y_pred, target_names=["Genuine", "Fraud"]))
    print(f"ROC AUC: {roc_auc_score(y_test, y_prob):.4f}")

    # Save
    os.makedirs(MODEL_DIR, exist_ok=True)
    model_path = os.path.join(MODEL_DIR, "fraud_model_xgb.pkl")
    with open(model_path, "wb") as f:
        pickle.dump(model, f)
    print(f"[✓] Model saved to {model_path}")

    return model


def train_document_model(n_samples: int = 2000, fraud_ratio: float = 0.3):
    """Train TF-IDF + Logistic Regression for document fraud detection."""
    print("\n" + "=" * 60)
    print("  TRAINING: TF-IDF + LogReg Document Fraud Model")
    print("=" * 60)

    # Generate data
    print(f"[1/5] Generating {n_samples} synthetic documents...")
    records = generate_document_dataset(n_samples=n_samples, fraud_ratio=fraud_ratio)

    texts = [r["text"] for r in records]
    labels = np.array([int(r["is_fraud"]) for r in records])

    # Vectorize
    print("[2/5] Fitting TF-IDF vectorizer...")
    vectorizer = TfidfVectorizer(
        max_features=5000,
        ngram_range=(1, 2),
        stop_words="english",
        min_df=2,
    )
    X = vectorizer.fit_transform(texts)

    # Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, labels, test_size=0.2, random_state=42, stratify=labels
    )

    # Train
    print("[3/5] Training Logistic Regression...")
    model = LogisticRegression(
        max_iter=1000,
        C=1.0,
        class_weight="balanced",
        random_state=42,
    )
    model.fit(X_train, y_train)

    # Evaluate
    y_pred = model.predict(X_test)
    y_prob = model.predict_proba(X_test)[:, 1]

    print("[4/5] Evaluation Results:")
    print(classification_report(y_test, y_pred, target_names=["Genuine", "Fraud"]))
    print(f"ROC AUC: {roc_auc_score(y_test, y_prob):.4f}")

    # Save
    os.makedirs(MODEL_DIR, exist_ok=True)
    model_path = os.path.join(MODEL_DIR, "fraud_model_doc.pkl")
    vectorizer_path = os.path.join(MODEL_DIR, "fraud_vectorizer_doc.pkl")

    with open(model_path, "wb") as f:
        pickle.dump(model, f)
    with open(vectorizer_path, "wb") as f:
        pickle.dump(vectorizer, f)

    print(f"[5/5] Model saved to {model_path}")
    print(f"[✓] Vectorizer saved to {vectorizer_path}")

    return model, vectorizer


# ─── Main ────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    print("Starting model training pipeline...\n")

    train_tabular_model(n_samples=3000, fraud_ratio=0.3)
    train_document_model(n_samples=2000, fraud_ratio=0.3)

    print("\n" + "=" * 60)
    print("  ALL MODELS TRAINED SUCCESSFULLY")
    print("=" * 60)
