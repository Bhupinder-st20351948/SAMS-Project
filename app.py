"""
SAMS — Student Attendance Management System
Main Streamlit Application Entry Point.
Handles session state, routing, and top-level layout.
"""

import streamlit as st
import sys
import os

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(__file__))

from models.user import UserRole
from ui.login_page import render_login_page
from ui.dashboard import render_dashboard
from ui.styles import inject_styles


def main():
    st.set_page_config(
        page_title="SAMS — Student Attendance Management",
        page_icon="🎓",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    inject_styles()

    # ── Session State Initialisation ──
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
    if "current_user" not in st.session_state:
        st.session_state.current_user = None
    if "page" not in st.session_state:
        st.session_state.page = "login"
    if "success_msg" not in st.session_state:
        st.session_state.success_msg = None
    if "error_msg" not in st.session_state:
        st.session_state.error_msg = None

    # ── Route ──
    if not st.session_state.authenticated:
        render_login_page()
    else:
        render_dashboard()


if __name__ == "__main__":
    main()
