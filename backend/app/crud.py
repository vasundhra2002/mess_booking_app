from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func
from app import models, schemas
from app.auth import get_password_hash


# User CRUD Operations
def create_user(db: Session, user: schemas.UserCreate):
    # Create a new user in database
    db_user = models.User(
        username=user.username,
        email=user.email,
        hashed_password=get_password_hash(user.password),
        #hashed_password=user.password,
        full_name=user.full_name,
        rank=user.rank,
        unit=user.unit,
        role=user.role,
    )

    # Encrypt age if provided
    if user.age:
        db_user.set_age(user.age)

    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user

def get_user_by_id(db: Session, id: int):
    # Get user by username
    return db.query(models.User).filter(models.User.id == id).first()

def get_user_by_username(db: Session, username: str):
    # Get user by username
    return db.query(models.User).filter(models.User.username == username).first()


def get_user_by_email(db: Session, email: str):
    # Get user by email
    return db.query(models.User).filter(models.User.email == email).first()


def get_users(db: Session, skip: int = 0, limit: int = 100):
    # Get list of users
    return db.query(models.User).offset(skip).limit(limit).all()


# Booking CRUD Operations
def create_booking(db: Session, booking: schemas.BookingCreate, user_id: int):
    # Create a new booking
    db_booking = models.Booking(
        user_id=user_id,
        check_in_date=booking.check_in_date,
        check_out_date=booking.check_out_date,
        purpose=booking.purpose,
        room_type=booking.room_type,
        number_of_guests=booking.number_of_guests,
        special_requirements=booking.special_requirements,
        status=models.BookingStatus.PENDING,
    )

    db.add(db_booking)
    db.commit()
    db.refresh(db_booking)
    return db_booking


def get_booking(db: Session, booking_id: int):
    # Get booking by ID
    return db.query(models.Booking).filter(models.Booking.id == booking_id).first()


def get_bookings(db: Session, skip: int = 0, limit: int = 100):
    # Get list of all bookings
    return db.query(models.Booking).offset(skip).limit(limit).all()


def get_user_bookings(db: Session, user_id: int):
    # Get bookings for a specific user
    return db.query(models.Booking).filter(models.Booking.user_id == user_id).all()


def update_booking(db: Session, booking_id: int, booking_update: schemas.BookingUpdate):
    # Update booking details
    db_booking = get_booking(db, booking_id)
    if not db_booking:
        return None

    # Update only provided fields
    update_data = booking_update.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_booking, key, value)

    db.commit()
    db.refresh(db_booking)
    return db_booking


def delete_booking(db: Session, booking_id: int):
    # Delete a booking
    db_booking = get_booking(db, booking_id)
    if db_booking:
        db.delete(db_booking)
        db.commit()
        return True
    return False


# Workflow Operations
def mess_secretary_review_booking(
    db: Session,
    booking_id: int,
    review: schemas.MessSecretaryReview,
):
    # Mess secretary reviews a booking
    db_booking = get_booking(db, booking_id)
    if not db_booking:
        return None

    db_booking.mess_secretary_recommendation = review.recommendation
    db_booking.mess_secretary_reviewed_at = datetime.utcnow()

    if review.action == "approve":
        db_booking.status = models.BookingStatus.PMC_REVIEW
    else:
        db_booking.status = models.BookingStatus.REJECTED
        db_booking.rejection_reason = review.recommendation

    db.commit()
    db.refresh(db_booking)
    return db_booking



def get_user_audit_logs(
    db: Session,
    user_id: int,
    skip: int = 0,
    limit: int = 100,
):
    """
    Return paginated audit logs for a specific user.
    """
    return (
        db.query(models.AuditLog)
        .filter(models.AuditLog.user_id == user_id)
        .offset(skip)
        .limit(limit)
        .all()
    )



def get_booking_audit_logs(
    db: Session,
    booking_id: int,
):
    """
    Get all audit logs related to a specific booking record.
    Assumes AuditLog.table_name == "bookings" and record_id stores booking_id.
    """
    return (
        db.query(models.AuditLog)
        .filter(
            models.AuditLog.table_name == "bookings",
            models.AuditLog.record_id == booking_id,
        )
        .order_by(models.AuditLog.timestamp.desc())
        .all()
    )






def get_audit_stats(
    db: Session,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
):
    """
    Return high-level statistics about audit logs:
    - total_logs
    - logs_by_action: {action: count}
    - logs_by_user: {user_id: count}
    """
    query = db.query(models.AuditLog)

    if start_date is not None:
        query = query.filter(models.AuditLog.created_at >= start_date)
    if end_date is not None:
        query = query.filter(models.AuditLog.created_at <= end_date)

    # Total logs
    total_logs = query.count()

    # Group by action
    action_rows = (
        db.query(models.AuditLog.action, func.count(models.AuditLog.id))
        .filter(
            models.AuditLog.created_at >= start_date if start_date else True,
            models.AuditLog.created_at <= end_date if end_date else True,
        )
        .group_by(models.AuditLog.action)
        .all()
    )
    logs_by_action = {action: count for action, count in action_rows}

    # Group by user_id
    user_rows = (
        db.query(models.AuditLog.user_id, func.count(models.AuditLog.id))
        .filter(
            models.AuditLog.created_at >= start_date if start_date else True,
            models.AuditLog.created_at <= end_date if end_date else True,
        )
        .group_by(models.AuditLog.user_id)
        .all()
    )
    logs_by_user = {user_id: count for user_id, count in user_rows if user_id is not None}

    return {
        "total_logs": total_logs,
        "logs_by_action": logs_by_action,
        "logs_by_user": logs_by_user,
    }


def pmc_review_booking(
    db: Session,
    booking_id: int,
    review: schemas.PMCReview,
):
    # PMC reviews a booking
    db_booking = get_booking(db, booking_id)
    if not db_booking:
        return None

    db_booking.pmc_decision = review.decision
    db_booking.pmc_reviewed_at = datetime.utcnow()

    if review.action == "approve":
        db_booking.status = models.BookingStatus.APPROVED
    else:
        db_booking.status = models.BookingStatus.REJECTED
        db_booking.rejection_reason = review.decision

    db.commit()
    db.refresh(db_booking)
    return db_booking


# Notification CRUD Operations
def create_notification(db: Session, user_id: int, message: str):
    # Create a notification for a user
    db_notification = models.Notification(
        user_id=user_id,
        message=message,
    )

    db.add(db_notification)
    db.commit()
    db.refresh(db_notification)
    return db_notification


def get_user_notifications(db: Session, user_id: int):
    # Get all notifications for a user
    return (
        db.query(models.Notification)
        .filter(models.Notification.user_id == user_id)
        .order_by(models.Notification.created_at.desc())
        .all()
    )


def mark_notification_read(db: Session, notification_id: int):
    # Mark a notification as read
    notification = (
        db.query(models.Notification)
        .filter(models.Notification.id == notification_id)
        .first()
    )
    if notification:
        notification.is_read = True
        db.commit()
    return notification


# Audit Log Operations
def create_audit_log(
    db: Session,
    user_id: int,
    action: str,
    table_name: str = None,
    record_id: int = None,
    old_values: str = None,
    new_values: str = None,
    ip_address: str = None,
    user_agent: str = None,
    description: str = None
):
    # Create an audit log entry
    db_audit = models.AuditLog(
        user_id=user_id,
        action=action,
        table_name=table_name,
        record_id=record_id,
        old_values=old_values,
        new_values=new_values,
        ip_address=ip_address,
        user_agent=user_agent,
    )

    db.add(db_audit)
    db.commit()
    return db_audit


def get_audit_logs(db: Session, skip: int = 0, limit: int = 100):
    # Get all audit logs
    return (
        db.query(models.AuditLog)
        .order_by(models.AuditLog.timestamp.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
