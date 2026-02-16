"""
Policy Management API Router
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
import uuid
from datetime import datetime

from database import get_db
from models import Policy, User
from schemas import PolicyCreate, PolicyResponse
from dependencies import get_current_user

router = APIRouter(prefix="/policies", tags=["policies"])


def generate_policy_number() -> str:
    """Generate unique policy number in format POL-YYYY-XXX"""
    year = datetime.now().year
    random_suffix = str(uuid.uuid4())[:3].upper()
    return f"POL-{year}-{random_suffix}"


@router.get("", response_model=List[PolicyResponse])
async def get_user_policies(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all policies for the authenticated user. Admins see all policies."""
    from models import UserRole
    
    print(f"[DEBUG POLICIES] User: {current_user.email}, Role: {current_user.role}, Is Admin: {current_user.role == UserRole.ADMIN}")
    
    if current_user.role == UserRole.ADMIN:
        # Admin sees ALL policies across all users
        print(f"[DEBUG POLICIES] Admin user - fetching all policies")
        result = await db.execute(select(Policy))
    else:
        # Regular users see only their own policies
        print(f"[DEBUG POLICIES] Regular user - filtering by user_id: {current_user.id}")
        result = await db.execute(
            select(Policy).where(Policy.user_id == current_user.id)
        )
    policies = result.scalars().all()
    print(f"[DEBUG POLICIES] Fetched {len(policies)} policies for user {current_user.email}")
    return policies


@router.post("", response_model=PolicyResponse)
async def create_policy(
    policy_data: PolicyCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new policy for the authenticated user"""
    from models import PolicyStatus, Claim, ClaimStatus
    from sqlalchemy import or_, and_
    
    # Check ALL active policies for this user+category
    # Expire any policies with final-state claims to allow new purchase
    existing_policies_result = await db.execute(
        select(Policy).where(
            Policy.user_id == current_user.id,
            Policy.category == policy_data.category,
            Policy.status == PolicyStatus.ACTIVE
        )
    )
    existing_policies = existing_policies_result.scalars().all()
    
    if existing_policies:
        # Check each policy for final-state claims
        policies_to_expire = []
        policies_blocking = []
        
        for policy in existing_policies:
            claims_result = await db.execute(
                select(Claim).where(Claim.policy_number == policy.policy_number)
            )
            policy_claims = claims_result.scalars().all()
            
            # If policy has claims in final states, mark for expiration
            if policy_claims and any(c.status in [ClaimStatus.APPROVED, ClaimStatus.PAID, ClaimStatus.REJECTED] for c in policy_claims):
                policies_to_expire.append(policy)
            else:
                # Policy has no claims or only in-progress claims - blocks new purchase
                policies_blocking.append(policy)
        
        # Expire all policies with final-state claims
        for policy in policies_to_expire:
            policy.status = PolicyStatus.EXPIRED
        
        if policies_to_expire:
            await db.commit()
        
        # If there are still active policies without final-state claims, block
        if policies_blocking:
            raise HTTPException(
                status_code=400,
                detail=f"You already have an active {policy_data.category} policy (Policy #{policies_blocking[0].policy_number}). You can purchase a new policy after your current claim is processed."
            )
    
    # Generate policy number
    policy_number = generate_policy_number()
    
    # Calculate expiry date (default 1 year from now)
    if policy_data.expiry_date:
        # Assuming ISO format YYYY-MM-DD
        expiry_date = datetime.strptime(policy_data.expiry_date, "%Y-%m-%d").date()
    else:
        expiry_date = datetime.now().date().replace(year=datetime.now().year + 1)

    # Create policy with ACTIVE status (immediately available for claims)
    from models import PolicyStatus
    
    new_policy = Policy(
        id=str(uuid.uuid4()),
        user_id=current_user.id,
        policy_number=policy_number,
        category=policy_data.category,
        title=policy_data.title,
        coverage_amount=policy_data.coverage_amount,
        premium=policy_data.premium,
        expiry_date=expiry_date,
        status=PolicyStatus.ACTIVE,  # All new policies are immediately active
        features=policy_data.features or []
    )
    
    db.add(new_policy)
    await db.commit()
    await db.refresh(new_policy)
    
    return new_policy


@router.get("/{policy_id}", response_model=PolicyResponse)
async def get_policy(
    policy_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get a specific policy by ID. Admins can view any policy."""
    from models import UserRole
    
    if current_user.role == UserRole.ADMIN:
        result = await db.execute(
            select(Policy).where(Policy.id == policy_id)
        )
    else:
        result = await db.execute(
            select(Policy).where(
                Policy.id == policy_id,
                Policy.user_id == current_user.id
            )
        )
    policy = result.scalar_one_or_none()
    
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    
    return policy


@router.patch("/{policy_id}/status")
async def update_policy_status(
    policy_id: str,
    status: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Update policy status (Admin only).
    Allowed status values: Active, Expired, Pending, Cancelled
    """
    from models import UserRole, PolicyStatus
    
    # Only admins can update policy status
    if current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=403,
            detail="Only administrators can update policy status"
        )
    
    # Validate status
    try:
        new_status = PolicyStatus(status)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid status. Must be one of: {', '.join([s.value for s in PolicyStatus])}"
        )
    
    # Get policy
    result = await db.execute(select(Policy).where(Policy.id == policy_id))
    policy = result.scalar_one_or_none()
    
    if not policy:
        raise HTTPException(status_code=404, detail="Policy not found")
    
    # Update status
    old_status = policy.status
    policy.status = new_status
    await db.commit()
    await db.refresh(policy)
    
    return {
        "message": f"Policy status updated from {old_status} to {new_status}",
        "policy": policy
    }
