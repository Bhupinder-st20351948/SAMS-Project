"""
Repository Service — Singleton Design Pattern (Creational).
Acts as the central, secure data repository for all SAMS data.
Single Responsibility: Only manages data persistence and retrieval.
"""

from typing import Dict, List, Optional
from models.user import (
    User, Student, Teacher, Headteacher, UserRole,
    ValidationError, DuplicateEntryError, RecordNotFoundError
)
from models.attendance import AttendanceRecord, ClassRoom, Notification
from datetime import date


class Repository:
    """
    CREATIONAL PATTERN: Singleton
    Ensures only one data store exists across the entire application.
    """

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialised = False
        return cls._instance

    def __init__(self):
        if self._initialised:
            return
        self._users: Dict[str, User] = {}            # user_id -> User
        self._email_index: Dict[str, str] = {}       # email -> user_id
        self._classes: Dict[str, ClassRoom] = {}     # class_id -> ClassRoom
        self._attendance: Dict[str, AttendanceRecord] = {}  # record_id -> record
        self._notifications: List[Notification] = []
        self._id_counters = {"user": 1000, "class": 100, "record": 10000, "notif": 1}
        self._initialised = True
        self._seed_data()

    # ── ID Generation ──
    def _next_id(self, prefix: str) -> str:
        key_map = {"U": "user", "C": "class", "R": "record", "N": "notif"}
        key = key_map.get(prefix, "user")
        self._id_counters[key] += 1
        return f"{prefix}{self._id_counters[key]}"

    # ── User Operations ──
    def add_user(self, user: User):
        if user.user_id in self._users:
            raise DuplicateEntryError(f"User ID '{user.user_id}' already exists.")
        if user.email in self._email_index:
            raise DuplicateEntryError(f"Email '{user.email}' is already registered.")
        self._users[user.user_id] = user
        self._email_index[user.email] = user.user_id

    def get_user_by_id(self, user_id: str) -> User:
        user = self._users.get(user_id)
        if not user:
            raise RecordNotFoundError(f"No user found with ID '{user_id}'.")
        return user

    def get_user_by_email(self, email: str) -> User:
        user_id = self._email_index.get(email)
        if not user_id:
            raise RecordNotFoundError(f"No user found with email '{email}'.")
        return self._users[user_id]

    def get_all_users(self, role: Optional[UserRole] = None) -> List[User]:
        users = list(self._users.values())
        if role:
            users = [u for u in users if u.role == role]
        return users

    def get_all_students(self) -> List[Student]:
        return [u for u in self._users.values() if isinstance(u, Student)]

    def get_all_teachers(self) -> List[Teacher]:
        return [u for u in self._users.values() if isinstance(u, Teacher)]

    def update_user_email(self, user_id: str, old_email: str, new_email: str):
        if new_email in self._email_index:
            raise DuplicateEntryError(f"Email '{new_email}' is already in use.")
        del self._email_index[old_email]
        self._email_index[new_email] = user_id

    def delete_user(self, user_id: str):
        user = self.get_user_by_id(user_id)
        del self._email_index[user.email]
        del self._users[user_id]

    def generate_user_id(self) -> str:
        return self._next_id("U")

    # ── Class Operations ──
    def add_class(self, classroom: ClassRoom):
        if classroom.class_id in self._classes:
            raise DuplicateEntryError(f"Class '{classroom.class_id}' already exists.")
        self._classes[classroom.class_id] = classroom

    def get_class(self, class_id: str) -> ClassRoom:
        cls = self._classes.get(class_id)
        if not cls:
            raise RecordNotFoundError(f"No class found with ID '{class_id}'.")
        return cls

    def get_all_classes(self) -> List[ClassRoom]:
        return list(self._classes.values())

    def delete_class(self, class_id: str):
        if class_id not in self._classes:
            raise RecordNotFoundError(f"Class '{class_id}' not found.")
        del self._classes[class_id]

    def generate_class_id(self) -> str:
        return self._next_id("C")

    # ── Attendance Operations ──
    def add_attendance_record(self, record: AttendanceRecord):
        if record.record_id in self._attendance:
            raise DuplicateEntryError(f"Attendance record '{record.record_id}' already exists.")
        self._attendance[record.record_id] = record

    def get_attendance_record(self, record_id: str) -> AttendanceRecord:
        rec = self._attendance.get(record_id)
        if not rec:
            raise RecordNotFoundError(f"Attendance record '{record_id}' not found.")
        return rec

    def get_attendance_by_student(self, student_id: str,
                                   from_date: Optional[date] = None,
                                   to_date: Optional[date] = None) -> List[AttendanceRecord]:
        records = [r for r in self._attendance.values() if r.student_id == student_id]
        if from_date:
            records = [r for r in records if r.session_date >= from_date]
        if to_date:
            records = [r for r in records if r.session_date <= to_date]
        return sorted(records, key=lambda r: r.session_date, reverse=True)

    def get_attendance_by_class(self, class_id: str,
                                 session_date: Optional[date] = None) -> List[AttendanceRecord]:
        records = [r for r in self._attendance.values() if r.class_id == class_id]
        if session_date:
            records = [r for r in records if r.session_date == session_date]
        return sorted(records, key=lambda r: r.session_date, reverse=True)

    def get_unvalidated_attendance(self, class_id: Optional[str] = None) -> List[AttendanceRecord]:
        records = [r for r in self._attendance.values() if not r.is_validated]
        if class_id:
            records = [r for r in records if r.class_id == class_id]
        return records

    def has_attendance_for_date(self, class_id: str, session_date: date) -> bool:
        return any(
            r.class_id == class_id and r.session_date == session_date
            for r in self._attendance.values()
        )

    def generate_record_id(self) -> str:
        return self._next_id("R")

    # ── Notification Operations ──
    def add_notification(self, notification: Notification):
        self._notifications.append(notification)

    def get_notifications(self) -> List[Notification]:
        return list(self._notifications)

    def generate_notification_id(self) -> str:
        return self._next_id("N")

    # ─────────────────────────────────────────────
    # Seed Data — pre-populated demo accounts
    # ─────────────────────────────────────────────
    def _seed_data(self):
        # Headteacher
        ht = Headteacher("U1001", "Dr. Sarah Mitchell", "headteacher@sams.edu", "Admin@123")
        self._users[ht.user_id] = ht
        self._email_index[ht.email] = ht.user_id

        # Teachers
        t1 = Teacher("U1002", "Mr. James Wilson", "j.wilson@sams.edu", "Teacher@1",
                     subject="Mathematics", assigned_classes=["C101", "C102"])
        t2 = Teacher("U1003", "Ms. Priya Sharma", "p.sharma@sams.edu", "Teacher@2",
                     subject="Science", assigned_classes=["C103"])
        for t in [t1, t2]:
            self._users[t.user_id] = t
            self._email_index[t.email] = t.user_id

        # Students
        students_data = [
            ("U1004", "Alice Johnson", "alice@student.sams.edu", "Student@1", "C101", "parent.alice@email.com"),
            ("U1005", "Bob Carter", "bob@student.sams.edu", "Student@2", "C101", "parent.bob@email.com"),
            ("U1006", "Clara Patel", "clara@student.sams.edu", "Student@3", "C102", "parent.clara@email.com"),
            ("U1007", "David Okafor", "david@student.sams.edu", "Student@4", "C102", "parent.david@email.com"),
            ("U1008", "Emma Lee", "emma@student.sams.edu", "Student@5", "C103", "parent.emma@email.com"),
        ]
        for uid, name, email, pwd, cid, parent in students_data:
            s = Student(uid, name, email, pwd, class_id=cid, parent_email=parent)
            s.add_grade("Mathematics", "A")
            s.add_grade("Science", "B+")
            self._users[s.user_id] = s
            self._email_index[s.email] = s.user_id

        # Classes
        classes_data = [
            ("C101", "10A - Mathematics", "Year 10", "U1002"),
            ("C102", "10B - Mathematics", "Year 10", "U1002"),
            ("C103", "11A - Science", "Year 11", "U1003"),
        ]
        for cid, cname, year, tid in classes_data:
            cls = ClassRoom(cid, cname, year, tid)
            self._classes[cid] = cls

        # Assign students to classes
        self._classes["C101"].add_student("U1004")
        self._classes["C101"].add_student("U1005")
        self._classes["C102"].add_student("U1006")
        self._classes["C102"].add_student("U1007")
        self._classes["C103"].add_student("U1008")

        # Sample attendance records
        from models.attendance import AttendanceStatus
        today = date.today()
        from datetime import timedelta

        sample_records = [
            ("R10001", "U1004", "C101", today - timedelta(days=1), AttendanceStatus.PRESENT, "U1002"),
            ("R10002", "U1005", "C101", today - timedelta(days=1), AttendanceStatus.ABSENT, "U1002"),
            ("R10003", "U1006", "C102", today - timedelta(days=1), AttendanceStatus.LATE, "U1002"),
            ("R10004", "U1007", "C102", today - timedelta(days=1), AttendanceStatus.PRESENT, "U1002"),
            ("R10005", "U1008", "C103", today - timedelta(days=2), AttendanceStatus.PRESENT, "U1003"),
        ]
        for rid, sid, cid, d, status, recorder in sample_records:
            rec = AttendanceRecord(rid, sid, cid, d, status, recorder)
            self._attendance[rid] = rec

        self._id_counters = {"user": 1008, "class": 103, "record": 10005, "notif": 1}
