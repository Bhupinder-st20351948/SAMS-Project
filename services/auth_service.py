"""
Authentication Service — Factory Design Pattern (Creational).
Handles login, logout, session management, and user creation via factory.
Single Responsibility: Authentication and user-factory only.
"""

from typing import Optional
from models.user import (
    User, Student, Teacher, Headteacher, UserRole,
    AuthenticationError, ValidationError, PermissionError, DuplicateEntryError
)
from services.repository import Repository


class UserFactory:
    """
    CREATIONAL PATTERN: Factory Method
    Creates User objects without exposing instantiation logic to callers.
    Centralises validation and object construction.
    """

    @staticmethod
    def create_user(role: str, user_id: str, name: str, email: str,
                    password: str, **kwargs) -> User:
        """
        Factory method: produces correct User subclass based on role string.
        Demonstrates polymorphism — caller receives a User reference pointing
        to any concrete subclass.
        """
        role_lower = role.lower().strip()

        if role_lower == "student":
            return Student(
                user_id=user_id, name=name, email=email, password=password,
                class_id=kwargs.get("class_id"),
                date_of_birth=kwargs.get("date_of_birth", ""),
                parent_email=kwargs.get("parent_email", ""),
                health_notes=kwargs.get("health_notes", ""),
            )
        elif role_lower == "teacher":
            return Teacher(
                user_id=user_id, name=name, email=email, password=password,
                subject=kwargs.get("subject", ""),
                assigned_classes=kwargs.get("assigned_classes", []),
            )
        elif role_lower == "headteacher":
            return Headteacher(user_id=user_id, name=name, email=email, password=password)
        else:
            raise ValidationError(f"Unknown role: '{role}'. Valid roles: student, teacher, headteacher.")


class AuthService:
    """
    Handles authentication. Uses Repository (Singleton) to look up users.
    BEHAVIOURAL PATTERN: Strategy is applied in permission checking.
    """

    def __init__(self):
        self._repo = Repository()
        self._factory = UserFactory()

    def login(self, email: str, password: str) -> User:
        """Authenticate a user by email and password."""
        if not email or not email.strip():
            raise ValidationError("Email address is required.")
        if not password:
            raise ValidationError("Password is required.")

        email = email.strip().lower()

        try:
            user = self._repo.get_user_by_email(email)
        except Exception:
            # Generic message — do not reveal whether email exists
            raise AuthenticationError("Invalid email or password. Please try again.")

        if not user.is_active:
            raise AuthenticationError("This account has been deactivated. Contact your administrator.")

        if not user.verify_password(password):
            raise AuthenticationError("Invalid email or password. Please try again.")

        return user

    def register_user(self, role: str, name: str, email: str, password: str,
                      confirm_password: str, **kwargs) -> User:
        """Create and register a new user via the factory."""
        # Validation
        if not name or not name.strip():
            raise ValidationError("Full name is required.")
        if not email or not email.strip():
            raise ValidationError("Email address is required.")
        if not password:
            raise ValidationError("Password is required.")
        if password != confirm_password:
            raise ValidationError("Passwords do not match.")
        if len(password) < 6:
            raise ValidationError("Password must be at least 6 characters.")

        email = email.strip().lower()

        # Check duplicate email
        try:
            self._repo.get_user_by_email(email)
            raise DuplicateEntryError(f"An account with email '{email}' already exists.")
        except Exception as e:
            if isinstance(e, DuplicateEntryError):
                raise

        user_id = self._repo.generate_user_id()
        user = self._factory.create_user(role, user_id, name, email, password, **kwargs)
        self._repo.add_user(user)
        return user

    def check_permission(self, user: User, action: str):
        """
        BEHAVIOURAL PATTERN: Strategy — permission checking strategy varies per role.
        Raises PermissionError if user does not have the required permission.
        """
        if action not in user.get_permissions():
            raise PermissionError(
                f"Access denied. Your role ({user.role.value}) does not have "
                f"permission to perform: '{action}'."
            )

    def has_permission(self, user: User, action: str) -> bool:
        """Returns True/False without raising — for conditional UI rendering."""
        return action in user.get_permissions()
