"""
Admin Pages:
- Manage Students (add, edit, remove, enrol)
- Manage Teachers (add, remove, assign classes)
- Manage Classes (add, remove)
- My Students (teacher view)
"""

import streamlit as st
import pandas as pd
from models.user import User, ValidationError, PermissionError, DuplicateEntryError
from services.admin_service import AdminService
from services.repository import Repository
from services.auth_service import AuthService
from ui.styles import page_header


# ──────────────────────────────────────────────
# MANAGE STUDENTS
# ──────────────────────────────────────────────
def render_manage_students(user: User):
    page_header("👥", "Manage Students", "Add, edit, enrol and remove students")

    admin = AdminService()
    repo = Repository()
    auth = AuthService()

    if not auth.has_permission(user, "manage_students"):
        st.error("🚫 You do not have permission to manage students.")
        return

    tab_list, tab_add, tab_edit, tab_grades = st.tabs(
        ["📋 All Students", "➕ Add Student", "✏️ Edit / Remove", "📝 Add Grade"]
    )

    # ── List ──
    with tab_list:
        students = admin.get_all_students()
        if not students:
            st.info("No students registered yet.")
        else:
            rows = []
            for s in students:
                cls_name = ""
                if s.class_id:
                    try:
                        cls_name = repo.get_class(s.class_id).class_name
                    except Exception:
                        cls_name = s.class_id
                rows.append({
                    "ID": s.user_id,
                    "Name": s.name,
                    "Email": s.email,
                    "Class": cls_name or "—",
                    "Parent Email": s.parent_email or "—",
                    "Active": "✅" if s.is_active else "❌",
                })
            df = pd.DataFrame(rows)
            st.dataframe(df, use_container_width=True, hide_index=True)
            st.caption(f"Total: {len(students)} student(s)")

    # ── Add ──
    with tab_add:
        st.markdown("#### Register New Student")
        with st.form("add_student_form"):
            col1, col2 = st.columns(2)
            with col1:
                name = st.text_input("Full Name *", placeholder="e.g. John Smith")
                email = st.text_input("Email Address *", placeholder="john@student.sams.edu")
                parent_email = st.text_input("Parent Email", placeholder="parent@email.com")
            with col2:
                password = st.text_input("Password *", type="password", placeholder="Min 6 characters")
                confirm_pwd = st.text_input("Confirm Password *", type="password")
                dob = st.text_input("Date of Birth", placeholder="DD/MM/YYYY")

            classes = admin.get_all_classes()
            class_options = {"— None —": None}
            class_options.update({f"{c.class_name}": c.class_id for c in classes})
            selected_class_label = st.selectbox("Assign to Class", list(class_options.keys()))
            selected_class_id = class_options[selected_class_label]
            health_notes = st.text_area("Health Notes", placeholder="Any relevant health information...")

            submitted = st.form_submit_button("➕ Add Student", type="primary", use_container_width=True)

        if submitted:
            errors = []
            if not name.strip():
                errors.append("Full name is required.")
            if not email.strip():
                errors.append("Email address is required.")
            if not password:
                errors.append("Password is required.")
            if password and len(password) < 6:
                errors.append("Password must be at least 6 characters.")
            if password != confirm_pwd:
                errors.append("Passwords do not match.")
            if parent_email.strip():
                import re
                if not re.match(r'^[\w\.\+\-]+@[\w\-]+\.[a-zA-Z]{2,}$', parent_email.strip()):
                    errors.append(f"Invalid parent email format: '{parent_email}'")

            if errors:
                for e in errors:
                    st.error(f"❌ {e}")
            else:
                try:
                    student = admin.add_student(
                        user, name.strip(), email.strip().lower(), password,
                        selected_class_id, parent_email.strip(),
                        health_notes.strip(), dob.strip()
                    )
                    st.success(f"✅ Student **{student.name}** (ID: {student.user_id}) added successfully!")
                except (ValidationError, DuplicateEntryError, PermissionError) as e:
                    st.error(f"❌ {e}")
                except Exception as e:
                    st.error(f"❌ Unexpected error: {e}")

    # ── Edit / Remove ──
    with tab_edit:
        students = admin.get_all_students()
        if not students:
            st.info("No students to edit.")
        else:
            stu_options = {f"{s.name} ({s.user_id})": s.user_id for s in students}
            sel_label = st.selectbox("Select Student", list(stu_options.keys()), key="edit_stu_sel")
            sel_id = stu_options[sel_label]

            try:
                stu = admin.get_student(sel_id)

                with st.form("edit_student_form"):
                    col1, col2 = st.columns(2)
                    with col1:
                        new_name = st.text_input("Full Name", value=stu.name)
                        new_email = st.text_input("Email", value=stu.email)
                    with col2:
                        new_parent = st.text_input("Parent Email", value=stu.parent_email or "")
                        new_health = st.text_area("Health Notes", value=stu.health_notes or "")

                    classes = admin.get_all_classes()
                    cls_options_edit = {"— None —": None}
                    cls_options_edit.update({f"{c.class_name}": c.class_id for c in classes})
                    default_cls = next((k for k, v in cls_options_edit.items() if v == stu.class_id), "— None —")
                    new_class_label = st.selectbox("Class", list(cls_options_edit.keys()),
                                                    index=list(cls_options_edit.keys()).index(default_cls))
                    new_class_id = cls_options_edit[new_class_label]

                    update_btn = st.form_submit_button("💾 Save Changes", type="primary")

                if update_btn:
                    errors = []
                    if not new_name.strip():
                        errors.append("Name cannot be empty.")
                    if not new_email.strip():
                        errors.append("Email cannot be empty.")
                    if errors:
                        for e in errors:
                            st.error(f"❌ {e}")
                    else:
                        try:
                            admin.update_student(user, sel_id, name=new_name,
                                                  email=new_email, parent_email=new_parent,
                                                  health_notes=new_health)
                            if new_class_id and new_class_id != stu.class_id:
                                admin.enrol_student_in_class(user, sel_id, new_class_id)
                            st.success(f"✅ Student **{new_name}** updated successfully.")
                        except (ValidationError, DuplicateEntryError, PermissionError) as e:
                            st.error(f"❌ {e}")
                        except Exception as e:
                            st.error(f"❌ Unexpected error: {e}")

                st.markdown("---")
                st.markdown("#### ⚠️ Remove Student")
                st.warning(f"This will permanently delete **{stu.name}** from the system.")
                if st.button(f"🗑️ Remove {stu.name}", type="primary", key="remove_stu"):
                    try:
                        admin.remove_student(user, sel_id)
                        st.success(f"✅ Student removed successfully.")
                        st.rerun()
                    except (ValidationError, PermissionError) as e:
                        st.error(f"❌ {e}")
                    except Exception as e:
                        st.error(f"❌ Unexpected error: {e}")

            except Exception as e:
                st.error(f"❌ Error loading student: {e}")

    # ── Add Grade ──
    with tab_grades:
        st.markdown("#### Add / Update Student Grade")
        students = admin.get_all_students()
        if not students:
            st.info("No students available.")
        else:
            stu_options_g = {f"{s.name} ({s.user_id})": s.user_id for s in students}
            sel_g_label = st.selectbox("Select Student", list(stu_options_g.keys()), key="grade_stu")
            sel_g_id = stu_options_g[sel_g_label]

            with st.form("add_grade_form"):
                col1, col2 = st.columns(2)
                with col1:
                    subject = st.text_input("Subject *", placeholder="e.g. Mathematics")
                with col2:
                    grade = st.text_input("Grade *", placeholder="e.g. A, B+, 85%")
                submitted_g = st.form_submit_button("📝 Save Grade", type="primary")

            if submitted_g:
                if not subject.strip():
                    st.error("❌ Subject name is required.")
                elif not grade.strip():
                    st.error("❌ Grade value is required.")
                else:
                    try:
                        admin.add_grade(user, sel_g_id, subject, grade)
                        st.success(f"✅ Grade **{grade}** for **{subject}** saved successfully.")
                    except (ValidationError, PermissionError) as e:
                        st.error(f"❌ {e}")
                    except Exception as e:
                        st.error(f"❌ Unexpected error: {e}")

            # Show existing grades
            try:
                stu = admin.get_student(sel_g_id)
                if stu.grades:
                    st.markdown("##### Current Grades")
                    st.dataframe(
                        pd.DataFrame([{"Subject": k, "Grade": v} for k, v in stu.grades.items()]),
                        use_container_width=True, hide_index=True
                    )
            except Exception:
                pass


# ──────────────────────────────────────────────
# MANAGE TEACHERS
# ──────────────────────────────────────────────
def render_manage_teachers(user: User):
    page_header("👨‍🏫", "Manage Teachers", "Add, assign and remove teachers")

    admin = AdminService()
    repo = Repository()
    auth = AuthService()

    if not auth.has_permission(user, "manage_teachers"):
        st.error("🚫 You do not have permission to manage teachers.")
        return

    tab_list, tab_add, tab_assign, tab_remove = st.tabs(
        ["📋 All Teachers", "➕ Add Teacher", "🔗 Assign to Class", "🗑️ Remove"]
    )

    with tab_list:
        teachers = admin.get_all_teachers()
        if not teachers:
            st.info("No teachers registered yet.")
        else:
            rows = []
            for t in teachers:
                classes_str = ", ".join(t.assigned_classes) if t.assigned_classes else "—"
                rows.append({
                    "ID": t.user_id,
                    "Name": t.name,
                    "Email": t.email,
                    "Subject": t.subject or "—",
                    "Classes": classes_str,
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with tab_add:
        st.markdown("#### Register New Teacher")
        with st.form("add_teacher_form"):
            col1, col2 = st.columns(2)
            with col1:
                t_name = st.text_input("Full Name *")
                t_email = st.text_input("Email Address *")
            with col2:
                t_subject = st.text_input("Subject")
                t_password = st.text_input("Password *", type="password")
                t_confirm = st.text_input("Confirm Password *", type="password")
            t_submit = st.form_submit_button("➕ Add Teacher", type="primary", use_container_width=True)

        if t_submit:
            errors = []
            if not t_name.strip(): errors.append("Full name is required.")
            if not t_email.strip(): errors.append("Email address is required.")
            if not t_password: errors.append("Password is required.")
            if t_password and len(t_password) < 6: errors.append("Password must be at least 6 characters.")
            if t_password != t_confirm: errors.append("Passwords do not match.")

            if errors:
                for e in errors:
                    st.error(f"❌ {e}")
            else:
                try:
                    teacher = admin.add_teacher(user, t_name.strip(), t_email.strip().lower(),
                                                 t_password, t_subject.strip())
                    st.success(f"✅ Teacher **{teacher.name}** (ID: {teacher.user_id}) added!")
                except (ValidationError, DuplicateEntryError, PermissionError) as e:
                    st.error(f"❌ {e}")
                except Exception as e:
                    st.error(f"❌ Unexpected error: {e}")

    with tab_assign:
        st.markdown("#### Assign Teacher to Class")
        teachers = admin.get_all_teachers()
        classes = admin.get_all_classes()

        if not teachers:
            st.info("No teachers available.")
        elif not classes:
            st.info("No classes available.")
        else:
            t_options = {f"{t.name}": t.user_id for t in teachers}
            c_options = {f"{c.class_name}": c.class_id for c in classes}

            col1, col2 = st.columns(2)
            with col1:
                t_sel_label = st.selectbox("Select Teacher", list(t_options.keys()), key="assign_t")
                t_sel_id = t_options[t_sel_label]
            with col2:
                c_sel_label = st.selectbox("Select Class", list(c_options.keys()), key="assign_c")
                c_sel_id = c_options[c_sel_label]

            col_a, col_b = st.columns(2)
            with col_a:
                if st.button("🔗 Assign", type="primary"):
                    try:
                        admin.assign_teacher_to_class(user, t_sel_id, c_sel_id)
                        st.success(f"✅ Teacher assigned to **{c_sel_label}** successfully.")
                    except (ValidationError, PermissionError) as e:
                        st.error(f"❌ {e}")
                    except Exception as e:
                        st.error(f"❌ Unexpected error: {e}")
            with col_b:
                if st.button("🔓 Remove from Class"):
                    try:
                        admin.remove_teacher_from_class(user, t_sel_id, c_sel_id)
                        st.success(f"✅ Teacher removed from **{c_sel_label}**.")
                    except (ValidationError, PermissionError) as e:
                        st.error(f"❌ {e}")
                    except Exception as e:
                        st.error(f"❌ Unexpected error: {e}")

    with tab_remove:
        st.markdown("#### Remove Teacher")
        teachers = admin.get_all_teachers()
        if not teachers:
            st.info("No teachers to remove.")
        else:
            t_rm_options = {f"{t.name} ({t.user_id})": t.user_id for t in teachers}
            t_rm_label = st.selectbox("Select Teacher to Remove", list(t_rm_options.keys()), key="rm_t")
            t_rm_id = t_rm_options[t_rm_label]
            st.warning(f"⚠️ This will permanently remove **{t_rm_label}** from the system.")
            if st.button("🗑️ Remove Teacher", type="primary"):
                try:
                    admin.remove_teacher(user, t_rm_id)
                    st.success("✅ Teacher removed successfully.")
                    st.rerun()
                except (ValidationError, PermissionError) as e:
                    st.error(f"❌ {e}")
                except Exception as e:
                    st.error(f"❌ Unexpected error: {e}")


# ──────────────────────────────────────────────
# MANAGE CLASSES
# ──────────────────────────────────────────────
def render_manage_classes(user: User):
    page_header("🏫", "Manage Classes", "Create and manage school classes")

    admin = AdminService()
    repo = Repository()
    auth = AuthService()

    if not auth.has_permission(user, "manage_classes"):
        st.error("🚫 You do not have permission to manage classes.")
        return

    tab_list, tab_add, tab_remove = st.tabs(["📋 All Classes", "➕ Add Class", "🗑️ Remove Class"])

    with tab_list:
        classes = admin.get_all_classes()
        if not classes:
            st.info("No classes yet.")
        else:
            rows = []
            for c in classes:
                teacher_name = "—"
                if c.teacher_id:
                    try:
                        t = repo.get_user_by_id(c.teacher_id)
                        teacher_name = t.name
                    except Exception:
                        teacher_name = c.teacher_id
                rows.append({
                    "ID": c.class_id,
                    "Class Name": c.class_name,
                    "Year Group": c.year_group,
                    "Teacher": teacher_name,
                    "Students": len(c.student_ids),
                })
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    with tab_add:
        st.markdown("#### Create New Class")
        teachers = admin.get_all_teachers()
        t_options = {"— No Teacher —": None}
        t_options.update({f"{t.name}": t.user_id for t in teachers})

        with st.form("add_class_form"):
            col1, col2 = st.columns(2)
            with col1:
                class_name = st.text_input("Class Name *", placeholder="e.g. 10A - Mathematics")
                year_group = st.text_input("Year Group *", placeholder="e.g. Year 10")
            with col2:
                t_label = st.selectbox("Assign Teacher", list(t_options.keys()))
                t_id = t_options[t_label]
            add_cls_submit = st.form_submit_button("➕ Create Class", type="primary", use_container_width=True)

        if add_cls_submit:
            errors = []
            if not class_name.strip(): errors.append("Class name is required.")
            if not year_group.strip(): errors.append("Year group is required.")
            if errors:
                for e in errors:
                    st.error(f"❌ {e}")
            else:
                try:
                    cls = admin.add_class(user, class_name.strip(), year_group.strip(), t_id)
                    st.success(f"✅ Class **{cls.class_name}** (ID: {cls.class_id}) created!")
                except (ValidationError, PermissionError) as e:
                    st.error(f"❌ {e}")
                except Exception as e:
                    st.error(f"❌ Unexpected error: {e}")

    with tab_remove:
        classes = admin.get_all_classes()
        if not classes:
            st.info("No classes to remove.")
        else:
            cls_rm_options = {f"{c.class_name} ({c.class_id})": c.class_id for c in classes}
            cls_rm_label = st.selectbox("Select Class", list(cls_rm_options.keys()), key="rm_cls")
            cls_rm_id = cls_rm_options[cls_rm_label]
            st.warning(f"⚠️ Removing **{cls_rm_label}** will not delete student records, but they will lose their class assignment.")
            if st.button("🗑️ Remove Class", type="primary"):
                try:
                    admin.remove_class(user, cls_rm_id)
                    st.success("✅ Class removed.")
                    st.rerun()
                except (ValidationError, PermissionError) as e:
                    st.error(f"❌ {e}")
                except Exception as e:
                    st.error(f"❌ Unexpected error: {e}")


# ──────────────────────────────────────────────
# TEACHER — MY STUDENTS VIEW
# ──────────────────────────────────────────────
def render_my_students(user: User):
    page_header("👥", "My Students", "Students enrolled in your classes")

    from models.user import Teacher
    if not isinstance(user, Teacher):
        st.error("🚫 This page is for teachers only.")
        return

    repo = Repository()
    class_ids = user.assigned_classes
    if not class_ids:
        st.info("ℹ️ You are not assigned to any classes.")
        return

    for cid in class_ids:
        try:
            cls = repo.get_class(cid)
            students = [repo.get_user_by_id(sid) for sid in cls.student_ids]
            st.markdown(f"#### 🏫 {cls.class_name} — {cls.year_group}")
            if not students:
                st.info("No students enrolled.")
            else:
                rows = [{"Name": s.name, "Email": s.email,
                          "Parent Email": s.parent_email or "—"} for s in students]
                st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        except Exception as e:
            st.error(f"❌ Error loading class {cid}: {e}")
