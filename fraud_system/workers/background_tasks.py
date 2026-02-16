"""
Background Worker — Asynchronous fraud recomputation.
After initial quick scoring on claim submission, this worker
performs a full recomputation after 15 seconds with all available data.
"""

import asyncio
import logging
from datetime import datetime

logger = logging.getLogger("fraud_worker")


async def recompute_fraud_score(
    claim_id: int,
    claim_data: dict,
    documents: list[dict],
    db_update_callback=None,
    delay_seconds: int = 15,
):
    """
    Asynchronous task to recompute full fraud score after a delay.

    This runs in the background after initial claim submission.
    It waits `delay_seconds`, then performs full analysis and updates the DB.

    Args:
        claim_id: ID of the claim to recompute
        claim_data: Full claim metadata dict
        documents: List of document dicts with ocr_text
        db_update_callback: async function(claim_id, result) to persist final score
        delay_seconds: Wait time before recomputing (default 15s)
    """
    logger.info(f"[Claim {claim_id}] Background recompute scheduled in {delay_seconds}s...")

    await asyncio.sleep(delay_seconds)

    logger.info(f"[Claim {claim_id}] Starting full fraud recomputation...")

    try:
        # Import services here to avoid circular imports
        from services.fraud_scoring import predict_tabular_fraud
        from services.nlp_service import score_documents
        from services.risk_engine import evaluate_rules
        from services.aggregation import aggregate_scores

        # 1. Tabular scoring
        tabular_result = predict_tabular_fraud(claim_data)
        logger.info(f"[Claim {claim_id}] Tabular score: {tabular_result['tabular_score']}/45")

        # 2. Document scoring
        document_result = score_documents(documents)
        logger.info(f"[Claim {claim_id}] Document score: {document_result['document_score']}/35")

        # 3. Rules scoring
        rules_result = evaluate_rules(claim_data)
        logger.info(f"[Claim {claim_id}] Rules score: {rules_result['rules_score']}/20")

        # 4. Aggregate
        final_result = aggregate_scores(
            tabular_result=tabular_result,
            document_result=document_result,
            rules_result=rules_result,
            claim=claim_data,
        )

        logger.info(
            f"[Claim {claim_id}] Final score: {final_result['final_score']}/100 "
            f"→ {final_result['decision_label']}"
        )

        # 5. Persist to DB
        if db_update_callback:
            await db_update_callback(claim_id, final_result)
            logger.info(f"[Claim {claim_id}] Database updated with final score.")
        else:
            logger.warning(f"[Claim {claim_id}] No DB callback — result not persisted.")

        return final_result

    except Exception as e:
        logger.error(f"[Claim {claim_id}] Recomputation failed: {e}", exc_info=True)
        raise


async def quick_score(claim_data: dict) -> dict:
    """
    Perform a quick preliminary fraud score (rules-only, no ML).
    Used for immediate response on claim submission.

    Returns:
        {
            "preliminary_score": float,
            "risk_level": str,
            "message": str
        }
    """
    from services.risk_engine import evaluate_rules

    rules_result = evaluate_rules(claim_data)
    rules_score = rules_result["rules_score"]

    # Scale rules score (0-20) to a preliminary estimate (0-100)
    preliminary_score = round(rules_score * 5, 1)  # rough estimate
    preliminary_score = min(preliminary_score, 100.0)

    if preliminary_score >= 65:
        risk_level = "HIGH"
        message = "Initial screening indicates high fraud risk. Full analysis in progress."
    elif preliminary_score >= 35:
        risk_level = "MEDIUM"
        message = "Initial screening flagged some concerns. Full analysis in progress."
    else:
        risk_level = "LOW"
        message = "Initial screening passed. Full analysis will complete shortly."

    return {
        "preliminary_score": preliminary_score,
        "risk_level": risk_level,
        "message": message,
        "rules_detail": rules_result,
    }
