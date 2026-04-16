"""
User Models - Demonstrates subtype polymorphism via inheritance.
Base User class with Student, Teacher, Headteacher subclasses.
Single Responsibility: Each class only manages its own data/role.
"""

from abc import ABC, abstractmethod
from typing import List, Optional
from enum import Enum
import hashlib
import re


class UserRole(Enum):
    STUDENT = "student"
    TEACHER = "teacher"
    HEADTEACHER = "headteacher"
    ADMIN = "admin"


class SAMSException(Exception):
    """Base exception for all SAMS-specific errors."""
    pass


class ValidationError(SAMSException):
    """Raised when input validation fails."""
    pass


class AuthenticationError(SAMSException):
    """Raised when authentication fails."""
    pass


class PermissionError(SAMSException):
    """Raised when user lacks permission for an action."""
    pass


class DuplicateEntryError(SAMSException):
    """Raised when a duplicate record is detected."""
    pass


class RecordNotFoundError(SAMSException):
    """Raised when a requested record does not exist."""
    pass


class AttendanceError(SAMSException):
    """Raised for attendance-related errors."""
    pass


# ─────────────────────────────────────────────
# Abstract Base User  (Subtype Polymorphism)
# ─────────────────────────────────────────────
class User(ABC):
    """
    Abstract base class for all system users.
    Demonstrates: Abstraction, Encapsulation, Polymorphism.
    """

    def __init__(self, user_id: str, name: str, email: str, password: str, role: UserRole):
        self._validate_name(name)
        self._validate_email(email)
        self._user_id = user_id
        self._name = name
        self._email = email
        self._password_hash = self._hash_password(password)
        self._role = role
        self._is_active = True

    # ── Validation helpers ──
    @staticmethod
    def _validate_name(name: str):
        if not name or not name.strip():
            raise ValidationError("Name cannot be empty.")
        if len(name.strip()) < 2:
            raise ValidationError("Name must be at least 2 characters long.")
        if not re.match(r"^[A-Za-z\s\-'\.]+$", name.strip()):
            raise ValidationError("Name must contain only letters, spaces, hyphens, or apostrophes.")

    @staticmethod
    def _validate_email(email: str):
        if not email or not email.strip():
            raise ValidationError("Email cannot be empty.")
        pattern = r'^[\w\.\+\-]+@[\w\-]+(\.[\w\-]+)+$'
        if not re.match(pattern, email.strip()):
            raise ValidationError(f"Invalid email format: '{email}'")

    @staticmethod
    def _hash_password(password: str) -> str:
        if not password or len(password) < 6:
            raise ValidationError("Password must be at least 6 characters long.")
        return hashlib.sha256(password.encode()).hexdigest()

    def verify_password(self, password: str) -> bool:
        return self._password_hash == self._hash_password(password)

    def change_password(self, old_password: str, new_password: str):
        if not self.verify_password(old_password):
            raise AuthenticationError("Current password is incorrect.")
        self._password_hash = self._hash_password(new_password)

    # ── Abstract method (polymorphism) ──
    @abstractmethod
    def get_dashboard_info(self) -> dict:
        """Returns role-specific dashboard data. Must be overridden."""
        pass

    @abstractmethod
    def get_permissions(self) -> List[str]:
        """Returns list of allowed actions for this role."""
        pass

    # ── Properties ──
    @property
    def user_id(self): return self._user_id

    @property
    def name(self): return self._name

    @name.setter
    def name(self, value: str):
        self._validate_name(value)
        self._name = value.strip()

    @property
    def email(self): return self._email

    @email.setter
    def email(self, value: str):
        self._validate_email(value)
        self._email = value.strip()

    @property
    def role(self): return self._role

    @property
    def is_active(self): return self._is_active

    def deactivate(self): self._is_active = False
    def activate(self): self._is_active = True

    def to_dict(self) -> dict:
        return {
            "user_id": self._user_id,
            "name": self._name,
            "email": self._email,
            "role": self._role.value,
            "is_active": self._is_active,
        }

    def __repr__(self):
        return f"{self.__class__.__name__}(id={self._user_id}, name={self._name})"


# ─────────────────────────────────────────────
# Concrete User Subclasses
# ─────────────────────────────────────────────
class Student(User):
    """Student user with read-only access to own attendance and grades."""

    def __init__(self, user_id: str, name: str, email: str, password: str,
                 class_id: Optional[str] = None, date_of_birth: str = "",
                 parent_email: str = "", health_notes: str = ""):
        super().__init__(user_id, name, email, password, UserRole.STUDENT)
        self._class_id = class_id
        self._date_of_birth = date_of_birth
        self._parent_email = parent_email
        self._health_notes = health_notes
        self._grades: dict = {}  # subject -> grade

    @property
    def class_id(self): return self._class_id

    @class_id.setter
    def class_id(self, value): self._class_id = value

    @property
    def parent_email(self): return self._parent_email

    @parent_email.setter
    def parent_email(self, value: str):
        if value:
            self._validate_email(value)
        self._parent_email = value

    @property
    def health_notes(self): return self._health_notes

    @health_notes.setter
    def health_notes(self, value): self._health_notes = value

    @property
    def grades(self): return self._grades

    def add_grade(self, subject: str, grade: str):
        if not subject.strip():
            raise ValidationError("Subject name cannot be empty.")
        self._grades[subject.strip()] = grade

    def get_permissions(self) -> List[str]:
        return ["view_own_attendance", "view_own_grades", "view_own_profile"]

    def get_dashboard_info(self) -> dict:
        return {
            "role": "Student",
            "class_id": self._class_id,
            "grades": self._grades,
            "parent_email": self._parent_email,
        }

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "class_id": self._class_id,
            "date_of_birth": self._date_of_birth,
            "parent_email": self._parent_email,
            "health_notes": self._health_notes,
            "grades": self._grades,
        })
        return d


class Teacher(User):
    """Teacher user — can record and view attendance for assigned classes."""

    def __init__(self, user_id: str, name: str, email: str, password: str,
                 subject: str = "", assigned_classes: Optional[List[str]] = None):
        super().__init__(user_id, name, email, password, UserRole.TEACHER)
        self._subject = subject
        self._assigned_classes: List[str] = assigned_classes or []

    @property
    def subject(self): return self._subject

    @subject.setter
    def subject(self, value): self._subject = value

    @property
    def assigned_classes(self): return list(self._assigned_classes)

    def assign_class(self, class_id: str):
        if class_id not in self._assigned_classes:
            self._assigned_classes.append(class_id)

    def remove_class(self, class_id: str):
        if class_id in self._assigned_classes:
            self._assigned_classes.remove(class_id)

    def get_permissions(self) -> List[str]:
        return [
            "take_attendance", "view_attendance", "view_students",
            "generate_reports", "view_own_profile"
        ]

    def get_dashboard_info(self) -> dict:
        return {
            "role": "Teacher",
            "subject": self._subject,
            "assigned_classes": self._assigned_classes,
        }

    def to_dict(self) -> dict:
        d = super().to_dict()
        d.update({
            "subject": self._subject,
            "assigned_classes": self._assigned_classes,
        })
        return d


class Headteacher(User):
    """Headteacher — full system access including attendance validation and correction."""

    def __init__(self, user_id: str, name: str, email: str, password: str):
        super().__init__(user_id, name, email, password, UserRole.HEADTEACHER)

    def get_permissions(self) -> List[str]:
        return [
            "take_attendance", "view_attendance", "validate_attendance",
            "alter_attendance", "view_students", "manage_students",
            "manage_teachers", "manage_classes", "generate_reports",
            "view_all_profiles", "system_admin"
        ]

    def get_dashboard_info(self) -> dict:
        return {"role": "Headteacher", "access": "Full system access"}

    def to_dict(self) -> dict:
        return super().to_dict()
