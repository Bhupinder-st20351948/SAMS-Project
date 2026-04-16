"""
Dashboard — main post-login layout with sidebar navigation.
Routes to sub-pages based on role and selection.
"""

import streamlit as st
from models.user import UserRole, Student, Teacher, Headteacher
from services.auth_service import AuthService


def render_sidebar(user) -> str:
    """Renders role-appropriate sidebar and returns the selected page key."""

    with st.sidebar:
        # User info pill
        role_emoji = {"student": "🎒", "teacher": "📚", "headteacher": "🏫"}.get(user.role.value, "👤")
        st.markdown(f"""
        <div class="user-pill">
            <div style="font-size:1.5rem; margin-bottom:.35rem;">{role_emoji}</div>
            <div class="user-name">{user.name}</div>
            <div class="user-role">{user.role.value.capitalize()}</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("---")

        # Navigation items by role
        pages = {}

        # Common
        pages["🏠 Dashboard"] = "home"

        if user.role == UserRole.STUDENT:
            pages["📅 My Attendance"] = "student_attendance"
            pages["📊 My Report"] = "student_report"
            pages["📝 My Grades"] = "student_grades"
            pages["👤 My Profile"] = "profile"

        elif user.role == UserRole.TEACHER:
            pages["✅ Record Attendance"] = "record_attendance"
            pages["📋 View Attendance"] = "view_attendance"
            pages["📊 Reports"] = "reports"
            pages["👥 My Students"] = "my_students"
            pages["👤 My Profile"] = "profile"

        elif user.role == UserRole.HEADTEACHER:
            pages["✅ Record Attendance"] = "record_attendance"
            pages["📋 View Attendance"] = "view_attendance"
            pages["🔍 Validate Attendance"] = "validate_attendance"
            pages["✏️ Alter Attendance"] = "alter_attendance"
            pages["📊 Reports"] = "reports"
            pages["👥 Manage Students"] = "manage_students"
            pages["👨‍🏫 Manage Teachers"] = "manage_teachers"
            pages["🏫 Manage Classes"] = "manage_classes"
            pages["🔔 Notifications"] = "notifications"
            pages["👤 My Profile"] = "profile"

        # Render buttons
        if "nav_page" not in st.session_state:
            st.session_state.nav_page = "home"

        for label, key in pages.items():
            btn_style = "primary" if st.session_state.nav_page == key else "secondary"
            if st.button(label, key=f"nav_{key}", use_container_width=True):
                st.session_state.nav_page = key
                st.rerun()

        st.markdown("---")
        if st.button("🚪 Sign Out", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()

    return st.session_state.get("nav_page", "home")


def _force_sidebar_open():
    """Inject JS that keeps the sidebar expanded and re-opens it if the user collapses it."""
    st.markdown("""
    <script>
    (function keepSidebarOpen() {
        function openSidebar() {
            const btn = window.parent.document.querySelector('[data-testid="collapsedControl"]');
            if (btn) { btn.click(); }
        }
        // Re-open immediately if already collapsed on load
        setTimeout(() => {
            const sidebar = window.parent.document.querySelector('[data-testid="stSidebar"]');
            if (sidebar) {
                const collapsed = sidebar.getAttribute('aria-expanded') === 'false'
                    || getComputedStyle(sidebar).transform.includes('matrix');
                if (collapsed) openSidebar();
            }
        }, 300);
    })();
    </script>
    """, unsafe_allow_html=True)


def render_dashboard():
    user = st.session_state.current_user
    # Force sidebar always expanded
    _force_sidebar_open()
    page = render_sidebar(user)

    # Route to page
    if page == "home":
        from ui.pages.home import render_home
        render_home(user)

    elif page == "student_attendance":
        from ui.pages.student_pages import render_my_attendance
        render_my_attendance(user)

    elif page == "student_report":
        from ui.pages.student_pages import render_my_report
        render_my_report(user)

    elif page == "student_grades":
        from ui.pages.student_pages import render_my_grades
        render_my_grades(user)

    elif page == "record_attendance":
        from ui.pages.attendance_pages import render_record_attendance
        render_record_attendance(user)

    elif page == "view_attendance":
        from ui.pages.attendance_pages import render_view_attendance
        render_view_attendance(user)

    elif page == "validate_attendance":
        from ui.pages.attendance_pages import render_validate_attendance
        render_validate_attendance(user)

    elif page == "alter_attendance":
        from ui.pages.attendance_pages import render_alter_attendance
        render_alter_attendance(user)

    elif page == "reports":
        from ui.pages.report_pages import render_reports
        render_reports(user)

    elif page == "manage_students":
        from ui.pages.admin_pages import render_manage_students
        render_manage_students(user)

    elif page == "manage_teachers":
        from ui.pages.admin_pages import render_manage_teachers
        render_manage_teachers(user)

    elif page == "manage_classes":
        from ui.pages.admin_pages import render_manage_classes
        render_manage_classes(user)

    elif page == "my_students":
        from ui.pages.admin_pages import render_my_students
        render_my_students(user)

    elif page == "notifications":
        from ui.pages.notification_page import render_notifications
        render_notifications(user)

    elif page == "profile":
        from ui.pages.profile_page import render_profile
        render_profile(user)

    else:
        st.error("Page not found.")
