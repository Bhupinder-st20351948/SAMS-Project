"""Notification page — view sent parent notifications."""

import streamlit as st
import pandas as pd
from models.user import User, PermissionError
from services.attendance_service import AttendanceService
from services.auth_service import AuthService
from ui.styles import page_header


def render_notifications(user: User):
    page_header("🔔", "Parent Notifications", "Log of notifications sent to parents")

    auth = AuthService()
    if not auth.has_permission(user, "system_admin"):
        st.error("🚫 You do not have permission to view system notifications.")
        return

    svc = AttendanceService()
    notifications = svc.get_notifications()

    if not notifications:
        st.info("ℹ️ No notifications have been sent yet. They are triggered automatically when absent/late attendance is recorded.")
        return

    st.info(f"📧 **{len(notifications)}** notification(s) have been sent.")

    rows = []
    for n in reversed(notifications):
        rows.append({
            "ID": n.notification_id,
            "Student": n.student_name or "—",
            "Recipient": n.recipient_email,
            "Subject": n.subject,
            "Sent At": n.sent_at.strftime("%d %b %Y %H:%M"),
            "Status": "✅ Sent" if n.is_sent else "⏳ Pending",
        })
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

    # Preview a notification
    st.markdown("---")
    st.markdown("#### 📩 Preview Notification")
    notif_options = {f"{n.student_name} — {n.sent_at.strftime('%d %b %Y')} ({n.notification_id})": i
                     for i, n in enumerate(notifications)}
    if notif_options:
        sel_label = st.selectbox("Select Notification", list(notif_options.keys()))
        sel_idx = notif_options[sel_label]
        sel_notif = notifications[sel_idx]
        st.markdown(f"""
        <div class="sams-card" style="font-family: 'JetBrains Mono', monospace; font-size:.85rem;
                                       white-space: pre-wrap; background:#f9fafb;">
**To:** {sel_notif.recipient_email}
**Subject:** {sel_notif.subject}

{sel_notif.message}
        </div>""", unsafe_allow_html=True)
