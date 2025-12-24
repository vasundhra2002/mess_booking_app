from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import schemas, crud, models
from app.database import get_db
from app.auth import get_current_active_user
from app.dependencies import RoleChecker

router = APIRouter(prefix="/api/bookings", tags=["bookings"])


@router.post(
    "/",
    response_model=schemas.BookingResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_booking(
    booking: schemas.BookingCreate,
    current_user: models.User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Create a new booking.

    Any authenticated user can create a booking.
    """
    # Create booking
    db_booking = crud.create_booking(db=db, booking=booking, user_id=current_user.id)

    # Create notification for mess secretary
    mess_secretaries = (
        db.query(models.User)
        .filter(models.User.role == models.UserRole.MESS_SECRETARY)
        .all()
    )
    for secretary in mess_secretaries:
        crud.create_notification(
            db=db,
            user_id=secretary.id,
            message=f"New booking request from {current_user.full_name}",
        )

    # Create audit log
    crud.create_audit_log(
        db=db,
        user_id=current_user.id,
        action="CREATE",
        table_name="bookings",
        record_id=db_booking.id,
    )

    return db_booking


@router.get("/", response_model=List[schemas.BookingResponse])
def get_bookings(
    skip: int = 0,
    limit: int = 100,
    current_user: models.User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Get bookings.

    Regular users see only their bookings.
    Admin/Mess Secretary/PMC see all bookings.
    """
    if current_user.role == models.UserRole.USER:
        # Regular users see only their bookings
        return crud.get_user_bookings(db=db, user_id=current_user.id)
    else:
        # Admin and other roles see all bookings
        return crud.get_bookings(db=db, skip=skip, limit=limit)


@router.get("/{booking_id}", response_model=schemas.BookingResponse)
def get_booking(
    booking_id: int,
    current_user: models.User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Get a specific booking by ID.
    """
    db_booking = crud.get_booking(db=db, booking_id=booking_id)
    if not db_booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found",
        )

    # Check if user has permission to view this booking
    if (
        current_user.role == models.UserRole.USER
        and db_booking.user_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to view this booking",
        )

    return db_booking


@router.put("/{booking_id}", response_model=schemas.BookingResponse)
def update_booking(
    booking_id: int,
    booking_update: schemas.BookingUpdate,
    current_user: models.User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Update a booking.

    Only the booking owner can update their booking.
    """
    db_booking = crud.get_booking(db=db, booking_id=booking_id)
    if not db_booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found",
        )

    # Check if user owns this booking
    if db_booking.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to update this booking",
        )

    # Update booking
    updated_booking = crud.update_booking(
        db=db,
        booking_id=booking_id,
        booking_update=booking_update,
    )

    # Create audit log
    crud.create_audit_log(
        db=db,
        user_id=current_user.id,
        action="UPDATE",
        table_name="bookings",
        record_id=booking_id,
    )

    return updated_booking


@router.delete("/{booking_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_booking(
    booking_id: int,
    current_user: models.User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
):
    """
    Delete a booking.

    Only the booking owner or admin can delete.
    """
    db_booking = crud.get_booking(db=db, booking_id=booking_id)
    if not db_booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found",
        )

    # Check permission
    if (
        current_user.role != models.UserRole.ADMIN
        and db_booking.user_id != current_user.id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this booking",
        )

    # Delete booking
    crud.delete_booking(db=db, booking_id=booking_id)

    # Create audit log
    crud.create_audit_log(
        db=db,
        user_id=current_user.id,
        action="DELETE",
        table_name="bookings",
        record_id=booking_id,
    )

    return None


# ============================================================================
# WORKFLOW ENDPOINTS - Multi-stage approval process
# ============================================================================


@router.post(
    "/{booking_id}/mess-secretary-review",
    response_model=schemas.BookingResponse,
)
def mess_secretary_review(
    booking_id: int,
    review: schemas.MessSecretaryReview,
    current_user: models.User = Depends(RoleChecker(["mess_secretary", "admin"])),
    db: Session = Depends(get_db),
):
    """
    Mess secretary reviews and recommends on a booking.

    Only mess secretary or admin can access.
    """
    updated_booking = crud.mess_secretary_review_booking(
        db=db,
        booking_id=booking_id,
        review=review,
    )

    if not updated_booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found",
        )

    # Notify PMC
    pmcs = (
        db.query(models.User)
        .filter(models.User.role == models.UserRole.PMC)
        .all()
    )
    for pmc in pmcs:
        crud.create_notification(
            db=db,
            user_id=pmc.id,
            message=f"Booking #{booking_id} has been reviewed by Mess Secretary",
        )

    # Notify user
    crud.create_notification(
        db=db,
        user_id=updated_booking.user_id,
        message=f"Your booking #{booking_id} has been reviewed by Mess Secretary",
    )

    # Create audit log
    crud.create_audit_log(
        db=db,
        user_id=current_user.id,
        action="MESS_SECRETARY_REVIEW",
        table_name="bookings",
        record_id=booking_id,
        description=f"Mess Secretary review: {review.action}",
    )

    return updated_booking


@router.post(
    "/{booking_id}/pmc-review",
    response_model=schemas.BookingResponse,
)
def pmc_review(
    booking_id: int,
    review: schemas.PMCReview,
    current_user: models.User = Depends(RoleChecker(["pmc", "admin"])),
    db: Session = Depends(get_db),
):
    """
    PMC makes final decision on a booking.

    Only PMC or admin can access.
    """
    updated_booking = crud.pmc_review_booking(
        db=db,
        booking_id=booking_id,
        review=review,
    )

    if not updated_booking:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Booking not found",
        )

    # Notify user
    status_msg = "approved" if review.action == "approve" else "rejected"
    crud.create_notification(
        db=db,
        user_id=updated_booking.user_id,
        message=f"Your booking #{booking_id} has been {status_msg}",
    )

    # Create audit log
    crud.create_audit_log(
        db=db,
        user_id=current_user.id,
        action="PMC_REVIEW",
        table_name="bookings",
        record_id=booking_id,
        description=f"PMC final decision: {review.action}",
    )

    return updated_booking
