"""Standalone, presentation-focused CRISP sign-in screen.

Run with ``python -m streamlit run login.py``.
"""

import hmac

import streamlit as st
from components.auth_session import set_reviewer_session_cookie

LOGIN_CSS = """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
    :root { color-scheme: light; }
    html, body, [data-testid="stAppViewContainer"], .stApp {
        background: #F4FAF6 !important;
        color: #113825;
        font-family: Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif !important;
    }
    [data-testid="stHeader"], footer { display: none !important; }
    [data-testid="stMainBlockContainer"] {
        min-height: 100vh;
        max-width: 100% !important;
        padding: 0 18px !important;
        display: flex;
        align-items: center;
        justify-content: center;
        position: relative;
        z-index: 1;
    }
    [data-testid="stMainBlockContainer"]:before,
    [data-testid="stMainBlockContainer"]:after {
        content: ""; position: fixed; pointer-events: none; z-index: -1;
        bottom: -55px; height: 150px; left: -5vw; width: 110vw;
        border-radius: 50% 50% 0 0 / 48% 48% 0 0;
    }
    [data-testid="stMainBlockContainer"]:before {
        background: #E4F2E9; transform: rotate(-2deg) translateY(-18px);
        opacity: .85;
    }
    [data-testid="stMainBlockContainer"]:after {
        background: #D5EBDD; transform: rotate(2deg) translateY(17px);
        opacity: .7;
    }
    div[data-testid="stVerticalBlock"]:has(.login-card-top) {
        width: min(100%, 440px) !important;
        padding: 38px 40px 36px !important;
        background: #FFFFFF !important;
        border: 1px solid #D8EDE0 !important;
        border-radius: 16px !important;
        box-shadow: 0 16px 44px rgba(17, 56, 37, .09), 0 3px 10px rgba(17, 56, 37, .035) !important;
        gap: 0 !important;
        position: relative;
        z-index: 2;
    }
    .login-card-top { text-align: center; margin-bottom: 23px; }
    .login-icon {
        width: 54px; height: 54px; margin: 0 auto 18px;
        display: grid; place-items: center;
        border-radius: 16px; background: #EEF7F1;
    }
    .login-title {
        color: #113825; font-size: 28px; line-height: 1.2;
        font-weight: 700; letter-spacing: -.65px; margin: 0 0 8px;
    }
    .login-subtitle { color: #718278; font-size: 14px; line-height: 1.5; margin: 0; }
    [data-testid="stTextInput"] { margin-bottom: 14px !important; }
    [data-testid="stTextInput"] label {
        color: #294B39 !important; font-size: 13px !important;
        font-weight: 600 !important; margin-bottom: 7px !important;
    }
    [data-testid="stTextInput"] input {
        height: 46px !important; background: #FFFFFF !important;
        color: #173B28 !important; border: 1px solid #DCE7E0 !important;
        border-radius: 9px !important; padding: 0 13px !important;
        font-size: 14px !important; box-shadow: none !important;
    }
    [data-testid="stTextInput"] input:focus {
        border-color: #6BA883 !important; box-shadow: 0 0 0 3px rgba(27,102,62,.1) !important;
    }
    [data-testid="stButton"] { margin-top: 0 !important; }
    [data-testid="stButton"] button, [data-testid="stFormSubmitButton"] button {
        width: 100% !important; height: 47px !important;
        border: 0 !important; border-radius: 9px !important;
        background: #1B663E !important; color: #FFFFFF !important;
        box-shadow: 0 5px 12px rgba(27,102,62,.16) !important;
        font-size: 14px !important; font-weight: 600 !important;
        transition: background .18s ease, transform .18s ease !important;
    }
    [data-testid="stButton"] button:hover, [data-testid="stFormSubmitButton"] button:hover { background: #155735 !important; transform: translateY(-1px); }
    [data-testid="stButton"] button p, [data-testid="stFormSubmitButton"] button p { color: #FFFFFF !important; font-size: 14px !important; font-weight: 600 !important; }
    @media (max-width: 520px) {
        div[data-testid="stVerticalBlock"]:has(.login-card-top) { padding: 32px 24px !important; }
        .login-title { font-size: 26px; }
    }
    </style>
    """


def render_login():
    st.markdown(LOGIN_CSS, unsafe_allow_html=True)
    with st.container():
        st.markdown(
            """
        <div class="login-card-top">
          <div class="login-icon" aria-hidden="true">
            <svg width="29" height="29" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg">
              <path d="M16 3.5 26 7v7.8c0 6.7-4.2 11.1-10 14.1-5.8-3-10-7.4-10-14.1V7l10-3.5Z" stroke="#1B663E" stroke-width="2" stroke-linejoin="round"/>
              <path d="M11 19.8c5.9-.1 9.7-3.4 10.8-9.1-5.8.5-9.2 3.2-10.8 9.1Zm0 0c1.5-2.1 3.5-3.7 6.2-4.9" stroke="#1B663E" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>
            </svg>
          </div>
          <h1 class="login-title">Welcome Back</h1>
          <p class="login-subtitle">Sign in to access your workspace</p>
        </div>
            """,
            unsafe_allow_html=True,
        )
        try:
            auth = st.secrets["auth"]
            expected_username = str(auth["username"])
            expected_password = str(auth["password"])
        except (KeyError, FileNotFoundError):
            st.error("Reviewer sign-in is not configured. Add the [auth] username and password to Streamlit secrets, then restart the app.")
            st.code('[auth]\nusername = "your-reviewer-username"\npassword = "your-strong-password"', language="toml")
            return

        with st.form("reviewer_login", clear_on_submit=False):
            username = st.text_input("Username", placeholder="Enter your username", key="reviewer_username")
            password = st.text_input("Password", placeholder="Enter your password", type="password", key="reviewer_password")
            submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)

        if submitted:
            username_matches = hmac.compare_digest(username, expected_username)
            password_matches = hmac.compare_digest(password, expected_password)
            if username_matches and password_matches:
                st.session_state.reviewer_authenticated = True
                st.session_state.reviewer_welcome_acknowledged = False
                st.session_state.reviewer_logged_out = False
                set_reviewer_session_cookie(
                    expected_username,
                    expected_password,
                    welcome_acknowledged=False,
                )
                st.success("Sign-in successful. Opening CRISP…")
                st.rerun()
            st.error("Username or password is incorrect.")
