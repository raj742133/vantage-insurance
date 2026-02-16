"""
Service for automatic fraud alert generation.
Generates fraud alerts based on claim risk scores and AI analysis.
"""

from decimal import Decimal
from datetime import datetime
from typing import Optional, Dict, Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text

from models import FraudAlert, Claim, Severity


def calculate_confidence_score(risk_score: int, ai_analysis: Optional[Dict[str, Any]] = None) -> float:
    """
    Calculate confidence score based on risk factors.
    Returns a value between 0-100.
    """
    base_confidence = float(risk_score)
    
    # Boost confidence if AI analysis exists
    if ai_analysis and isinstance(ai_analysis, dict):
        fraud_indicators = ai_analysis.get('fraud_indicators', [])
        if fraud_indicators and len(fraud_indicators) > 0:
            # Add 2-5% per indicator, capped
            boost = min(len(fraud_indicators) * 3, 15)
            base_confidence += boost
        
        # Check if cross-verification failed
        cross_verification = ai_analysis.get('cross_verification', {})
        if cross_verification and not cross_verification.get('verified', True):
            base_confidence += 8  # Boost for failed verification
    
    # Cap at 99.9 (never claim 100% certainty)
    return min(base_confidence, 99.9)


def determine_fraud_type(claim: Claim, ai_analysis: Optional[Dict[str, Any]] = None) -> str:
    """Determine the type of fraud based on risk score and claim characteristics"""
    risk_score = claim.risk_score
    
    # Use AI-identified fraud indicators
    if ai_analysis and isinstance(ai_analysis, dict):
        indicators = ai_analysis.get('fraud_indicators', [])
        if indicators and len(indicators) > 0:
            # Use first indicator as primary fraud type
            primary = indicators[0]
            if primary:
                # Clean up the indicator text for display
                return primary.strip().title()
    
    # Fallback based on risk score
    if risk_score >= 80:
        return "Critical Fraud Indicators"
    elif risk_score >= 60:
        return "High Risk Pattern Detected"
    elif risk_score >= 40:
        return "Suspicious Activity"
    else:
        return "Anomaly Detected"


def generate_alert_description(claim: Claim, confidence: float, ai_analysis: Optional[Dict[str, Any]] = None) -> str:
    """Generate detailed alert description with context"""
    descriptions = []
    
    # Base description
    descriptions.append(
        f"Claim {claim.id} flagged for {claim.type} insurance with risk score {claim.risk_score}/100."
    )
    
    # Add confidence
    descriptions.append(f"Detection confidence: {confidence:.1f}%.")
    
    # Add AI analysis insights
    if ai_analysis and isinstance(ai_analysis, dict):
        reasoning = ai_analysis.get('reasoning', '')
        if reasoning:
            # Truncate reasoning to first 120 chars
            truncated = reasoning[:120]
            if len(reasoning) > 120:
                truncated += "..."
            descriptions.append(f"Analysis: {truncated}")
        
        indicators = ai_analysis.get('fraud_indicators', [])
        if indicators and len(indicators) > 0:
            # List up to 3 key indicators
            indicator_list = ', '.join(indicators[:3])
            descriptions.append(f"Key indicators: {indicator_list}.")
    
    # Add amount info
    descriptions.append(f"Claim amount: ₹{float(claim.amount):,.2f}.")
    
    # Add claimant info
    descriptions.append(f"Claimant: {claim.claimant_name}.")
    
    return " ".join(descriptions)


async def generate_fraud_alert(
    db: AsyncSession,
    claim: Claim,
    ai_analysis: Optional[Dict[str, Any]] = None
) -> Optional[FraudAlert]:
    """
    Generate a fraud alert for a high-risk claim.
    Only creates alerts for claims with risk_score >= 40.
    
    Args:
        db: Database session
        claim: The claim to generate alert for
        ai_analysis: Optional AI analysis data
    
    Returns:
        Created FraudAlert or None if not applicable
    """
    # Only create alerts for medium+ risk (score >= 40)
    if claim.risk_score < 40:
        return None
    
    try:
        # Check if alert already exists for this claim
        existing = await db.execute(
            select(FraudAlert).where(
                FraudAlert.related_claims.contains([claim.id])
            )
        )
        existing_alert = existing.scalar_one_or_none()
        
        if existing_alert:
            # Update existing alert if risk increased
            confidence = calculate_confidence_score(claim.risk_score, ai_analysis)
            fraud_type = determine_fraud_type(claim, ai_analysis)
            description = generate_alert_description(claim, confidence, ai_analysis)
            
            # Determine new severity
            if claim.risk_score >= 80:
                new_severity = Severity.HIGH
            elif claim.risk_score >= 60:
                new_severity = Severity.MEDIUM
            else:
                new_severity = Severity.LOW
            
            # Update if severity increased or significant confidence change
            old_confidence = float(existing_alert.confidence_score)
            if (new_severity.value != existing_alert.severity.value or 
                abs(confidence - old_confidence) >= 10):
                
                existing_alert.severity = new_severity
                existing_alert.type = fraud_type
                existing_alert.description = description
                existing_alert.confidence_score = Decimal(str(confidence))
                existing_alert.date = datetime.utcnow()
                
                await db.commit()
                print(f"[FRAUD ALERT] Updated alert for claim {claim.id} "
                      f"(Severity: {new_severity.value}, Confidence: {confidence:.1f}%)")
            
            return existing_alert
        
        # Determine severity based on risk score
        if claim.risk_score >= 80:
            severity = Severity.HIGH
        elif claim.risk_score >= 60:
            severity = Severity.MEDIUM
        else:
            severity = Severity.LOW
        
        # Calculate confidence score
        confidence = calculate_confidence_score(claim.risk_score, ai_analysis)
        
        # Determine fraud type
        fraud_type = determine_fraud_type(claim, ai_analysis)
        
        # Generate description
        description = generate_alert_description(claim, confidence, ai_analysis)
        
        # Create new fraud alert
        alert = FraudAlert(
            severity=severity,
            type=fraud_type,
            description=description,
            confidence_score=Decimal(str(confidence)),
            related_claims=[claim.id],
            date=claim.submission_date or datetime.utcnow()
        )
        
        db.add(alert)
        await db.commit()
        await db.refresh(alert)
        
        print(f"[FRAUD ALERT] Created {severity.value} severity alert for claim {claim.id} "
              f"(Risk: {claim.risk_score}, Confidence: {confidence:.1f}%)")
        
        return alert
        
    except Exception as e:
        print(f"[ERROR] Failed to generate fraud alert for claim {claim.id}: {e}")
        # Don't fail the main operation if alert generation fails
        return None
