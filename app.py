import os
import streamlit as st
from config import LOGO_PATH
from components.styles import load_all_styles
from components.navbar import render_navbar
from components.account_ui import render_account_view
from components.auth_state import logout_user
from login import render_login
from views import crisp_over_version2, users, framework, risk_module, limitations, developers, evolving
# Original overview retained in views/overview.py for reference; v2 is routed below.

st.set_page_config(
    page_title="CRISP — Environmental & Human Health Risk Platform",
    page_icon=LOGO_PATH if LOGO_PATH and os.path.exists(LOGO_PATH) else "🌱",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# Authentication is tied to this Streamlit WebSocket session. Streamlit keeps
# these values across widget-triggered script reruns.
if "authenticated" not in st.session_state:
    st.session_state["authenticated"] = False
if "username" not in st.session_state:
    st.session_state["username"] = ""
if "current_user" not in st.session_state:
    st.session_state["current_user"] = None

if not st.session_state["authenticated"]:
    login_succeeded = render_login()
    if login_succeeded:
        # Restart before drawing the authenticated shell. Otherwise the login
        # form remains in this run's output behind the reviewer welcome dialog
        # and can flash again when that dialog is dismissed.
        st.rerun()
    st.stop()

# Keep existing account UI integrations compatible with the authenticated user.
if st.session_state.get("current_user") is None:
    username = st.session_state["username"]
    st.session_state["current_user"] = {
        "id": None,
        "full_name": username,
        "email": "",
        "username": username,
        "institution": "CRISP Reviewer",
        "designation": "Reviewer",
        "access_role": "user",
        "is_active": 1,
    }

# Logout is a normal Streamlit widget, so it clears this session and reruns
# without depending on cookies or browser storage.
with st.sidebar:
    st.caption(f"Signed in as **{st.session_state['username']}**")
    st.button(
        "Log out",
        key="crisp_sidebar_logout",
        use_container_width=True,
        on_click=logout_user,
    )

# Show the beta reviewer notice only immediately after a successful sign-in.
# The pending flag is not set during ordinary navigation or session restoration.
if st.session_state.get("reviewer_welcome_pending"):
    from components.reviewer_welcome import show_reviewer_welcome
    show_reviewer_welcome()
    st.stop()

# Load global design styles
load_all_styles()

# Render the shared navigation and return the active page
selected_nav = render_navbar()

# Account screens are rendered within the authenticated app shell.
if render_account_view(st.session_state.current_user):
    from components.helpers import render_html
    render_html("""
    <div style="width:100%;display:flex;justify-content:flex-end;padding:12px 14px 6px;margin-top:10px;color:#6B7280;text-align:right;line-height:1.35;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
      <div><div style="font-size:.82rem;">Version: 1.0 | Release: Beta | Date: 30<sup>th</sup> November 2026</div><div style="font-size:.41rem;">Conceptualized &amp; Developed by CSIR-NEERI, Nagpur | In Collaboration with NIT Calicut</div></div>
    </div>""")
    st.stop()

# Global Launch CRISP Software state initialization
if "software_launched" not in st.session_state:
    st.session_state.software_launched = False
if "terms_accepted" not in st.session_state:
    st.session_state.terms_accepted = False
if "active_crisp_module" not in st.session_state:
    st.session_state.active_crisp_module = "Module 1"

# Route to active view (handles all naming variants and labels)
VIEWS = {
    # "CRISP Overview": overview.render,  # Original page temporarily disabled.
    "CRISP Overview": crisp_over_version2.render,
    "Intended Users & Applications": users.render,
    "Intended Users and Applications": users.render,
    "Scientific Framework & Methodology": framework.render,
    "Scientific Framework and Methodology": framework.render,
    "CRISP Modules": risk_module.render,
    "CRISP Module": risk_module.render,
    "Risk Assessment Model": risk_module.render,
    "Risk Assessment Module": risk_module.render,
    "Modules": risk_module.render,
    "Scientific Interpretation & Limitations": limitations.render,
    "Scientific Interpretation and Limitations": limitations.render,
    "An Evolving Initiative": evolving.render,
    "An Evolving Initiative – The Beginning of CRISP": evolving.render,
    "An Evolving Initiative — The Beginning of CRISP": evolving.render,
    "Developers & Acknowledgements": developers.render,
    "Developers and Acknowledgements": developers.render,
}

# Normalize current selection for flexible matching
normalized_key = " ".join(selected_nav.split()).replace(" and ", " & ").lower() if selected_nav else ""

if selected_nav in VIEWS:
    VIEWS[selected_nav]()
else:
    matched_view = None
    for k, v in VIEWS.items():
        if " ".join(k.split()).replace(" and ", " & ").lower() == normalized_key:
            matched_view = v
            break

    if not matched_view:
        # Keyword-based routing guarantee
        if "user" in normalized_key:
            matched_view = users.render
        elif "framework" in normalized_key or "methodology" in normalized_key:
            matched_view = framework.render
        elif "module" in normalized_key or "risk" in normalized_key:
            matched_view = risk_module.render
        elif "interpretation" in normalized_key or "limitation" in normalized_key:
            matched_view = limitations.render
        elif "evolving" in normalized_key or "initiative" in normalized_key:
            matched_view = evolving.render
        elif "developer" in normalized_key or "acknowledgement" in normalized_key:
            matched_view = developers.render

    if matched_view:
        matched_view()
    else:
        crisp_over_version2.render()

# Bottom-right small footer note
from components.helpers import render_html
render_html("""
<div style="width:100%; display:flex; justify-content:flex-end; padding:12px 14px 6px 14px; margin-top:10px;">
    <div style="color:#6B7280; text-align:right; line-height:1.35; font-family:-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;">
        <div style="font-size:0.82rem;">Version: 1.0 | Release: Beta | Date: 30<sup>th</sup> November 2026</div>
        <div style="font-size:0.41rem;">Conceptualized &amp; Developed by CSIR-NEERI, Nagpur | In Collaboration with NIT Calicut</div>
    </div>
</div>
""")
