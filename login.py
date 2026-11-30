"""CRISP sign-in and account registration screens."""

import hmac
import os
import streamlit as st

from components import user_accounts


def _credential_for(username):
    """Find a configured password in supported Streamlit Secrets formats."""
    username = str(username or "").strip()
    if not username:
        return None

    # Preferred flat format: username = "password".
    try:
        value = st.secrets.get(username)
        if isinstance(value, str) and value:
            return value
    except Exception:
        pass

    # Backward-compatible formats: [passwords], [users], or [auth].
    for section_name in ("passwords", "users"):
        try:
            section = st.secrets.get(section_name, {})
            value = section.get(username) if hasattr(section, "get") else None
            if isinstance(value, str) and value:
                return value
        except Exception:
            continue

    try:
        auth = st.secrets.get("auth", {})
        if (
            hasattr(auth, "get")
            and str(auth.get("username", "")).strip().casefold() == username.casefold()
        ):
            configured_password = str(auth.get("password", ""))
            return configured_password or None
    except Exception:
        pass

    # Environment variable fallback for hosts that inject secrets as env vars.
    try:
        env_username = os.getenv("CRISP_USERNAME", "").strip()
        env_password = os.getenv("CRISP_PASSWORD", "")
        if env_username and env_username.casefold() == username.casefold() and env_password:
            return env_password
    except Exception:
        pass
    return None


AUTH_CSS = """
<style>
  [data-testid="stHeader"],footer {display:none!important}
  .stApp {background:linear-gradient(135deg,#f1f8f4 0%,#f8fbf9 52%,#eaf5ef 100%)!important}
  .main .block-container,[data-testid="stMainBlockContainer"] {max-width:100%!important;padding:0!important}
  div[data-testid="stForm"]:has(.auth-card-marker) {width:100%!important;max-width:550px!important;margin:0 auto!important;padding:30px 36px!important;background:#fff!important;border:1px solid #cfe4d8!important;border-radius:18px!important;box-shadow:0 18px 46px rgba(6,78,59,.10)!important}
  .auth-card-marker {height:0;overflow:hidden}
  .auth-heading {text-align:center;margin-bottom:22px}
  .auth-heading h1 {font-size:28px;font-weight:800;color:#064e3b;margin:0 0 6px}
  .auth-heading p {font-size:14px;color:#718278;margin:0}
  [data-testid="stTextInput"] label {color:#294b39!important;font-size:13px!important;font-weight:650!important}
  [data-testid="stTextInput"] input {height:44px!important;background:white!important;color:#173b28!important;border:1px solid #dce7e0!important;border-radius:9px!important}
  [data-testid="stTextInput"] input:focus {border-color:#059669!important;box-shadow:0 0 0 3px rgba(5,150,105,.14)!important}
  div[data-testid="stForm"]:has(.auth-card-marker) [data-testid="stFormSubmitButton"] button {border:1px solid #047857!important;border-radius:999px!important;background:linear-gradient(100deg,#064e3b 0%,#047857 55%,#059669 100%)!important;color:#fff!important;font-weight:700!important;box-shadow:0 6px 16px rgba(6,78,59,.18)!important;transition:filter .18s ease,transform .18s ease!important}
  div[data-testid="stForm"]:has(.auth-card-marker) [data-testid="stFormSubmitButton"] button:hover {filter:brightness(1.06)!important;transform:translateY(-1px)!important;border-color:#065f46!important}
  div[data-testid="stForm"]:has(.auth-card-marker) [data-testid="stFormSubmitButton"] button p {color:#fff!important}
  [data-testid="stCheckbox"] input {accent-color:#059669!important}
  @media(max-width:700px) {div[data-testid="stForm"]:has(.auth-card-marker) {max-width:100%!important;padding:22px!important}}
  @media(prefers-reduced-motion:reduce) {div[data-testid="stForm"]:has(.auth-card-marker) [data-testid="stFormSubmitButton"] button {transition:none!important}}
</style>
"""


def _login_form():
    with st.form("crisp_login_form", clear_on_submit=False):
        st.markdown('<div class="auth-card-marker"></div><div class="auth-heading"><h1>Welcome to CRISP V1.0 (Beta Version)</h1><p>Sign in to access your workspace</p></div>', unsafe_allow_html=True)
        username = st.text_input("Username", placeholder="Enter your username", key="auth_login_username")
        show_password = st.checkbox("Show password", key="auth_login_show_password")
        password = st.text_input("Password", placeholder="Enter your password", type="default" if show_password else "password", key="auth_login_password")
        submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)
    if not submitted:
        return False
    expected_password = _credential_for(username)
    if (
        not expected_password
        or not password
        or not hmac.compare_digest(password.encode("utf-8"), expected_password.encode("utf-8"))
    ):
        st.error("Username or password is incorrect, or the account is inactive.")
        return False
    normalized_username = username.strip()
    user = {
        "id": None,
        "full_name": normalized_username,
        "email": "",
        "username": normalized_username,
        "institution": "CRISP Reviewer",
        "designation": "Reviewer",
        "access_role": "user",
        "is_active": 1,
    }
    st.session_state["authenticated"] = True
    st.session_state["username"] = normalized_username
    st.session_state.current_user = user
    st.session_state.auth_mode = "login"
    st.session_state.pop("auth_notice", None)
    st.session_state.reviewer_welcome_pending = True
    st.session_state.reviewer_welcome_acknowledged = False
    return True


def _signup_form():
    with st.form("crisp_signup_form", clear_on_submit=False):
        full_name = st.text_input("Full Name", key="signup_full_name", max_chars=120)
        email = st.text_input("Institutional Email Address", key="signup_email", max_chars=254)
        username = st.text_input("Username", key="signup_username", max_chars=40)
        institution = st.text_input("Institution / Organisation", key="signup_institution", max_chars=160)
        designation = st.text_input("Designation / Role", key="signup_designation", max_chars=120)
        show_password = st.checkbox("Show password", key="signup_show_password")
        password_type = "default" if show_password else "password"
        password = st.text_input("Password", key="signup_password", type=password_type)
        confirm_password = st.text_input("Confirm Password", key="signup_confirm_password", type=password_type)
        agree = st.checkbox("I agree to the CRISP terms and conditions", key="signup_terms")
        st.caption("Your account will have standard user access. Administrator permissions are assigned separately.")
        submitted = st.form_submit_button("Create Account", type="primary", use_container_width=True)
    if not submitted:
        return
    created, message = user_accounts.register_user(
        full_name, email, username, password, confirm_password, institution, designation, agree
    )
    if created:
        st.session_state.auth_mode = "login"
        st.session_state.auth_notice = message
        st.rerun()
    st.error(message)


def render_login():
    st.markdown(AUTH_CSS, unsafe_allow_html=True)
    # Signup is temporarily disabled; sign-in remains available for existing accounts.
    st.session_state.auth_mode = "login"
    left, center, right = st.columns([1, 1, 1])
    with center:
        notice = st.session_state.pop("auth_notice", None)
        if notice:
            st.success(notice)
        if _login_form():
            return True
    return False
