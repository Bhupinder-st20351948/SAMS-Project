"""
Unit Tests for SAMS — Student Attendance Management System
CMP7001 Advanced Programming — Cardiff Metropolitan University

Covers:
- User model validation and polymorphism
- UserFactory (Creational pattern)
- Repository (Singleton pattern)
- AuthService (login, permissions)
- AttendanceService (record, validate, alter, reports)
- AdminService (student/teacher/class management)
- Exception handling (custom exceptions)
- Edge cases and deliberate failure tests
"""

import sys
import os
import unittest
from datetime import date, timedelta

# Ensure project root is on path when running directly
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from models.user import (
    User, Student, Teacher, Headteacher, UserRole,
    SAMSException, ValidationError, AuthenticationError,
    PermissionError, DuplicateEntryError, RecordNotFoundError, AttendanceError
)
from models.attendance import AttendanceRecord, AttendanceStatus, ClassRoom, Notification
from services.repository import Repository
from services.auth_service import AuthService, UserFactory
from services.attendance_service import AttendanceService
from services.admin_service import AdminService


# ══════════════════════════════════════════════════════
# HELPER — reset the singleton between test classes
# ══════════════════════════════════════════════════════
def _reset_repository():
    """Force the Singleton to re-initialise with fresh seed data."""
    repo = Repository()
    repo._initialised = False
    repo.__init__()


# ══════════════════════════════════════════════════════
# 1. USER MODEL TESTS
# ══════════════════════════════════════════════════════
class TestUserModel(unittest.TestCase):
    """Tests for abstract User base class and concrete subclasses."""

    def setUp(self):
        _reset_repository()

    # ── Successful creation ──
    def test_student_creation_success(self):
        s = Student("U9001", "Alice Test", "alice@test.com", "Pass@1234",
                    class_id="C101", parent_email="parent@test.com")
        self.assertEqual(s.name, "Alice Test")
        self.assertEqual(s.email, "alice@test.com")
        self.assertEqual(s.role, UserRole.STUDENT)
        self.assertTrue(s.is_active)

    def test_teacher_creation_success(self):
        t = Teacher("U9002", "Bob Teacher", "bob@test.com", "Pass@1234",
                    subject="Maths", assigned_classes=["C101"])
        self.assertEqual(t.role, UserRole.TEACHER)
        self.assertIn("C101", t.assigned_classes)

    def test_headteacher_creation_success(self):
        ht = Headteacher("U9003", "Dr Head", "head@test.com", "Pass@1234")
        self.assertEqual(ht.role, UserRole.HEADTEACHER)

    # ── Validation failures (expected to raise) ──
    def test_empty_name_raises_validation_error(self):
        with self.assertRaises(ValidationError):
            Student("U9004", "", "x@x.com", "Pass@1234")

    def test_short_name_raises_validation_error(self):
        with self.assertRaises(ValidationError):
            Student("U9005", "A", "x@x.com", "Pass@1234")

    def test_name_with_numbers_raises_validation_error(self):
        with self.assertRaises(ValidationError):
            Student("U9006", "Alice123", "x@x.com", "Pass@1234")

    def test_invalid_email_raises_validation_error(self):
        with self.assertRaises(ValidationError):
            Student("U9007", "Alice Test", "not-an-email", "Pass@1234")

    def test_empty_email_raises_validation_error(self):
        with self.assertRaises(ValidationError):
            Student("U9008", "Alice Test", "", "Pass@1234")

    def test_short_password_raises_validation_error(self):
        with self.assertRaises(ValidationError):
            Student("U9009", "Alice Test", "a@b.com", "123")

    # ── Password verification ──
    def test_password_verification_correct(self):
        s = Student("U9010", "Alice Test", "a@b.com", "Secure@99")
        self.assertTrue(s.verify_password("Secure@99"))

    def test_password_verification_wrong(self):
        s = Student("U9011", "Alice Test", "a@b.com", "Secure@99")
        self.assertFalse(s.verify_password("WrongPass"))

    def test_change_password_success(self):
        s = Student("U9012", "Alice Test", "a@b.com", "OldPass@1")
        s.change_password("OldPass@1", "NewPass@2")
        self.assertTrue(s.verify_password("NewPass@2"))
        self.assertFalse(s.verify_password("OldPass@1"))

    def test_change_password_wrong_old_raises(self):
        s = Student("U9013", "Alice Test", "a@b.com", "OldPass@1")
        with self.assertRaises(AuthenticationError):
            s.change_password("WrongOld", "NewPass@2")

    # ── Polymorphism — permissions ──
    def test_student_permissions(self):
        s = Student("U9014", "Alice Test", "a@b.com", "Pass@1234")
        self.assertIn("view_own_attendance", s.get_permissions())
        self.assertNotIn("take_attendance", s.get_permissions())

    def test_teacher_permissions(self):
        t = Teacher("U9015", "Bob Teacher", "b@b.com", "Pass@1234")
        self.assertIn("take_attendance", t.get_permissions())
        self.assertNotIn("alter_attendance", t.get_permissions())

    def test_headteacher_permissions(self):
        ht = Headteacher("U9016", "Head", "h@h.com", "Pass@1234")
        self.assertIn("alter_attendance", ht.get_permissions())
        self.assertIn("validate_attendance", ht.get_permissions())
        self.assertIn("manage_students", ht.get_permissions())

    # ── Polymorphism — get_dashboard_info ──
    def test_dashboard_info_polymorphism(self):
        users = [
            Student("U9017", "Alice Test", "a1@b.com", "Pass@1234"),
            Teacher("U9018", "Bob Teacher", "b1@b.com", "Pass@1234"),
            Headteacher("U9019", "Head", "h1@h.com", "Pass@1234"),
        ]
        for u in users:
            info = u.get_dashboard_info()
            self.assertIsInstance(info, dict)
            self.assertIn("role", info)

    # ── Student-specific ──
    def test_student_add_grade(self):
        s = Student("U9020", "Alice Test", "ag@b.com", "Pass@1234")
        s.add_grade("Maths", "A")
        self.assertEqual(s.grades["Maths"], "A")

    def test_student_add_grade_empty_subject_raises(self):
        s = Student("U9021", "Alice Test", "ag2@b.com", "Pass@1234")
        with self.assertRaises(ValidationError):
            s.add_grade("", "A")

    def test_student_invalid_parent_email_raises(self):
        s = Student("U9022", "Alice Test", "ag3@b.com", "Pass@1234")
        with self.assertRaises(ValidationError):
            s.parent_email = "not-an-email"

    # ── Teacher-specific ──
    def test_teacher_assign_and_remove_class(self):
        t = Teacher("U9023", "Bob Teacher", "bt@b.com", "Pass@1234")
        t.assign_class("C200")
        self.assertIn("C200", t.assigned_classes)
        t.remove_class("C200")
        self.assertNotIn("C200", t.assigned_classes)

    # ── Deactivation ──
    def test_deactivate_and_reactivate(self):
        s = Student("U9024", "Alice Test", "da@b.com", "Pass@1234")
        s.deactivate()
        self.assertFalse(s.is_active)
        s.activate()
        self.assertTrue(s.is_active)


# ══════════════════════════════════════════════════════
# 2. ATTENDANCE MODEL TESTS
# ══════════════════════════════════════════════════════
class TestAttendanceModel(unittest.TestCase):
    """Tests for AttendanceRecord and ClassRoom models."""

    def test_attendance_record_creation(self):
        r = AttendanceRecord("R1", "U1", "C1", date.today(),
                              AttendanceStatus.PRESENT, "U_TEACHER")
        self.assertEqual(r.status, AttendanceStatus.PRESENT)
        self.assertFalse(r.is_validated)

    def test_attendance_record_validation(self):
        r = AttendanceRecord("R2", "U1", "C1", date.today(),
                              AttendanceStatus.PRESENT, "U_TEACHER")
        r.validate("U_HEAD")
        self.assertTrue(r.is_validated)
        self.assertEqual(r.validated_by, "U_HEAD")

    def test_attendance_record_alteration(self):
        r = AttendanceRecord("R3", "U1", "C1", date.today(),
                              AttendanceStatus.ABSENT, "U_TEACHER")
        r.alter(AttendanceStatus.EXCUSED, "U_HEAD", "Medical note submitted")
        self.assertEqual(r.status, AttendanceStatus.EXCUSED)

    def test_attendance_record_empty_record_id_raises(self):
        with self.assertRaises(ValidationError):
            AttendanceRecord("", "U1", "C1", date.today(),
                              AttendanceStatus.PRESENT, "U_TEACHER")

    def test_attendance_record_empty_student_id_raises(self):
        with self.assertRaises(ValidationError):
            AttendanceRecord("R4", "", "C1", date.today(),
                              AttendanceStatus.PRESENT, "U_TEACHER")

    def test_attendance_record_invalid_date_type_raises(self):
        with self.assertRaises(ValidationError):
            AttendanceRecord("R5", "U1", "C1", "2024-01-01",
                              AttendanceStatus.PRESENT, "U_TEACHER")

    def test_attendance_alter_no_reason_still_works(self):
        r = AttendanceRecord("R6", "U1", "C1", date.today(),
                              AttendanceStatus.PRESENT, "U_TEACHER")
        r.alter(AttendanceStatus.LATE, "U_HEAD")
        self.assertEqual(r.status, AttendanceStatus.LATE)

    def test_classroom_creation(self):
        cls = ClassRoom("C200", "12A Maths", "Year 12", "U_TEACHER")
        self.assertEqual(cls.class_id, "C200")
        self.assertEqual(len(cls.student_ids), 0)

    def test_classroom_add_remove_student(self):
        cls = ClassRoom("C201", "12B Science", "Year 12")
        cls.add_student("U_STU1")
        self.assertIn("U_STU1", cls.student_ids)
        cls.remove_student("U_STU1")
        self.assertNotIn("U_STU1", cls.student_ids)

    def test_classroom_duplicate_student_raises(self):
        cls = ClassRoom("C202", "12C English", "Year 12")
        cls.add_student("U_STU2")
        with self.assertRaises(ValidationError):
            cls.add_student("U_STU2")

    def test_classroom_remove_nonexistent_student_raises(self):
        cls = ClassRoom("C203", "12D History", "Year 12")
        with self.assertRaises(RecordNotFoundError):
            cls.remove_student("U_NONEXISTENT")

    def test_classroom_empty_name_raises(self):
        with self.assertRaises(ValidationError):
            ClassRoom("C204", "", "Year 12")

    def test_classroom_empty_id_raises(self):
        with self.assertRaises(ValidationError):
            ClassRoom("", "12E Art", "Year 12")


# ══════════════════════════════════════════════════════
# 3. REPOSITORY (SINGLETON) TESTS
# ══════════════════════════════════════════════════════
class TestRepository(unittest.TestCase):
    """Tests for Repository Singleton pattern and data operations."""

    def setUp(self):
        _reset_repository()
        self.repo = Repository()

    def test_singleton_same_instance(self):
        repo2 = Repository()
        self.assertIs(self.repo, repo2)

    def test_seed_data_loaded(self):
        students = self.repo.get_all_students()
        teachers = self.repo.get_all_teachers()
        classes = self.repo.get_all_classes()
        self.assertGreater(len(students), 0)
        self.assertGreater(len(teachers), 0)
        self.assertGreater(len(classes), 0)

    def test_get_user_by_email(self):
        user = self.repo.get_user_by_email("headteacher@sams.edu")
        self.assertIsNotNone(user)
        self.assertIsInstance(user, Headteacher)

    def test_get_user_not_found_raises(self):
        with self.assertRaises(RecordNotFoundError):
            self.repo.get_user_by_id("U_DOES_NOT_EXIST")

    def test_get_user_by_email_not_found_raises(self):
        with self.assertRaises(RecordNotFoundError):
            self.repo.get_user_by_email("nobody@nowhere.com")

    def test_add_and_get_user(self):
        s = Student("U_TEST_99", "Test User", "test99@test.com", "Pass@1234")
        self.repo.add_user(s)
        retrieved = self.repo.get_user_by_id("U_TEST_99")
        self.assertEqual(retrieved.name, "Test User")

    def test_duplicate_user_id_raises(self):
        s1 = Student("U_DUP", "User One", "u1@test.com", "Pass@1234")
        s2 = Student("U_DUP", "User Two", "u2@test.com", "Pass@1234")
        self.repo.add_user(s1)
        with self.assertRaises(DuplicateEntryError):
            self.repo.add_user(s2)

    def test_duplicate_email_raises(self):
        s1 = Student("U_EM1", "User One", "same@test.com", "Pass@1234")
        s2 = Student("U_EM2", "User Two", "same@test.com", "Pass@1234")
        self.repo.add_user(s1)
        with self.assertRaises(DuplicateEntryError):
            self.repo.add_user(s2)

    def test_delete_user(self):
        s = Student("U_DEL", "Delete Me", "del@test.com", "Pass@1234")
        self.repo.add_user(s)
        self.repo.delete_user("U_DEL")
        with self.assertRaises(RecordNotFoundError):
            self.repo.get_user_by_id("U_DEL")

    def test_get_class_not_found_raises(self):
        with self.assertRaises(RecordNotFoundError):
            self.repo.get_class("C_NOT_EXIST")

    def test_has_attendance_for_date_false(self):
        future = date.today() + timedelta(days=100)
        result = self.repo.has_attendance_for_date("C101", future)
        self.assertFalse(result)


# ══════════════════════════════════════════════════════
# 4. USER FACTORY TESTS
# ══════════════════════════════════════════════════════
class TestUserFactory(unittest.TestCase):
    """Tests for UserFactory creational pattern."""

    def test_create_student(self):
        u = UserFactory.create_user("student", "U_F1", "Factory Student",
                                     "fs@test.com", "Pass@1234")
        self.assertIsInstance(u, Student)

    def test_create_teacher(self):
        u = UserFactory.create_user("teacher", "U_F2", "Factory Teacher",
                                     "ft@test.com", "Pass@1234", subject="Art")
        self.assertIsInstance(u, Teacher)
        self.assertEqual(u.subject, "Art")

    def test_create_headteacher(self):
        u = UserFactory.create_user("headteacher", "U_F3", "Factory Head",
                                     "fh@test.com", "Pass@1234")
        self.assertIsInstance(u, Headteacher)

    def test_invalid_role_raises(self):
        with self.assertRaises(ValidationError):
            UserFactory.create_user("admin_wizard", "U_F4", "No Role",
                                     "nr@test.com", "Pass@1234")

    def test_factory_returns_user_type(self):
        """Demonstrates polymorphism — all return User subclass."""
        for role, expected_type in [("student", Student), ("teacher", Teacher),
                                      ("headteacher", Headteacher)]:
            u = UserFactory.create_user(role, f"U_POLY_{role}", "Poly User",
                                         f"poly_{role}@test.com", "Pass@1234")
            self.assertIsInstance(u, User)
            self.assertIsInstance(u, expected_type)


# ══════════════════════════════════════════════════════
# 5. AUTH SERVICE TESTS
# ══════════════════════════════════════════════════════
class TestAuthService(unittest.TestCase):
    """Tests for authentication, registration and permissions."""

    def setUp(self):
        _reset_repository()
        self.auth = AuthService()

    def test_login_headteacher_success(self):
        user = self.auth.login("headteacher@sams.edu", "Admin@123")
        self.assertIsInstance(user, Headteacher)

    def test_login_teacher_success(self):
        user = self.auth.login("j.wilson@sams.edu", "Teacher@1")
        self.assertIsInstance(user, Teacher)

    def test_login_student_success(self):
        user = self.auth.login("alice@student.sams.edu", "Student@1")
        self.assertIsInstance(user, Student)

    def test_login_wrong_password_raises(self):
        with self.assertRaises(AuthenticationError):
            self.auth.login("headteacher@sams.edu", "WrongPassword")

    def test_login_unknown_email_raises(self):
        with self.assertRaises(AuthenticationError):
            self.auth.login("nobody@nowhere.com", "SomePass@1")

    def test_login_empty_email_raises(self):
        with self.assertRaises(ValidationError):
            self.auth.login("", "SomePass@1")

    def test_login_empty_password_raises(self):
        with self.assertRaises(ValidationError):
            self.auth.login("headteacher@sams.edu", "")

    def test_login_deactivated_account_raises(self):
        repo = Repository()
        user = repo.get_user_by_email("alice@student.sams.edu")
        user.deactivate()
        with self.assertRaises(AuthenticationError):
            self.auth.login("alice@student.sams.edu", "Student@1")

    def test_register_user_success(self):
        u = self.auth.register_user("student", "New Student", "new@test.com",
                                     "NewPass@1", "NewPass@1")
        self.assertIsNotNone(u)
        self.assertEqual(u.email, "new@test.com")

    def test_register_duplicate_email_raises(self):
        self.auth.register_user("student", "Stu One", "dup_reg@test.com",
                                 "Pass@1234", "Pass@1234")
        with self.assertRaises(DuplicateEntryError):
            self.auth.register_user("teacher", "Tea One", "dup_reg@test.com",
                                     "Pass@1234", "Pass@1234")

    def test_register_password_mismatch_raises(self):
        with self.assertRaises(ValidationError):
            self.auth.register_user("student", "Stu Mismatch", "mismatch@test.com",
                                     "Pass@1234", "Diff@5678")

    def test_register_short_password_raises(self):
        with self.assertRaises(ValidationError):
            self.auth.register_user("student", "Short Pass", "short@test.com", "123", "123")

    def test_check_permission_granted(self):
        ht = self.auth.login("headteacher@sams.edu", "Admin@123")
        self.auth.check_permission(ht, "validate_attendance")  # Should not raise

    def test_check_permission_denied_raises(self):
        student = self.auth.login("alice@student.sams.edu", "Student@1")
        with self.assertRaises(PermissionError):
            self.auth.check_permission(student, "alter_attendance")

    def test_has_permission_true(self):
        teacher = self.auth.login("j.wilson@sams.edu", "Teacher@1")
        self.assertTrue(self.auth.has_permission(teacher, "take_attendance"))

    def test_has_permission_false(self):
        student = self.auth.login("alice@student.sams.edu", "Student@1")
        self.assertFalse(self.auth.has_permission(student, "manage_students"))


# ══════════════════════════════════════════════════════
# 6. ATTENDANCE SERVICE TESTS
# ══════════════════════════════════════════════════════
class TestAttendanceService(unittest.TestCase):
    """Tests for attendance recording, validation, alteration and reporting."""

    def setUp(self):
        _reset_repository()
        self.svc = AttendanceService()
        self.auth = AuthService()
        self.repo = Repository()
        self.teacher = self.auth.login("j.wilson@sams.edu", "Teacher@1")
        self.headteacher = self.auth.login("headteacher@sams.edu", "Admin@123")
        self.student = self.auth.login("alice@student.sams.edu", "Student@1")

    def _get_today_attendance_map(self):
        classroom = self.repo.get_class("C101")
        return {sid: "Present" for sid in classroom.student_ids}

    def test_record_attendance_success(self):
        att_map = self._get_today_attendance_map()
        records = self.svc.record_attendance(self.teacher, "C101", date.today(), att_map)
        self.assertGreater(len(records), 0)

    def test_record_attendance_generates_notification_for_absent(self):
        classroom = self.repo.get_class("C101")
        att_map = {sid: "Absent" for sid in classroom.student_ids}
        today = date.today() + timedelta(days=10)
        self.svc.record_attendance(self.teacher, "C101", today, att_map)
        notifs = self.svc.get_notifications()
        self.assertGreater(len(notifs), 0)

    def test_record_attendance_duplicate_raises(self):
        att_map = self._get_today_attendance_map()
        self.svc.record_attendance(self.teacher, "C101", date.today(), att_map)
        with self.assertRaises(AttendanceError):
            self.svc.record_attendance(self.teacher, "C101", date.today(), att_map)

    def test_record_attendance_invalid_status_raises(self):
        att_map = {"U1004": "Flying"}
        with self.assertRaises(ValidationError):
            self.svc.record_attendance(self.teacher, "C101", date.today(), att_map)

    def test_record_attendance_student_no_permission_raises(self):
        att_map = {"U1004": "Present"}
        with self.assertRaises(PermissionError):
            self.svc.record_attendance(self.student, "C101", date.today(), att_map)

    def test_record_attendance_empty_class_id_raises(self):
        with self.assertRaises(ValidationError):
            self.svc.record_attendance(self.teacher, "", date.today(), {"U1004": "Present"})

    def test_record_attendance_empty_map_raises(self):
        with self.assertRaises(ValidationError):
            self.svc.record_attendance(self.teacher, "C101", date.today(), {})

    def test_validate_attendance_success(self):
        att_map = self._get_today_attendance_map()
        self.svc.record_attendance(self.teacher, "C101", date.today(), att_map)
        validated = self.svc.validate_attendance(self.headteacher, "C101", date.today())
        self.assertGreater(len(validated), 0)
        for r in validated:
            self.assertTrue(r.is_validated)

    def test_validate_attendance_no_records_raises(self):
        future = date.today() + timedelta(days=999)
        with self.assertRaises(AttendanceError):
            self.svc.validate_attendance(self.headteacher, "C101", future)

    def test_validate_attendance_teacher_cannot_validate_raises(self):
        att_map = self._get_today_attendance_map()
        self.svc.record_attendance(self.teacher, "C101", date.today(), att_map)
        with self.assertRaises(PermissionError):
            self.svc.validate_attendance(self.teacher, "C101", date.today())

    def test_alter_attendance_success(self):
        att_map = self._get_today_attendance_map()
        records = self.svc.record_attendance(self.teacher, "C101", date.today(), att_map)
        record_id = records[0].record_id
        altered = self.svc.alter_attendance(self.headteacher, record_id, "Excused",
                                              "Medical certificate received")
        self.assertEqual(altered.status, AttendanceStatus.EXCUSED)

    def test_alter_attendance_no_reason_raises(self):
        att_map = self._get_today_attendance_map()
        records = self.svc.record_attendance(self.teacher, "C101", date.today(), att_map)
        with self.assertRaises(ValidationError):
            self.svc.alter_attendance(self.headteacher, records[0].record_id, "Excused", "")

    def test_alter_attendance_teacher_cannot_alter_raises(self):
        att_map = self._get_today_attendance_map()
        records = self.svc.record_attendance(self.teacher, "C101", date.today(), att_map)
        with self.assertRaises(PermissionError):
            self.svc.alter_attendance(self.teacher, records[0].record_id,
                                       "Excused", "Some reason")

    def test_alter_attendance_invalid_status_raises(self):
        att_map = self._get_today_attendance_map()
        records = self.svc.record_attendance(self.teacher, "C101", date.today(), att_map)
        with self.assertRaises(ValidationError):
            self.svc.alter_attendance(self.headteacher, records[0].record_id,
                                       "SuperPresent", "reason")

    def test_generate_student_report(self):
        report = self.svc.generate_student_report(
            self.teacher, "U1004",
            date.today() - timedelta(days=30), date.today()
        )
        self.assertIn("attendance_percentage", report)
        self.assertIn("total_sessions", report)

    def test_generate_student_report_non_student_raises(self):
        with self.assertRaises(ValidationError):
            self.svc.generate_student_report(
                self.headteacher, self.teacher.user_id, None, None
            )

    def test_generate_class_report(self):
        report = self.svc.generate_class_report(self.teacher, "C101")
        self.assertIn("class", report)
        self.assertIn("total_records", report)

    def test_student_cannot_view_others_attendance(self):
        with self.assertRaises(PermissionError):
            self.svc.generate_student_report(self.student, "U1005", None, None)


# ══════════════════════════════════════════════════════
# 7. ADMIN SERVICE TESTS
# ══════════════════════════════════════════════════════
class TestAdminService(unittest.TestCase):
    """Tests for AdminService — student, teacher, class management."""

    def setUp(self):
        _reset_repository()
        self.admin = AdminService()
        self.auth = AuthService()
        self.headteacher = self.auth.login("headteacher@sams.edu", "Admin@123")
        self.teacher = self.auth.login("j.wilson@sams.edu", "Teacher@1")

    def test_add_student_success(self):
        s = self.admin.add_student(self.headteacher, "New Student", "new_stu@sams.edu",
                                    "Pass@1234", "C101", "parent@email.com")
        self.assertIsInstance(s, Student)
        self.assertEqual(s.name, "New Student")

    def test_add_student_invalid_email_raises(self):
        with self.assertRaises(ValidationError):
            self.admin.add_student(self.headteacher, "Bad Email", "not-valid",
                                    "Pass@1234", None)

    def test_add_student_teacher_no_permission_raises(self):
        with self.assertRaises(PermissionError):
            self.admin.add_student(self.teacher, "Sneaky Student", "sneaky@sams.edu",
                                    "Pass@1234", None)

    def test_remove_student_success(self):
        s = self.admin.add_student(self.headteacher, "Remove Me", "remove_me@sams.edu",
                                    "Pass@1234", None)
        self.admin.remove_student(self.headteacher, s.user_id)
        with self.assertRaises(RecordNotFoundError):
            Repository().get_user_by_id(s.user_id)

    def test_update_student_name(self):
        students = self.admin.get_all_students()
        s = students[0]
        self.admin.update_student(self.headteacher, s.user_id, name="Updated Name")
        self.assertEqual(s.name, "Updated Name")

    def test_add_teacher_success(self):
        t = self.admin.add_teacher(self.headteacher, "New Teacher", "new_tea@sams.edu",
                                    "Pass@1234", "Physics")
        self.assertIsInstance(t, Teacher)
        self.assertEqual(t.subject, "Physics")

    def test_remove_teacher_success(self):
        t = self.admin.add_teacher(self.headteacher, "Rm Teacher", "rm_tea@sams.edu", "Pass@1234")
        self.admin.remove_teacher(self.headteacher, t.user_id)
        with self.assertRaises(RecordNotFoundError):
            Repository().get_user_by_id(t.user_id)

    def test_assign_teacher_to_class(self):
        t = self.admin.add_teacher(self.headteacher, "Assign Teacher",
                                    "assign_tea@sams.edu", "Pass@1234")
        self.admin.assign_teacher_to_class(self.headteacher, t.user_id, "C103")
        cls = self.admin.get_class("C103")
        self.assertEqual(cls.teacher_id, t.user_id)

    def test_add_class_success(self):
        cls = self.admin.add_class(self.headteacher, "13A Physics", "Year 13")
        self.assertEqual(cls.class_name, "13A Physics")

    def test_add_class_empty_name_raises(self):
        with self.assertRaises(ValidationError):
            self.admin.add_class(self.headteacher, "", "Year 13")

    def test_remove_class_success(self):
        cls = self.admin.add_class(self.headteacher, "To Delete", "Year 9")
        self.admin.remove_class(self.headteacher, cls.class_id)
        with self.assertRaises(RecordNotFoundError):
            Repository().get_class(cls.class_id)

    def test_enrol_student_in_class(self):
        s = self.admin.add_student(self.headteacher, "Enrol Test", "enrol@sams.edu",
                                    "Pass@1234", None)
        self.admin.enrol_student_in_class(self.headteacher, s.user_id, "C103")
        cls = self.admin.get_class("C103")
        self.assertIn(s.user_id, cls.student_ids)

    def test_add_grade_success(self):
        students = self.admin.get_all_students()
        s = students[0]
        self.admin.add_grade(self.headteacher, s.user_id, "Drama", "B+")
        self.assertEqual(s.grades.get("Drama"), "B+")

    def test_add_grade_empty_subject_raises(self):
        students = self.admin.get_all_students()
        with self.assertRaises(ValidationError):
            self.admin.add_grade(self.headteacher, students[0].user_id, "", "A")

    def test_add_grade_empty_grade_raises(self):
        students = self.admin.get_all_students()
        with self.assertRaises(ValidationError):
            self.admin.add_grade(self.headteacher, students[0].user_id, "Art", "")


# ══════════════════════════════════════════════════════
# MAIN TEST RUNNER
# ══════════════════════════════════════════════════════
if __name__ == "__main__":
    print("=" * 65)
    print("  SAMS — Unit Test Suite")
    print("  CMP7001 Advanced Programming — Cardiff Met")
    print("=" * 65)
    loader = unittest.TestLoader()
    suite = unittest.TestSuite()

    for test_class in [
        TestUserModel,
        TestAttendanceModel,
        TestRepository,
        TestUserFactory,
        TestAuthService,
        TestAttendanceService,
        TestAdminService,
    ]:
        suite.addTests(loader.loadTestsFromTestCase(test_class))

    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)

    print("\n" + "=" * 65)
    passed = result.testsRun - len(result.failures) - len(result.errors)
    print(f"  Tests Run: {result.testsRun} | Passed: {passed} | "
          f"Failed: {len(result.failures)} | Errors: {len(result.errors)}")
    print("=" * 65)

    sys.exit(0 if result.wasSuccessful() else 1)
