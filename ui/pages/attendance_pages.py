"""
Attendance Pages:
- Record attendance (Teacher / Headteacher)
- View attendance
- Validate attendance (Headteacher)
- Alter attendance (Headteacher)
"""

import streamlit as st
import pandas as pd
from datetime import date
from models.user import User, ValidationError, PermissionError, AttendanceError
from models.attendance import AttendanceStatus
from services.attendance_service import AttendanceService
from services.repository import Repository
from services.auth_service import AuthService
from ui.styles import page_header


def render_record_attendance(user: User):
    page_header("✅", "Record Attendance", "Mark attendance for a class session")

    repo = Repository()
    svc = AttendanceService()
    auth = AuthService()

    # Permission check
    if not auth.has_permission(user, "take_attendance"):
        st.error("🚫 You do not have permission to record attendance.")
        return

    # Determine available classes
    from models.user import Teacher
    if isinstance(user, Teacher):
        class_ids = user.assigned_classes
    else:
        class_ids = [c.class_id for c in repo.get_all_classes()]

    if not class_ids:
        st.warning("⚠️ You are not assigned to any classes. Contact the headteacher.")
        return

    classes = []
    for cid in class_ids:
        try:
            classes.append(repo.get_class(cid))
        except Exception:
            pass

    if not classes:
        st.warning("⚠️ No classes found.")
        return

    col1, col2 = st.columns([2, 1])
    with col1:
        class_options = {f"{c.class_name} ({c.class_id})": c.class_id for c in classes}
        selected_class_label = st.selectbox("Select Class", list(class_options.keys()))
        selected_class_id = class_options[selected_class_label]
    with col2:
        session_date = st.date_input("Session Date", value=date.today(),
                                      max_value=date.today())

    # Check if already done
    if repo.has_attendance_for_date(selected_class_id, session_date):
        st.warning(f"⚠️ Attendance for **{selected_class_label}** on "
                   f"**{session_date.strftime('%d %b %Y')}** has already been recorded.")
        st.info("💡 If you need to make corrections, the Headteacher can use 'Alter Attendance'.")
        return

    # Load students in this class
    try:
        classroom = repo.get_class(selected_class_id)
    except Exception as e:
        st.error(f"❌ Error loading class: {e}")
        return

    student_ids = classroom.student_ids
    if not student_ids:
        st.info("ℹ️ This class has no students enrolled.")
        return

    students = []
    for sid in student_ids:
        try:
            s = repo.get_user_by_id(sid)
            students.append(s)
        except Exception:
            pass

    if not students:
        st.info("ℹ️ No students found for this class.")
        return

    st.markdown(f"#### 📋 Marking Attendance — {len(students)} Student(s)")
    st.markdown(f"<small style='color:#6b7280;'>Class: **{classroom.class_name}** | Date: **{session_date.strftime('%d %B %Y')}**</small>", unsafe_allow_html=True)
    st.markdown("---")

    status_options = [s.value for s in AttendanceStatus]
    attendance_map = {}

    with st.form("attendance_form"):
        for s in students:
            col_name, col_status = st.columns([3, 2])
            with col_name:
                st.markdown(f"**{s.name}**  \n<small style='color:#6b7280;'>{s.email}</small>",
                            unsafe_allow_html=True)
            with col_status:
                status = st.selectbox(
                    "Status",
                    options=status_options,
                    index=0,
                    key=f"att_{s.user_id}",
                    label_visibility="collapsed"
                )
            attendance_map[s.user_id] = status
            st.markdown("<hr style='margin:.3rem 0; border-color:#f3f4f6;'>", unsafe_allow_html=True)

        submitted = st.form_submit_button("💾 Submit Attendance", type="primary", use_container_width=True)

    if submitted:
        # Validate: at least one student
        if not attendance_map:
            st.error("❌ No attendance data to submit.")
            return
        try:
            records = svc.record_attendance(user, selected_class_id, session_date, attendance_map)
            st.success(f"✅ Attendance recorded successfully for {len(records)} student(s).")
            st.info("📧 Parent notifications have been sent for any absent or late students.")
            st.balloons()
        except (ValidationError, AttendanceError, PermissionError) as e:
            st.error(f"❌ {e}")
        except Exception as e:
            st.error(f"❌ Unexpected error: {e}")


def render_view_attendance(user: User):
    page_header("📋", "View Attendance", "Browse recorded attendance sessions")

    repo = Repository()
    auth = AuthService()

    if not auth.has_permission(user, "view_attendance"):
        st.error("🚫 You do not have permission to view attendance.")
        return

    all_classes = repo.get_all_classes()
    if not all_classes:
        st.info("No classes found.")
        return

    # Filter by teacher if applicable
    from models.user import Teacher
    if isinstance(user, Teacher):
        all_classes = [c for c in all_classes if c.class_id in user.assigned_classes]

    class_options = {f"{c.class_name}": c.class_id for c in all_classes}
    selected_label = st.selectbox("Select Class", list(class_options.keys()))
    selected_id = class_options[selected_label]

    records = repo.get_attendance_by_class(selected_id)
    if not records:
        st.info(f"ℹ️ No attendance records found for **{selected_label}**.")
        return

    # Show sessions grouped by date
    dates = sorted(set(r.session_date for r in records), reverse=True)
    selected_date_str = st.selectbox("Session Date", [d.strftime("%d %b %Y") for d in dates])
    selected_date = next(d for d in dates if d.strftime("%d %b %Y") == selected_date_str)

    day_records = [r for r in records if r.session_date == selected_date]

    rows = []
    for r in day_records:
        try:
            s = repo.get_user_by_id(r.student_id)
            name = s.name
        except Exception:
            name = r.student_id

        rows.append({
            "Student": name,
            "Status": r.status.value,
            "Validated": "✅ Yes" if r.is_validated else "⏳ Pending",
            "Record ID": r.record_id,
            "Notes": r.notes or "—",
        })

    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)


def render_validate_attendance(user: User):
    page_header("🔍", "Validate Attendance", "Review and approve submitted attendance sessions")

    repo = Repository()
    svc = AttendanceService()
    auth = AuthService()

    if not auth.has_permission(user, "validate_attendance"):
        st.error("🚫 Only the Headteacher can validate attendance.")
        return

    pending = svc.get_unvalidated_sessions()
    if not pending:
        st.success("✅ All attendance records have already been validated. Nothing pending.")
        return

    # Group by class + date
    sessions = {}
    for r in pending:
        key = (r.class_id, r.session_date)
        sessions.setdefault(key, []).append(r)

    st.info(f"📋 {len(sessions)} session(s) awaiting validation.")

    for (class_id, sess_date), recs in sessions.items():
        try:
            cls = repo.get_class(class_id)
            class_name = cls.class_name
        except Exception:
            class_name = class_id

        with st.expander(f"📅 {class_name} — {sess_date.strftime('%d %B %Y')} ({len(recs)} records)", expanded=False):
            rows = []
            for r in recs:
                try:
                    s = repo.get_user_by_id(r.student_id)
                    name = s.name
                except Exception:
                    name = r.student_id
                rows.append({"Student": name, "Status": r.status.value, "Recorded By": r.recorded_by})

            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

            if st.button(f"✅ Validate This Session", key=f"val_{class_id}_{sess_date}"):
                try:
                    validated = svc.validate_attendance(user, class_id, sess_date)
                    st.success(f"✅ {len(validated)} record(s) validated successfully.")
                    st.rerun()
                except (PermissionError, AttendanceError, ValidationError) as e:
                    st.error(f"❌ {e}")
                except Exception as e:
                    st.error(f"❌ Unexpected error: {e}")


def render_alter_attendance(user: User):
    page_header("✏️", "Alter Attendance", "Correct an existing attendance record (Headteacher only)")

    repo = Repository()
    svc = AttendanceService()
    auth = AuthService()

    if not auth.has_permission(user, "alter_attendance"):
        st.error("🚫 Only the Headteacher can alter attendance records.")
        return

    all_classes = repo.get_all_classes()
    if not all_classes:
        st.info("No classes available.")
        return

    class_options = {f"{c.class_name}": c.class_id for c in all_classes}
    selected_label = st.selectbox("Select Class", list(class_options.keys()))
    selected_id = class_options[selected_label]

    records = repo.get_attendance_by_class(selected_id)
    if not records:
        st.info(f"ℹ️ No attendance records for **{selected_label}**.")
        return

    dates = sorted(set(r.session_date for r in records), reverse=True)
    selected_date_str = st.selectbox("Session Date", [d.strftime("%d %b %Y") for d in dates])
    selected_date = next(d for d in dates if d.strftime("%d %b %Y") == selected_date_str)

    day_records = [r for r in records if r.session_date == selected_date]

    # Build display rows
    record_map = {}
    for r in day_records:
        try:
            s = repo.get_user_by_id(r.student_id)
            label = f"{s.name} — Current: {r.status.value} (ID: {r.record_id})"
        except Exception:
            label = f"{r.student_id} — {r.status.value} (ID: {r.record_id})"
        record_map[label] = r.record_id

    selected_record_label = st.selectbox("Select Record to Alter", list(record_map.keys()))
    selected_record_id = record_map[selected_record_label]

    col1, col2 = st.columns(2)
    with col1:
        new_status = st.selectbox("New Status", [s.value for s in AttendanceStatus])
    with col2:
        reason = st.text_input("Reason for Alteration *", placeholder="e.g. Medical certificate received")

    if st.button("✏️ Apply Alteration", type="primary"):
        if not reason.strip():
            st.error("❌ A reason is required before altering an attendance record.")
        else:
            try:
                record = svc.alter_attendance(user, selected_record_id, new_status, reason)
                st.success(f"✅ Record **{selected_record_id}** updated to **{new_status}** successfully.")
            except (PermissionError, ValidationError, AttendanceError) as e:
                st.error(f"❌ {e}")
            except Exception as e:
                st.error(f"❌ Unexpected error: {e}")
