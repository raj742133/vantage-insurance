"""
Script to populate fraud alerts from existing claims and add confidence_score column.
This creates fraud alerts for all high-risk claims in the database.
"""

import asyncio
import sys
from datetime import datetime, timedelta
from decimal import Decimal
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from database import async_session_maker
from models import FraudAlert, Claim, Severity


async def add_confidence_score_column():
    """Add confidence_score column to fraud_alerts table if it doesn't exist"""
    async with async_session_maker() as session:
        try:
            # Check if column exists and add if not
            await session.execute(text("""
                SELECT confidence_score FROM fraud_alerts LIMIT 1
            """))
            print("✓ confidence_score column already exists")
        except Exception:
            # Column doesn't exist, add it
            await session.execute(text("""
                ALTER TABLE fraud_alerts 
                ADD COLUMN confidence_score NUMERIC(5, 2) DEFAULT 0.0 NOT NULL
            """))
            await session.commit()
            print("✓ Added confidence_score column to fraud_alerts table")


def calculate_confidence_score(risk_score: int, claim) -> float:
    """
    Calculate confidence score based on risk factors.
    Returns a value between 0-100.
    """
    base_confidence = float(risk_score)
    
    # Boost confidence if AI analysis exists
    if claim.ai_analysis and isinstance(claim.ai_analysis, dict):
        ai_score = claim.ai_analysis.get('score', 0)
        fraud_indicators = claim.ai_analysis.get('fraud_indicators', [])
        if fraud_indicators and len(fraud_indicators) > 0:
            base_confidence += len(fraud_indicators) * 2  # +2% per indicator
    
    # Boost confidence for very high amounts
    if claim.amount > 100000:
        base_confidence += 5
    
    # Cap at 100
    return min(base_confidence, 100.0)


def determine_fraud_type(claim) -> str:
    """Determine the type of fraud based on risk score and claim characteristics"""
    risk_score = claim.risk_score
    
    if claim.ai_analysis and isinstance(claim.ai_analysis, dict):
        indicators = claim.ai_analysis.get('fraud_indicators', [])
        if indicators:
            # Use first indicator as primary fraud type
            return indicators[0] if indicators[0] else "Suspicious Activity"
    
    # Fallback based on risk score
    if risk_score >= 80:
        return "Critical Fraud Indicators"
    elif risk_score >= 60:
        return "High Risk Pattern Detected"
    elif risk_score >= 40:
        return "Suspicious Activity"
    else:
        return "Anomaly Detected"


def generate_alert_description(claim, confidence: float) -> str:
    """Generate detailed alert description"""
    descriptions = []
    
    # Base description
    descriptions.append(
        f"Claim {claim.id} flagged for {claim.type} insurance with risk score {claim.risk_score}/100."
    )
    
    # Add confidence
    descriptions.append(f"Detection confidence: {confidence:.1f}%.")
    
    # Add AI analysis insights
    if claim.ai_analysis and isinstance(claim.ai_analysis, dict):
        reasoning = claim.ai_analysis.get('reasoning', '')
        if reasoning:
            descriptions.append(f"Analysis: {reasoning[:150]}...")
        
        indicators = claim.ai_analysis.get('fraud_indicators', [])
        if indicators and len(indicators) > 0:
            descriptions.append(f"Key indicators: {', '.join(indicators[:3])}.")
    
    # Add amount info
    descriptions.append(f"Claim amount: ₹{claim.amount:,.2f}.")
    
    return " ".join(descriptions)


async def populate_fraud_alerts():
    """Generate fraud alerts for all high-risk claims"""
    async with async_session_maker() as session:
        # Fetch all claims with risk_score >= 40 (Yellow zone and above)
        result = await session.execute(
            text("""
                SELECT id, policy_number, claimant_name, type, amount, status, 
                       risk_score, risk_level, submission_date, ai_analysis
                FROM claims 
                WHERE risk_score >= 40
                ORDER BY risk_score DESC
            """)
        )
        high_risk_claims = result.fetchall()
        
        if not high_risk_claims:
            print("No high-risk claims found in database.")
            return
        
        print(f"\nFound {len(high_risk_claims)} high-risk claims")
        print("Generating fraud alerts...\n")
        
        alerts_created = 0
        
        for claim_row in high_risk_claims:
            # Create a claim-like object
            class ClaimObj:
                def __init__(self, row):
                    self.id = row[0]
                    self.policy_number = row[1]
                    self.claimant_name = row[2]
                    self.type = row[3]
                    self.amount = row[4]
                    self.status = row[5]
                    self.risk_score = row[6]
                    self.risk_level = row[7]
                    self.submission_date = row[8]
                    self.ai_analysis = row[9]
            
            claim = ClaimObj(claim_row)
            
            # Determine severity
            if claim.risk_score >= 80:
                severity = Severity.HIGH
            elif claim.risk_score >= 60:
                severity = Severity.MEDIUM
            else:
                severity = Severity.LOW
            
            # Calculate confidence score
            confidence = calculate_confidence_score(claim.risk_score, claim)
            
            # Determine fraud type
            fraud_type = determine_fraud_type(claim)
            
            # Generate description
            description = generate_alert_description(claim, confidence)
                        # Parse submission_date if it's a string
            if isinstance(claim.submission_date, str):
                try:
                    alert_date = datetime.fromisoformat(claim.submission_date.replace('Z', '+00:00'))
                except (ValueError, AttributeError):
                    alert_date = datetime.utcnow()
            elif isinstance(claim.submission_date, datetime):
                alert_date = claim.submission_date
            else:
                alert_date = datetime.utcnow()
                        # Check if alert already exists for this claim
            existing = await session.execute(
                text("""
                    SELECT id FROM fraud_alerts 
                    WHERE json_extract(related_claims, '$[0]') = :claim_id
                """),
                {"claim_id": claim.id}
            )
            
            if existing.fetchone():
                print(f"  ⊗ Alert already exists for claim {claim.id}")
                continue
            
            # Create fraud alert
            alert = FraudAlert(
                severity=severity,
                type=fraud_type,
                description=description,
                confidence_score=Decimal(str(confidence)),
                related_claims=[claim.id],
                date=alert_date
            )
            
            session.add(alert)
            alerts_created += 1
            
            print(f"  ✓ Created {severity.value} severity alert for claim {claim.id} "
                  f"(Risk: {claim.risk_score}, Confidence: {confidence:.1f}%)")
        
        await session.commit()
        
        print(f"\n{'='*60}")
        print(f"Successfully created {alerts_created} fraud alerts!")
        print(f"{'='*60}")


async def main():
    """Main execution function"""
    print("\n" + "="*60)
    print("Fraud Alert Population Script")
    print("="*60 + "\n")
    
    print("Step 1: Adding confidence_score column...")
    await add_confidence_score_column()
    
    print("\nStep 2: Populating fraud alerts from existing claims...")
    await populate_fraud_alerts()
    
    print("\n✓ Script completed successfully!\n")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\nScript interrupted by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
