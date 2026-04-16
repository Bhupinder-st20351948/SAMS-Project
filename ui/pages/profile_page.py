"""Profile page — view and update own profile, change password."""

import streamlit as st
from models.user import User, Student, Teacher, Headteacher, ValidationError, AuthenticationError
from services.repository import Repository
from ui.styles import page_header


def render_profile(user: User):
    page_header("👤", "My Profile", "View and update your account details")

    repo = Repository()

    role_emoji = {"student": "🎒", "teacher": "📚", "headteacher": "🏫"}.get(user.role.value, "👤")

    # Profile header card
    st.markdown(f"""
    <div class="sams-card" style="display:flex; align-items:center; gap:1.5rem; padding:1.5rem;">
        <div style="font-size:3rem; background:#e8f0fe; border-radius:50%; width:72px; height:72px;
                    display:flex; align-items:center; justify-content:center;">{role_emoji}</div>
        <div>
            <div style="font-size:1.4rem; font-weight:700; color:#111827;">{user.name}</div>
            <div style="color:#6b7280; font-size:.9rem;">{user.email}</div>
            <span class="badge badge-role">{user.role.value.capitalize()}</span>
        </div>
    </div>""", unsafe_allow_html=True)

    # Role-specific info
    if isinstance(user, Student):
        _student_profile_info(user, repo)
    elif isinstance(user, Teacher):
        _teacher_profile_info(user, repo)

    # Permissions
    st.markdown("#### 🔐 My Permissions")
    perms = user.get_permissions()
    cols = st.columns(3)
    for i, perm in enumerate(perms):
        with cols[i % 3]:
            st.markdown(f"✅ `{perm}`")

    # Change password
    st.markdown("---")
    st.markdown("#### 🔑 Change Password")
    with st.form("change_pwd_form"):
        old_pwd = st.text_input("Current Password", type="password")
        new_pwd = st.text_input("New Password", type="password", help="Minimum 6 characters")
        confirm_pwd = st.text_input("Confirm New Password", type="password")
        pwd_submit = st.form_submit_button("🔑 Update Password", type="primary")

    if pwd_submit:
        errors = []
        if not old_pwd:
            errors.append("Current password is required.")
        if not new_pwd:
            errors.append("New password is required.")
        elif len(new_pwd) < 6:
            errors.append("New password must be at least 6 characters.")
        if new_pwd != confirm_pwd:
            errors.append("New passwords do not match.")
        if new_pwd and new_pwd == old_pwd:
            errors.append("New password must be different from current password.")

        if errors:
            for e in errors:
                st.error(f"❌ {e}")
        else:
            try:
                user.change_password(old_pwd, new_pwd)
                st.success("✅ Password updated successfully.")
            except (AuthenticationError, ValidationError) as e:
                st.error(f"❌ {e}")
            except Exception as e:
                st.error(f"❌ Unexpected error: {e}")


def _student_profile_info(user: Student, repo: Repository):
    st.markdown("#### 📋 Student Details")
    col1, col2 = st.columns(2)
    with col1:
        cls_name = "—"
        if user.class_id:
            try:
                cls_name = repo.get_class(user.class_id).class_name
            except Exception:
                cls_name = user.class_id
        st.markdown(f"**Class:** {cls_name}")
        st.markdown(f"**Parent/Guardian Email:** {user.parent_email or '—'}")
    with col2:
        st.markdown(f"**Account Status:** {'✅ Active' if user.is_active else '❌ Inactive'}")
        if user.health_notes:
            st.markdown(f"**Health Notes:** {user.health_notes}")

    if user.grades:
        st.markdown("#### 📝 My Grades")
        for subject, grade in user.grades.items():
            st.markdown(f"• **{subject}**: {grade}")


def _teacher_profile_info(user: Teacher, repo: Repository):
    st.markdown("#### 📋 Teacher Details")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"**Subject:** {user.subject or '—'}")
    with col2:
        if user.assigned_classes:
            class_names = []
            for cid in user.assigned_classes:
                try:
                    class_names.append(repo.get_class(cid).class_name)
                except Exception:
                    class_names.append(cid)
            st.markdown(f"**Assigned Classes:** {', '.join(class_names)}")
        else:
            st.markdown("**Assigned Classes:** —")
