"""Report generation pages."""

import streamlit as st
import pandas as pd
from datetime import date, timedelta
from models.user import User, ValidationError, PermissionError
from services.attendance_service import AttendanceService
from services.repository import Repository
from services.auth_service import AuthService
from ui.styles import page_header


def render_reports(user: User):
    page_header("📊", "Attendance Reports", "Generate daily, weekly and custom reports")

    repo = Repository()
    svc = AttendanceService()
    auth = AuthService()

    if not auth.has_permission(user, "generate_reports"):
        st.error("🚫 You do not have permission to generate reports.")
        return

    from models.user import Teacher
    all_classes = repo.get_all_classes()
    if isinstance(user, Teacher):
        all_classes = [c for c in all_classes if c.class_id in user.assigned_classes]

    if not all_classes:
        st.info("No classes available for reporting.")
        return

    tab_class, tab_student = st.tabs(["🏫 Class Report", "👤 Student Report"])

    # ── Class Report ──
    with tab_class:
        class_options = {f"{c.class_name}": c.class_id for c in all_classes}
        sel_label = st.selectbox("Select Class", list(class_options.keys()), key="rep_class")
        sel_id = class_options[sel_label]

        period = st.selectbox("Period", ["Today", "This Week", "Last 30 Days", "Custom Range"],
                               key="rep_period")
        today = date.today()

        from_date, to_date = None, None
        if period == "Today":
            from_date = to_date = today
        elif period == "This Week":
            from_date = today - timedelta(days=today.weekday())
            to_date = today
        elif period == "Last 30 Days":
            from_date = today - timedelta(days=30)
            to_date = today
        else:
            c1, c2 = st.columns(2)
            with c1: from_date = st.date_input("From", today - timedelta(days=7), key="from_r")
            with c2: to_date = st.date_input("To", today, key="to_r")
            if from_date > to_date:
                st.error("❌ 'From' date cannot be after 'To' date.")
                return

        if st.button("📊 Generate Class Report", type="primary"):
            try:
                report = svc.generate_class_report(user, sel_id, from_date, to_date)
                records = report["records"]

                if not records:
                    st.info("ℹ️ No records found for this period.")
                else:
                    c1, c2, c3 = st.columns(3)
                    with c1: st.metric("Total Records", report["total_records"])
                    with c2: st.metric("Period From", str(from_date) if from_date else "All time")
                    with c3: st.metric("Period To", str(to_date) if to_date else "Today")

                    # Per-student summary
                    st.markdown("#### Per-Student Summary")
                    rows = []
                    for sid, summary in report["student_summary"].items():
                        try:
                            s = repo.get_user_by_id(sid)
                            name = s.name
                        except Exception:
                            name = sid
                        total = summary["total"]
                        present = summary.get("Present", 0)
                        pct = round(present / total * 100, 1) if total else 0
                        rows.append({
                            "Student": name,
                            "Total": total,
                            "Present": present,
                            "Absent": summary.get("Absent", 0),
                            "Late": summary.get("Late", 0),
                            "Excused": summary.get("Excused", 0),
                            "Rate %": pct,
                        })
                    if rows:
                        df = pd.DataFrame(rows).sort_values("Rate %", ascending=False)
                        st.dataframe(df, use_container_width=True, hide_index=True)

            except (ValidationError, PermissionError) as e:
                st.error(f"❌ {e}")
            except Exception as e:
                st.error(f"❌ Unexpected error: {e}")

    # ── Student Report ──
    with tab_student:
        all_students = repo.get_all_students()

        # Filter to teacher's classes
        if isinstance(user, Teacher):
            class_ids = user.assigned_classes
            all_students = [s for s in all_students if s.class_id in class_ids]

        if not all_students:
            st.info("No students available.")
            return

        student_options = {f"{s.name} ({s.user_id})": s.user_id for s in all_students}
        sel_stu_label = st.selectbox("Select Student", list(student_options.keys()), key="rep_stu")
        sel_stu_id = student_options[sel_stu_label]

        period_s = st.selectbox("Period", ["Last 7 Days", "Last 30 Days", "Last 90 Days", "All Time"],
                                 key="rep_stu_period")
        period_days = {"Last 7 Days": 7, "Last 30 Days": 30, "Last 90 Days": 90, "All Time": None}
        days = period_days[period_s]
        from_s = (date.today() - timedelta(days=days)) if days else None

        if st.button("📊 Generate Student Report", type="primary", key="gen_stu"):
            try:
                report = svc.generate_student_report(user, sel_stu_id, from_s, date.today())
                total = report["total_sessions"]

                if total == 0:
                    st.info("ℹ️ No attendance records for this student in this period.")
                    return

                pct = report["attendance_percentage"]
                color = "#0e9f6e" if pct >= 90 else ("#e3a008" if pct >= 75 else "#e02424")

                c1, c2, c3, c4, c5 = st.columns(5)
                with c1: st.metric("Total", total)
                with c2: st.metric("Present", report["present"])
                with c3: st.metric("Absent", report["absent"])
                with c4: st.metric("Late", report["late"])
                with c5: st.metric("Rate %", f"{pct}%")

                # Attendance bar
                st.markdown(f"""
                <div style="background:#f3f4f6; border-radius:999px; height:20px; overflow:hidden; margin:1rem 0;">
                    <div style="background:{color}; width:{pct}%; height:100%; border-radius:999px;"></div>
                </div>""", unsafe_allow_html=True)

                # Detail table
                st.markdown("#### Session Details")
                rows = [{"Date": r["session_date"], "Class": r["class_id"],
                          "Status": r["status"],
                          "Validated": "✅" if r["is_validated"] else "⏳"}
                         for r in report["records"]]
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

            except (ValidationError, PermissionError) as e:
                st.error(f"❌ {e}")
            except Exception as e:
                st.error(f"❌ Unexpected error: {e}")
