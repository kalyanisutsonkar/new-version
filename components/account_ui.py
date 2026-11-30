"""Profile, account settings, user management, and logout confirmation UI."""

import streamlit as st

from components import user_accounts
from components import auth_session


def render_account_view(user):
    view = st.session_state.get("account_view")
    if view != "logout":
        # Other account pages are intentionally disabled for the current release.
        if view:
            st.session_state.account_view = None
        return False
    user_accounts.revoke_session(st.session_state.get("auth_session_token"))
    auth_session.clear_reviewer_session_cookie()
    st.session_state.current_user = None
    st.session_state.auth_session_token = None
    st.session_state.account_view = None
    st.session_state.auth_mode = "login"
    st.session_state.reviewer_logged_out = True
    st.rerun()
    return True


def _profile_form(user):
    with st.form("edit_crisp_profile"):
        full_name = st.text_input("Full Name", value=user["full_name"])
        st.text_input("Username", value=user["username"], disabled=True)
        email = st.text_input("Institutional Email", value=user["email"])
        institution = st.text_input("Institution / Organisation", value=user["institution"])
        designation = st.text_input("Designation / Role", value=user["designation"])
        submitted = st.form_submit_button("Save Profile", type="primary")
    if submitted:
        ok, message = user_accounts.profile_update(user["id"], full_name, email, institution, designation)
        if ok:
            user.update(full_name=full_name.strip(), email=email.strip().casefold(), institution=institution.strip(), designation=designation.strip())
            st.session_state.current_user = user
            st.success(message)
        else:
            st.error(message)


def _settings_form(user):
    with st.form("change_crisp_password"):
        current_password = st.text_input("Current Password", type="password")
        new_password = st.text_input("New Password", type="password")
        confirm_password = st.text_input("Confirm New Password", type="password")
        submitted = st.form_submit_button("Update Password", type="primary")
    st.caption("Use at least 10 characters, including uppercase and lowercase letters and a number.")
    if submitted:
        ok, message = user_accounts.change_password(user["id"], current_password, new_password, confirm_password)
        if ok:
            token = st.session_state.get("auth_session_token")
            user_accounts.revoke_session(token)
            st.session_state.current_user = None
            st.session_state.auth_session_token = None
            st.session_state.reviewer_logged_out = True
            st.session_state.account_view = None
            st.info("Password updated. Please sign in with your new password.")
            st.rerun()
        else:
            st.error(message)


def _admin_controls(actor):
    if actor.get("access_role") != "admin":
        st.error("Administrator access is required to manage accounts.")
        return
    users = user_accounts.list_users()
    if not users:
        st.info("No registered users found.")
        return
    st.dataframe(
        [{"Name": u["full_name"], "Email": u["email"], "Username": u["username"], "Institution": u["institution"], "Designation": u["designation"], "Access": u["access_role"], "Status": "Active" if u["is_active"] else "Inactive"} for u in users],
        use_container_width=True,
        hide_index=True,
    )
    selected_username = st.selectbox("Select account to manage", [u["username"] for u in users])
    selected = next(u for u in users if u["username"] == selected_username)
    with st.form("manage_crisp_account"):
        role = st.selectbox("Access Role", ["user", "admin"], index=["user", "admin"].index(selected["access_role"]))
        active = st.checkbox("Account active", value=bool(selected["is_active"]))
        submitted = st.form_submit_button("Save Account Access", type="primary")
    if submitted:
        ok, message = user_accounts.update_user_access(actor["id"], selected["id"], role, active)
        if ok:
            st.success(message)
            st.rerun()
        else:
            st.error(message)


@st.dialog("Log out of CRISP?")
def _logout_dialog():
    st.write("You will need to sign in again to access your account.")
    left, right = st.columns(2)
    with left:
        if st.button("Cancel", key="cancel_crisp_logout", use_container_width=True):
            st.session_state.account_view = None
            st.rerun()
    with right:
        if st.button("Log out", key="confirm_crisp_logout", type="primary", use_container_width=True):
            user_accounts.revoke_session(st.session_state.get("auth_session_token"))
            auth_session.clear_reviewer_session_cookie()
            st.session_state.current_user = None
            st.session_state.auth_session_token = None
            st.session_state.account_view = None
            st.session_state.auth_mode = "login"
            st.session_state.reviewer_logged_out = True
            st.rerun()


def render_logout_confirmation():
    _logout_dialog()
