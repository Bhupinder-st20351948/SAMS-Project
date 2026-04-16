# 🎓 SAMS — Student Attendance Management System

A fully functional prototype of a Student Attendance Management System built in **Python** using the **Streamlit** framework, following object-oriented design principles, design patterns, and best practices.

---

## 📋 Table of Contents

- [Quick Start](#-quick-start)
- [Demo Login Credentials](#-demo-login-credentials)
- [Design Patterns Implemented](#-design-patterns-implemented)
- [OOP Concepts](#-oop-concepts)
- [Running Unit Tests](#-running-unit-tests)
- [System Features](#-system-features)
- [Requirements Coverage](#-requirements-coverage)

---

## 🚀 Quick Start

### Prerequisites
- Python 3.9 or higher
- pip (Python package manager)

### Installation & Running

```bash
# 1. Clone or extract the project
cd sams

# 2. (Recommended) Create and activate a virtual environment
python -m venv venv

# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run the application
streamlit run app.py
```

The application will open automatically in your browser at `http://localhost:8501`

---

## 👤 Demo Login Credentials

| Role | Email | Password | Access Level |
|------|-------|----------|-------------|
| 🏫 Headteacher | `headteacher@sams.edu` | `Admin@123` | Full system access |
| 📚 Teacher (Maths) | `j.wilson@sams.edu` | `Teacher@1` | Classes 10A & 10B |
| 🔬 Teacher (Science) | `p.sharma@sams.edu` | `Teacher@2` | Class 11A |
| 🎒 Student | `alice@student.sams.edu` | `Student@1` | Own records only |

---


---

## 🏗️ Design Patterns Implemented

### Creational Patterns
| Pattern | Where | Description |
|---------|-------|-------------|
| **Singleton** | `services/repository.py` | `Repository` class — ensures only one data store exists. `Repository._instance` is checked before creation. |
| **Factory Method** | `services/auth_service.py` | `UserFactory.create_user()` — creates the correct User subclass (Student/Teacher/Headteacher) based on a role string without exposing instantiation logic. |

### Structural Patterns
| Pattern | Where | Description |
|---------|-------|-------------|
| **Facade** | `services/attendance_service.py` | `AttendanceService` provides a single, simplified interface over the complex attendance recording, notification, and reporting subsystems. |

### Behavioural Patterns
| Pattern | Where | Description |
|---------|-------|-------------|
| **Observer** | `services/attendance_service.py` | `AttendanceObserver` (abstract) / `NotificationObserver` (concrete) — automatically triggered when attendance is recorded; sends parent notifications. |
| **Strategy** | `services/auth_service.py` | Permission checking strategy varies by role — `user.get_permissions()` returns different sets per subclass. The `check_permission()` method applies this strategy uniformly. |

---

## 🧬 OOP Concepts

### Abstraction & Inheritance (Subtype Polymorphism)
```
User (Abstract Base Class)
├── Student     — view_own_attendance, view_own_grades
├── Teacher     — take_attendance, view_attendance, generate_reports
└── Headteacher — full system access including validate/alter
```

- `User` defines abstract methods `get_permissions()` and `get_dashboard_info()`
- Each subclass provides its own concrete implementation
- Callers use `User` type references — runtime dispatch selects correct method

### Encapsulation
- All model attributes are private (`_name`, `_email`, etc.)
- Controlled access via `@property` and `@setter` with validation

### Exception Hierarchy
```
SAMSException (base)
├── ValidationError        — invalid input data
├── AuthenticationError    — login failure
├── PermissionError        — unauthorised action
├── DuplicateEntryError    — duplicate record
├── RecordNotFoundError    — missing data
└── AttendanceError        — attendance-specific errors
```

---

## 🧪 Running Unit Tests

```bash
# From the sams/ directory
python -m pytest tests/test_sams.py -v

# Or using unittest directly
python tests/test_sams.py
```

The test suite contains **100 tests** across 7 test classes covering:
- User model validation (success + deliberate failure cases)
- Attendance model operations
- Repository Singleton behaviour
- UserFactory creation
- AuthService login/permission logic
- AttendanceService full workflow
- AdminService student/teacher/class management

---

## 🌟 System Features

### All User Roles
- ✅ Secure login with hashed passwords
- ✅ Role-based navigation menu
- ✅ Profile page with password change
- ✅ Input validation with clear error messages

### Teacher
- ✅ Take attendance for assigned classes via digital interface
- ✅ Select attendance status per student (Present/Absent/Late/Excused)
- ✅ Duplicate submission prevention
- ✅ View recorded attendance sessions
- ✅ Generate student and class reports
- ✅ View student roster per class

### Headteacher
- ✅ All teacher capabilities
- ✅ Validate submitted attendance sessions
- ✅ Alter (correct) any attendance record with mandatory reason
- ✅ Manage students (add, edit, remove, enrol in class)
- ✅ Manage teachers (add, remove, assign to classes)
- ✅ Manage classes (create, remove)
- ✅ Add/update student grades (system integration)
- ✅ View parent notification log
- ✅ Dashboard overview with pending validation alerts

### Student
- ✅ View own attendance records with date filtering
- ✅ Attendance percentage report with visual bar
- ✅ View own grades (integration with student data)
- ✅ See health notes on profile

### Automatic Features
- ✅ Parent notifications auto-generated for Absent/Late records
- ✅ Notification log maintained for Headteacher review
- ✅ Data pre-seeded with realistic demo content

---

## ✅ Requirements Coverage

| Requirement | Status | Implementation |
|------------|--------|----------------|
| Teachers take attendance from digital interface | ✅ | `Record Attendance` page |
| Store attendance in secure repository | ✅ | `Repository` Singleton with hashed passwords |
| Auto-generate daily/weekly reports | ✅ | `Reports` page with period selection |
| Notify parents | ✅ | `NotificationObserver` + notification log |
| Validation checks on data entry | ✅ | All models + services validate inputs |
| Admin tools for classes, teachers, students | ✅ | Full admin pages |
| Integration with grades / health records | ✅ | Student grades and health notes |
| Headteacher validates attendance | ✅ | `Validate Attendance` page |
| Different access levels | ✅ | 3 roles with distinct permissions |
| Headteacher can alter attendance | ✅ | `Alter Attendance` page |
| Class-based design (SRP) | ✅ | Separate model, service, UI layers |
| Design patterns (creational, structural, behavioural) | ✅ | Singleton, Factory, Facade, Observer, Strategy |
| Polymorphism | ✅ | Subtype: User hierarchy; get_permissions() dispatch |
| GUI menu system | ✅ | Streamlit sidebar navigation |
| Exception handling | ✅ | 6-level custom exception hierarchy |
| Unit tests | ✅ | 80+ tests in `tests/test_sams.py` |

---

