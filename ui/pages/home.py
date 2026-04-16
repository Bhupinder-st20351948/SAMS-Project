"""Home dashboard page — role-specific overview and stats."""

import streamlit as st
from datetime import date
from models.user import UserRole, Student, Teacher, Headteacher
from services.repository import Repository
from services.attendance_service import AttendanceService
from ui.styles import page_header, stat_card


def render_home(user):
    repo = Repository()
    page_header("🏠", "Dashboard", f"Welcome back, {user.name}!")

    # ── Student Home ──
    if user.role == UserRole.STUDENT:
        _student_home(user, repo)

    # ── Teacher Home ──
    elif user.role == UserRole.TEACHER:
        _teacher_home(user, repo)

    # ── Headteacher Home ──
    elif user.role == UserRole.HEADTEACHER:
        _headteacher_home(user, repo)


def _student_home(user: Student, repo: Repository):
    from services.attendance_service import AttendanceService
    from datetime import timedelta

    svc = AttendanceService()
    today = date.today()
    thirty_days_ago = today - timedelta(days=30)

    try:
        report = svc.generate_student_report(user, user.user_id, thirty_days_ago, today)
        total = report["total_sessions"]
        present = report["present"]
        absent = report["absent"]
        late = report["late"]
        pct = report["attendance_percentage"]

        c1, c2, c3, c4 = st.columns(4)
        with c1: stat_card("📅", "Total Sessions", str(total), "#e8f0fe", "#1a56db")
        with c2: stat_card("✅", "Present", str(present), "#def7ec", "#0e9f6e")
        with c3: stat_card("❌", "Absent", str(absent), "#fde8e8", "#e02424")
        with c4: stat_card("⏰", "Late", str(late), "#fdf6b2", "#d97706")

        st.markdown("<br>", unsafe_allow_html=True)

        # Attendance percentage bar
        st.markdown("#### 📈 Attendance Rate (Last 30 Days)")
        color = "#0e9f6e" if pct >= 90 else ("#e3a008" if pct >= 75 else "#e02424")
        st.markdown(f"""
        <div style="background:#f3f4f6; border-radius:999px; height:24px; overflow:hidden; margin-bottom:.5rem;">
            <div style="background:{color}; width:{pct}%; height:100%; border-radius:999px;
                        display:flex; align-items:center; justify-content:center;
                        color:white; font-size:.8rem; font-weight:700;">
                {pct}%
            </div>
        </div>
        """, unsafe_allow_html=True)

        if pct < 75:
            st.warning("⚠️ Your attendance is below the 75% threshold. Please contact your teacher.")
        elif pct < 90:
            st.info("ℹ️ Good attendance! Aim for 90%+ to maintain excellent records.")
        else:
            st.success("🌟 Excellent attendance! Keep it up.")

    except Exception as e:
        st.error(f"❌ Could not load attendance data: {e}")

    # Class info
    if isinstance(user, Student) and user.class_id:
        try:
            classroom = repo.get_class(user.class_id)
            st.markdown("#### 🏫 My Class")
            st.markdown(f"""
            <div class="sams-card">
                <b>{classroom.class_name}</b> — {classroom.year_group}
            </div>""", unsafe_allow_html=True)
        except Exception:
            pass


def _teacher_home(user: Teacher, repo: Repository):
    classes = user.assigned_classes
    students = [s for s in repo.get_all_students() if s.class_id in classes]
    today = date.today()

    c1, c2, c3 = st.columns(3)
    with c1: stat_card("🏫", "My Classes", str(len(classes)), "#e8f0fe", "#1a56db")
    with c2: stat_card("👥", "My Students", str(len(students)), "#def7ec", "#0e9f6e")
    with c3: stat_card("📅", "Today", today.strftime("%d %b %Y"), "#f3f4f6", "#374151")

    st.markdown("<br>", unsafe_allow_html=True)

    # Check which classes still need attendance today
    st.markdown("#### ✅ Today's Attendance Status")
    if not classes:
        st.info("ℹ️ You are not assigned to any classes yet.")
    else:
        for cid in classes:
            try:
                classroom = repo.get_class(cid)
                done = repo.has_attendance_for_date(cid, today)
                icon = "✅" if done else "⏳"
                status = "Recorded" if done else "Not yet recorded"
                color = "#def7ec" if done else "#fdf6b2"
                border = "#0e9f6e" if done else "#e3a008"
                st.markdown(f"""
                <div style="background:{color}; border-left:4px solid {border};
                            border-radius:8px; padding:.75rem 1rem; margin-bottom:.5rem;">
                    {icon} <b>{classroom.class_name}</b> — {status}
                </div>""", unsafe_allow_html=True)
            except Exception:
                pass

    # Quick list of my students
    st.markdown("#### 👥 My Students")
    if not students:
        st.info("No students found in your classes.")
    else:
        for s in students:
            cls_name = ""
            try:
                cls_name = repo.get_class(s.class_id).class_name
            except Exception:
                pass
            st.markdown(f"• **{s.name}** — {cls_name} `{s.email}`")


def _headteacher_home(user: Headteacher, repo: Repository):
    all_students = repo.get_all_students()
    all_teachers = repo.get_all_teachers()
    all_classes = repo.get_all_classes()
    from services.attendance_service import AttendanceService
    svc = AttendanceService()
    pending = svc.get_unvalidated_sessions()
    notifs = svc.get_notifications()

    c1, c2, c3, c4 = st.columns(4)
    with c1: stat_card("👥", "Total Students", str(len(all_students)), "#e8f0fe", "#1a56db")
    with c2: stat_card("👨‍🏫", "Total Teachers", str(len(all_teachers)), "#def7ec", "#0e9f6e")
    with c3: stat_card("🏫", "Total Classes", str(len(all_classes)), "#fdf6b2", "#d97706")
    with c4: stat_card("🔔", "Pending Validation", str(len(pending)), "#fde8e8", "#e02424")

    st.markdown("<br>", unsafe_allow_html=True)

    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown("#### 🔍 Pending Attendance Validations")
        if not pending:
            st.success("✅ All attendance records have been validated.")
        else:
            seen = set()
            for r in pending[:10]:
                key = (r.class_id, r.session_date)
                if key not in seen:
                    seen.add(key)
                    try:
                        cls = repo.get_class(r.class_id)
                        st.markdown(f"""
                        <div class="sams-card" style="padding:.8rem 1rem;">
                            📋 <b>{cls.class_name}</b> — {r.session_date.strftime('%d %b %Y')}
                            <span class="badge badge-pending" style="margin-left:.5rem;">Pending</span>
                        </div>""", unsafe_allow_html=True)
                    except Exception:
                        pass

    with col_b:
        st.markdown("#### 🔔 Recent Notifications Sent")
        if not notifs:
            st.info("No notifications sent yet.")
        else:
            for n in notifs[-5:][::-1]:
                st.markdown(f"""
                <div class="sams-card" style="padding:.8rem 1rem;">
                    📧 <b>{n.student_name}</b> — {n.subject[:50]}
                    <div style="font-size:.78rem; color:#6b7280; margin-top:.2rem;">
                        {n.sent_at.strftime('%d %b %Y %H:%M')}
                    </div>
                </div>""", unsafe_allow_html=True)
