
import sys
import os
import json

# Add current directory to sys.path so we can import fraud_system
sys.path.append(os.getcwd())

def test_fraud_system():
    print("Testing Fraud System Services directly...")
    
    try:
        from fraud_system.services import fraud_scoring
        from fraud_system.services import risk_engine
        from fraud_system.services import nlp_service
        print("[OK] Imports successful")
    except ImportError as e:
        print(f"[FAIL] Import failed: {e}")
        return

    # 1. Test Fraud Scoring (XGBoost)
    print("\n--- Testing Fraud Scoring (XGBoost) ---")
    mock_claim_ml = {
        "claim_amount": 15000.0,
        "claim_ratio": 0.015,
        "days_to_report": 6.0,
        "prior_claims_count": 2.0,
        "policy_age_months": 24.0,
        "has_witnesses": 0.0,
        "description_length": 13.0
    }
    try:
        score_result = fraud_scoring.predict_tabular_fraud(mock_claim_ml)
        print(f"Result: {json.dumps(score_result, indent=2)}")
        if "tabular_score" in score_result:
            print("[OK] XGBoost scoring works")
        else:
            print("[FAIL] XGBoost scoring returned unexpected structure")
    except Exception as e:
        print(f"[FAIL] XGBoost execution failed: {e}")
        import traceback
        traceback.print_exc()

    # 2. Test Risk Engine (Rules)
    print("\n--- Testing Risk Engine (Rules) ---")
    mock_claim_rules = {
        "days_to_report": 45,
        "documents": [], # Missing docs
        "description": "Short",
        "has_witnesses": False,
        "amount": 50000,
        "policy_type": "auto"
    }
    try:
        rule_result = risk_engine.evaluate_rules(mock_claim_rules)
        print(f"Result: {json.dumps(rule_result, indent=2)}")
        if rule_result["rules_score"] > 0:
             print("[OK] Rules engine works (caught risks)")
        else:
             print("[WARN] Rules engine returned 0 score (might be intended)")
    except Exception as e:
        print(f"[FAIL] Rules engine failed: {e}")

    # 3. Test NLP Service (Regex/Simple)
    print("\n--- Testing NLP Service ---")
    mock_docs = [
        {"doc_type": "police_report", "ocr_text": "This is a fake forged document created by photoshop."}
    ]
    try:
        nlp_result = nlp_service.score_documents(mock_docs)
        print(f"Result: {json.dumps(nlp_result, indent=2)}")
        if nlp_result["document_score"] >= 0:
            print("[OK] NLP service works")
    except Exception as e:
        print(f"[FAIL] NLP service failed: {e}")

if __name__ == "__main__":
    test_fraud_system()
