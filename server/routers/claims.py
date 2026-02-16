"""
Claims management routes for the insurance application.
"""

import logging
from datetime import datetime
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, extract, and_
import io
from sqlalchemy.orm import selectinload

from database import get_db
from models import Claim, Policy, User, ClaimStatus, RiskLevel, Document, DocumentType, UserRole, DocumentCategory
from schemas import (
    ClaimCreate, ClaimResponse, ClaimStatusUpdate, DocumentResponse, DocumentUpload
)
from dependencies import get_current_user

logger = logging.getLogger("claims_router")

router = APIRouter()


def generate_claim_id(year: int, sequence: int) -> str:
    """
    Generate a custom claim ID in the format CLM-{Year}-{Sequence}.
    
    Args:
        year: Current year
        sequence: Sequential number for the year
        
    Returns:
        Formatted claim ID (e.g., 'CLM-2026-001')
    """
    return f"CLM-{year}-{sequence:03d}"


async def get_next_claim_sequence(db: AsyncSession, year: int) -> int:
    """
    Get the next sequential number for claims in the given year.
    
    Args:
        db: Database session
        year: Year to get sequence for
        
    Returns:
        Next sequence number
    """
    # Count claims in the current year
    result = await db.execute(
        select(func.count(Claim.id)).where(
            extract('year', Claim.submission_date) == year
        )
    )
    count = result.scalar() or 0
    return count + 1


def calculate_risk_score(claim_data: ClaimCreate) -> tuple[int, RiskLevel]:
    """
    Calculate risk score and level for a claim.
    This is a placeholder implementation - should be replaced with actual ML model.
    
    Args:
        claim_data: Claim creation data
        
    Returns:
        Tuple of (risk_score, risk_level)
    """
    # Placeholder logic - in production, use ML model
    score = 50  # Default medium risk
    
    # Adjust based on amount
    if claim_data.amount > 100000:
        score += 20
    elif claim_data.amount > 50000:
        score += 10
    
    # Adjust based on claim type
    if claim_data.type.lower() == "life":
        score += 15
    
    # Determine risk level
    if score >= 75:
        level = RiskLevel.CRITICAL
    elif score >= 60:
        level = RiskLevel.HIGH
    elif score >= 40:
        level = RiskLevel.MEDIUM
    else:
        level = RiskLevel.LOW
    
    return min(score, 100), level


@router.get("/", response_model=list[ClaimResponse])
async def get_claims(
    status: Optional[str] = Query(None, description="Filter by claim status"),
    min_risk_score: Optional[int] = Query(None, description="Filter by minimum risk score"),
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum number of records to return"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get a list of claims with optional filtering.
    
    - **status**: Filter by claim status (optional)
    - **min_risk_score**: Filter by minimum risk score (optional)
    - **skip**: Pagination offset
    - **limit**: Maximum number of results
    """
    # Build query
    query = select(Claim).options(selectinload(Claim.documents))
    
    # Debug logging
    print(f"[DEBUG] User: {current_user.email}, Role: {current_user.role}, Is Admin: {current_user.role == UserRole.ADMIN}")
    
    # Apply filters
    if status:
        try:
            status_enum = ClaimStatus(status)
            query = query.where(Claim.status == status_enum)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid status: {status}"
            )
    
    if min_risk_score is not None:
        query = query.where(Claim.risk_score >= min_risk_score)
    
    # Apply user filtering (non-admins see only their own claims)
    if current_user.role != UserRole.ADMIN:
        print(f"[DEBUG] Applying user filter for user_id: {current_user.id}")
        query = query.join(Policy).where(Policy.user_id == current_user.id)
    else:
        print(f"[DEBUG] Admin user - no filtering applied")
    
    # Apply pagination
    query = query.offset(skip).limit(limit)
    
    # Execute query
    result = await db.execute(query)
    claims = result.scalars().all()
    
    print(f"[DEBUG] Fetched {len(claims)} claims for user {current_user.email}")
    if claims:
        c = claims[0]
        print(f"[DEBUG] First claim: id={c.id}, claimant_name={c.claimant_name}, status={c.status}")
    
    return claims


@router.post("/", response_model=ClaimResponse, status_code=status.HTTP_201_CREATED)
async def create_claim(
    claim_data: ClaimCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Create a new claim.
    
    Generates a custom claim ID in the format CLM-{Year}-{Sequence}.
    Accepts nested JSON objects for type-specific information.
    """
    print(f"[DEBUG] Creating claim for policy: {claim_data.policy_number}")
    print(f"[DEBUG] Claimant: {claim_data.claimant_name}, Type: {claim_data.type}, Amount: {claim_data.amount}")
    
    # Verify policy exists
    result = await db.execute(
        select(Policy).where(Policy.policy_number == claim_data.policy_number)
    )
    policy = result.scalar_one_or_none()
    
    if not policy:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Policy {claim_data.policy_number} not found"
        )
    
    # Verify policy ownership
    if current_user.role != UserRole.ADMIN and policy.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to create a claim for this policy"
        )
    
    # Check for existing claims on this policy
    # One policy = one claim lifecycle. Once a claim exists, the policy is used.
    # Users must purchase a new policy to file additional claims.
    existing_claim_result = await db.execute(
        select(Claim).where(Claim.policy_number == claim_data.policy_number)
    )
    existing_claim = existing_claim_result.scalar_one_or_none()
    
    if existing_claim:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"This policy already has a claim ({existing_claim.id}). Each policy can only have one claim. Please purchase a new policy to file additional claims."
        )
    
    # Generate claim ID
    current_year = datetime.utcnow().year
    sequence = await get_next_claim_sequence(db, current_year)
    claim_id = generate_claim_id(current_year, sequence)
    
    # Prepare polymorphic data (before risk scoring so ML can use it)
    polymorphic_data = {}
    if claim_data.vehicle_info:
        polymorphic_data["vehicleInfo"] = claim_data.vehicle_info.model_dump()
    if claim_data.health_info:
        polymorphic_data["healthInfo"] = claim_data.health_info.model_dump()
    if claim_data.life_info:
        polymorphic_data["lifeInfo"] = claim_data.life_info.model_dump()
    if claim_data.property_info:
        polymorphic_data["propertyInfo"] = claim_data.property_info.model_dump()
    if claim_data.itemized_loss:
        polymorphic_data["itemizedLoss"] = [item.model_dump() for item in claim_data.itemized_loss]

    # ── ML-based risk scoring (quick path, no reasoning) ─────────────
    try:
        from services.ai_service import quick_risk_score as _quick_score

        # Flatten nested poly for ML feature extraction
        flat_poly = {}
        for v in (polymorphic_data or {}).values():
            if isinstance(v, dict):
                flat_poly.update(v)

        # Count prior claims on this policy
        prior_result = await db.execute(
            select(func.count()).select_from(Claim).where(
                Claim.policy_number == claim_data.policy_number
            )
        )
        prior_claims_count = prior_result.scalar() or 0

        incident_date = (
            flat_poly.get("incidentDate") or flat_poly.get("incident_date")
            or flat_poly.get("admissionDate") or flat_poly.get("dateOfDeath")
            or flat_poly.get("time")
        )
        has_witnesses = bool(
            flat_poly.get("has_witnesses") or flat_poly.get("policeReportFiled")
            or flat_poly.get("fireDeptInvolved")
        )

        ml_claim_data = {
            "id": claim_id,
            "policy_number": claim_data.policy_number,
            "claimant_name": claim_data.claimant_name,
            "type": claim_data.type,
            "amount": float(claim_data.amount),
            "description": claim_data.description or "",
            "submission_date": datetime.utcnow().isoformat(),
            "polymorphic_data": polymorphic_data,
            "prior_claims_count": prior_claims_count,
            "policy_start_date": policy.created_at.isoformat() if policy.created_at else None,
            "incident_date": incident_date,
            "has_witnesses": has_witnesses,
            "coverage_amount": float(policy.coverage_amount) if policy.coverage_amount else None,
        }
        ml_result = await _quick_score(ml_claim_data)
        risk_score = ml_result["risk_score"]
        _level_map = {
            "Low": RiskLevel.LOW, "Medium": RiskLevel.MEDIUM,
            "High": RiskLevel.HIGH, "Critical": RiskLevel.CRITICAL,
        }
        risk_level = _level_map.get(ml_result["risk_level"], RiskLevel.MEDIUM)
        
        # Store the full AI analysis for immediate display
        ai_analysis_data = {
            "score": risk_score,
            "reasoning": ml_result.get("reasoning", ""),
            "recommendations": ml_result.get("recommendations", ""),
            "fraud_indicators": ml_result.get("fraud_indicators", []),
            "cross_verification": ml_result.get("cross_verification", {}),
        }
        print(f"[ML] Quick-score at submission for {claim_id}: score={risk_score}, level={risk_level}")
    except Exception as e:
        print(f"[WARN] ML quick-score failed at submission: {e}, using fallback")
        risk_score, risk_level = calculate_risk_score(claim_data)
        ai_analysis_data = None
    
    # ALL claims must be manually reviewed by admin before approval
    # Determine initial status based on risk score for admin prioritization:
    # High risk (60+): Set to Flagged for urgent investigation
    # Medium/Low risk (<60): Set to In Review for standard processing
    # No claim should start as "New" - all require admin review
    if risk_score >= 60:
        initial_status = ClaimStatus.FLAGGED
    else:
        # All claims default to IN_REVIEW requiring mandatory admin approval
        initial_status = ClaimStatus.IN_REVIEW
    
    # Create claim
    new_claim = Claim(
        id=claim_id,
        policy_number=claim_data.policy_number,
        claimant_name=claim_data.claimant_name,
        type=claim_data.type,
        amount=claim_data.amount,
        description=claim_data.description,
        status=initial_status,
        risk_score=risk_score,
        risk_level=risk_level,
        polymorphic_data=polymorphic_data if polymorphic_data else None,
        ai_analysis=ai_analysis_data,
        ip_address=claim_data.ip_address,
        phone_number=claim_data.phone_number,
        device_fingerprint=claim_data.device_fingerprint,
    )
    
    db.add(new_claim)
    await db.commit()
    await db.refresh(new_claim, attribute_names=['documents'])
    
    # Generate fraud alert if risk score is high enough
    try:
        from services.fraud_alert_service import generate_fraud_alert
        await generate_fraud_alert(db, new_claim, ai_analysis_data)
    except Exception as e:
        print(f"[WARN] Failed to generate fraud alert: {e}")
    
    print(f"[DEBUG] Claim created successfully: {new_claim.id}")
    print(f"[DEBUG] Returning claim - status: {new_claim.status}, claimant_name: {new_claim.claimant_name}")
    
    return new_claim


@router.get("/{claim_id}", response_model=ClaimResponse)
async def get_claim(
    claim_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get detailed information about a specific claim.
    
    Includes all claim details and associated documents.
    """
    if current_user.role != UserRole.ADMIN:
        result = await db.execute(
            select(Claim)
            .options(selectinload(Claim.documents))
            .join(Policy)
            .where(
                and_(
                    Claim.id == claim_id,
                    Policy.user_id == current_user.id
                )
            )
        )
    else:
        result = await db.execute(
            select(Claim)
            .options(selectinload(Claim.documents))
            .where(Claim.id == claim_id)
        )
    claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Claim {claim_id} not found"
        )
    
    return claim


@router.patch("/{claim_id}/status", response_model=ClaimResponse)
async def update_claim_status(
    claim_id: str,
    status_update: ClaimStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Update the status of a claim.
    
    **ADMIN ONLY** - Only administrators can approve/reject claims.
    
    - **status**: New status value (New, In Review, Approved, Rejected, Flagged, Paid)
    """
    # SECURITY: Only admins can update claim status
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only administrators can approve or reject claims"
        )
    
    # Get claim with policy relationship
    result = await db.execute(
        select(Claim)
        .options(selectinload(Claim.documents), selectinload(Claim.policy))
        .where(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Claim {claim_id} not found"
        )
    
    # Validate status
    try:
        new_status = ClaimStatus(status_update.status)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status: {status_update.status}"
        )
    
    # Store old status for notification logic
    old_status = claim.status
    
    # Update status
    claim.status = new_status
    
    # Create notification for policy holder when status changes to Approved or Rejected
    from models import UserNotification
    if new_status in [ClaimStatus.APPROVED, ClaimStatus.REJECTED] and old_status != new_status:
        # Get policy owner's user_id
        policy_owner_id = claim.policy.user_id
        
        # Create appropriate notification message
        if new_status == ClaimStatus.APPROVED:
            message = f"Great news! Your claim #{claim.id} for {claim.type} insurance has been approved for ₹{claim.amount:,.0f}."
        else:  # REJECTED
            message = f"Your claim #{claim.id} for {claim.type} insurance has been rejected. Please contact support for details."
        
        # Create notification record
        notification = UserNotification(
            user_id=policy_owner_id,
            claim_id=claim.id,
            message=message,
            is_read=False
        )
        db.add(notification)
    
    await db.commit()
    await db.refresh(claim)
    
    return claim


# Document upload endpoints
@router.post("/{claim_id}/documents", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
async def upload_document(
    claim_id: str,
    file: UploadFile = File(...),
    document_type: str = Query(..., description="Type of document (e.g., 'Police Report', 'Medical Bills')"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Upload a PDF document for a claim.
    
    - **claim_id**: ID of the claim to attach document to
    - **file**: PDF file to upload
    - **document_type**: Type/category of the document
    """
    # Fetch claim with policy and user eagerly loaded
    result = await db.execute(
        select(Claim)
        .options(selectinload(Claim.policy).selectinload(Policy.user))
        .where(Claim.id == claim_id)
    )
    claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Claim {claim_id} not found in DB lookup"
        )

    # Verify ownership
    if current_user.role != UserRole.ADMIN:
        if not claim.policy or claim.policy.user_id != current_user.id:
            debug_info = f"User: {current_user.id}, Policy Owner: {claim.policy.user_id if claim.policy else 'None'}, Policy: {claim.policy_number}"
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Claim {claim_id} ownership check failed: {debug_info}"
            )
        
        # Validate file type
        if not file.content_type or file.content_type != "application/pdf":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Only PDF files are allowed"
            )
        
        # Read file data
        file_data = await file.read()
        file_size_bytes = len(file_data)
        
        # Validate file size (max 10MB)
        max_size = 10 * 1024 * 1024  # 10MB
        if file_size_bytes > max_size:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"File size exceeds maximum allowed size of {max_size / (1024 * 1024)}MB"
            )
        
        # Format file size for display
        if file_size_bytes < 1024:
            size_str = f"{file_size_bytes} B"
        elif file_size_bytes < 1024 * 1024:
            size_str = f"{file_size_bytes / 1024:.1f} KB"
        else:
            size_str = f"{file_size_bytes / (1024 * 1024):.1f} MB"
        
        # Map frontend document types to backend categories
        category_map = {
            "incidentReport": DocumentCategory.LEGAL,
            "medicalReport": DocumentCategory.MEDICAL,
            "damagePhotos": DocumentCategory.EVIDENCE,
            "witnessStatement": DocumentCategory.LEGAL, 
            "repairEstimate": DocumentCategory.FINANCIAL,
            "otherDocs": DocumentCategory.OTHER,
            "policeReport": DocumentCategory.LEGAL,
            "medicalBills": DocumentCategory.FINANCIAL
        }
        
        # Determine category (case-insensitive fallback)
        doc_category = category_map.get(document_type)
        if not doc_category:
            # Try to match by value
            try:
                doc_category = DocumentCategory(document_type)
            except ValueError:
                # Default to OTHER
                doc_category = DocumentCategory.OTHER

        # Create document record
        document = Document(
            claim_id=claim_id,
            name=file.filename or "document.pdf",
            type=DocumentType.PDF,
            url="",  # Empty string for uploaded files
            size=size_str,
            file_size_bytes=file_size_bytes,
            file_data=file_data,
            content_type=file.content_type,
            category=doc_category,
            date=datetime.utcnow(),
            # Direct mapping
            user_id=claim.policy.user_id if claim.policy else None,
            user_email=claim.policy.user.email if claim.policy and claim.policy.user else None,
            policy_number=claim.policy_number
        )
        
        db.add(document)
        await db.commit()
        await db.refresh(document)
        
        return document


@router.get("/{claim_id}/documents", response_model=List[DocumentResponse])
async def get_claim_documents(
    claim_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all documents for a specific claim.
    
    - **claim_id**: ID of the claim
    """
    # Verify claim exists
    if current_user.role != UserRole.ADMIN:
        result = await db.execute(
            select(Claim)
            .join(Policy)
            .where(
                and_(
                    Claim.id == claim_id,
                    Policy.user_id == current_user.id
                )
            )
        )
    else:
        result = await db.execute(
            select(Claim).where(Claim.id == claim_id)
        )
    claim = result.scalar_one_or_none()
    
    if not claim:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Claim {claim_id} not found"
        )
    
    # Get all documents for this claim
    result = await db.execute(
        select(Document).where(Document.claim_id == claim_id).order_by(Document.created_at.desc())
    )
    documents = result.scalars().all()
    
    return documents


@router.get("/documents/{document_id}")
async def download_document(
    document_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Download a specific document by ID.
    
    Returns the PDF file as a binary response.
    """
    # Get document
    if current_user.role != UserRole.ADMIN:
        result = await db.execute(
            select(Document)
            .join(Claim)
            .join(Policy)
            .where(
                and_(
                    Document.id == document_id,
                    Policy.user_id == current_user.id
                )
            )
        )
    else:
        result = await db.execute(
            select(Document).where(Document.id == document_id)
        )
    document = result.scalar_one_or_none()
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document {document_id} not found"
        )
    
    if not document.file_data:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document file data not found"
        )
    
    # Return file as response
    return Response(
        content=document.file_data,
        media_type=document.content_type or "application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{document.name}"'
        }
    )
