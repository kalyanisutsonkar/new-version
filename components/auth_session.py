"""Signed browser-session cookies for keeping reviewer login across page loads."""

import base64
import hashlib
import hmac
import json

import streamlit as st


COOKIE_NAME = "crisp_reviewer_session"


def _encode(payload):
    return base64.urlsafe_b64encode(payload).decode("ascii").rstrip("=")


def _decode(value):
    return base64.urlsafe_b64decode(value + "=" * (-len(value) % 4))


def _make_token(username, password, welcome_acknowledged):
    payload = json.dumps(
        {"username": username, "welcome_acknowledged": bool(welcome_acknowledged)},
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    encoded_payload = _encode(payload)
    signature = hmac.new(password.encode("utf-8"), encoded_payload.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{encoded_payload}.{signature}"


def _read_token(token, expected_username, password):
    if not token or "." not in token:
        return None
    encoded_payload, signature = token.rsplit(".", 1)
    expected_signature = hmac.new(password.encode("utf-8"), encoded_payload.encode("ascii"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(signature, expected_signature):
        return None
    try:
        payload = json.loads(_decode(encoded_payload))
    except (ValueError, TypeError, UnicodeDecodeError):
        return None
    if not hmac.compare_digest(str(payload.get("username", "")), expected_username):
        return None
    return bool(payload.get("welcome_acknowledged", False))


def restore_reviewer_session():
    """Restore reviewer auth after a full page navigation, if its cookie is valid."""
    try:
        auth = st.secrets["auth"]
        username = str(auth["username"])
        password = str(auth["password"])
        cookie_value = st.context.cookies.get(COOKIE_NAME)
    except (KeyError, FileNotFoundError, AttributeError):
        return False

    welcome_acknowledged = _read_token(cookie_value, username, password)
    if welcome_acknowledged is None:
        return False
    st.session_state.reviewer_authenticated = True
    st.session_state.reviewer_welcome_acknowledged = welcome_acknowledged
    return True


def configured_reviewer():
    """Return the single reviewer configured in Streamlit Secrets, if present."""
    try:
        auth = st.secrets["auth"]
        username = str(auth["username"]).strip()
        password = str(auth["password"])
    except (KeyError, FileNotFoundError, AttributeError, TypeError):
        return None
    return (username, password) if username and password else None


def set_reviewer_session_cookie(username, password, welcome_acknowledged=False):
    token = _make_token(username, password, welcome_acknowledged)
    _write_cookie(token)


def set_cookie_from_secrets(welcome_acknowledged):
    auth = configured_reviewer()
    if not auth:
        return
    set_reviewer_session_cookie(
        auth[0],
        auth[1],
        welcome_acknowledged=welcome_acknowledged,
    )


def clear_reviewer_session_cookie():
    _write_cookie("", clear=True)


def _write_cookie(value, clear=False):
    cookie_name = json.dumps(COOKIE_NAME)
    cookie_value = json.dumps(value)
    expiration = "Max-Age=0; " if clear else ""
    html = f"""
    <script>
    (() => {{
      const secure = window.location.protocol === "https:" ? "; Secure" : "";
      document.cookie = {cookie_name} + "=" + {cookie_value} + "; {expiration}Path=/; SameSite=Lax" + secure;
    }})();
    </script>
    """
    st.components.v1.html(html, height=0, scrolling=False)
