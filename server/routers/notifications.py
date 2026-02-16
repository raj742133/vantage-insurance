"""
Notifications router for managing user notifications.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, delete
from typing import List

from database import get_db
from models import User, UserNotification
from dependencies import get_current_user
from pydantic import BaseModel
from datetime import datetime


router = APIRouter(prefix="/notifications", tags=["Notifications"])


class NotificationResponse(BaseModel):
    id: str
    message: str
    is_read: bool
    created_at: datetime
    claim_id: str

    class Config:
        from_attributes = True


@router.get("/", response_model=List[NotificationResponse])
async def get_notifications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Get all notifications for the current user, ordered by most recent first.
    """
    result = await db.execute(
        select(UserNotification)
        .where(UserNotification.user_id == current_user.id)
        .order_by(UserNotification.created_at.desc())
    )
    notifications = result.scalars().all()
    return notifications


@router.delete("/clear-all")
async def clear_all_notifications(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Clear (delete) all notifications for the current user.
    """
    await db.execute(
        delete(UserNotification)
        .where(UserNotification.user_id == current_user.id)
    )
    await db.commit()
    return {"message": "All notifications cleared successfully"}


@router.patch("/{notification_id}/read")
async def mark_notification_as_read(
    notification_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Mark a specific notification as read.
    """
    result = await db.execute(
        select(UserNotification)
        .where(
            and_(
                UserNotification.id == notification_id,
                UserNotification.user_id == current_user.id
            )
        )
    )
    notification = result.scalar_one_or_none()
    
    if not notification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    
    notification.is_read = True
    await db.commit()
    await db.refresh(notification)
    
    return {"message": "Notification marked as read"}
