"""
Attendance and Class Models.
Single Responsibility: Each class manages one domain concept.
"""

from datetime import date, datetime
from typing import Dict, List, Optional
from enum import Enum
from models.user import ValidationError, RecordNotFoundError, AttendanceError


class AttendanceStatus(Enum):
    PRESENT = "Present"
    ABSENT = "Absent"
    LATE = "Late"
    EXCUSED = "Excused"


class AttendanceRecord:
    """
    Represents a single student's attendance for one session.
    Immutable once validated — only Headteacher may alter it.
    """

    def __init__(self, record_id: str, student_id: str, class_id: str,
                 session_date: date, status: AttendanceStatus,
                 recorded_by: str, notes: str = ""):
        if not record_id:
            raise ValidationError("Record ID cannot be empty.")
        if not student_id:
            raise ValidationError("Student ID cannot be empty.")
        if not class_id:
            raise ValidationError("Class ID cannot be empty.")
        if not recorded_by:
            raise ValidationError("Recorder ID cannot be empty.")
        if not isinstance(session_date, date):
            raise ValidationError("session_date must be a date object.")

        self._record_id = record_id
        self._student_id = student_id
        self._class_id = class_id
        self._session_date = session_date
        self._status = status
        self._recorded_by = recorded_by
        self._notes = notes
        self._is_validated = False
        self._validated_by: Optional[str] = None
        self._validated_at: Optional[datetime] = None
        self._last_modified_by: Optional[str] = None
        self._created_at = datetime.now()

    # ── Properties ──
    @property
    def record_id(self): return self._record_id

    @property
    def student_id(self): return self._student_id

    @property
    def class_id(self): return self._class_id

    @property
    def session_date(self): return self._session_date

    @property
    def status(self): return self._status

    @property
    def recorded_by(self): return self._recorded_by

    @property
    def notes(self): return self._notes

    @property
    def is_validated(self): return self._is_validated

    @property
    def validated_by(self): return self._validated_by

    @property
    def created_at(self): return self._created_at

    def validate(self, headteacher_id: str):
        """Headteacher validates this attendance record."""
        if not headteacher_id:
            raise ValidationError("Headteacher ID required for validation.")
        self._is_validated = True
        self._validated_by = headteacher_id
        self._validated_at = datetime.now()

    def alter(self, new_status: AttendanceStatus, altered_by: str, reason: str = ""):
        """Only Headteacher may alter a record after submission."""
        if not altered_by:
            raise AttendanceError("Alteration requires an authorised user ID.")
        self._status = new_status
        self._last_modified_by = altered_by
        self._notes = f"[ALTERED by {altered_by}: {reason}] " + self._notes if reason else self._notes

    def to_dict(self) -> dict:
        return {
            "record_id": self._record_id,
            "student_id": self._student_id,
            "class_id": self._class_id,
            "session_date": self._session_date.isoformat(),
            "status": self._status.value,
            "recorded_by": self._recorded_by,
            "notes": self._notes,
            "is_validated": self._is_validated,
            "validated_by": self._validated_by,
            "created_at": self._created_at.isoformat(),
        }

    def __repr__(self):
        return (f"AttendanceRecord(student={self._student_id}, "
                f"date={self._session_date}, status={self._status.value})")


class ClassRoom:
    """
    Represents a school class/classroom.
    Manages its own student roster and teacher assignment.
    """

    def __init__(self, class_id: str, class_name: str, year_group: str,
                 teacher_id: Optional[str] = None):
        if not class_id or not class_id.strip():
            raise ValidationError("Class ID cannot be empty.")
        if not class_name or not class_name.strip():
            raise ValidationError("Class name cannot be empty.")
        if not year_group or not year_group.strip():
            raise ValidationError("Year group cannot be empty.")

        self._class_id = class_id
        self._class_name = class_name.strip()
        self._year_group = year_group.strip()
        self._teacher_id = teacher_id
        self._student_ids: List[str] = []
        self._created_at = datetime.now()

    @property
    def class_id(self): return self._class_id

    @property
    def class_name(self): return self._class_name

    @class_name.setter
    def class_name(self, value: str):
        if not value or not value.strip():
            raise ValidationError("Class name cannot be empty.")
        self._class_name = value.strip()

    @property
    def year_group(self): return self._year_group

    @property
    def teacher_id(self): return self._teacher_id

    @teacher_id.setter
    def teacher_id(self, value: Optional[str]):
        self._teacher_id = value

    @property
    def student_ids(self): return list(self._student_ids)

    def add_student(self, student_id: str):
        if not student_id:
            raise ValidationError("Student ID cannot be empty.")
        if student_id in self._student_ids:
            raise ValidationError(f"Student '{student_id}' is already in this class.")
        self._student_ids.append(student_id)

    def remove_student(self, student_id: str):
        if student_id not in self._student_ids:
            raise RecordNotFoundError(f"Student '{student_id}' not found in this class.")
        self._student_ids.remove(student_id)

    def to_dict(self) -> dict:
        return {
            "class_id": self._class_id,
            "class_name": self._class_name,
            "year_group": self._year_group,
            "teacher_id": self._teacher_id,
            "student_ids": self._student_ids,
        }

    def __repr__(self):
        return f"ClassRoom(id={self._class_id}, name={self._class_name})"


class Notification:
    """Represents a parent/user notification."""

    def __init__(self, notification_id: str, recipient_email: str,
                 subject: str, message: str, student_name: str = ""):
        if not recipient_email:
            raise ValidationError("Recipient email cannot be empty.")
        if not subject:
            raise ValidationError("Notification subject cannot be empty.")
        self._notification_id = notification_id
        self._recipient_email = recipient_email
        self._subject = subject
        self._message = message
        self._student_name = student_name
        self._sent_at = datetime.now()
        self._is_sent = False

    @property
    def notification_id(self): return self._notification_id

    @property
    def recipient_email(self): return self._recipient_email

    @property
    def subject(self): return self._subject

    @property
    def message(self): return self._message

    @property
    def student_name(self): return self._student_name

    @property
    def sent_at(self): return self._sent_at

    @property
    def is_sent(self): return self._is_sent

    def mark_sent(self):
        self._is_sent = True

    def to_dict(self) -> dict:
        return {
            "notification_id": self._notification_id,
            "recipient_email": self._recipient_email,
            "subject": self._subject,
            "message": self._message,
            "student_name": self._student_name,
            "sent_at": self._sent_at.isoformat(),
            "is_sent": self._is_sent,
        }
