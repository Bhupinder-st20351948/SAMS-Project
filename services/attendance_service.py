"""
Attendance Service — Observer Design Pattern (Behavioural).
AttendanceService notifies registered observers (e.g. NotificationObserver)
whenever attendance is recorded.
Single Responsibility: Manages attendance recording and reporting logic only.
"""

from abc import ABC, abstractmethod
from typing import List, Optional, Dict
from datetime import date, timedelta
from models.user import User, Student, ValidationError, AttendanceError, PermissionError
from models.attendance import AttendanceRecord, AttendanceStatus, Notification
from services.repository import Repository
from services.auth_service import AuthService


# ─────────────────────────────────────────────
# BEHAVIOURAL PATTERN: Observer
# ─────────────────────────────────────────────
class AttendanceObserver(ABC):
    """Abstract observer — receives notifications when attendance is saved."""

    @abstractmethod
    def on_attendance_recorded(self, records: List[AttendanceRecord], class_id: str):
        pass

    @abstractmethod
    def on_attendance_validated(self, records: List[AttendanceRecord], validated_by: str):
        pass


class NotificationObserver(AttendanceObserver):
    """
    Concrete Observer: generates parent notifications for absent students.
    Demonstrates Single Responsibility — only handles notification logic.
    """

    def __init__(self, repo: Repository):
        self._repo = repo

    def on_attendance_recorded(self, records: List[AttendanceRecord], class_id: str):
        """Send notifications to parents of absent/late students."""
        for record in records:
            if record.status in (AttendanceStatus.ABSENT, AttendanceStatus.LATE):
                try:
                    student = self._repo.get_user_by_id(record.student_id)
                    if isinstance(student, Student) and student.parent_email:
                        status_word = record.status.value.lower()
                        notif_id = self._repo.generate_notification_id()
                        msg = (
                            f"Dear Parent/Guardian,\n\n"
                            f"This is an automated message from SAMS.\n"
                            f"Your child {student.name} was recorded as {status_word} "
                            f"on {record.session_date.strftime('%d %B %Y')} "
                            f"for class {record.class_id}.\n\n"
                            f"Please contact the school if you have any queries.\n\n"
                            f"SAMS - Student Attendance Management System"
                        )
                        notif = Notification(
                            notif_id,
                            recipient_email=student.parent_email,
                            subject=f"Attendance Alert: {student.name} - {record.status.value}",
                            message=msg,
                            student_name=student.name,
                        )
                        notif.mark_sent()
                        self._repo.add_notification(notif)
                except Exception:
                    pass  # Notifications are best-effort; don't fail the main operation

    def on_attendance_validated(self, records: List[AttendanceRecord], validated_by: str):
        pass  # Could send confirmation notifications here


# ─────────────────────────────────────────────
# STRUCTURAL PATTERN: Facade
# AttendanceService is a Facade over the complex
# attendance recording, reporting, and notification subsystems.
# ─────────────────────────────────────────────
class AttendanceService:
    """
    STRUCTURAL PATTERN: Facade
    Provides a simplified interface to the attendance subsystem.
    Also acts as the Subject in the Observer pattern.
    """

    def __init__(self):
        self._repo = Repository()
        self._auth = AuthService()
        self._observers: List[AttendanceObserver] = []
        # Auto-register notification observer
        self._observers.append(NotificationObserver(self._repo))

    def register_observer(self, observer: AttendanceObserver):
        self._observers.append(observer)

    def _notify_recorded(self, records: List[AttendanceRecord], class_id: str):
        for obs in self._observers:
            obs.on_attendance_recorded(records, class_id)

    def _notify_validated(self, records: List[AttendanceRecord], validated_by: str):
        for obs in self._observers:
            obs.on_attendance_validated(records, validated_by)

    # ── Record Attendance ──
    def record_attendance(self, teacher: User, class_id: str,
                          session_date: date,
                          attendance_map: Dict[str, str]) -> List[AttendanceRecord]:
        """
        Records attendance for an entire class in one session.
        attendance_map: {student_id -> status_string}
        """
        self._auth.check_permission(teacher, "take_attendance")

        if not class_id:
            raise ValidationError("Class ID is required.")
        if not attendance_map:
            raise ValidationError("Attendance data cannot be empty.")

        classroom = self._repo.get_class(class_id)

        # Check for duplicate submission
        if self._repo.has_attendance_for_date(class_id, session_date):
            raise AttendanceError(
                f"Attendance for class '{classroom.class_name}' on "
                f"{session_date.strftime('%d %b %Y')} has already been recorded."
            )

        records = []
        for student_id, status_str in attendance_map.items():
            try:
                status = AttendanceStatus(status_str)
            except ValueError:
                raise ValidationError(
                    f"Invalid attendance status '{status_str}'. "
                    f"Valid values: {[s.value for s in AttendanceStatus]}"
                )

            record_id = self._repo.generate_record_id()
            record = AttendanceRecord(
                record_id=record_id,
                student_id=student_id,
                class_id=class_id,
                session_date=session_date,
                status=status,
                recorded_by=teacher.user_id,
            )
            self._repo.add_attendance_record(record)
            records.append(record)

        self._notify_recorded(records, class_id)
        return records

    # ── Validate Attendance (Headteacher) ──
    def validate_attendance(self, headteacher: User, class_id: str,
                             session_date: date) -> List[AttendanceRecord]:
        """Headteacher validates all records for a class session."""
        self._auth.check_permission(headteacher, "validate_attendance")

        records = self._repo.get_attendance_by_class(class_id, session_date)
        if not records:
            raise AttendanceError(
                f"No attendance records found for class '{class_id}' "
                f"on {session_date.strftime('%d %b %Y')}."
            )

        validated = []
        for record in records:
            if not record.is_validated:
                record.validate(headteacher.user_id)
                validated.append(record)

        self._notify_validated(validated, headteacher.user_id)
        return validated

    # ── Alter Attendance (Headteacher only) ──
    def alter_attendance(self, headteacher: User, record_id: str,
                          new_status: str, reason: str = "") -> AttendanceRecord:
        """Headteacher corrects an existing attendance record."""
        self._auth.check_permission(headteacher, "alter_attendance")

        if not reason.strip():
            raise ValidationError("A reason must be provided when altering attendance.")

        try:
            status = AttendanceStatus(new_status)
        except ValueError:
            raise ValidationError(f"Invalid status '{new_status}'.")

        record = self._repo.get_attendance_record(record_id)
        record.alter(status, headteacher.user_id, reason)
        return record

    # ── Reports ──
    def generate_student_report(self, requester: User, student_id: str,
                                  from_date: Optional[date] = None,
                                  to_date: Optional[date] = None) -> dict:
        """Generates an attendance summary report for a student."""
        # Students may view their own records; teachers/HT may view any
        if requester.user_id == student_id:
            self._auth.check_permission(requester, "view_own_attendance")
        else:
            self._auth.check_permission(requester, "view_attendance")

        student = self._repo.get_user_by_id(student_id)
        if not isinstance(student, Student):
            raise ValidationError(f"User '{student_id}' is not a student.")

        records = self._repo.get_attendance_by_student(student_id, from_date, to_date)
        total = len(records)
        counts = {s: 0 for s in AttendanceStatus}
        for r in records:
            counts[r.status] += 1

        pct = round((counts[AttendanceStatus.PRESENT] / total * 100), 1) if total else 0

        return {
            "student": student.to_dict(),
            "from_date": from_date.isoformat() if from_date else None,
            "to_date": to_date.isoformat() if to_date else None,
            "total_sessions": total,
            "present": counts[AttendanceStatus.PRESENT],
            "absent": counts[AttendanceStatus.ABSENT],
            "late": counts[AttendanceStatus.LATE],
            "excused": counts[AttendanceStatus.EXCUSED],
            "attendance_percentage": pct,
            "records": [r.to_dict() for r in records],
        }

    def generate_class_report(self, requester: User, class_id: str,
                               from_date: Optional[date] = None,
                               to_date: Optional[date] = None) -> dict:
        """Generates an attendance summary for the whole class."""
        self._auth.check_permission(requester, "view_attendance")

        classroom = self._repo.get_class(class_id)
        records = self._repo.get_attendance_by_class(class_id)

        if from_date:
            records = [r for r in records if r.session_date >= from_date]
        if to_date:
            records = [r for r in records if r.session_date <= to_date]

        student_summary = {}
        for r in records:
            sid = r.student_id
            if sid not in student_summary:
                student_summary[sid] = {s.value: 0 for s in AttendanceStatus}
                student_summary[sid]["total"] = 0
            student_summary[sid][r.status.value] += 1
            student_summary[sid]["total"] += 1

        return {
            "class": classroom.to_dict(),
            "from_date": from_date.isoformat() if from_date else None,
            "to_date": to_date.isoformat() if to_date else None,
            "total_records": len(records),
            "student_summary": student_summary,
            "records": [r.to_dict() for r in records],
        }

    def get_weekly_report(self, requester: User, class_id: str) -> dict:
        today = date.today()
        start = today - timedelta(days=today.weekday())
        return self.generate_class_report(requester, class_id, start, today)

    def get_daily_report(self, requester: User, class_id: str,
                          report_date: Optional[date] = None) -> dict:
        d = report_date or date.today()
        return self.generate_class_report(requester, class_id, d, d)

    # ── Admin Helpers ──
    def get_unvalidated_sessions(self, class_id: Optional[str] = None) -> List[AttendanceRecord]:
        return self._repo.get_unvalidated_attendance(class_id)

    def get_notifications(self) -> List[Notification]:
        return self._repo.get_notifications()
