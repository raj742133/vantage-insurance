"""
AI service for risk analysis and document summarization.

Uses the hybrid fraud detection system (XGBoost + TF-IDF/NLP + Rules Engine)
for ML-powered scoring, with OpenRouter AI as a fallback for reasoning
enrichment.
"""

import os
import sys
import json
from typing import Optional
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables from .env file
load_dotenv()

# ── Load fraud_system ML modules directly (avoid package conflicts) ──────────
_FRAUD_SYSTEM_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fraud_system")

_ml_available = False
try:
    import importlib.util

    if not os.path.exists(_FRAUD_SYSTEM_DIR):
        print(f"[ERROR] Fraud system directory not found at: {_FRAUD_SYSTEM_DIR}")

    def _load_fraud_module(name, filepath):
        if not os.path.exists(filepath):
             print(f"[ERROR] Module file not found: {filepath}")
        spec = importlib.util.spec_from_file_location(name, filepath)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod

    _fraud_scoring = _load_fraud_module(
        "fraud_scoring",
        os.path.join(_FRAUD_SYSTEM_DIR, "services", "fraud_scoring.py"),
    )
    _nlp_service = _load_fraud_module(
        "nlp_service",
        os.path.join(_FRAUD_SYSTEM_DIR, "services", "nlp_service.py"),
    )
    _risk_engine = _load_fraud_module(
        "risk_engine",
        os.path.join(_FRAUD_SYSTEM_DIR, "services", "risk_engine.py"),
    )
    _aggregation = _load_fraud_module(
        "aggregation",
        os.path.join(_FRAUD_SYSTEM_DIR, "services", "aggregation.py"),
    )
    _ocr_service = _load_fraud_module(
        "ocr_service",
        os.path.join(_FRAUD_SYSTEM_DIR, "services", "ocr_service.py"),
    )

    predict_tabular_fraud = _fraud_scoring.predict_tabular_fraud
    POLICY_COVERAGE_LIMITS = _fraud_scoring.POLICY_COVERAGE_LIMITS
    predict_document_fraud = _nlp_service.predict_document_fraud
    score_documents = _nlp_service.score_documents
    evaluate_rules = _risk_engine.evaluate_rules
    get_required_documents = _risk_engine.get_required_documents
    aggregate_scores = _aggregation.aggregate_scores
    extract_text_from_bytes = _ocr_service.extract_text_from_bytes
    clean_ocr_text = _ocr_service.clean_text

    _doc_intel = _load_fraud_module(
        "document_intelligence",
        os.path.join(_FRAUD_SYSTEM_DIR, "services", "document_intelligence.py"),
    )
    verify_documents = _doc_intel.verify_documents

    _ml_available = True
    print("[OK] Fraud detection ML models loaded successfully.")
except Exception as e:
    print(f"[WARN] Fraud ML models not available: {e}. Falling back to AI-only analysis.")

# ---------------------------------------------------------------------------
# OpenRouter client setup
# ---------------------------------------------------------------------------
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
_AI_MODEL = "google/gemini-2.0-flash-001"  # fast + capable on OpenRouter

if OPENROUTER_API_KEY:
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=OPENROUTER_API_KEY,
    )
    print(f"[OK] OpenRouter AI service ready (model: {_AI_MODEL})")
else:
    client = None
    print("[WARN] OPENROUTER_API_KEY not set. AI features will be disabled.")


def _chat(system_prompt: str, user_prompt: str, *, temperature: float = 0.3, max_tokens: int = 1024) -> str:
    """
    Send a chat completion request to OpenRouter and return the text response.
    """
    if not client:
        raise ValueError("OPENROUTER_API_KEY not configured. Cannot perform AI operations.")

    completion = client.chat.completions.create(
        model=_AI_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return completion.choices[0].message.content.strip()


async def quick_risk_score(claim_data: dict) -> dict:
    """
    Fast ML scoring path.  Runs the SAME pipeline as analyze_risk and
    returns the full analysis including risk_score, risk_level, reasoning,
    and fraud_indicators so they can be stored during claim creation.
    """
    full = await analyze_risk(claim_data)
    return full


async def analyze_risk(claim_data: dict) -> dict:
    """
    Analyze claim risk using the hybrid fraud detection system.

    Scoring pipeline:
      1. XGBoost on tabular metadata (0–45)
      2. TF-IDF + LogReg on document text (0–35)
      3. Rule-based engine (0–20)
      4. Aggregate to final 0–100 score

    Falls back to OpenRouter AI if ML models aren't available.
    """

    # ── Try hybrid ML scoring first ──────────────────────────────────────────
    if _ml_available:
        try:
            return await _hybrid_ml_analysis(claim_data)
        except Exception as e:
            import traceback
            print(f"[WARN] Hybrid ML analysis failed: {e}. Falling back to AI.")
            traceback.print_exc()

    # ── Fallback: OpenRouter AI analysis ─────────────────────────────────────
    if not client:
        raise ValueError("Neither ML models nor OPENROUTER_API_KEY are available.")

    return await _openrouter_analysis(claim_data)


# ── Missing-Field Penalty Definitions ────────────────────────────────────────
# Tier 1 (Critical) → auto-reject if missing
# Tier 2 (Important) → +25 penalty each
# Tier 3 (Moderate) → +10 penalty each

_FIELD_REQUIREMENTS = {
    "auto": {
        "info_key": "vehicleInfo",
        "critical": {
            "time": "Incident Date/Time",          # when did it happen?
        },
        "important": {
            "makeModel": "Vehicle Make & Model",
            "regNumber": "Registration Number",
            "policeReportFiled": "Police Report Filed",
            "location": "Incident Location",
        },
        "moderate": {
            "incidentType": "Incident Type",
            "vin": "VIN",
        },
    },
    "health": {
        "info_key": "healthInfo",
        "critical": {
            "admissionDate": "Admission Date",     # when did it happen?
            "hospitalName": "Hospital Name",       # where?
        },
        "important": {
            "patientName": "Patient Name",
            "diagnosis": "Diagnosis",
            "treatment": "Treatment Provided",
            "doctorName": "Doctor Name",
        },
        "moderate": {
            "dischargeDate": "Discharge Date",
            "relationship": "Relationship to Policyholder",
        },
    },
    "life": {
        "info_key": "lifeInfo",
        "critical": {
            "dateOfDeath": "Date of Death",        # when?
            "causeOfDeath": "Cause of Death",      # what?
        },
        "important": {
            "deceasedName": "Deceased Name",
            "nomineeName": "Nominee Name",
            "nomineeRelationship": "Nominee Relationship",
        },
        "moderate": {
            "nomineeContact": "Nominee Contact",
            "bankDetails": "Bank Account Details",
        },
    },
    "home": {
        "info_key": "propertyInfo",
        "critical": {
            "incidentType": "Type of Incident",    # what happened?
        },
        "important": {
            "address": "Property Address",
            "locationOfDamage": "Location of Damage",
            "fireDeptInvolved": "Fire Dept Involved",
        },
        "moderate": {
            "reportNumber": "Report Number",
        },
    },
}


def _is_field_empty(value) -> bool:
    """Check if a field value is effectively empty/not provided."""
    if value is None:
        return True
    if isinstance(value, str):
        cleaned = value.strip().lower()
        return cleaned in ("", "not provided", "n/a", "na", "none", "null", "-", "unknown")
    if isinstance(value, bool):
        return False  # booleans are always "provided" (True or False)
    return False


def _safe_float(val) -> float:
    """Safely convert value to float, handling strings with currency symbols."""
    try:
        if val is None:
            return 0.0
        if isinstance(val, (int, float)):
            return float(val)
        if isinstance(val, str):
            clean = val.replace("$", "").replace(",", "").strip()
            if not clean:
                return 0.0
            return float(clean)
        return 0.0
    except Exception:
        return 0.0


def _evaluate_missing_fields(poly: dict, description: str, policy_type: str, raw_type: str) -> dict:
    """
    Evaluate missing/empty fields and return penalty info.
    
    Returns:
        {
            "auto_reject": bool,          # True if critical fields missing
            "penalty": int,               # total penalty points to add
            "missing_critical": list,     # names of missing critical fields
            "missing_important": list,    # names of missing important fields
            "missing_moderate": list,     # names of missing moderate fields
            "reasons": list,             # human-readable reasons
        }
    """
    reqs = _FIELD_REQUIREMENTS.get(policy_type, {})
    if not reqs:
        return {"auto_reject": False, "penalty": 0, "missing_critical": [],
                "missing_important": [], "missing_moderate": [], "reasons": []}

    # Get the type-specific info dict from polymorphic_data
    info_key = reqs["info_key"]
    info = poly.get(info_key) or {}

    missing_critical = []
    missing_important = []
    missing_moderate = []
    reasons = []

    # Check critical fields (Tier 1)
    for field, label in reqs.get("critical", {}).items():
        if _is_field_empty(info.get(field)):
            missing_critical.append(label)
            reasons.append(f"CRITICAL MISSING: {label} not provided")

    # Check if description is effectively empty (universal critical field)
    if len((description or "").strip()) < 10:
        missing_critical.append("Claim Description")
        reasons.append(f"CRITICAL MISSING: Claim description too short ({len(description.strip())} chars)")

    # Check important fields (Tier 2)
    for field, label in reqs.get("important", {}).items():
        if _is_field_empty(info.get(field)):
            missing_important.append(label)
            reasons.append(f"MISSING: {label} not provided (+25 penalty)")

    # Check moderate fields (Tier 3)
    for field, label in reqs.get("moderate", {}).items():
        if _is_field_empty(info.get(field)):
            missing_moderate.append(label)
            reasons.append(f"INCOMPLETE: {label} not provided (+10 penalty)")

    # Calculate penalty
    auto_reject = len(missing_critical) > 0
    penalty = (len(missing_important) * 25) + (len(missing_moderate) * 10)

    return {
        "auto_reject": auto_reject,
        "penalty": penalty,
        "missing_critical": missing_critical,
        "missing_important": missing_important,
        "missing_moderate": missing_moderate,
        "reasons": reasons,
    }


async def _hybrid_ml_analysis(claim_data: dict) -> dict:
    """Run the full hybrid ML fraud detection pipeline."""

    # Map website claim type → fraud system policy type
    type_map = {
        "vehicle": "auto", "auto": "auto", "car": "auto", "motor": "auto",
        "property": "home", "home": "home", "homeowner": "home",
        "health": "health", "medical": "health",
        "life": "life", "term_life": "life", "whole_life": "life",
    }
    raw_type = (claim_data.get("type") or "auto").lower().strip()
    policy_type = type_map.get(raw_type, "auto")

    # Build metadata dict for the ML pipeline
    from datetime import datetime as _dt
    
    # Handle polymorphic_data safely (could be dict, none, or json string)
    poly = claim_data.get("polymorphic_data")
    if isinstance(poly, str):
        try:
            poly = json.loads(poly)
        except:
            poly = {}
    if not isinstance(poly, dict):
        poly = {}
        
    description = claim_data.get("description") or ""
    amount = _safe_float(claim_data.get("amount"))

    # ── Missing-Field Penalty Engine ─────────────────────────────────────
    field_penalty = _evaluate_missing_fields(poly, description, policy_type, raw_type)
    print(f"  [FIELDS] penalty={field_penalty['penalty']}, auto_reject={field_penalty['auto_reject']}, "
          f"missing_critical={field_penalty['missing_critical']}, missing_important={field_penalty['missing_important']}")

    # Extract document types from claim if available
    submitted_doc_types = []
    if "documents" in claim_data and claim_data["documents"]:
        submitted_doc_types = [d.get("type", "") for d in claim_data["documents"] if d.get("type")]

    required_docs = get_required_documents(policy_type)

    # ── Derive real feature values ───────────────────────────────────────

    # days_to_report = submission_date - incident_date
    days_to_report = 5  # fallback if dates unavailable
    submission_str = claim_data.get("submission_date")
    incident_str = claim_data.get("incident_date")
    if submission_str and incident_str:
        try:
            sub_dt = _dt.fromisoformat(submission_str)
            inc_dt = _dt.fromisoformat(incident_str)
            delta = (sub_dt - inc_dt).days
            days_to_report = max(delta, 0)
            print(f"  [FEATURE] days_to_report = {days_to_report}  (submission={submission_str}, incident={incident_str})")
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"  [FEATURE] days_to_report parse error: {e}, using fallback=5")
    else:
        print(f"  [FEATURE] days_to_report: dates missing (submission={submission_str}, incident={incident_str}), using fallback=5")

    # prior_claims_count from DB query (passed by router)
    prior_claims_count = int(_safe_float(claim_data.get("prior_claims_count")))
    print(f"  [FEATURE] prior_claims_count = {prior_claims_count}")

    # policy_age_months = months between policy start and submission
    policy_age_months = 24  # fallback
    policy_start_str = claim_data.get("policy_start_date")
    if policy_start_str and submission_str:
        try:
            pol_dt = _dt.fromisoformat(policy_start_str)
            sub_dt = _dt.fromisoformat(submission_str)
            policy_age_months = max((sub_dt.year - pol_dt.year) * 12 + (sub_dt.month - pol_dt.month), 0)
            print(f"  [FEATURE] policy_age_months = {policy_age_months}  (start={policy_start_str})")
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"  [FEATURE] policy_age_months parse error: {e}, using fallback=24")
    else:
        print(f"  [FEATURE] policy_age_months: dates missing (policy_start={policy_start_str}), using fallback=24")

    # has_witnesses from router (derived from policeReportFiled / fireDeptInvolved)
    has_witnesses = int(bool(claim_data.get("has_witnesses", False)))
    print(f"  [FEATURE] has_witnesses = {has_witnesses}")

    ml_claim = {
        "claim_id": claim_data.get("id", "unknown"),
        "policy_type": policy_type,
        "claim_amount": amount,
        "days_to_report": days_to_report,
        "prior_claims_count": prior_claims_count,
        "policy_age_months": policy_age_months,
        "has_witnesses": has_witnesses,
        "description_length": len(description),
        "claimant_name": claim_data.get("claimant_name", "Unknown"),
        "submitted_doc_types": submitted_doc_types,
    }

    # ── Compute claim_ratio from real policy coverage_amount ────────────
    coverage_amount_db = claim_data.get("coverage_amount")
    if coverage_amount_db and coverage_amount_db > 0:
        coverage_limit = coverage_amount_db
        print(f"  [FEATURE] coverage_limit = {coverage_limit} (from DB policy.coverage_amount)")
    else:
        # Fallback: try to match policy_number against known policy codes
        policy_num = claim_data.get("policy_number", "")
        coverage_limit = 1000000  # default
        for code, limit in POLICY_COVERAGE_LIMITS.items():
            if code in policy_num:
                coverage_limit = limit
                break
        print(f"  [FEATURE] coverage_limit = {coverage_limit} (fallback, policy_number={policy_num})")

    claim_ratio = round(amount / max(coverage_limit, 1), 4)
    ml_claim["claim_ratio"] = claim_ratio
    print(f"  [FEATURE] claim_ratio = {amount} / {coverage_limit} = {claim_ratio}")

    # 1. Tabular ML scoring (XGBoost) → 0-45
    print(f"  [Layer1] ml_claim metadata for XGBoost:")
    for k, v in ml_claim.items():
        if k not in ("submitted_doc_types",):
            print(f"    {k}: {v}")
    tabular_result = predict_tabular_fraud(ml_claim)
    print(f"  [Layer1] tabular_result = {tabular_result}")

    # 2. Document NLP scoring — OCR actual uploaded document BLOBs → 0-35
    per_doc_results = []
    ocr_entries = []  # for cross-verification (Layer 2.5)
    print(f"  [Layer2] Scoring documents for claim {ml_claim['claim_id']}")

    if claim_data.get("documents"):
        for doc in claim_data["documents"]:
            file_bytes = doc.get("file_data")
            doc_id = doc.get("id", "unknown")
            doc_name = doc.get("name", "unknown")

            if not file_bytes:
                print(f"    [DOC] {doc_id} ({doc_name}): no file_data, skipping")
                continue

            try:
                raw_text = extract_text_from_bytes(
                    file_bytes, doc.get("content_type", "application/pdf")
                )
                ocr_text = clean_ocr_text(raw_text)
                print(f"    [DOC] {doc_id} ({doc_name}): extracted {len(ocr_text)} chars")

                if ocr_text and len(ocr_text) > 10:
                    result = predict_document_fraud(ocr_text)
                    doc_category = doc.get("category") or doc.get("type", "unknown")
                    result["doc_type"] = doc_category
                    result["doc_id"] = doc_id
                    per_doc_results.append(result)
                    print(
                        f"    [NLP] {doc_name}: fraud_prob={result['fraud_probability']:.4f}, "
                        f"score={result['risk_score']}/35, flags={result['flags']}"
                    )

                    # Save OCR text for cross-verification
                    ocr_entries.append({
                        "doc_id": str(doc_id),
                        "doc_name": doc_name,
                        "doc_category": str(doc_category),
                        "ocr_text": ocr_text,
                    })
                else:
                    print(f"    [DOC] {doc_id} ({doc_name}): text too short ({len(ocr_text)} chars), skipping")
            except Exception as e:
                print(f"    [DOC] {doc_id} ({doc_name}): OCR failed — {e}")

    # Fallback: score claim description if no documents yielded text
    if not per_doc_results:
        print("    [DOC] No document text extracted, falling back to claim description")
        if description and len(description) > 10:
            result = predict_document_fraud(description)
            result["doc_type"] = policy_type
            result["doc_id"] = "description_fallback"
            per_doc_results.append(result)
            print(
                f"    [NLP] description: fraud_prob={result['fraud_probability']:.4f}, "
                f"score={result['risk_score']}/35"
            )

    # Aggregate: sum of per-doc scores, capped at 35
    total_doc_score = min(sum(r["risk_score"] for r in per_doc_results), 35.0) if per_doc_results else 0.0
    flagged = [d for d in per_doc_results if d["is_fraud"]]
    reasoning_parts = []
    if flagged:
        reasoning_parts.append(f"{len(flagged)}/{len(per_doc_results)} documents flagged as potentially fraudulent.")
        for d in flagged:
            reasoning_parts.append(f"  - {d['doc_type']}: score {d['risk_score']}/35, flags: {', '.join(d['flags'][:3])}")
    else:
        reasoning_parts.append("All documents passed NLP fraud screening.")

    document_result = {
        "document_score": round(total_doc_score, 2),
        "per_document": per_doc_results,
        "reasoning": "\n".join(reasoning_parts),
    }
    print(f"  [Layer2] Final document_score = {document_result['document_score']}/35")

    # 2.5. Document Intelligence — Field Extraction + Cross-Verification → 0-30
    xverify_result = {"cross_verification_score": 0, "reasons": [], "per_document_fields": [], "all_extracted_fields": {}}
    if ocr_entries:
        try:
            xverify_result = verify_documents(
                ocr_texts=ocr_entries,
                claim_data=claim_data,
                policy_type=policy_type,
            )
        except Exception as e:
            print(f"  [Layer2.5] Cross-verification failed: {e}")
    else:
        print("  [Layer2.5] No OCR entries for cross-verification (skipped)")

    xverify_score = xverify_result.get("cross_verification_score", 0)

    # 3. Rules engine → 0-20
    rules_result = evaluate_rules(ml_claim)

    # 4. Aggregate all scores
    final = aggregate_scores(
        tabular_result=tabular_result,
        document_result=document_result,
        rules_result=rules_result,
        claim=ml_claim,
    )

    # Add cross-verification bonus to final score (0-30 scaled into remaining headroom)
    # The base aggregate is designed for 0-100 (45+35+20).  Cross-verification
    # findings ADD risk, so we add xverify_score directly and re-cap at 100.
    base_score = final["final_score"]
    score = min(base_score + xverify_score, 100)
    if xverify_score > 0:
        print(f"  [Layer2.5] Score adjustment: {base_score} + {xverify_score} (xverify) = {score}")

    # Add missing-field penalty
    if field_penalty["auto_reject"]:
        score = 100
        final["decision_label"] = "REJECTED"
        final["decision"] = "REJECTED — Critical claim information missing"
        print(f"  [FIELDS] AUTO-REJECT: missing critical fields → score=100")
    elif field_penalty["penalty"] > 0:
        old_score = score
        score = min(score + field_penalty["penalty"], 100)
        print(f"  [FIELDS] Score adjustment: {old_score} + {field_penalty['penalty']} (missing fields) = {score}")

    final["final_score"] = score
    final["cross_verification_score"] = xverify_score
    final["cross_verification_reasons"] = xverify_result.get("reasons", [])
    final["missing_field_penalty"] = field_penalty

    # Map to risk level
    doc_score = document_result.get("document_score", 0)
    if score >= 75:
        risk_level = "Critical"
    elif score >= 60:
        risk_level = "High"
    elif score >= 40:
        risk_level = "Medium"
    else:
        risk_level = "Low"

    # Hard override: auto-reject forces Critical
    if field_penalty["auto_reject"]:
        risk_level = "Critical"
        print(f"  [OVERRIDE] missing critical fields → risk forced to CRITICAL")

    # Hard override: high document score must elevate risk level
    if doc_score >= 30 and risk_level in ("Low", "Medium"):
        risk_level = "High"
        print(f"  [OVERRIDE] document_score={doc_score}/35 >= 30 → risk forced to HIGH")
    elif doc_score >= 25 and risk_level == "Low":
        risk_level = "Medium"
        print(f"  [OVERRIDE] document_score={doc_score}/35 >= 25 → risk forced to MEDIUM")

    # Build fraud indicators list — Missing fields FIRST, then XVerify, then others
    fraud_indicators = []
    # Missing critical fields → auto-reject indicators
    for label in field_penalty.get("missing_critical", []):
        fraud_indicators.append(f"🚫 MISSING CRITICAL: {label} — claim auto-rejected")
    for label in field_penalty.get("missing_important", []):
        fraud_indicators.append(f"⚠ MISSING: {label} not provided (+25 penalty)")
    for label in field_penalty.get("missing_moderate", []):
        fraud_indicators.append(f"⚡ INCOMPLETE: {label} not provided (+10 penalty)")
    # Cross-verification mismatches
    for reason in xverify_result.get("reasons", []):
        fraud_indicators.append(f"⚠ DOCUMENT MISMATCH: {reason}")
    for rule in rules_result.get("triggered_rules", []):
        fraud_indicators.append(f"[Rule] {rule['rule']}: {rule['reason']}")
    for doc in document_result.get("per_document", []):
        if doc.get("is_fraud"):
            fraud_indicators.append(f"[Document] {doc['doc_type']}: flagged as suspicious (score {doc['risk_score']}/35)")
        for flag in doc.get("flags", []):
            fraud_indicators.append(f"[NLP] {flag}")
    if tabular_result.get("fraud_probability", 0) > 0.6:
        fraud_indicators.append(f"[ML] XGBoost fraud probability: {tabular_result['fraud_probability']:.1%}")

    # Deduplicate
    fraud_indicators = list(dict.fromkeys(fraud_indicators))

    # Build reasoning
    field_penalty_display = field_penalty["penalty"]
    field_reject_tag = " ⛔ AUTO-REJECTED" if field_penalty["auto_reject"] else ""
    reasoning = (
        f"Hybrid Fraud Analysis (Score: {score}/100){field_reject_tag}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"Tabular ML (XGBoost):  {tabular_result['tabular_score']:.1f}/45\n"
        f"Document NLP:          {document_result['document_score']:.1f}/35\n"
        f"Rules Engine:          {rules_result['rules_score']:.1f}/20\n"
        f"Cross-Verification:    {xverify_score}/30\n"
        f"Missing Fields:        +{field_penalty_display} penalty\n"
        f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        f"Decision: {final['decision']}\n\n"
    )
    # Missing field findings (highest priority)
    if field_penalty["missing_critical"] or field_penalty["missing_important"] or field_penalty["missing_moderate"]:
        if field_penalty["auto_reject"]:
            reasoning += "🚫 CLAIM AUTO-REJECTED — CRITICAL INFORMATION MISSING:\n"
            for label in field_penalty["missing_critical"]:
                reasoning += f"  ⛔ {label}\n"
            reasoning += "\n"
        if field_penalty["missing_important"]:
            reasoning += "⚠ IMPORTANT FIELDS MISSING:\n"
            for label in field_penalty["missing_important"]:
                reasoning += f"  • {label} (+25 penalty)\n"
            reasoning += "\n"
        if field_penalty["missing_moderate"]:
            reasoning += "⚡ INCOMPLETE FIELDS:\n"
            for label in field_penalty["missing_moderate"]:
                reasoning += f"  • {label} (+10 penalty)\n"
            reasoning += "\n"
    # Cross-verification findings (highlighted prominently)
    xv_reasons = xverify_result.get("reasons", [])
    if xv_reasons:
        reasoning += "⚠ DOCUMENT vs CLAIM MISMATCHES:\n"
        for r in xv_reasons:
            reasoning += f"  ⛔ {r}\n"
        reasoning += "\n"

    if rules_result.get("triggered_rules"):
        reasoning += "Risk factors:\n"
        for t in rules_result["triggered_rules"]:
            reasoning += f"  • {t['rule']}: {t['reason']}\n"

    recommendations = final.get("decision", "")
    if final["decision_label"] == "REJECTED":
        if field_penalty["auto_reject"]:
            recommendations = ("Auto-rejected: Critical claim information missing "
                             f"({', '.join(field_penalty['missing_critical'])}). "
                             "Claimant must resubmit with complete information.")
        else:
            recommendations = "Auto-reject recommended. Escalate to fraud investigation team."
    elif final["decision_label"] == "MANUAL_REVIEW":
        recommendations = "Flag for manual review by senior claims analyst."
    elif final["decision_label"] == "APPROVED_WITH_NOTE":
        recommendations = "Approve with audit note. Low-risk indicators present."
    else:
        recommendations = "Standard processing. No significant risk detected."

    return {
        "risk_score": int(round(score)),
        "risk_level": risk_level,
        "reasoning": reasoning,
        "fraud_indicators": fraud_indicators[:15],  # Top 15
        "recommendations": recommendations,
        "cross_verification": {
            "score": int(xverify_score), # Ensure int
            "max_score": 30,
            "mismatches": xv_reasons,
            "fields_extracted": xverify_result.get("all_extracted_fields", {}),
        },
    }


async def _openrouter_analysis(claim_data: dict) -> dict:
    """Fallback: Analyze claim risk using OpenRouter AI."""

    # Prepare claim data for analysis
    claim_summary = {
        "claim_id": claim_data.get("id"),
        "type": claim_data.get("type"),
        "amount": claim_data.get("amount"),
        "claimant_name": claim_data.get("claimant_name"),
        "description": claim_data.get("description"),
        "polymorphic_data": claim_data.get("polymorphic_data", {}),
        "submission_date": claim_data.get("submission_date"),
    }

    system_prompt = (
        "You are an expert insurance fraud detection and risk assessment AI. "
        "Analyze insurance claims and provide risk assessments in JSON format. "
        "Provide ONLY the JSON response, no additional text or markdown."
    )

    user_prompt = f"""Analyze the following insurance claim and provide a comprehensive risk assessment.

Claim Details:
{json.dumps(claim_summary, indent=2)}

Respond in this exact JSON format:
{{
    "risk_score": <number between 0-100>,
    "risk_level": "<Low|Medium|High|Critical>",
    "reasoning": "<detailed explanation of your risk assessment>",
    "fraud_indicators": [<list of potential fraud signals, if any>],
    "recommendations": "<recommendations for claim processing>"
}}

Consider the following factors in your analysis:
1. Claim amount relative to typical claims of this type
2. Completeness and consistency of information provided
3. Any unusual patterns or red flags
4. Historical context (if available)
5. Type-specific risk factors (vehicle, health, life, property)"""

    try:
        response_text = _chat(system_prompt, user_prompt, temperature=0.2, max_tokens=1024)

        # Remove markdown code blocks if present
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()

        # Parse JSON response
        analysis = json.loads(response_text)

        # Handle 'ai_reasoning' vs 'reasoning'
        if "ai_reasoning" in analysis and "reasoning" not in analysis:
            analysis["reasoning"] = analysis.pop("ai_reasoning")
        
        # Ensure reasoning field exists
        if "reasoning" not in analysis:
            analysis["reasoning"] = "AI risk assessment provided without detailed reasoning."

        # Validate required fields
        required_fields = ["risk_score", "risk_level"]
        for field in required_fields:
            if field not in analysis:
                raise ValueError(f"AI response missing required field: {field}")

        # Ensure risk_score is within bounds
        analysis["risk_score"] = max(0, min(100, int(analysis["risk_score"])))

        # Validate risk_level
        valid_levels = ["Low", "Medium", "High", "Critical"]
        if analysis["risk_level"] not in valid_levels:
            # Map to valid level based on score
            score = analysis["risk_score"]
            if score >= 75:
                analysis["risk_level"] = "Critical"
            elif score >= 60:
                analysis["risk_level"] = "High"
            elif score >= 40:
                analysis["risk_level"] = "Medium"
            else:
                analysis["risk_level"] = "Low"

        return analysis

    except json.JSONDecodeError as e:
        print(f"Failed to parse AI response as JSON: {e}")
        # Return fallback analysis
        return {
            "risk_score": 50,
            "risk_level": "Medium",
            "reasoning": "AI analysis failed to parse. Manual review recommended.",
            "fraud_indicators": [],
            "recommendations": "Manual review required due to AI parsing error."
        }
    except Exception as e:
        print(f"AI analysis error: {e}")
        raise


async def copilot_chat(message: str, context: Optional[dict] = None) -> str:
    """
    Handle copilot chat interactions using OpenRouter AI.

    Args:
        message: User's message/question
        context: Optional context dictionary

    Returns:
        AI-generated response text
    """
    if not client:
        raise ValueError("OPENROUTER_API_KEY not configured. Cannot perform AI chat.")

    context = context or {}

    # Build context-aware system prompt
    system_prompt = (
        "You are an intelligent insurance assistant copilot. You help users with:\n"
        "- Understanding insurance policies and coverage\n"
        "- Guidance on submitting claims\n"
        "- Explaining claim statuses and processes\n"
        "- Answering general insurance questions\n"
        "- Providing helpful, accurate, and friendly assistance\n\n"
        "Be concise, professional, and helpful. If you don't have specific "
        "information, guide users on how to find it or who to contact."
    )

    # Add context information
    context_info = []
    if context.get("active_category"):
        context_info.append(f"Current context: {context['active_category']}")
    if context.get("user_role"):
        context_info.append(f"User role: {context['user_role']}")
    if context.get("claim_id"):
        context_info.append(f"Discussing claim: {context['claim_id']}")
    if context.get("policy_id"):
        context_info.append(f"Discussing policy: {context['policy_id']}")

    context_str = "\n".join(context_info) if context_info else "General inquiry"
    user_prompt = f"Context: {context_str}\n\nUser Question: {message}"

    try:
        return _chat(system_prompt, user_prompt)
    except Exception as e:
        print(f"Copilot chat error: {e}")
        raise


async def summarize_document(document_text: str, document_type: str) -> dict:
    """
    Summarize a document using OpenRouter AI.

    Args:
        document_text: Text content of the document
        document_type: Type of document (e.g., "medical_report", "police_report")

    Returns:
        Dictionary with summary and extracted entities
    """
    if not client:
        raise ValueError("OPENROUTER_API_KEY not configured. Cannot perform document summarization.")

    system_prompt = (
        "You are a document analysis AI. Extract summaries and key entities "
        "from documents. Respond ONLY in JSON format, no markdown."
    )

    user_prompt = f"""Analyze the following {document_type} document and provide:
1. A concise summary (2-3 sentences)
2. Key entities extracted (names, dates, amounts, locations, etc.)

Document:
{document_text[:5000]}

Provide your response in JSON format:
{{
    "summary": "<concise summary>",
    "entities": {{
        "names": [<list of names>],
        "dates": [<list of dates>],
        "amounts": [<list of monetary amounts>],
        "locations": [<list of locations>],
        "other": [<other relevant entities>]
    }}
}}"""

    try:
        response_text = _chat(system_prompt, user_prompt, max_tokens=1024)

        # Clean response
        if response_text.startswith("```json"):
            response_text = response_text[7:]
        if response_text.startswith("```"):
            response_text = response_text[3:]
        if response_text.endswith("```"):
            response_text = response_text[:-3]
        response_text = response_text.strip()

        return json.loads(response_text)

    except Exception as e:
        print(f"Document summarization error: {e}")
        return {
            "summary": "Failed to generate summary.",
            "entities": {}
        }
