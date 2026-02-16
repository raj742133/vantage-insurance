"""Test retrained XGBoost model with various claim profiles."""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "fraud_system", "services"))

# Force fresh model load
if 'fraud_scoring' in sys.modules:
    del sys.modules['fraud_scoring']
from fraud_scoring import predict_tabular_fraud

scenarios = [
    ("REAL claim (ratio=0.12, days=0, prior=0, age=0)", {
        'claim_amount': 60000, 'claim_ratio': 0.12, 'days_to_report': 0,
        'prior_claims_count': 0, 'policy_age_months': 0, 'has_witnesses': 0,
        'description_length': 12
    }),
    ("With AI fallbacks (days=5, age=24)", {
        'claim_amount': 60000, 'claim_ratio': 0.12, 'days_to_report': 5,
        'prior_claims_count': 0, 'policy_age_months': 24, 'has_witnesses': 0,
        'description_length': 12
    }),
    ("Moderate suspicious (ratio=0.30, age=4mo)", {
        'claim_amount': 150000, 'claim_ratio': 0.30, 'days_to_report': 8,
        'prior_claims_count': 1, 'policy_age_months': 4, 'has_witnesses': 0,
        'description_length': 20
    }),
    ("HIGH claim ratio (0.586, like CLM-2026-034)", {
        'claim_amount': 293000, 'claim_ratio': 0.586, 'days_to_report': 5,
        'prior_claims_count': 0, 'policy_age_months': 24, 'has_witnesses': 0,
        'description_length': 269
    }),
    ("Clearly FRAUDULENT", {
        'claim_amount': 400000, 'claim_ratio': 0.80, 'days_to_report': 45,
        'prior_claims_count': 5, 'policy_age_months': 2, 'has_witnesses': 0,
        'description_length': 30
    }),
    ("Clearly GENUINE", {
        'claim_amount': 50000, 'claim_ratio': 0.10, 'days_to_report': 2,
        'prior_claims_count': 0, 'policy_age_months': 24, 'has_witnesses': 1,
        'description_length': 150
    }),
]

print("=" * 70)
print("RETRAINED XGBOOST MODEL TEST")
print("=" * 70)
for name, features in scenarios:
    r = predict_tabular_fraud(features)
    print(f"\n{name}:")
    print(f"  score = {r['tabular_score']:.1f} / 45   probability = {r['fraud_probability']:.4f}")
    if r.get('feature_importance'):
        top3 = sorted(r['feature_importance'].items(), key=lambda x: -x[1])[:3]
        print(f"  top features: {', '.join(f'{k}={v:.3f}' for k,v in top3)}")
