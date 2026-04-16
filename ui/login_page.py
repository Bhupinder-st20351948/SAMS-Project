"""
Login Page — handles user authentication UI.
"""

import streamlit as st
from services.auth_service import AuthService
from models.user import AuthenticationError, ValidationError


def render_login_page():
    auth_service = AuthService()

    # Centre the login form
    col1, col2, col3 = st.columns([1, 1.2, 1])
    with col2:
        st.markdown("""
        <div style="text-align:center; padding: 2rem 0 1.5rem;">
            <div style="font-size:3.5rem; margin-bottom:.5rem;">🎓</div>
            <h1 style="font-size:1.8rem; font-weight:800; color:#111827; margin:0;">SAMS</h1>
            <p style="color:#6b7280; font-size:.9rem; margin-top:.3rem;">
                Student Attendance Management System
            </p>
            <p style="color:#9ca3af; font-size:.8rem;"></p>
        </div>
        """, unsafe_allow_html=True)

        with st.container():
            st.markdown('<div class="sams-card">', unsafe_allow_html=True)

            tab_login, tab_demo = st.tabs(["🔐 Sign In", "👤 Demo Accounts"])

            with tab_login:
                st.markdown("#### Welcome back")
                st.markdown(
                    "<p style='color:#6b7280;font-size:.875rem;margin-bottom:1rem;'>"
                    "Enter your credentials to access the system.</p>",
                    unsafe_allow_html=True
                )

                with st.form("login_form", clear_on_submit=False):
                    email = st.text_input(
                        "Email Address",
                        placeholder="your@email.com",
                        help="Enter the email address associated with your account."
                    )
                    password = st.text_input(
                        "Password",
                        type="password",
                        placeholder="••••••••",
                        help="Your account password."
                    )
                    submitted = st.form_submit_button("Sign In →", type="primary", use_container_width=True)

                if submitted:
                    # Validate inputs before calling service
                    errors = []
                    if not email or not email.strip():
                        errors.append("Email address is required.")
                    if not password:
                        errors.append("Password is required.")

                    if errors:
                        for e in errors:
                            st.error(f"⚠️ {e}")
                    else:
                        try:
                            user = auth_service.login(email.strip(), password)
                            st.session_state.authenticated = True
                            st.session_state.current_user = user
                            st.session_state.page = "dashboard"
                            st.success(f"✅ Welcome back, {user.name}!")
                            st.rerun()
                        except (AuthenticationError, ValidationError) as e:
                            st.error(f"🔒 {e}")
                        except Exception as e:
                            st.error(f"❌ An unexpected error occurred: {e}")

            with tab_demo:
                st.markdown("#### Pre-loaded Demo Accounts")
                st.markdown(
                    "<p style='color:#6b7280;font-size:.85rem;'>Use these credentials to explore the system.</p>",
                    unsafe_allow_html=True
                )

                accounts = [
                    ("🏫 Headteacher", "headteacher@sams.edu", "Admin@123",
                     "Full system access — validate attendance, manage all users"),
                    ("📚 Teacher (Maths)", "j.wilson@sams.edu", "Teacher@1",
                     "Record attendance for classes 10A & 10B"),
                    ("🔬 Teacher (Science)", "p.sharma@sams.edu", "Teacher@2",
                     "Record attendance for class 11A"),
                    ("🎒 Student", "alice@student.sams.edu", "Student@1",
                     "View own attendance records and grades"),
                ]

                for label, em, pw, desc in accounts:
                    with st.expander(f"{label} — `{em}`"):
                        st.markdown(f"**Email:** `{em}`")
                        st.markdown(f"**Password:** `{pw}`")
                        st.caption(desc)
                        if st.button(f"Login as {label}", key=f"quick_{em}"):
                            try:
                                user = auth_service.login(em, pw)
                                st.session_state.authenticated = True
                                st.session_state.current_user = user
                                st.session_state.page = "dashboard"
                                st.rerun()
                            except Exception as e:
                                st.error(str(e))

            st.markdown('</div>', unsafe_allow_html=True)

        st.markdown(
            "<p style='text-align:center; color:#9ca3af; font-size:.75rem; margin-top:1.5rem;'>"
            "CMP7001 Advanced Programming</p>",
            unsafe_allow_html=True
        )
