"""Student view pages: attendance, report, grades."""

import streamlit as st
import pandas as pd
from datetime import date, timedelta
from models.user import Student, ValidationError
from services.attendance_service import AttendanceService
from services.repository import Repository
from ui.styles import page_header, alert


def render_my_attendance(user: Student):
    page_header("📅", "My Attendance", "Your attendance records")
    svc = AttendanceService()

    col1, col2 = st.columns(2)
    with col1:
        from_date = st.date_input("From", value=date.today() - timedelta(days=30))
    with col2:
        to_date = st.date_input("To", value=date.today())

    if from_date > to_date:
        st.error("❌ 'From' date cannot be after 'To' date.")
        return

    try:
        report = svc.generate_student_report(user, user.user_id, from_date, to_date)
        records = report["records"]

        if not records:
            st.info("ℹ️ No attendance records found for the selected period.")
            return

        # Summary stats
        c1, c2, c3, c4 = st.columns(4)
        with c1: st.metric("Total Sessions", report["total_sessions"])
        with c2: st.metric("Present", report["present"])
        with c3: st.metric("Absent", report["absent"])
        with c4: st.metric("Attendance %", f"{report['attendance_percentage']}%")

        st.markdown("<br>", unsafe_allow_html=True)

        # Table
        rows = []
        for r in records:
            rows.append({
                "Date": r["session_date"],
                "Class": r["class_id"],
                "Status": r["status"],
                "Validated": "✅ Yes" if r["is_validated"] else "⏳ Pending",
                "Notes": r["notes"] or "—",
            })
        df = pd.DataFrame(rows)
        st.dataframe(df, use_container_width=True, hide_index=True)

    except Exception as e:
        st.error(f"❌ Error loading attendance: {e}")


def render_my_report(user: Student):
    page_header("📊", "My Attendance Report", "Summary statistics")
    svc = AttendanceService()

    period = st.selectbox("Report Period", ["Last 7 days", "Last 30 days", "Last 90 days", "All time"])
    period_map = {
        "Last 7 days": 7,
        "Last 30 days": 30,
        "Last 90 days": 90,
        "All time": None,
    }
    days = period_map[period]
    from_date = (date.today() - timedelta(days=days)) if days else None

    try:
        report = svc.generate_student_report(user, user.user_id, from_date, date.today())
        total = report["total_sessions"]
        if total == 0:
            st.info("ℹ️ No records found for this period.")
            return

        pct = report["attendance_percentage"]
        color = "#0e9f6e" if pct >= 90 else ("#e3a008" if pct >= 75 else "#e02424")

        st.markdown(f"""
        <div class="sams-card" style="text-align:center; padding:2rem;">
            <div style="font-size:3rem; font-weight:800; color:{color};">{pct}%</div>
            <div style="color:#6b7280; font-size:1rem; margin-top:.5rem;">Attendance Rate</div>
        </div>""", unsafe_allow_html=True)

        c1, c2, c3, c4 = st.columns(4)
        with c1: st.metric("📅 Total", total)
        with c2: st.metric("✅ Present", report["present"])
        with c3: st.metric("❌ Absent", report["absent"])
        with c4: st.metric("⏰ Late", report["late"])

        if pct < 75:
            st.error("🚨 Your attendance is critically low. Please speak with your teacher immediately.")
        elif pct < 90:
            st.warning("⚠️ Your attendance is below the recommended 90% threshold.")
        else:
            st.success("🌟 Excellent attendance record! Keep it up.")

    except Exception as e:
        st.error(f"❌ Error generating report: {e}")


def render_my_grades(user: Student):
    page_header("📝", "My Grades", "Academic performance records")

    if not user.grades:
        st.info("ℹ️ No grade records are currently available for your account.")
        return

    st.markdown("#### Current Grades")
    rows = [{"Subject": subj, "Grade": grade} for subj, grade in user.grades.items()]
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

    # Health notes (integration with other student data)
    if user.health_notes:
        st.markdown("#### 🏥 Health Notes")
        st.markdown(f"""
        <div class="sams-card" style="border-left:4px solid #0694a2; background:#e0f7fa;">
            {user.health_notes}
        </div>""", unsafe_allow_html=True)
