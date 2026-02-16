"""
Document Intelligence Service — Field Extraction + Cross-Verification.

Pipeline: OCR text → field extraction (regex) → normalization → cross-verify against claim_data.

Extracts structured fields from noisy OCR output per document category,
normalizes amounts/dates, then compares extracted values against the
claim record to detect inconsistencies.

Returns a cross-verification score (0–30) and human-readable mismatch reasons.
"""

import re
from datetime import date, datetime
from typing import Optional

# ── Fuzzy matching ───────────────────────────────────────────────────────────
try:
    from rapidfuzz import fuzz as _rfuzz
    def fuzzy_match(a: str, b: str) -> float:
        """Return similarity score 0–100 using RapidFuzz."""
        if not a or not b:
            return 0.0
        return _rfuzz.token_sort_ratio(a.strip().lower(), b.strip().lower())
    _FUZZY_ENGINE = "rapidfuzz"
except ImportError:
    from difflib import SequenceMatcher
    def fuzzy_match(a: str, b: str) -> float:
        """Return similarity score 0–100 using difflib."""
        if not a or not b:
            return 0.0
        return SequenceMatcher(None, a.strip().lower(), b.strip().lower()).ratio() * 100
    _FUZZY_ENGINE = "difflib"

print(f"[OK] Document intelligence loaded (fuzzy engine: {_FUZZY_ENGINE})")


# ═════════════════════════════════════════════════════════════════════════════
# 1. AMOUNT NORMALIZATION
# ═════════════════════════════════════════════════════════════════════════════

_AMOUNT_CLEANUP = re.compile(r"[₹$,\s]")
_LAKH_PATTERN = re.compile(r"([\d.]+)\s*(l(?:akh?s?)?|lac)", re.IGNORECASE)
_CRORE_PATTERN = re.compile(r"([\d.]+)\s*(?:cr(?:ore)?s?)", re.IGNORECASE)
_K_PATTERN = re.compile(r"([\d.]+)\s*k\b", re.IGNORECASE)
_RS_PREFIX = re.compile(r"(?:rs\.?|inr|rupees?)\s*", re.IGNORECASE)


def normalize_amount(raw: str) -> Optional[float]:
    """
    Parse a noisy currency string into a float.

    Handles: ₹1,50,000 | 150000 | 1.5L | 2 Lakhs | Rs. 50,000 | 3.2 Crore | 25k
    Returns None if parsing fails.
    """
    if not raw:
        return None

    text = raw.strip()

    # Strip currency symbols / prefixes
    text = _RS_PREFIX.sub("", text)
    text = text.replace("/-", "").strip()

    # Lakhs
    m = _LAKH_PATTERN.search(text)
    if m:
        return round(float(m.group(1)) * 100_000, 2)

    # Crores
    m = _CRORE_PATTERN.search(text)
    if m:
        return round(float(m.group(1)) * 10_000_000, 2)

    # K notation (25k)
    m = _K_PATTERN.search(text)
    if m:
        return round(float(m.group(1)) * 1_000, 2)

    # Plain number with commas / spaces / ₹
    cleaned = _AMOUNT_CLEANUP.sub("", text)
    # Remove trailing dots (OCR artefact)
    cleaned = cleaned.rstrip(".")

    if cleaned:
        try:
            return round(float(cleaned), 2)
        except ValueError:
            pass

    return None


# ═════════════════════════════════════════════════════════════════════════════
# 2. DATE NORMALIZATION
# ═════════════════════════════════════════════════════════════════════════════

# Common Indian date formats (order matters — try specific first)
_DATE_FORMATS = [
    "%d/%m/%Y",     # 15/02/2026
    "%d-%m-%Y",     # 15-02-2026
    "%d.%m.%Y",     # 15.02.2026
    "%d %b %Y",     # 15 Feb 2026
    "%d %B %Y",     # 15 February 2026
    "%d-%b-%Y",     # 15-Feb-2026
    "%Y-%m-%d",     # 2026-02-15 (ISO)
    "%Y/%m/%d",     # 2026/02/15
    "%d %b, %Y",    # 15 Feb, 2026
    "%B %d, %Y",    # February 15, 2026
    "%m/%d/%Y",     # 02/15/2026 (US — low priority)
]


def normalize_date(raw: str) -> Optional[date]:
    """
    Parse a noisy date string into a date object.
    Tries multiple Indian and international formats.
    Returns None if all fail.
    """
    if not raw:
        return None

    text = raw.strip()
    # Remove ordinal suffixes (1st, 2nd, 3rd, 4th, ...)
    text = re.sub(r"(\d+)(st|nd|rd|th)", r"\1", text, flags=re.IGNORECASE)

    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue

    # Last resort: dateutil (if available)
    try:
        from dateutil import parser as _dparser
        return _dparser.parse(text, dayfirst=True).date()
    except Exception:
        pass

    return None


# ═════════════════════════════════════════════════════════════════════════════
# 3. FIELD EXTRACTION — per document category
# ═════════════════════════════════════════════════════════════════════════════

# Regex helpers
_NAME_PATTERN = re.compile(
    r"(?:patient\s*(?:name)?|name\s*of\s*(?:the\s*)?patient|insured|claimant|"
    r"deceased|nominee|policyholder|mr\.?|mrs\.?|ms\.?|shri|smt)\s*[:\-–]?\s*"
    r"([A-Z][a-zA-Z.\s]{2,40}?)\s*(?:\n|$|\b(?:DOB|D\.O\.B|Age|dob|date|Address|Phone|Mobile|Contact|Gender|Sex|S/o|D/o|W/o))",
    re.IGNORECASE | re.MULTILINE,
)
_HOSPITAL_PATTERN = re.compile(
    r"(?:hospital|clinic|medical\s*(?:center|centre)|nursing\s*home|"
    r"healthcare|institute|aiims)\s*(?:name)?\s*[:\-–]?\s*(.+?)(?:\n|,|\.|\d)",
    re.IGNORECASE,
)
# Standalone hospital name on a line (e.g. "City Hospital" as a header)
_HOSPITAL_HEADER = re.compile(
    r"^\s*([A-Z][A-Za-z\s.&]+(?:Hospital|Clinic|Medical\s*(?:Center|Centre)|Nursing\s*Home|Healthcare|Institute|AIIMS))",
    re.IGNORECASE | re.MULTILINE,
)
_DOCTOR_PATTERN = re.compile(
    r"(?:dr\.?|doctor|attending\s*physician|consultant)\s*[:\-–]?\s*"
    r"([A-Z][a-zA-Z.\s]{2,40})",
    re.IGNORECASE,
)
_DATE_GENERIC = re.compile(
    r"(\d{1,2}[\s/\-\.]\d{1,2}[\s/\-\.]\d{2,4}|\d{1,2}\s+\w{3,9}\s+\d{4})"
)
_AMOUNT_PATTERN = re.compile(
    r"(?:₹|rs\.?|inr|total|amount|sum|net\s*payable|grand\s*total)\s*[:\-–]?\s*"
    r"([\d,.\s₹]+(?:\s*(?:lakhs?|lacs?|crores?|k))?)",
    re.IGNORECASE,
)
_VEHICLE_REG = re.compile(
    r"\b([A-Z]{2}\s*\d{1,2}\s*[A-Z]{1,3}\s*\d{4})\b",
    re.IGNORECASE,
)
_ADMISSION_DATE = re.compile(
    r"(?:admission|admitted|date\s*of\s*admission|doa)\s*[:\-–]?\s*"
    r"(\d{1,2}[\s/\-\.]\d{1,2}[\s/\-\.]\d{2,4}|\d{1,2}\s+\w{3,9}[\s,]+\d{4})",
    re.IGNORECASE,
)
_DISCHARGE_DATE = re.compile(
    r"(?:discharge|discharged|date\s*of\s*discharge|dod)\s*[:\-–]?\s*"
    r"(\d{1,2}[\s/\-\.]\d{1,2}[\s/\-\.]\d{2,4}|\d{1,2}\s+\w{3,9}[\s,]+\d{4})",
    re.IGNORECASE,
)
_DIAGNOSIS_PATTERN = re.compile(
    r"(?:diagnosis|diagnosed|condition|ailment)\s*[:\-–]?\s*(.+?)(?:\n|\.{2})",
    re.IGNORECASE,
)
_INCIDENT_DATE = re.compile(
    r"(?:incident|accident|date\s*of\s*(?:accident|incident|loss|death|occurrence)|"
    r"fir\s*date)\s*[:\-–]?\s*"
    r"(\d{1,2}[\s/\-\.]\d{1,2}[\s/\-\.]\d{2,4}|\d{1,2}\s+\w{3,9}[\s,]+\d{4})",
    re.IGNORECASE,
)
_FIR_NUMBER = re.compile(r"(?:fir|first\s*information\s*report)\s*(?:no\.?|number)?\s*[:\-–]?\s*(\S+)", re.IGNORECASE)
_DEATH_DATE = re.compile(
    r"(?:date\s*of\s*death|died\s*on)\s*[:\-–]?\s*"
    r"(\d{1,2}[\s/\-\.]\d{1,2}[\s/\-\.]\d{2,4}|\d{1,2}\s+\w{3,9}[\s,]+\d{4})",
    re.IGNORECASE,
)
_CAUSE_DEATH = re.compile(
    r"(?:cause\s*of\s*death|reason\s*of\s*death|died\s*(?:due\s*to|of))\s*[:\-–]?\s*(.+?)(?:\n|\.{2})",
    re.IGNORECASE,
)
_SURGERY_PATTERN = re.compile(
    r"(?:surgery|surgical|operation|procedure)\s*[:\-–]?\s*(.+?)(?:\n|\.{2}|,)",
    re.IGNORECASE,
)
_DOB_PATTERN = re.compile(
    r"(?:d\.?o\.?b\.?|date\s*of\s*birth|birth\s*date|born\s*(?:on)?|age/dob)"
    r"\s*[:\-–]?\s*"
    r"(\d{1,2}[\s/\-\.]\d{1,2}[\s/\-\.]\d{2,4}|\d{1,2}\s+\w{3,9}[\s,]+\d{4})",
    re.IGNORECASE,
)
_AGE_PATTERN = re.compile(
    r"(?:age|aged)\s*[:\-–]?\s*(\d{1,3})\s*(?:years?|yrs?|y\.?o\.?)?",
    re.IGNORECASE,
)


def _first_match(pattern, text) -> Optional[str]:
    m = pattern.search(text)
    return m.group(1).strip() if m else None


def extract_fields(ocr_text: str, doc_category: str, policy_type: str) -> dict:
    """
    Extract structured fields from OCR text based on document category.

    Args:
        ocr_text: Raw OCR text from document.
        doc_category: Document category (e.g., 'medical', 'legal', 'financial', 'evidence').
        policy_type: Claim type (auto, home, health, life).

    Returns:
        Dict of extracted field name → raw string value.
    """
    fields = {}
    cat = (doc_category or "").lower()
    pt = (policy_type or "").lower()

    # ── Universal fields ──────────────────────────────────────────────
    name = _first_match(_NAME_PATTERN, ocr_text)
    if name:
        fields["person_name"] = name

    # Amounts (grab all, store the largest as primary)
    amounts_raw = _AMOUNT_PATTERN.findall(ocr_text)
    if amounts_raw:
        parsed = [normalize_amount(a) for a in amounts_raw]
        parsed = [a for a in parsed if a is not None and a > 0]
        if parsed:
            fields["total_amount_raw"] = amounts_raw[0] if len(amounts_raw) == 1 else str(amounts_raw)
            fields["total_amount"] = max(parsed)

    # Incident / accident date
    inc = _first_match(_INCIDENT_DATE, ocr_text)
    if inc:
        fields["incident_date_raw"] = inc
        d = normalize_date(inc)
        if d:
            fields["incident_date"] = d.isoformat()

    # ── DOB / Age (universal — useful for health, life) ───────────────
    dob_raw = _first_match(_DOB_PATTERN, ocr_text)
    if dob_raw:
        fields["dob_raw"] = dob_raw
        d = normalize_date(dob_raw)
        if d:
            fields["dob"] = d.isoformat()
    age_raw = _first_match(_AGE_PATTERN, ocr_text)
    if age_raw:
        try:
            fields["age"] = int(age_raw)
        except ValueError:
            pass

    # ── Health / Medical ──────────────────────────────────────────────
    if cat in ("medical",) or pt in ("health",):
        # Try header-style hospital name first (e.g. "City Hospital" on its own line)
        hosp = _first_match(_HOSPITAL_HEADER, ocr_text)
        if not hosp:
            hosp = _first_match(_HOSPITAL_PATTERN, ocr_text)
        if hosp:
            fields["hospital_name"] = hosp
        doc_name = _first_match(_DOCTOR_PATTERN, ocr_text)
        if doc_name:
            fields["doctor_name"] = doc_name
        adm = _first_match(_ADMISSION_DATE, ocr_text)
        if adm:
            fields["admission_date_raw"] = adm
            d = normalize_date(adm)
            if d:
                fields["admission_date"] = d.isoformat()
        dis = _first_match(_DISCHARGE_DATE, ocr_text)
        if dis:
            fields["discharge_date_raw"] = dis
            d = normalize_date(dis)
            if d:
                fields["discharge_date"] = d.isoformat()
        diag = _first_match(_DIAGNOSIS_PATTERN, ocr_text)
        if diag:
            fields["diagnosis"] = diag
        surg = _first_match(_SURGERY_PATTERN, ocr_text)
        if surg:
            fields["surgery"] = surg

    # ── Auto / Vehicle ────────────────────────────────────────────────
    if cat in ("legal", "evidence") or pt in ("auto",):
        reg = _first_match(_VEHICLE_REG, ocr_text)
        if reg:
            fields["vehicle_reg_number"] = re.sub(r"\s+", "", reg).upper()
        fir = _first_match(_FIR_NUMBER, ocr_text)
        if fir:
            fields["fir_number"] = fir

    # ── Life ──────────────────────────────────────────────────────────
    if pt in ("life",):
        dd = _first_match(_DEATH_DATE, ocr_text)
        if dd:
            fields["death_date_raw"] = dd
            d = normalize_date(dd)
            if d:
                fields["death_date"] = d.isoformat()
        cd = _first_match(_CAUSE_DEATH, ocr_text)
        if cd:
            fields["cause_of_death"] = cd

    return fields


# ═════════════════════════════════════════════════════════════════════════════
# 4. CROSS-VERIFICATION ENGINE
# ═════════════════════════════════════════════════════════════════════════════

# Penalty points per check failure
_PENALTY_NAME_MISMATCH = 8
_PENALTY_AMOUNT_MISMATCH = 7
_PENALTY_DATE_MISMATCH = 6
_PENALTY_DATE_LOGIC_ERROR = 8
_PENALTY_VEHICLE_MISMATCH = 7
_PENALTY_HOSPITAL_MISMATCH = 5
_PENALTY_SURGERY_MISSING = 5
_PENALTY_FIR_MISSING = 4
_PENALTY_DIAGNOSIS_MISSING = 3
_PENALTY_DOB_MISMATCH = 8

_NAME_SIMILARITY_THRESHOLD = 75  # percent


def cross_verify(extracted_fields: dict, claim_data: dict, policy_type: str) -> tuple:
    """
    Compare extracted document fields against the claim record.

    Args:
        extracted_fields: Dict from extract_fields().
        claim_data: Dict with claim metadata (from DB).
        policy_type: auto | home | health | life.

    Returns:
        (cross_verification_score: int 0–30, reasons: list[str])
    """
    score = 0
    reasons = []
    poly = claim_data.get("polymorphic_data") or {}
    pt = (policy_type or "").lower()

    # ── 1. Name check ─────────────────────────────────────────────────
    doc_name = extracted_fields.get("person_name")
    claim_name = claim_data.get("claimant_name")
    # Also check type-specific name fields
    if pt == "health":
        claim_name = poly.get("patientName") or claim_name
    elif pt == "life":
        claim_name = poly.get("deceasedName") or claim_name

    if doc_name and claim_name:
        sim = fuzzy_match(doc_name, claim_name)
        if sim < _NAME_SIMILARITY_THRESHOLD:
            score += _PENALTY_NAME_MISMATCH
            reasons.append(
                f"[Name Mismatch] Document name '{doc_name}' does not match "
                f"claim name '{claim_name}' (similarity: {sim:.0f}%)"
            )
            print(f"    [XVERIFY] Name mismatch: '{doc_name}' vs '{claim_name}' → {sim:.0f}%")
        else:
            print(f"    [XVERIFY] Name match OK: '{doc_name}' vs '{claim_name}' → {sim:.0f}%")

    # ── 1b. DOB check ────────────────────────────────────────────────
    doc_dob = extracted_fields.get("dob")
    claim_dob = poly.get("dob")  # from HealthInfo / LifeInfo
    # Also check deceasedDob for life claims
    if not claim_dob and pt == "life":
        claim_dob = poly.get("deceasedDob")

    if doc_dob and claim_dob:
        try:
            d1 = date.fromisoformat(doc_dob) if isinstance(doc_dob, str) else doc_dob
            d2 = normalize_date(claim_dob) if isinstance(claim_dob, str) else claim_dob
            if d1 and d2:
                delta = abs((d1 - d2).days)
                if delta > 1:  # allow 1-day tolerance for format ambiguity
                    score += _PENALTY_DOB_MISMATCH
                    reasons.append(
                        f"[DOB Mismatch] Document DOB {doc_dob} does not match "
                        f"claim DOB {claim_dob} (difference: {delta} days)"
                    )
                    print(f"    [XVERIFY] DOB mismatch: doc={doc_dob} vs claim={claim_dob} → {delta} days")
                else:
                    print(f"    [XVERIFY] DOB match OK: {doc_dob} vs {claim_dob}")
        except (ValueError, TypeError) as e:
            print(f"    [XVERIFY] DOB parse error: {e}")
    elif doc_dob and not claim_dob:
        print(f"    [XVERIFY] DOB found in document ({doc_dob}) but not in claim form — cannot verify")

    # ── 2. Amount check (>5% deviation) ───────────────────────────────
    doc_amount = extracted_fields.get("total_amount")
    claim_amount = float(claim_data.get("amount") or 0)
    if doc_amount and claim_amount > 0:
        deviation = abs(doc_amount - claim_amount) / claim_amount
        if deviation > 0.05:
            score += _PENALTY_AMOUNT_MISMATCH
            reasons.append(
                f"[Amount Mismatch] Document total ₹{doc_amount:,.2f} differs from "
                f"claim amount ₹{claim_amount:,.2f} by {deviation:.0%}"
            )
            print(f"    [XVERIFY] Amount mismatch: doc={doc_amount} vs claim={claim_amount} → {deviation:.0%}")
        else:
            print(f"    [XVERIFY] Amount match OK: doc={doc_amount} vs claim={claim_amount}")

    # ── 3. Incident date consistency ──────────────────────────────────
    doc_incident = extracted_fields.get("incident_date")
    claim_incident = claim_data.get("incident_date")
    if doc_incident and claim_incident:
        try:
            d1 = date.fromisoformat(doc_incident) if isinstance(doc_incident, str) else doc_incident
            d2 = date.fromisoformat(claim_incident) if isinstance(claim_incident, str) else claim_incident
            delta = abs((d1 - d2).days)
            if delta > 3:  # allow 3-day tolerance
                score += _PENALTY_DATE_MISMATCH
                reasons.append(
                    f"[Date Mismatch] Document incident date {doc_incident} differs from "
                    f"claim incident date {claim_incident} by {delta} days"
                )
                print(f"    [XVERIFY] Incident date mismatch: {doc_incident} vs {claim_incident} → {delta} days")
            else:
                print(f"    [XVERIFY] Incident date OK: within {delta} day(s)")
        except (ValueError, TypeError) as e:
            print(f"    [XVERIFY] Incident date parse error: {e}")

    # ── 4. Admission/Discharge date logic (health) ────────────────────
    if pt == "health":
        adm_str = extracted_fields.get("admission_date")
        dis_str = extracted_fields.get("discharge_date")
        if adm_str and dis_str:
            try:
                adm = date.fromisoformat(adm_str)
                dis = date.fromisoformat(dis_str)
                if dis < adm:
                    score += _PENALTY_DATE_LOGIC_ERROR
                    reasons.append(
                        f"[Date Logic Error] Discharge date {dis_str} is BEFORE "
                        f"admission date {adm_str}"
                    )
                    print(f"    [XVERIFY] Discharge before admission: {dis_str} < {adm_str}")
                else:
                    print(f"    [XVERIFY] Admission/discharge dates OK: {adm_str} → {dis_str}")
            except (ValueError, TypeError):
                pass

        # Cross-check admission date vs claim
        claim_adm = poly.get("admissionDate")
        if adm_str and claim_adm:
            try:
                d1 = date.fromisoformat(adm_str)
                d2 = normalize_date(claim_adm) or date.fromisoformat(claim_adm)
                delta = abs((d1 - d2).days)
                if delta > 3:
                    score += _PENALTY_DATE_MISMATCH
                    reasons.append(
                        f"[Admission Date Mismatch] Document: {adm_str} vs claim: {claim_adm} ({delta} days)"
                    )
                    print(f"    [XVERIFY] Admission date mismatch: {adm_str} vs {claim_adm}")
            except (ValueError, TypeError):
                pass

        # Surgery check
        claim_surgery = poly.get("surgeryPerformed")
        doc_surgery = extracted_fields.get("surgery")
        if claim_surgery and not doc_surgery:
            score += _PENALTY_SURGERY_MISSING
            reasons.append(
                "[Surgery Missing] Claim states surgery was performed but no surgery mentioned in documents"
            )
            print("    [XVERIFY] Surgery claimed but not found in document text")

        # Hospital name check
        doc_hosp = extracted_fields.get("hospital_name")
        claim_hosp = poly.get("hospitalName")
        if doc_hosp and claim_hosp:
            sim = fuzzy_match(doc_hosp, claim_hosp)
            if sim < _NAME_SIMILARITY_THRESHOLD:
                score += _PENALTY_HOSPITAL_MISMATCH
                reasons.append(
                    f"[Hospital Mismatch] Document: '{doc_hosp}' vs claim: '{claim_hosp}' ({sim:.0f}%)"
                )
                print(f"    [XVERIFY] Hospital mismatch: '{doc_hosp}' vs '{claim_hosp}' → {sim:.0f}%")

        # Diagnosis check
        claim_diagnosis = poly.get("diagnosis")
        doc_diagnosis = extracted_fields.get("diagnosis")
        if claim_diagnosis and not doc_diagnosis:
            score += _PENALTY_DIAGNOSIS_MISSING
            reasons.append(
                f"[Diagnosis Missing] Claim diagnosis '{claim_diagnosis}' not confirmed in document"
            )

    # ── 5. Vehicle registration (auto) ────────────────────────────────
    if pt == "auto":
        doc_reg = extracted_fields.get("vehicle_reg_number")
        claim_reg = poly.get("regNumber")
        if doc_reg and claim_reg:
            # Normalize both
            doc_reg_clean = re.sub(r"\s+", "", doc_reg).upper()
            claim_reg_clean = re.sub(r"\s+", "", claim_reg).upper()
            if doc_reg_clean != claim_reg_clean:
                score += _PENALTY_VEHICLE_MISMATCH
                reasons.append(
                    f"[Vehicle Reg Mismatch] Document: '{doc_reg_clean}' vs claim: '{claim_reg_clean}'"
                )
                print(f"    [XVERIFY] Vehicle reg mismatch: {doc_reg_clean} vs {claim_reg_clean}")
            else:
                print(f"    [XVERIFY] Vehicle reg match OK: {doc_reg_clean}")

        # FIR check — if police report filed but no FIR number in documents
        claim_police = poly.get("policeReportFiled")
        claim_fir_no = poly.get("policeReportNo")
        doc_fir = extracted_fields.get("fir_number")
        if claim_police and claim_fir_no and not doc_fir:
            score += _PENALTY_FIR_MISSING
            reasons.append(
                f"[FIR Missing] Claim references FIR #{claim_fir_no} but no FIR number found in documents"
            )

    # ── 6. Life-specific checks ───────────────────────────────────────
    if pt == "life":
        doc_death = extracted_fields.get("death_date")
        claim_death = poly.get("dateOfDeath")
        if doc_death and claim_death:
            try:
                d1 = date.fromisoformat(doc_death)
                d2 = normalize_date(claim_death) or date.fromisoformat(claim_death)
                delta = abs((d1 - d2).days)
                if delta > 3:
                    score += _PENALTY_DATE_MISMATCH
                    reasons.append(
                        f"[Death Date Mismatch] Document: {doc_death} vs claim: {claim_death} ({delta} days)"
                    )
            except (ValueError, TypeError):
                pass

    # Cap at 30
    score = min(score, 30)

    return score, reasons


# ═════════════════════════════════════════════════════════════════════════════
# 5. AGGREGATE per-document verification
# ═════════════════════════════════════════════════════════════════════════════

def verify_documents(
    ocr_texts: list,
    claim_data: dict,
    policy_type: str,
) -> dict:
    """
    Run field extraction + cross-verification on all OCR texts.

    Args:
        ocr_texts: List of dicts with keys:
            - "doc_id": str
            - "doc_name": str
            - "doc_category": str (medical, legal, financial, evidence, other)
            - "ocr_text": str
        claim_data: Full claim record dict.
        policy_type: auto | home | health | life.

    Returns:
        {
            "cross_verification_score": int (0–30),
            "per_document_fields": list of per-doc extraction results,
            "reasons": list[str] — all mismatch reasons,
            "all_extracted_fields": dict — merged fields from all documents,
        }
    """
    all_reasons = []
    all_fields = {}
    per_doc = []
    total_score = 0

    print(f"  [Layer2.5] Cross-verification for {len(ocr_texts)} document(s)")

    for entry in ocr_texts:
        doc_id = entry.get("doc_id", "unknown")
        doc_name = entry.get("doc_name", "unknown")
        doc_cat = entry.get("doc_category", "other")
        ocr_text = entry.get("ocr_text", "")

        if not ocr_text or len(ocr_text) < 20:
            print(f"    [XVERIFY] {doc_name}: text too short ({len(ocr_text)} chars), skipping")
            continue

        # Extract fields
        fields = extract_fields(ocr_text, doc_cat, policy_type)
        print(f"    [XVERIFY] {doc_name}: extracted {len(fields)} fields → {list(fields.keys())}")

        # Cross-verify
        doc_score, doc_reasons = cross_verify(fields, claim_data, policy_type)
        print(f"    [XVERIFY] {doc_name}: cross_verification_score = {doc_score}/30, "
              f"mismatches = {len(doc_reasons)}")

        per_doc.append({
            "doc_id": doc_id,
            "doc_name": doc_name,
            "extracted_fields": fields,
            "verification_score": doc_score,
            "mismatches": doc_reasons,
        })

        total_score += doc_score
        all_reasons.extend(doc_reasons)
        all_fields.update(fields)

    # Cap total at 30
    total_score = min(total_score, 30)

    # Deduplicate reasons
    all_reasons = list(dict.fromkeys(all_reasons))

    print(f"  [Layer2.5] Final cross_verification_score = {total_score}/30, "
          f"total mismatches = {len(all_reasons)}")

    return {
        "cross_verification_score": total_score,
        "per_document_fields": per_doc,
        "reasons": all_reasons,
        "all_extracted_fields": all_fields,
    }
