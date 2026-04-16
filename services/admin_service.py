"""
Admin Service — manages classes, students, teachers.
Uses Repository and AuthService. Single Responsibility: admin operations only.
"""

from typing import List, Optional
from models.user import (
    User, Student, Teacher, UserRole,
    ValidationError, PermissionError, RecordNotFoundError
)
from models.attendance import ClassRoom
from services.repository import Repository
from services.auth_service import AuthService, UserFactory


class AdminService:
    """Provides admin tools: add/remove students, assign teachers, manage classes."""

    def __init__(self):
        self._repo = Repository()
        self._auth = AuthService()
        self._factory = UserFactory()

    # ── Student Management ──
    def add_student(self, requester: User, name: str, email: str, password: str,
                    class_id: Optional[str], parent_email: str = "",
                    health_notes: str = "", date_of_birth: str = "") -> Student:
        self._auth.check_permission(requester, "manage_students")
        user_id = self._repo.generate_user_id()
        student = self._factory.create_user(
            "student", user_id, name, email, password,
            class_id=class_id, parent_email=parent_email,
            health_notes=health_notes, date_of_birth=date_of_birth,
        )
        self._repo.add_user(student)
        if class_id:
            try:
                classroom = self._repo.get_class(class_id)
                classroom.add_student(user_id)
            except Exception:
                pass  # Class assignment is optional; don't block student creation
        return student

    def remove_student(self, requester: User, student_id: str):
        self._auth.check_permission(requester, "manage_students")
        student = self._repo.get_user_by_id(student_id)
        if not isinstance(student, Student):
            raise ValidationError(f"User '{student_id}' is not a student.")
        # Remove from class
        if student.class_id:
            try:
                classroom = self._repo.get_class(student.class_id)
                classroom.remove_student(student_id)
            except Exception:
                pass
        self._repo.delete_user(student_id)

    def update_student(self, requester: User, student_id: str, **kwargs):
        self._auth.check_permission(requester, "manage_students")
        student = self._repo.get_user_by_id(student_id)
        if not isinstance(student, Student):
            raise ValidationError(f"User '{student_id}' is not a student.")

        if "name" in kwargs and kwargs["name"]:
            student.name = kwargs["name"]
        if "parent_email" in kwargs:
            student.parent_email = kwargs["parent_email"]
        if "health_notes" in kwargs:
            student.health_notes = kwargs["health_notes"]
        if "email" in kwargs and kwargs["email"]:
            old_email = student.email
            new_email = kwargs["email"].strip().lower()
            if new_email != old_email:
                self._repo.update_user_email(student_id, old_email, new_email)
                student.email = new_email

    def add_grade(self, requester: User, student_id: str, subject: str, grade: str):
        self._auth.check_permission(requester, "manage_students")
        student = self._repo.get_user_by_id(student_id)
        if not isinstance(student, Student):
            raise ValidationError(f"'{student_id}' is not a student.")
        if not subject.strip():
            raise ValidationError("Subject name cannot be empty.")
        if not grade.strip():
            raise ValidationError("Grade cannot be empty.")
        student.add_grade(subject.strip(), grade.strip())

    # ── Teacher Management ──
    def add_teacher(self, requester: User, name: str, email: str, password: str,
                    subject: str = "") -> Teacher:
        self._auth.check_permission(requester, "manage_teachers")
        user_id = self._repo.generate_user_id()
        teacher = self._factory.create_user(
            "teacher", user_id, name, email, password, subject=subject
        )
        self._repo.add_user(teacher)
        return teacher

    def remove_teacher(self, requester: User, teacher_id: str):
        self._auth.check_permission(requester, "manage_teachers")
        teacher = self._repo.get_user_by_id(teacher_id)
        if not isinstance(teacher, Teacher):
            raise ValidationError(f"User '{teacher_id}' is not a teacher.")
        # Unassign from classes
        for cls in self._repo.get_all_classes():
            if cls.teacher_id == teacher_id:
                cls.teacher_id = None
        self._repo.delete_user(teacher_id)

    def assign_teacher_to_class(self, requester: User, teacher_id: str, class_id: str):
        self._auth.check_permission(requester, "manage_teachers")
        teacher = self._repo.get_user_by_id(teacher_id)
        if not isinstance(teacher, Teacher):
            raise ValidationError(f"'{teacher_id}' is not a teacher.")
        classroom = self._repo.get_class(class_id)
        classroom.teacher_id = teacher_id
        teacher.assign_class(class_id)

    def remove_teacher_from_class(self, requester: User, teacher_id: str, class_id: str):
        self._auth.check_permission(requester, "manage_teachers")
        teacher = self._repo.get_user_by_id(teacher_id)
        if not isinstance(teacher, Teacher):
            raise ValidationError(f"'{teacher_id}' is not a teacher.")
        classroom = self._repo.get_class(class_id)
        if classroom.teacher_id == teacher_id:
            classroom.teacher_id = None
        teacher.remove_class(class_id)

    # ── Class Management ──
    def add_class(self, requester: User, class_name: str, year_group: str,
                  teacher_id: Optional[str] = None) -> ClassRoom:
        self._auth.check_permission(requester, "manage_classes")
        if not class_name.strip():
            raise ValidationError("Class name cannot be empty.")
        if not year_group.strip():
            raise ValidationError("Year group cannot be empty.")
        class_id = self._repo.generate_class_id()
        classroom = ClassRoom(class_id, class_name, year_group, teacher_id)
        self._repo.add_class(classroom)
        if teacher_id:
            try:
                teacher = self._repo.get_user_by_id(teacher_id)
                if isinstance(teacher, Teacher):
                    teacher.assign_class(class_id)
            except Exception:
                pass
        return classroom

    def remove_class(self, requester: User, class_id: str):
        self._auth.check_permission(requester, "manage_classes")
        self._repo.delete_class(class_id)

    def enrol_student_in_class(self, requester: User, student_id: str, class_id: str):
        self._auth.check_permission(requester, "manage_students")
        student = self._repo.get_user_by_id(student_id)
        if not isinstance(student, Student):
            raise ValidationError(f"'{student_id}' is not a student.")
        classroom = self._repo.get_class(class_id)
        # Remove from old class
        if student.class_id and student.class_id != class_id:
            try:
                old_class = self._repo.get_class(student.class_id)
                old_class.remove_student(student_id)
            except Exception:
                pass
        classroom.add_student(student_id)
        student.class_id = class_id

    # ── Getters for UI ──
    def get_all_students(self) -> List[Student]:
        return self._repo.get_all_students()

    def get_all_teachers(self) -> List[Teacher]:
        return self._repo.get_all_teachers()

    def get_all_classes(self) -> List[ClassRoom]:
        return self._repo.get_all_classes()

    def get_class(self, class_id: str) -> ClassRoom:
        return self._repo.get_class(class_id)

    def get_student(self, student_id: str) -> Student:
        s = self._repo.get_user_by_id(student_id)
        if not isinstance(s, Student):
            raise ValidationError(f"'{student_id}' is not a student.")
        return s

    def get_teacher(self, teacher_id: str) -> Teacher:
        t = self._repo.get_user_by_id(teacher_id)
        if not isinstance(t, Teacher):
            raise ValidationError(f"'{teacher_id}' is not a teacher.")
        return t
