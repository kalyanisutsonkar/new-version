"""Streamlit session-state helpers for reviewer authentication."""

import streamlit as st


def logout_user():
    """Clear active and legacy reviewer login state for this WebSocket session."""
    for key in (
        "reviewer_authenticated",
        "reviewer_logged_out",
        "reviewer_welcome_pending",
        "reviewer_welcome_acknowledged",
        "auth_session_token",
        "auth_mode",
        "account_view",
        "current_user",
        "username",
        "authenticated",
        "auth_login_username",
        "auth_login_password",
        "auth_login_show_password",
    ):
        st.session_state.pop(key, None)

    st.session_state["authenticated"] = False
    st.session_state["username"] = ""
    st.session_state["current_user"] = None
