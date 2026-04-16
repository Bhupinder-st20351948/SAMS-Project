"""
Global CSS styles for SAMS application.
Clean, professional educational system aesthetic.
"""

import streamlit as st


def inject_styles():
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@300;400;500;600;700;800&family=JetBrains+Mono:wght@400;500&display=swap');

    /* ── Root Variables ── */
    :root {
        --primary:       #1a56db;
        --primary-dark:  #1341a8;
        --primary-light: #e8f0fe;
        --success:       #0e9f6e;
        --success-light: #def7ec;
        --warning:       #e3a008;
        --warning-light: #fdf6b2;
        --danger:        #e02424;
        --danger-light:  #fde8e8;
        --info:          #0694a2;
        --info-light:    #e0f7fa;
        --neutral-50:    #f9fafb;
        --neutral-100:   #f3f4f6;
        --neutral-200:   #e5e7eb;
        --neutral-600:   #4b5563;
        --neutral-700:   #374151;
        --neutral-900:   #111827;
        --sidebar-bg:    #0f172a;
        --sidebar-text:  #cbd5e1;
        --card-shadow:   0 1px 3px rgba(0,0,0,.08), 0 1px 2px rgba(0,0,0,.04);
        --card-shadow-hover: 0 10px 25px rgba(0,0,0,.10);
        --radius:        12px;
        --radius-sm:     8px;
    }

    /* ── Global Font ── */
    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', sans-serif !important;
    }

    /* ── Hide Streamlit chrome ── */
    #MainMenu, footer, header { visibility: hidden; }
    .block-container { padding-top: 1.5rem !important; }

    /* ── Hide sidebar collapse/expand arrow buttons ── */
    /* This prevents the sidebar from being accidentally collapsed */
    [data-testid="collapsedControl"],
    button[kind="header"][data-testid="baseButton-header"],
    [data-testid="stSidebarCollapseButton"] {
        display: none !important;
    }

    /* ── Keep sidebar always visible ── */
    [data-testid="stSidebar"] {
        transform: none !important;
        min-width: 240px !important;
        transition: none !important;
    }

    /* ── Sidebar ── */
    [data-testid="stSidebar"] {
        background: var(--sidebar-bg) !important;
        border-right: 1px solid rgba(255,255,255,.06);
    }
    [data-testid="stSidebar"] * {
        color: var(--sidebar-text) !important;
    }
    [data-testid="stSidebar"] .stButton > button {
        background: transparent !important;
        color: var(--sidebar-text) !important;
        border: none !important;
        text-align: left !important;
        width: 100% !important;
        padding: .5rem 1rem !important;
        border-radius: var(--radius-sm) !important;
        font-size: .9rem !important;
        transition: background .2s !important;
    }
    [data-testid="stSidebar"] .stButton > button:hover {
        background: rgba(255,255,255,.08) !important;
    }

    /* ── Cards ── */
    .sams-card {
        background: white;
        border-radius: var(--radius);
        padding: 1.5rem;
        box-shadow: var(--card-shadow);
        border: 1px solid var(--neutral-200);
        margin-bottom: 1rem;
        transition: box-shadow .2s;
    }
    .sams-card:hover { box-shadow: var(--card-shadow-hover); }

    /* ── Stat Cards ── */
    .stat-card {
        background: white;
        border-radius: var(--radius);
        padding: 1.25rem 1.5rem;
        box-shadow: var(--card-shadow);
        border: 1px solid var(--neutral-200);
        display: flex;
        align-items: center;
        gap: 1rem;
    }
    .stat-icon {
        font-size: 2rem;
        width: 56px;
        height: 56px;
        display: flex;
        align-items: center;
        justify-content: center;
        border-radius: var(--radius-sm);
    }
    .stat-label { font-size: .8rem; color: var(--neutral-600); font-weight: 500; text-transform: uppercase; letter-spacing: .05em; }
    .stat-value { font-size: 1.8rem; font-weight: 700; color: var(--neutral-900); line-height: 1.1; }

    /* ── Page Header ── */
    .page-header {
        display: flex;
        align-items: center;
        gap: .75rem;
        margin-bottom: 1.5rem;
        padding-bottom: 1rem;
        border-bottom: 2px solid var(--neutral-100);
    }
    .page-header h1 {
        font-size: 1.6rem !important;
        font-weight: 700 !important;
        color: var(--neutral-900) !important;
        margin: 0 !important;
    }
    .page-header .subtitle {
        font-size: .875rem;
        color: var(--neutral-600);
        margin-top: .15rem;
    }

    /* ── Badges ── */
    .badge {
        display: inline-block;
        padding: .2rem .65rem;
        border-radius: 999px;
        font-size: .75rem;
        font-weight: 600;
        letter-spacing: .02em;
    }
    .badge-present  { background: var(--success-light); color: var(--success); }
    .badge-absent   { background: var(--danger-light);  color: var(--danger); }
    .badge-late     { background: var(--warning-light); color: var(--warning); }
    .badge-excused  { background: var(--info-light);    color: var(--info); }
    .badge-role     { background: var(--primary-light); color: var(--primary); }
    .badge-validated { background: var(--success-light); color: var(--success); }
    .badge-pending   { background: var(--warning-light); color: var(--warning); }

    /* ── Alerts ── */
    .alert {
        padding: .9rem 1.1rem;
        border-radius: var(--radius-sm);
        font-size: .9rem;
        margin: .75rem 0;
        display: flex;
        align-items: flex-start;
        gap: .6rem;
    }
    .alert-success { background: var(--success-light); border-left: 4px solid var(--success); color: #065f46; }
    .alert-error   { background: var(--danger-light);  border-left: 4px solid var(--danger);  color: #9b1c1c; }
    .alert-warning { background: var(--warning-light); border-left: 4px solid var(--warning); color: #92400e; }
    .alert-info    { background: var(--info-light);    border-left: 4px solid var(--info);    color: #164e63; }

    /* ── Table Styling ── */
    .dataframe { border-radius: var(--radius-sm) !important; overflow: hidden; }
    .dataframe th { background: var(--neutral-50) !important; font-weight: 600 !important; }

    /* ── Login Page ── */
    .login-container {
        max-width: 440px;
        margin: 4rem auto;
        background: white;
        border-radius: 20px;
        padding: 2.5rem;
        box-shadow: 0 20px 60px rgba(0,0,0,.12);
        border: 1px solid var(--neutral-200);
    }
    .login-logo {
        text-align: center;
        margin-bottom: 2rem;
    }
    .login-logo .school-icon {
        font-size: 3.5rem;
        display: block;
        margin-bottom: .5rem;
    }
    .login-logo h1 {
        font-size: 1.5rem !important;
        font-weight: 800 !important;
        color: var(--neutral-900) !important;
        margin: 0 !important;
    }
    .login-logo p {
        color: var(--neutral-600);
        font-size: .875rem;
        margin-top: .25rem;
    }

    /* ── Streamlit Button Override ── */
    .stButton > button {
        border-radius: var(--radius-sm) !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
        font-weight: 600 !important;
        transition: all .2s !important;
    }
    .stButton > button[kind="primary"] {
        background: var(--primary) !important;
        border-color: var(--primary) !important;
    }
    .stButton > button[kind="primary"]:hover {
        background: var(--primary-dark) !important;
        border-color: var(--primary-dark) !important;
    }

    /* ── Form inputs ── */
    .stTextInput input, .stSelectbox select, .stTextArea textarea {
        border-radius: var(--radius-sm) !important;
        font-family: 'Plus Jakarta Sans', sans-serif !important;
    }

    /* ── Sidebar Nav Active ── */
    .nav-active {
        background: rgba(26,86,219,.15) !important;
        color: #93c5fd !important;
        border-left: 3px solid #3b82f6;
    }

    /* ── User pill in sidebar ── */
    .user-pill {
        background: rgba(255,255,255,.07);
        border-radius: var(--radius);
        padding: .85rem 1rem;
        margin-bottom: 1.25rem;
        border: 1px solid rgba(255,255,255,.1);
    }
    .user-pill .user-name { font-weight: 700; font-size: 1rem; color: #f1f5f9 !important; }
    .user-pill .user-role { font-size: .78rem; color: #94a3b8 !important; text-transform: capitalize; }
    </style>
    """, unsafe_allow_html=True)


def alert(msg: str, kind: str = "info"):
    icons = {"success": "✅", "error": "❌", "warning": "⚠️", "info": "ℹ️"}
    icon = icons.get(kind, "ℹ️")
    st.markdown(f"""
    <div class="alert alert-{kind}">
        <span>{icon}</span>
        <span>{msg}</span>
    </div>""", unsafe_allow_html=True)


def page_header(icon: str, title: str, subtitle: str = ""):
    st.markdown(f"""
    <div class="page-header">
        <span style="font-size:1.8rem">{icon}</span>
        <div>
            <h1>{title}</h1>
            {f'<div class="subtitle">{subtitle}</div>' if subtitle else ''}
        </div>
    </div>""", unsafe_allow_html=True)


def stat_card(icon: str, label: str, value: str, bg: str = "#e8f0fe", color: str = "#1a56db"):
    st.markdown(f"""
    <div class="stat-card">
        <div class="stat-icon" style="background:{bg}; color:{color}">{icon}</div>
        <div>
            <div class="stat-label">{label}</div>
            <div class="stat-value">{value}</div>
        </div>
    </div>""", unsafe_allow_html=True)


def badge(text: str, kind: str = "present"):
    return f'<span class="badge badge-{kind}">{text}</span>'
