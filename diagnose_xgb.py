"""Diagnose why XGBoost gives low scores on real claims."""
import sys, os, sqlite3, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "fraud_system", "data"))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "fraud_system", "services"))

# 1. Show synthetic training data ranges
from synthetic_generator import _generate_claim_metadata

print("=" * 80)
print("SYNTHETIC TRAINING DATA SAMPLES")
print("=" * 80)
print("\nFRAUD claims (label=1):")
for i in range(5):
    c = _generate_claim_metadata(True, i)
    print(f"  amount={c['claim_amount']:>12,.0f}  ratio={c['claim_ratio']:.4f}  "
          f"days={c['days_to_report']:>3}  prior={c['prior_claims_count']}  "
          f"policy_age={c['policy_age_months']:>3}  witness={c['has_witnesses']}  "
          f"missing_ratio={c['missing_docs_ratio']:.2f}  desc_len={c['description_length']:>3}")

print("\nGENUINE claims (label=0):")
for i in range(5):
    c = _generate_claim_metadata(False, i)
    print(f"  amount={c['claim_amount']:>12,.0f}  ratio={c['claim_ratio']:.4f}  "
          f"days={c['days_to_report']:>3}  prior={c['prior_claims_count']}  "
          f"policy_age={c['policy_age_months']:>3}  witness={c['has_witnesses']}  "
          f"missing_ratio={c['missing_docs_ratio']:.2f}  desc_len={c['description_length']:>3}")

# 2. Check real claims from DB
print("\n" + "=" * 80)
print("REAL CLAIMS FROM DATABASE")
print("=" * 80)

db_path = os.path.join(os.path.dirname(__file__), "server", "vantage.db")
conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

cursor.execute("""
    SELECT c.id, c.type, c.amount, c.status, c.risk_score,
           c.created_at, c.description, c.polymorphic_data, c.policy_number
    FROM claims c
    ORDER BY c.created_at DESC
    LIMIT 20
""")

claims = cursor.fetchall()
print(f"\nFound {len(claims)} claims\n")

from datetime import datetime

def parse_pd(raw):
    if raw and isinstance(raw, str):
        try:
            result = json.loads(raw)
            return result if isinstance(result, dict) else {}
        except:
            return {}
    elif raw and isinstance(raw, dict):
        return raw
    return {}

for cl in claims:
    amount = float(cl['amount']) if cl['amount'] else 0
    pd_data = parse_pd(cl['polymorphic_data'])
    
    # Get coverage from polymorphic_data or policy
    coverage = float(pd_data.get('coverage_amount', 0) or 0)
    if coverage == 0 and cl['policy_number']:
        cursor.execute("SELECT coverage_amount FROM policies WHERE policy_number = ?", (cl['policy_number'],))
        pol = cursor.fetchone()
        if pol:
            coverage = float(pol['coverage_amount'] or 0)
    
    ratio = amount / coverage if coverage > 0 else 0
    
    # Days to report
    days = 0
    inc_date = pd_data.get('incident_date') or pd_data.get('accident_date') or pd_data.get('date_of_incident')
    created = cl['created_at']
    if inc_date and created:
        try:
            inc = datetime.fromisoformat(str(inc_date).replace('Z', '').split('T')[0])
            crt = datetime.fromisoformat(str(created).replace('Z', '').split('T')[0])
            days = (crt - inc).days
        except:
            pass
    
    # Policy age
    policy_age = 0
    policy_start = pd_data.get('policy_start_date')
    if not policy_start and cl['policy_number']:
        cursor.execute("SELECT created_at FROM policies WHERE policy_number = ?", (cl['policy_number'],))
        pol = cursor.fetchone()
        if pol:
            policy_start = pol['created_at']
    if policy_start:
        try:
            ps = datetime.fromisoformat(str(policy_start).replace('Z', '').split('T')[0])
            policy_age = max(0, (datetime.now() - ps).days // 30)
        except:
            pass
    
    desc_len = len(cl['description']) if cl['description'] else 0
    witnesses = 1 if pd_data.get('has_witnesses') else 0
    
    print(f"  Claim {cl['id']}: type={cl['type']}")
    print(f"    amount={amount:>12,.0f}  coverage={coverage:>12,.0f}  ratio={ratio:.4f}")
    print(f"    days_to_report={days:>3}  policy_age_months={policy_age:>3}  "
          f"has_witnesses={witnesses}  desc_len={desc_len:>3}")
    print(f"    risk_score={cl['risk_score']}  status={cl['status']}")
    print()

# 3. Now test XGBoost directly
print("=" * 80)
print("XGBOOST DIRECT TEST")
print("=" * 80)

from fraud_scoring import predict_tabular_fraud, FEATURE_COLUMNS

# Test with a clearly fraudulent feature vector
fraud_test = {
    'claim_amount': 400000,
    'claim_ratio': 0.80,
    'days_to_report': 45,
    'prior_claims_count': 5,
    'policy_age_months': 2,
    'has_witnesses': 0,
    'docs_submitted_count': 1,
    'docs_required_count': 5,
    'missing_docs_ratio': 0.80,
    'description_length': 30
}
print(f"\nTest with CLEARLY FRAUDULENT features:")
for k, v in fraud_test.items():
    print(f"  {k}: {v}")
result = predict_tabular_fraud(fraud_test)
print(f"  => score={result['tabular_score']:.1f}/45, proba={result.get('fraud_probability', 'N/A')}")

# Test with genuine features 
genuine_test = {
    'claim_amount': 50000,
    'claim_ratio': 0.10,
    'days_to_report': 2,
    'prior_claims_count': 0,
    'policy_age_months': 24,
    'has_witnesses': 1,
    'docs_submitted_count': 5,
    'docs_required_count': 5,
    'missing_docs_ratio': 0.0,
    'description_length': 150
}
print(f"\nTest with CLEARLY GENUINE features:")
for k, v in genuine_test.items():
    print(f"  {k}: {v}")
result = predict_tabular_fraud(genuine_test)
print(f"  => score={result['tabular_score']:.1f}/45, proba={result.get('fraud_probability', 'N/A')}")

# Test with a real claim's features (first one from DB)
if claims:
    cl = claims[0]
    amount = float(cl['amount']) if cl['amount'] else 0
    pd_data = parse_pd(cl['polymorphic_data'])
    
    coverage = float(pd_data.get('coverage_amount', 0) or 0)
    if coverage == 0 and cl['policy_number']:
        cursor.execute("SELECT coverage_amount FROM policies WHERE policy_number = ?", (cl['policy_number'],))
        pol = cursor.fetchone()
        if pol:
            coverage = float(pol['coverage_amount'] or 0)
    
    ratio = amount / coverage if coverage > 0 else 0
    
    days = 0
    inc_date = pd_data.get('incident_date') or pd_data.get('accident_date')
    created = cl['created_at']
    if inc_date and created:
        try:
            inc = datetime.fromisoformat(str(inc_date).replace('Z', '').split('T')[0])
            crt = datetime.fromisoformat(str(created).replace('Z', '').split('T')[0])
            days = (crt - inc).days
        except:
            pass
    
    policy_age = 0
    policy_start = pd_data.get('policy_start_date')
    if not policy_start and cl['policy_number']:
        cursor.execute("SELECT created_at FROM policies WHERE policy_number = ?", (cl['policy_number'],))
        pol = cursor.fetchone()
        if pol:
            policy_start = pol['created_at']
    if policy_start:
        try:
            ps = datetime.fromisoformat(str(policy_start).replace('Z', '').split('T')[0])
            policy_age = max(0, (datetime.now() - ps).days // 30)
        except:
            pass
    
    real_test = {
        'claim_amount': amount,
        'claim_ratio': min(ratio, 1.0),
        'days_to_report': max(0, days),
        'prior_claims_count': 0,
        'policy_age_months': policy_age,
        'has_witnesses': 1 if pd_data.get('has_witnesses') else 0,
        'docs_submitted_count': 3,
        'docs_required_count': 5,
        'missing_docs_ratio': 0.4,
        'description_length': len(cl['description']) if cl['description'] else 50
    }
    print(f"\nTest with REAL claim features (claim {cl['id']}):")
    for k, v in real_test.items():
        print(f"  {k}: {v}")
    result = predict_tabular_fraud(real_test)
    print(f"  => score={result['tabular_score']:.1f}/45, proba={result.get('fraud_probability', 'N/A')}")

conn.close()
