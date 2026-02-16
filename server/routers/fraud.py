"""
Fraud detection and analytics routes for the insurance application.
"""

import logging
from datetime import datetime, timedelta
from typing import List
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, extract, or_
from collections import defaultdict

from database import get_db
from models import Claim, FraudAlert, ClaimStatus, RiskLevel, Severity
from dependencies import get_current_user
from schemas import ClaimResponse

logger = logging.getLogger("fraud_router")

router = APIRouter()


@router.get("/alerts")
async def get_fraud_alerts(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Get all fraud alerts from the database.
    """
    try:
        result = await db.execute(
            select(FraudAlert).order_by(FraudAlert.date.desc())
        )
        alerts = result.scalars().all()
        
        return [
            {
                "id": alert.id,
                "severity": alert.severity.value,
                "type": alert.type,
                "description": alert.description,
                "confidence": float(alert.confidence_score) if hasattr(alert, 'confidence_score') else 0.0,
                "relatedClaims": alert.related_claims,
                "date": alert.date.strftime("%Y-%m-%d %H:%M")
            }
            for alert in alerts
        ]
    except Exception as e:
        logger.error(f"Error fetching fraud alerts: {e}")
        return []


@router.get("/trends")
async def get_fraud_trends(
    months: int = 6,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Get fraud detection trends for the last N months.
    Returns detected (high risk) vs prevented (rejected) fraud cases.
    """
    try:
        # Calculate date range
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=months * 30)
        
        # Get claims in the date range
        result = await db.execute(
            select(Claim).where(
                Claim.submission_date >= start_date
            )
        )
        claims = result.scalars().all()
        
        # Group by month
        monthly_data = defaultdict(lambda: {"detected": 0, "prevented": 0})
        
        for claim in claims:
            month_key = claim.submission_date.strftime("%b")
            
            # Count high risk claims as "detected"
            if claim.risk_score >= 60:
                monthly_data[month_key]["detected"] += 1
            
            # Count rejected claims as "prevented" 
            if claim.status == ClaimStatus.REJECTED:
                monthly_data[month_key]["prevented"] += 1
        
        # Create ordered list of last N months
        result_data = []
        for i in range(months):
            date = end_date - timedelta(days=(months - i - 1) * 30)
            month_key = date.strftime("%b")
            result_data.append({
                "month": month_key,
                "detected": monthly_data[month_key]["detected"],
                "prevented": monthly_data[month_key]["prevented"]
            })
        
        return result_data
        
    except Exception as e:
        logger.error(f"Error fetching fraud trends: {e}")
        # Return empty data structure
        return [{"month": (datetime.utcnow() - timedelta(days=i*30)).strftime("%b"), "detected": 0, "prevented": 0} for i in range(months)]


@router.get("/alert-categories")
async def get_alert_categories(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Get distribution of fraud alert types/categories.
    Categories are derived from claim characteristics.
    """
    try:
        # Get all claims
        result = await db.execute(select(Claim))
        claims = result.scalars().all()
        
        # Analyze claims for fraud patterns
        categories = defaultdict(int)
        
        # Track claimants for duplicate detection
        claimant_claims = defaultdict(list)
        for claim in claims:
            if claim.risk_score >= 40:  # Only track medium+ risk claims
                claimant_claims[claim.claimant_name].append(claim)
        
        # Count duplicate claimants (count each claimant with multiple claims once)
        duplicate_claimants = sum(1 for claims_list in claimant_claims.values() if len(claims_list) > 1)
        if duplicate_claimants > 0:
            categories["Duplicate Claims"] = duplicate_claimants
        
        for claim in claims:
            # Only count medium+ risk patterns (risk_score >= 40)
            if claim.risk_score < 40:
                continue
            
            # 2. High Value Anomaly (very high amounts)
            if claim.amount > 100000 and claim.risk_score >= 50:
                categories["High Value Anomaly"] += 1
            
            # 3. Critical Risk Pattern (very high risk scores)
            if claim.risk_score >= 80:
                categories["Critical Risk Pattern"] += 1
            
            # 4. Documentation Issues
            if claim.risk_score >= 50 and claim.status == ClaimStatus.FLAGGED:
                categories["Documentation Issues"] += 1
            
            # 5. IP Anomalies (suspicious IP patterns)
            if claim.ip_address:
                # Check for localhost/suspicious IPs
                if claim.ip_address.startswith("127.") or claim.ip_address.startswith("0."):
                    categories["IP Anomalies"] += 1
                elif claim.risk_score >= 60:
                    categories["IP Anomalies"] += 1
            
            # 6. Velocity Check (rapid claim submission from AI analysis)
            if claim.ai_analysis and isinstance(claim.ai_analysis, dict):
                fraud_indicators = claim.ai_analysis.get('fraud_indicators', [])
                for indicator in fraud_indicators:
                    if 'rapid' in indicator.lower() or 'velocity' in indicator.lower() or 'multiple' in indicator.lower():
                        categories["Velocity Check"] += 1
                        break
                    elif 'duplicate' in indicator.lower():
                        # Already counted in Duplicate Claims
                        pass
                    elif 'document' in indicator.lower() or 'inconsistent' in indicator.lower():
                        # Already counted in Documentation Issues
                        pass
        
        # Define colors for categories
        color_map = {
            "Duplicate Claims": "#EF4444",           # Red
            "High Value Anomaly": "#F59E0B",         # Amber
            "Critical Risk Pattern": "#8B5CF6",      # Purple
            "Documentation Issues": "#3B82F6",       # Blue
            "IP Anomalies": "#10B981",               # Green
            "Velocity Check": "#EC4899"              # Pink
        }
        
        # Convert to list format
        result_data = [
            {
                "name": name,
                "count": count,
                "color": color_map.get(name, "#6B7280")
            }
            for name, count in categories.items()
            if count > 0
        ]
        
        # Sort by count descending
        result_data.sort(key=lambda x: x['count'], reverse=True)
        
        # If no data, return default categories with 0 counts
        if not result_data:
            result_data = [
                {"name": "Duplicate Claims", "count": 0, "color": "#EF4444"},
                {"name": "High Value Anomaly", "count": 0, "color": "#F59E0B"},
                {"name": "Critical Risk Pattern", "count": 0, "color": "#8B5CF6"},
                {"name": "Documentation Issues", "count": 0, "color": "#3B82F6"}
            ]
        
        return result_data
        
    except Exception as e:
        logger.error(f"Error fetching alert categories: {e}")
        return []


@router.post("/auto-flag-claims")
async def auto_flag_high_risk_claims(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user)
):
    """
    Automatically flag claims based on risk score thresholds.
    Yellow/Medium risk (40-59): Review
    High risk (60+): Flag for investigation
    """
    try:
        # Get all claims that should be flagged but aren't
        result = await db.execute(
            select(Claim).where(
                and_(
                    Claim.risk_score >= 40,  # Yellow and above
                    Claim.status.in_([ClaimStatus.NEW, ClaimStatus.IN_REVIEW])
                )
            )
        )
        claims = result.scalars().all()
        
        flagged_count = 0
        for claim in claims:
            # Yellow risk (40-59): Keep in review
            if 40 <= claim.risk_score < 60:
                if claim.status != ClaimStatus.IN_REVIEW:
                    claim.status = ClaimStatus.IN_REVIEW
                    flagged_count += 1
            
            # High risk (60+): Flag
            elif claim.risk_score >= 60:
                claim.status = ClaimStatus.FLAGGED
                flagged_count += 1
        
        await db.commit()
        
        return {
            "success": True,
            "flagged_count": flagged_count,
            "message": f"Auto-flagged {flagged_count} claims based on risk scores"
        }
        
    except Exception as e:
        logger.error(f"Error auto-flagging claims: {e}")
        await db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
