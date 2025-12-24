from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Text, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
from cryptography.fernet import Fernet
import os
from dotenv import load_dotenv
import enum

load_dotenv()
# Get encryption key for age column
ENCRYPTION_KEY = os.getenv("ENCRYPTION_KEY").encode()
cipher_suite = Fernet(ENCRYPTION_KEY)

# Define enums for status fields
class UserRole(str, enum.Enum):
    ADMIN = "admin"
    USER = "user"
    MESS_SECRETARY = "mess_secretary"
    PMC = "pmc"

class BookingStatus(str, enum.Enum):
    PENDING = "pending"
    MESS_SECRETARY_REVIEW = "mess_secretary_review"
    PMC_REVIEW = "pmc_review"
    APPROVED = "approved"
    REJECTED = "rejected"

class BookingPurpose(str, enum.Enum):
    TD = "td"
    LEAVE = "leave"

# User Model
class User(Base):
    #User table stores information about all users.Passwords are hashed, age is encrypted.
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    rank = Column(String(50))
    unit = Column(String(100))
    encrypted_age = Column(String(255)) # Encrypted field
    role = Column(Enum(UserRole), default=UserRole.USER)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # Relationships
    bookings = relationship("Booking", back_populates="user")
    notifications = relationship("Notification", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates="user")

    def set_age(self, age: int):
    #Encrypt and store age
        encrypted = cipher_suite.encrypt(str(age).encode())
        self.encrypted_age = encrypted.decode()

    def get_age(self) -> int:
    #Decrypt and return age
        if self.encrypted_age:
            decrypted = cipher_suite.decrypt(self.encrypted_age.encode())
            return int(decrypted.decode())
        return None
    
# Booking Model
class Booking(Base):
    #Booking table stores all room booking requests.Includes workflow status tracking.
    __tablename__ = "bookings"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    check_in_date = Column(DateTime, nullable=False)
    check_out_date = Column(DateTime, nullable=False)
    purpose = Column(Enum(BookingPurpose), nullable=False)
    room_type = Column(String(50))
    number_of_guests = Column(Integer, default=1)
    special_requirements = Column(Text)
    status = Column(Enum(BookingStatus), default=BookingStatus.PENDING)
    mess_secretary_recommendation = Column(Text)
    mess_secretary_reviewed_at = Column(DateTime)
    pmc_decision = Column(Text)
    pmc_reviewed_at = Column(DateTime)
    rejection_reason = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    # Relationships
    user = relationship("User", back_populates="bookings")

        
  
# Notification Model
class Notification(Base):
    #Notification table stores all user notifications.
    __tablename__ = "notifications"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    # Relationships
    user = relationship("User", back_populates="notifications")



# Audit Log Model
class AuditLog(Base):
    #Audit log table tracks all activities in the application.Records who did what and when.
    __tablename__ = "audit_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    action = Column(String(50), nullable=False) # CREATE, UPDATE, DELETE, LOGIN
    table_name = Column(String(50))
    record_id = Column(Integer)
    old_values = Column(Text)
    new_values = Column(Text)
    ip_address = Column(String(50))
    user_agent = Column(String(255))
    timestamp = Column(DateTime(timezone=True), server_default=func.now())
    # Relationships
    user = relationship("User", back_populates="audit_logs")