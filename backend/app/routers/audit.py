from datetime import datetime
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import schemas, crud, models
from app.database import get_db
from app.auth import get_current_active_user

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("/", response_model=List[schemas.AuditLogResponse])
def get_audit_logs(
    skip: int = 0,
    limit: int = 100,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    user_id: Optional[int] = None,
    action: Optional[str] = None,
    current_user: models.User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Get audit logs.
    Admin and PMC can view all audit logs.
    """
    if current_user.role not in [models.UserRole.ADMIN, models.UserRole.PMC]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin or PMC access only",
        )

    logs = crud.get_audit_logs(
        db=db,
        skip=skip,
        limit=limit,
        # start_date=start_date,
        # end_date=end_date,
        # user_id=user_id,
        # action=action,
    )
    return logs


@router.get("/users/{user_id}", response_model=List[schemas.AuditLogResponse])
def get_user_audit_logs(
    user_id: int,
    skip: int = 0,
    limit: int = 100,
    current_user: models.User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Get audit logs for a specific user.
    Admin/PMC can view any; a user can view own logs.e
    """

    
    target = crud.get_user_by_id(db=db, id=user_id)
    if not target:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found",
        )

    if current_user.role not in [models.UserRole.ADMIN, models.UserRole.PMC] and current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this user's audit logs",
        )

    logs = crud.get_user_audit_logs(db=db, user_id=user_id, skip=skip, limit=limit)
    return logs


@router.get("/bookings/{booking_id}", response_model=List[schemas.AuditLogResponse])
def get_booking_audit_logs(
    booking_id: int,
    current_user: models.User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Get audit logs for a specific booking.
    Admin / PMC / Mess Secretary / booking owner can view.
    """
    booking = crud.get_booking(db=db, booking_id=booking_id)
    if not booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found",
        )

    allowed_roles = [
        models.UserRole.ADMIN,
        models.UserRole.PMC,
        models.UserRole.MESS_SECRETARY,
    ]
    if current_user.role not in allowed_roles and booking.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this booking's audit logs",
        )

    logs = crud.get_booking_audit_logs(db=db, booking_id=booking_id)
    return logs


@router.get("/stats", response_model=schemas.AuditStatsResponse)
def get_audit_stats(
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    current_user: models.User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Get high-level audit statistics for dashboard.
    Admin and PMC only.
    """
    if current_user.role not in [models.UserRole.ADMIN, models.UserRole.PMC]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin or PMC access only",
        )

    stats = crud.get_audit_stats(db=db, start_date=start_date, end_date=end_date)
    return stats
