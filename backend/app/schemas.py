from pydantic import BaseModel, EmailStr, validator, Field
from datetime import datetime
from typing import Optional
from app.models import UserRole, BookingStatus, BookingPurpose
from typing import Dict


# User Schemas
class UserBase(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: EmailStr
    full_name: str = Field(..., min_length=3, max_length=100)
    rank: Optional[str] = None
    unit: Optional[str] = None
    age: Optional[int] = Field(None, ge=18, le=100)

    @validator("username")
    def username_alphanumeric(cls, v):
        # Ensure username contains only letters, numbers, and underscores
        if not v.replace("_", "").isalnum():
            raise ValueError(
                "Username must contain only letters, numbers, and underscores"
            )
        return v

class UserUpdate(BaseModel):
    # all fields optional so user can update any combination
    username: Optional[str] = Field(None, min_length=3, max_length=50)
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    age: Optional[int] = Field(None, gt=0, lt=150)
    password: Optional[str] = Field(None, min_length=8, max_length=72)    
    role: Optional[str] = None  # keep only if admin is allowed to change role


class UserCreate(UserBase):
    # Schema for creating a new user
    password: str = Field(..., min_length=8, max_length=72)
    role: UserRole = UserRole.USER

class AuditStatsResponse(BaseModel):
    total_logs: int
    logs_by_action: Dict[str, int]  # e.g. {"CREATE": 10, "UPDATE": 5}
    logs_by_user: Dict[int, int]    # e.g. {1: 5, 2: 3}

    class Config:
        orm_mode = False

class AuditLogResponse(BaseModel):
    id: int
    user_id: Optional[int] = None
    action: str
    table_name: Optional[str] = None
    record_id: Optional[int] = None
    description: Optional[str] = None
    ip_address: Optional[str] = None
    created_at: str  # or datetime if you already use datetime

    class Config:
        orm_mode = True

class UserResponse(UserBase):
    # Schema for returning user data
    id: int
    role: UserRole
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True  # Allows reading from SQLAlchemy models


class UserLogin(BaseModel):
    # Schema for user login
    username: str
    password: str


# Token Schemas
class Token(BaseModel):
    # Schema for JWT token response
    access_token: str
    token_type: str


class TokenData(BaseModel):
    # Schema for data stored in JWT token
    username: Optional[str] = None
    role: Optional[str] = None


# Booking Schemas
class BookingBase(BaseModel):
    check_in_date: datetime
    check_out_date: datetime
    purpose: BookingPurpose
    room_type: str
    number_of_guests: int = 1
    special_requirements: Optional[str] = None

    @validator("check_out_date")
    def check_dates(cls, v, values):
        # Ensure check-out date is after check-in date
        if "check_in_date" in values and v == values["check_in_date"]:
            raise ValueError("Check-out date must be after check-in date")
        return v


class BookingCreate(BookingBase):
    # Schema for creating a booking
    pass


class BookingUpdate(BaseModel):
    # Schema for updating a booking
    check_in_date: Optional[datetime] = None
    check_out_date: Optional[datetime] = None
    purpose: Optional[BookingPurpose] = None
    room_type: Optional[str] = None
    number_of_guests: Optional[int] = None
    special_requirements: Optional[str] = None


class BookingResponse(BookingBase):
    # Schema for returning booking data
    id: int
    user_id: int
    status: BookingStatus
    mess_secretary_recommendation: Optional[str] = None
    pmc_decision: Optional[str] = None
    rejection_reason: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True


# Workflow Schemas
class MessSecretaryReview(BaseModel):
    # Schema for mess secretary's recommendation
    recommendation: str
    action: str  # "approve" or "reject"


class PMCReview(BaseModel):
    # Schema for PMC's decision
    decision: str
    action: str  # "approve" or "reject"


# Notification Schemas
class NotificationResponse(BaseModel):
    # Schema for returning notification data
    id: int
    message: str
    is_read: bool
    created_at: datetime

    class Config:
        from_attributes = True


# Audit Log Schemas
class AuditLogResponse(BaseModel):
    # Schema for returning audit log data
    id: int
    user_id: Optional[int] = None
    action: str
    table_name: Optional[str] = None
    record_id: Optional[int] = None
    ip_address: Optional[str] = None
    timestamp: datetime

    class Config:
        from_attributes = True
