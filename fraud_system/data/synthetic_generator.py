"""
Synthetic data generator for insurance fraud detection training.
Generates:
  - Tabular claim metadata (genuine + fraudulent)
  - Fake vs genuine document text (police reports, bills, invoices, medical records)
"""

import random
import json
import csv
import os
from datetime import datetime, timedelta

# ─── Configuration ───────────────────────────────────────────────────────────

POLICY_TYPES = ["auto", "home", "health", "life"]

REQUIRED_DOCS = {
    "auto": ["vehicle_rc", "damage_photos", "repair_estimate", "driving_license", "fir_police_report"],
    "home": ["damage_photographs", "repair_estimate_contractor", "ownership_proof", "incident_report"],
    "health": ["medical_report", "hospital_bill", "prescription"],
    "life": ["death_certificate", "nominee_id_proof", "policy_document", "medical_records", "cancelled_cheque_bank_proof"],
}

GENUINE_KEYWORDS = {
    # ── Auto (Vehicle) Documents ──
    "vehicle_rc": [
        "registration number verified", "chassis number matches records",
        "vehicle registered under claimant name", "RC validity confirmed",
        "engine number cross-referenced", "RTO records consistent",
    ],
    "damage_photos": [
        "timestamp embedded", "GPS coordinates match location",
        "high resolution images", "multiple angles captured",
        "original metadata intact", "no evidence of digital editing",
    ],
    "repair_estimate": [
        "authorized service center", "itemized parts and labor",
        "OEM parts quoted", "warranty on repairs included",
        "GST registration verified", "estimate within market range",
    ],
    "driving_license": [
        "license valid and not expired", "license class matches vehicle type",
        "holder name matches claimant", "issued by regional transport authority",
        "no prior suspensions on record", "license number verified with RTO",
    ],
    "fir_police_report": [
        "FIR filed at nearest station", "incident occurred at approximately",
        "officer responded to the scene", "witness statement corroborates",
        "filed under case number", "damage consistent with reported incident",
    ],
    # ── Home (Property) Documents ──
    "damage_photographs": [
        "property damage clearly visible", "timestamp on photographs",
        "multiple rooms documented", "before and after comparison available",
        "photographed by licensed assessor", "GPS location matches property",
    ],
    "repair_estimate_contractor": [
        "licensed contractor estimate", "itemized material and labor costs",
        "contractor registration verified", "estimate within market range",
        "scope of work clearly defined", "timeline for completion specified",
    ],
    "ownership_proof": [
        "property deed on file", "title clear and unencumbered",
        "owner name matches claimant", "property registered with municipality",
        "no liens or disputes recorded", "deed notarized and verified",
    ],
    "incident_report": [
        "incident report filed with authority", "fire brigade report attached",
        "police verification completed", "society secretary statement obtained",
        "cause of damage documented", "report filed within 48 hours",
    ],
    # ── Health Documents ──
    "medical_report": [
        "patient presents with", "physical examination findings",
        "diagnosis confirmed via", "treatment plan recommended",
        "follow-up scheduled", "lab results within normal range",
    ],
    "hospital_bill": [
        "patient admitted on", "attending physician", "discharge summary",
        "insurance verification completed", "ICD-10 code", "copay applied",
    ],
    "prescription": [
        "prescribed by Dr.", "dosage instructions",
        "refill authorized", "pharmacy verification",
        "drug interaction check completed", "patient ID verified",
    ],
    # ── Life Documents ──
    "death_certificate": [
        "cause of death certified", "attending physician signed",
        "date and time of death recorded", "registrar signature present",
        "certificate number assigned", "place of death documented",
    ],
    "nominee_id_proof": [
        "nominee identity verified", "Aadhaar or PAN cross-checked",
        "photo ID matches nominee", "address proof consistent",
        "nominee name matches policy records", "ID not expired",
    ],
    "policy_document": [
        "policy number referenced", "policy active at time of claim",
        "premium payments up to date", "sum assured clearly stated",
        "nominee listed in policy", "policy terms and conditions attached",
    ],
    "medical_records": [
        "patient medical history on file", "treating physician records",
        "diagnosis consistent with cause of death", "hospital records attached",
        "lab reports corroborate diagnosis", "treatment timeline documented",
    ],
    "cancelled_cheque_bank_proof": [
        "bank account verified", "IFSC code confirmed",
        "account holder matches nominee", "cancelled cheque legible",
        "bank branch details consistent", "account is active",
    ],
}

FRAUD_KEYWORDS = {
    # ── Auto (Vehicle) Documents ──
    "vehicle_rc": [
        "RC details do not match vehicle", "chassis number mismatch",
        "registration expired at time of claim", "vehicle not registered to claimant",
        "duplicate RC number detected", "RTO records inconsistent",
    ],
    "damage_photos": [
        "metadata stripped from images", "evidence of digital manipulation",
        "timestamp inconsistent with claim date", "low resolution suspicious",
        "GPS data missing or altered", "EXIF data modified",
    ],
    "repair_estimate": [
        "handwritten estimate with no letterhead", "no itemization provided",
        "garage not registered or authorized", "inflated labor costs detected",
        "duplicate charges in estimate", "no GST number listed",
    ],
    "driving_license": [
        "license expired at time of incident", "license class does not match vehicle",
        "holder name does not match claimant", "license appears tampered",
        "license number not found in RTO database", "suspensions on record",
    ],
    "fir_police_report": [
        "FIR filed 30+ days after incident", "details are unclear and vague",
        "no witnesses available", "inconsistent timeline in report",
        "officer unable to verify incident", "conflicting statements recorded",
    ],
    # ── Home (Property) Documents ──
    "damage_photographs": [
        "photos appear staged", "no timestamp on images",
        "damage inconsistent with reported cause", "pre-existing damage visible",
        "photos taken at different location", "evidence of photo manipulation",
    ],
    "repair_estimate_contractor": [
        "contractor not licensed or registered", "estimate inflated beyond market rate",
        "no itemized breakdown provided", "contractor address unverifiable",
        "scope of work inconsistent with damage", "duplicate entries in estimate",
    ],
    "ownership_proof": [
        "property deed name mismatch", "title has encumbrances or disputes",
        "deed appears altered or forged", "property not registered with municipality",
        "ownership transfer date suspicious", "notarization irregularities found",
    ],
    "incident_report": [
        "report filed significantly after incident", "no authority verification",
        "cause of damage inconsistent with evidence", "report appears fabricated",
        "no corroborating witness statements", "multiple conflicting reports filed",
    ],
    # ── Health Documents ──
    "medical_report": [
        "inconsistent symptoms described", "no supporting lab work",
        "diagnosis does not match treatment", "records appear altered",
        "missing physician signature", "dates do not align",
    ],
    "hospital_bill": [
        "unbundled charges", "upcoded procedures",
        "services not matching diagnosis", "phantom charges",
        "duplicate billing entries", "provider not in network",
    ],
    "prescription": [
        "prescription appears forged", "dosage abnormally high",
        "prescribing doctor not found", "pharmacy cannot verify",
        "multiple prescriptions same period", "drug not FDA approved",
    ],
    # ── Life Documents ──
    "death_certificate": [
        "cause of death unspecified", "certificate appears altered",
        "issuing authority unverifiable", "date discrepancy noted",
        "missing registrar information", "duplicate certificate number",
    ],
    "nominee_id_proof": [
        "nominee ID does not match records", "ID appears tampered or forged",
        "address mismatch with policy records", "ID expired at time of claim",
        "multiple IDs submitted with different details", "photo does not match nominee",
    ],
    "policy_document": [
        "policy was lapsed at time of claim", "recent policy reinstatement suspicious",
        "sum assured recently increased", "nominee changed shortly before claim",
        "premium payment gaps detected", "policy terms appear altered",
    ],
    "medical_records": [
        "medical history inconsistent with cause of death", "records appear backdated",
        "treating physician cannot be verified", "hospital has no record of patient",
        "lab reports do not match diagnosis", "treatment timeline has gaps",
    ],
    "cancelled_cheque_bank_proof": [
        "bank account does not match nominee name", "account recently opened",
        "IFSC code invalid or incorrect", "cheque appears altered",
        "multiple bank accounts submitted", "account flagged by bank",
    ],
}

CLAIMANT_FIRST_NAMES = [
    "James", "Mary", "Robert", "Patricia", "John", "Jennifer", "Michael",
    "Linda", "David", "Elizabeth", "William", "Barbara", "Richard", "Susan",
    "Joseph", "Jessica", "Thomas", "Sarah", "Christopher", "Karen",
    "Raj", "Priya", "Wei", "Fatima", "Carlos", "Aisha", "Hiroshi", "Olga",
]

CLAIMANT_LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller",
    "Davis", "Rodriguez", "Martinez", "Anderson", "Taylor", "Thomas",
    "Hernandez", "Moore", "Martin", "Jackson", "Thompson", "White", "Lee",
    "Patel", "Kim", "Chen", "Singh", "Ali", "Nakamura", "Ivanov", "Santos",
]

CITIES = [
    "New York", "Los Angeles", "Chicago", "Houston", "Phoenix",
    "Philadelphia", "San Antonio", "San Diego", "Dallas", "Austin",
    "Miami", "Atlanta", "Denver", "Seattle", "Boston",
]

STATES = [
    "NY", "CA", "IL", "TX", "AZ", "PA", "TX", "CA", "TX", "TX",
    "FL", "GA", "CO", "WA", "MA",
]


# ─── Generators ──────────────────────────────────────────────────────────────

def _random_date(start_year=2022, end_year=2025):
    start = datetime(start_year, 1, 1)
    end = datetime(end_year, 12, 31)
    delta = end - start
    return start + timedelta(days=random.randint(0, delta.days))


def _generate_claim_metadata(is_fraud: bool, claim_id: int) -> dict:
    """Generate a single claim metadata record."""
    policy_type = random.choice(POLICY_TYPES)
    claim_date = _random_date()
    incident_date = claim_date - timedelta(days=random.randint(1, 60))

    # Coverage limits per policy type (matches POLICY_COVERAGE_LIMITS)
    coverage_limits = {"auto": 1500000, "home": 5000000,
                       "health": 500000, "life": 10000000}
    coverage_limit = coverage_limits[policy_type]

    # Claim amount is a ratio of coverage — fraud claims tend to have higher ratios
    # but ranges OVERLAP so the model learns nuanced boundaries
    if is_fraud:
        # ~30% of fraud claims are "sophisticated" with moderate ratios
        if random.random() < 0.30:
            claim_ratio = round(random.uniform(0.15, 0.45), 4)  # overlap zone
        else:
            claim_ratio = round(random.uniform(0.40, 0.95), 4)  # high ratio
        
        # Days to report: some fraudsters file quickly to avoid suspicion
        if random.random() < 0.25:
            days_to_report = random.randint(0, 10)  # quick filing fraud
        else:
            days_to_report = random.randint(8, 90)  # delayed reporting
        
        # Prior claims: some first-time fraudsters exist
        if random.random() < 0.20:
            prior_claims = random.randint(0, 2)  # first-time fraudster
        else:
            prior_claims = random.randint(2, 12)
        
        # Policy age: some fraud on established policies too
        if random.random() < 0.25:
            policy_age_months = random.randint(6, 36)  # mature policy fraud
        else:
            policy_age_months = random.randint(0, 8)  # new policy fraud
        
        has_witnesses = random.choice([False, False, False, True])
        
        # Description length: some fraud has detailed (rehearsed) descriptions
        if random.random() < 0.20:
            description_length = random.randint(80, 200)  # over-explained
        else:
            description_length = random.randint(5, 45)  # vague
    else:
        # ~15% of genuine claims have moderate-to-high ratios (expensive repairs etc.)
        if random.random() < 0.15:
            claim_ratio = round(random.uniform(0.25, 0.60), 4)  # higher genuine
        else:
            claim_ratio = round(random.uniform(0.01, 0.30), 4)  # typical genuine
        
        # Days to report: most genuine claims filed within 2 weeks
        days_to_report = random.randint(0, 21)
        
        # Prior claims: some genuine claimants have history
        prior_claims = random.randint(0, 3)
        
        # Policy age: mostly established, some newer
        if random.random() < 0.15:
            policy_age_months = random.randint(1, 12)  # newer policy genuine
        else:
            policy_age_months = random.randint(6, 120)
        
        has_witnesses = random.choice([True, True, True, False, False])
        description_length = random.randint(30, 200)

    claim_amount = round(claim_ratio * coverage_limit, 2)

    idx = random.randint(0, len(CITIES) - 1)

    return {
        "claim_id": claim_id,
        "policy_type": policy_type,
        "claim_amount": claim_amount,
        "claim_ratio": claim_ratio,
        "claim_date": claim_date.strftime("%Y-%m-%d"),
        "incident_date": incident_date.strftime("%Y-%m-%d"),
        "days_to_report": days_to_report,
        "prior_claims_count": prior_claims,
        "policy_age_months": policy_age_months,
        "has_witnesses": int(has_witnesses),
        "description_length": description_length,
        "claimant_name": f"{random.choice(CLAIMANT_FIRST_NAMES)} {random.choice(CLAIMANT_LAST_NAMES)}",
        "city": CITIES[idx],
        "state": STATES[idx],
        "is_fraud": int(is_fraud),
    }


def _generate_document_text(doc_type: str, is_fraud: bool) -> str:
    """Generate synthetic document text for a given document type."""
    # Normalize doc_type for keyword lookup
    lookup = doc_type.lower().replace(" ", "_")
    if lookup not in GENUINE_KEYWORDS:
        lookup = random.choice(list(GENUINE_KEYWORDS.keys()))

    if is_fraud:
        phrases = random.sample(FRAUD_KEYWORDS[lookup], k=min(4, len(FRAUD_KEYWORDS[lookup])))
        filler = random.sample(GENUINE_KEYWORDS[lookup], k=min(1, len(GENUINE_KEYWORDS[lookup])))
        phrases += filler  # mix in a little genuine to be realistic
    else:
        phrases = random.sample(GENUINE_KEYWORDS[lookup], k=min(4, len(GENUINE_KEYWORDS[lookup])))
        filler = random.sample(FRAUD_KEYWORDS[lookup], k=min(0, len(FRAUD_KEYWORDS[lookup])))
        phrases += filler

    random.shuffle(phrases)
    # Build a paragraph
    doc_id = f"DOC-{random.randint(100000, 999999)}"
    date_str = _random_date().strftime("%B %d, %Y")
    header = f"Document ID: {doc_id}\nDate: {date_str}\nType: {doc_type.replace('_', ' ').title()}\n\n"
    body = ". ".join(phrases) + "."
    return header + body


def generate_tabular_dataset(n_samples: int = 2000, fraud_ratio: float = 0.3,
                             output_path: str = None) -> list:
    """Generate tabular claim metadata dataset."""
    n_fraud = int(n_samples * fraud_ratio)
    n_genuine = n_samples - n_fraud

    records = []
    claim_id = 1
    for _ in range(n_genuine):
        records.append(_generate_claim_metadata(is_fraud=False, claim_id=claim_id))
        claim_id += 1
    for _ in range(n_fraud):
        records.append(_generate_claim_metadata(is_fraud=True, claim_id=claim_id))
        claim_id += 1

    random.shuffle(records)

    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=records[0].keys())
            writer.writeheader()
            writer.writerows(records)
        print(f"[+] Saved {n_samples} tabular records to {output_path}")

    return records


def generate_document_dataset(n_samples: int = 1000, fraud_ratio: float = 0.3,
                              output_path: str = None) -> list:
    """Generate document text dataset for NLP fraud detection."""
    n_fraud = int(n_samples * fraud_ratio)
    n_genuine = n_samples - n_fraud

    records = []
    for _ in range(n_genuine):
        doc_type = random.choice(list(GENUINE_KEYWORDS.keys()))
        text = _generate_document_text(doc_type, is_fraud=False)
        records.append({"doc_type": doc_type, "text": text, "is_fraud": 0})

    for _ in range(n_fraud):
        doc_type = random.choice(list(FRAUD_KEYWORDS.keys()))
        text = _generate_document_text(doc_type, is_fraud=True)
        records.append({"doc_type": doc_type, "text": text, "is_fraud": 1})

    random.shuffle(records)

    if output_path:
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["doc_type", "text", "is_fraud"])
            writer.writeheader()
            writer.writerows(records)
        print(f"[+] Saved {n_samples} document records to {output_path}")

    return records


# ─── CLI Entry Point ─────────────────────────────────────────────────────────

if __name__ == "__main__":
    base_dir = os.path.dirname(os.path.abspath(__file__))
    generate_tabular_dataset(
        n_samples=5000, fraud_ratio=0.35,
        output_path=os.path.join(base_dir, "claims_tabular.csv"),
    )
    generate_document_dataset(
        n_samples=3000, fraud_ratio=0.35,
        output_path=os.path.join(base_dir, "documents_text.csv"),
    )
    print("[✓] Synthetic data generation complete.")
