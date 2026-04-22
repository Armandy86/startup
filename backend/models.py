# We now import Base directly from the database.py file since they are in the same folder.
from database import Base
from sqlalchemy import Column, Integer, String, DateTime, Enum as SQLAlchemyEnum, ForeignKey, Date, Text, Boolean
from sqlalchemy.orm import relationship
import datetime
from enum import Enum


class RoleEnum(Enum):
    student = "student"
    staff = "staff"


class LogTypeEnum(Enum):
    """Per-tap action type. Each successful tap stores one AttendanceLog row
    with log_type = time_in or time_out, so entries and exits are kept as
    separate history records."""
    time_in = "time_in"
    time_out = "time_out"


class FailureTypeEnum(Enum):
    no_face_detected = "no_face_detected"
    face_mismatch = "face_mismatch"
    id_not_found = "id_not_found"
    multiple_faces = "multiple_faces"
    poor_image_quality = "poor_image_quality"
    system_error = "system_error"
    spoofing_detected = "spoofing_detected"  # Anti-spoofing detection


class User(Base):  # <--- RENAMED from Person to User
    __tablename__ = "users"  # <--- CHANGED from "people" to "users"
    id = Column(Integer, primary_key=True, index=True)
    folder_name = Column(String(50), unique=True, index=True, nullable=False)
    full_name = Column(String(100), nullable=False)
    id_no = Column(String(50), unique=True, nullable=False)
    role = Column(SQLAlchemyEnum(RoleEnum), nullable=False)
    department_id = Column(Integer, ForeignKey("department.id"), nullable=True)
    image_path = Column(String(255), nullable=False)
    rfid_uid = Column(String(20), unique=True, nullable=True)  # RFID card UID

    department = relationship("Department", backref="users")
    logs = relationship("AttendanceLog", back_populates="user")  # <--- CHANGED from "person" to "user"


class AttendanceLog(Base):
    """
    One row per SUCCESSFUL tap event.

    Business rule (per user, per calendar day):
      odd-numbered successful tap  → TIME IN   (log_type = time_in)
      even-numbered successful tap → TIME OUT  (log_type = time_out)

    `time_in` holds the wall-clock timestamp of THIS event regardless of type
    (kept as the column name for backward compatibility with existing queries
    and exports). `time_out` is retained only for legacy rows created before
    this migration; new rows always leave it NULL.
    """
    __tablename__ = "attendance_logs"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    log_date = Column(Date, default=datetime.date.today, nullable=False)
    time_in = Column(DateTime, default=datetime.datetime.now, nullable=False)
    time_out = Column(DateTime, nullable=True)  # legacy; no longer written for new rows
    log_type = Column(
        SQLAlchemyEnum(LogTypeEnum),
        default=LogTypeEnum.time_in,
        nullable=False,
    )

    user = relationship("User", back_populates="logs")

class Admin(Base):
    __tablename__ = 'admins'

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)


class FailedScan(Base):
    __tablename__ = 'failed_scans'
    
    id = Column(Integer, primary_key=True, index=True)
    scanned_id = Column(String(50), nullable=True)  # The ID that was scanned (if any)
    failure_type_id = Column(Integer, ForeignKey("failure_types.id"), nullable=False)
    failure_reason = Column(Text, nullable=True)  # Detailed reason for failure
    image_path = Column(String(255), nullable=True)  # Path to captured image (if any)
    timestamp = Column(DateTime, default=datetime.datetime.now, nullable=False)
    
    failure_type_rel = relationship("FailureType", backref="failed_scans")


class Department(Base):
    __tablename__ = 'department'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)


class FailureType(Base):
    __tablename__ = 'failure_types'
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)


# ── ADMIN / SECURITY GUARD CARDS ───────────────────────────────────────────
class AdminCard(Base):
    """RFID cards registered as security-guard / admin cards.
    When one of these cards is tapped, the gate enters Visitor Registration Mode
    instead of doing a normal face+RFID verification.
    """
    __tablename__ = 'admin_cards'

    id           = Column(Integer, primary_key=True, index=True)
    rfid_uid     = Column(String(50), unique=True, nullable=False)
    guard_name   = Column(String(100), nullable=False)
    is_active    = Column(Boolean, default=True, nullable=False)
    created_at   = Column(DateTime, default=datetime.datetime.now, nullable=False)


# ── VISITOR LOG ─────────────────────────────────────────────────────────────
class Visitor(Base):
    """Records of visitors registered by a security guard.
    Each row stores the visitor's face screenshot and basic metadata.
    """
    __tablename__ = 'visitors'

    id                  = Column(Integer, primary_key=True, index=True)
    visit_datetime      = Column(DateTime, default=datetime.datetime.now, nullable=False)
    visit_date          = Column(Date, default=datetime.date.today, nullable=False)
    face_image_path     = Column(String(255), nullable=True)   # path under static/
    registered_by_guard = Column(String(100), nullable=True)   # guard's display name
    registered_by_rfid  = Column(String(50),  nullable=True)   # guard's RFID UID
    purpose             = Column(String(255), nullable=True)
    notes               = Column(String(500), nullable=True)