"""
Fraud Detection System — FastAPI Application
=============================================

Endpoints:
  POST /api/claims/submit       — Submit a new claim and get immediate score
  GET  /api/claims/{id}/analysis — Get full fraud analysis for a claim
  GET  /api/claims/{id}/status   — Check claim processing status
  GET  /api/policies/{type}/documents — Get required documents for policy type
  GET  /api/health               — Health check
"""

import os
import sys
import asyncio
import logging
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Add parent to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))

from services.risk_engine import evaluate_rules, get_required_documents
from workers.background_tasks import recompute_fraud_score, quick_score

# Lazy-load ML services (only after models are trained)
_ml_available = False
try:
    from services.fraud_scoring import predict_tabular_fraud, explain_tabular_score
    from services.nlp_service import score_documents, predict_document_fraud
    from services.aggregation import aggregate_scores
    _ml_available = True
except Exception:
    pass

# ─── Logging ─────────────────────────────────────────────────────────────────

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("fraud_api")

# ─── App Setup ───────────────────────────────────────────────────────────────

app = FastAPI(
    title="Insurance Fraud Detection API",
    description="Hybrid fraud detection using ML, NLP, and rule-based scoring.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── In-Memory Store (replace with DB in production) ─────────────────────────

_claims_store: dict[int, dict] = {}
_analysis_store: dict[int, dict] = {}
_claim_counter = 0


# ─── Request / Response Models ───────────────────────────────────────────────

class ClaimSubmission(BaseModel):
    policy_type: str = Field(..., description="auto, home, health, or life")
    claim_amount: float = Field(..., gt=0)
    days_to_report: int = Field(0, ge=0)
    prior_claims_count: int = Field(0, ge=0)
    policy_age_months: int = Field(12, ge=0)
    has_witnesses: bool = False
    description: str = Field("", max_length=2000)
    claimant_name: str = Field("Unknown")
    city: str = Field("")
    state: str = Field("")
    submitted_doc_types: list[str] = Field(default_factory=list)


class ClaimResponse(BaseModel):
    claim_id: int
    status: str
    preliminary_score: float
    risk_level: str
    message: str
    required_documents: list[str]
    submitted_documents: list[str]
    missing_documents: list[str]


class AnalysisResponse(BaseModel):
    claim_id: int
    status: str
    final_score: Optional[float] = None
    tabular_score: Optional[float] = None
    document_score: Optional[float] = None
    rules_score: Optional[float] = None
    decision: Optional[str] = None
    decision_label: Optional[str] = None
    reasoning: Optional[str] = None
    timestamp: Optional[str] = None


# ─── Helper Functions ────────────────────────────────────────────────────────

def _claim_to_metadata(submission: ClaimSubmission, claim_id: int) -> dict:
    """Convert API submission to internal claim metadata format."""
    required = get_required_documents(submission.policy_type)
    submitted = submission.submitted_doc_types

    return {
        "claim_id": claim_id,
        "policy_type": submission.policy_type.lower(),
        "claim_amount": submission.claim_amount,
        "claim_date": datetime.utcnow().strftime("%Y-%m-%d"),
        "incident_date": datetime.utcnow().strftime("%Y-%m-%d"),
        "days_to_report": submission.days_to_report,
        "prior_claims_count": submission.prior_claims_count,
        "policy_age_months": submission.policy_age_months,
        "has_witnesses": int(submission.has_witnesses),
        "docs_submitted_count": len(submitted),
        "docs_required_count": len(required),
        "missing_docs_ratio": round(1 - len(submitted) / max(len(required), 1), 2),
        "description_length": len(submission.description),
        "claimant_name": submission.claimant_name,
        "city": submission.city,
        "state": submission.state,
        "submitted_doc_types": submitted,
    }


async def _db_update_callback(claim_id: int, result: dict):
    """Callback to update in-memory store with final analysis."""
    _analysis_store[claim_id] = result
    if claim_id in _claims_store:
        _claims_store[claim_id]["status"] = "analyzed"
        _claims_store[claim_id]["fraud_score"] = result["final_score"]
    logger.info(f"[Claim {claim_id}] Analysis stored: {result['decision_label']}")


# ─── Endpoints ───────────────────────────────────────────────────────────────

@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "ml_models_loaded": _ml_available,
        "timestamp": datetime.utcnow().isoformat(),
    }


@app.post("/api/claims/submit", response_model=ClaimResponse)
async def submit_claim(submission: ClaimSubmission, background_tasks: BackgroundTasks):
    """
    Submit a new insurance claim.
    Returns an immediate preliminary score and schedules full analysis in background.
    """
    global _claim_counter
    _claim_counter += 1
    claim_id = _claim_counter

    # Convert to internal format
    claim_data = _claim_to_metadata(submission, claim_id)

    # Determine required/missing documents
    required = get_required_documents(submission.policy_type)
    submitted = submission.submitted_doc_types
    missing = [d for d in required if d not in submitted]

    # Quick preliminary score (rules-only, immediate)
    quick_result = await quick_score(claim_data)

    # Store claim
    _claims_store[claim_id] = {
        **claim_data,
        "status": "processing",
        "preliminary_score": quick_result["preliminary_score"],
    }

    # Schedule full recomputation in background (15 second delay)
    documents = [{"doc_type": dt, "ocr_text": ""} for dt in submitted]

    if _ml_available:
        background_tasks.add_task(
            recompute_fraud_score,
            claim_id=claim_id,
            claim_data=claim_data,
            documents=documents,
            db_update_callback=_db_update_callback,
            delay_seconds=15,
        )
        logger.info(f"[Claim {claim_id}] Full analysis scheduled (15s delay)")
    else:
        # Without ML models, just use rules
        rules_result = evaluate_rules(claim_data)
        _analysis_store[claim_id] = {
            "final_score": rules_result["rules_score"] * 5,
            "tabular_score": 0,
            "document_score": 0,
            "rules_score": rules_result["rules_score"],
            "decision": "ML models not trained — rules-only analysis.",
            "decision_label": "RULES_ONLY",
            "reasoning": rules_result["reasoning"],
            "timestamp": datetime.utcnow().isoformat(),
        }
        _claims_store[claim_id]["status"] = "analyzed"

    return ClaimResponse(
        claim_id=claim_id,
        status="processing" if _ml_available else "analyzed",
        preliminary_score=quick_result["preliminary_score"],
        risk_level=quick_result["risk_level"],
        message=quick_result["message"],
        required_documents=required,
        submitted_documents=submitted,
        missing_documents=missing,
    )


@app.get("/api/claims/{claim_id}/analysis", response_model=AnalysisResponse)
async def get_analysis(claim_id: int):
    """Get the full fraud analysis for a claim."""
    if claim_id not in _claims_store:
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found.")

    claim = _claims_store[claim_id]
    analysis = _analysis_store.get(claim_id)

    if not analysis:
        return AnalysisResponse(
            claim_id=claim_id,
            status="processing",
        )

    return AnalysisResponse(
        claim_id=claim_id,
        status="analyzed",
        final_score=analysis.get("final_score"),
        tabular_score=analysis.get("tabular_score"),
        document_score=analysis.get("document_score"),
        rules_score=analysis.get("rules_score"),
        decision=analysis.get("decision"),
        decision_label=analysis.get("decision_label"),
        reasoning=analysis.get("reasoning"),
        timestamp=analysis.get("timestamp"),
    )


@app.get("/api/claims/{claim_id}/status")
async def get_claim_status(claim_id: int):
    """Check processing status of a claim."""
    if claim_id not in _claims_store:
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found.")

    claim = _claims_store[claim_id]
    return {
        "claim_id": claim_id,
        "status": claim.get("status", "unknown"),
        "has_analysis": claim_id in _analysis_store,
        "preliminary_score": claim.get("preliminary_score"),
    }


@app.get("/api/policies/{policy_type}/documents")
async def get_policy_documents(policy_type: str):
    """Get required documents for a specific policy type."""
    docs = get_required_documents(policy_type)
    if not docs:
        raise HTTPException(
            status_code=404,
            detail=f"Unknown policy type: {policy_type}. Use: auto, home, health, life."
        )
    return {
        "policy_type": policy_type,
        "required_documents": docs,
    }


@app.get("/api/claims")
async def list_claims():
    """List all submitted claims."""
    return {
        "total": len(_claims_store),
        "claims": [
            {
                "claim_id": cid,
                "policy_type": c.get("policy_type"),
                "claim_amount": c.get("claim_amount"),
                "status": c.get("status"),
                "preliminary_score": c.get("preliminary_score"),
                "fraud_score": c.get("fraud_score"),
            }
            for cid, c in _claims_store.items()
        ],
    }


# ─── Run ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001, reload=False)
