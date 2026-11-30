from urllib.parse import quote
from html import escape
import os

import streamlit as st
import streamlit.components.v1 as components

from components.helpers import get_base64_image
from config import BASE_DIR, NAV_ITEMS

_nav_component = components.declare_component(
    "crisp_session_navbar",
    path=os.path.join(os.path.dirname(__file__), "nav_component"),
)

NAV_LOGO = get_base64_image(os.path.join(BASE_DIR, "Logo.png"))
HOME_ICON = get_base64_image(os.path.join(BASE_DIR, "house_symbol.png"))


def _match_nav(target):
    if not target or not isinstance(target, str):
        return None
    target_norm = " ".join(target.split()).lower().replace("and", "&")
    for item in NAV_ITEMS:
        if " ".join(item.split()).lower().replace("and", "&") == target_norm:
            return item
    if "module" in target_norm or "risk" in target_norm:
        return next((item for item in NAV_ITEMS if "module" in item.lower() or "risk" in item.lower()), None)
    return None


def _render_reference_navbar(selected_nav="CRISP Overview"):
    items = [
        ("CRISP Overview", "CRISP<br>Overview", "home", True),
        ("Intended Users & Applications", "Intended Users &amp;<br>Applications", "", False),
        ("Scientific Framework & Methodology", "Scientific Framework &amp;<br>Methodology", "", False),
        ("CRISP Modules", "CRISP<br>Modules", "", False),
        ("Scientific Interpretation & Limitations", "Scientific Interpretation &amp;<br>Limitations", "", False),
        ("An Evolving Initiative", "An Evolving<br>Initiative", "", False),
        ("Developers & Acknowledgements", "Developers &amp;<br>Acknowledgements", "", False),
    ]
    links = []
    for label, display, icon, _ in items:
        active = label == selected_nav
        active_class = " active" if active else ""
        icon_html = (
            f'<span class="crisp-nav-home"><img src="{HOME_ICON}" alt="" /></span>'
            if icon == "home" and HOME_ICON
            else (f'<span class="crisp-nav-home">⌂</span>' if icon == "home" else "")
        )
        links.append(
            f'<a class="crisp-nav-pill{active_class}" href="?nav={quote(label, safe="")}" '
            f'aria-label="Open {label}" title="{label}">{icon_html}<span>{display}</span></a>'
        )
    links_html = "".join(links)
    launch_href = f'?nav={quote("An Evolving Initiative", safe="")}&amp;launch=1'
    brand_html = (
        f'<div class="crisp-nav-brand" aria-label="CRISP"><img src="{NAV_LOGO}" alt="CRISP — Contaminated Site Risk Intelligence and Site Prioritization Engine" /></div>'
        if NAV_LOGO
        else '<div class="crisp-nav-brand crisp-nav-brand-fallback">CRISP</div>'
    )
    user = st.session_state.get("current_user") or {}
    full_name = escape(str(user.get("full_name") or "CRISP User"))
    email = escape(str(user.get("email") or ""))
    affiliation = escape(str(user.get("institution") or ""))
    initials = "".join(part[0] for part in full_name.split()[:2]).upper() or "U"
    initials = escape(initials)
    profile_href = lambda page: f'?account={quote(page, safe="")}'
    profile_html = f"""
      <details class="crisp-profile-menu">
        <summary aria-label="Open account menu" title="Account: {full_name}"><span>{initials}</span></summary>
        <div class="crisp-profile-panel">
          <a class="crisp-profile-logout" href="{profile_href('logout')}">⇥&nbsp; Log out</a>
        </div>
      </details>
    """
    navbar_html = f"""
    <style>
      .crisp-reference-navbar {{
        --bar-height:clamp(50px,4.45vw,90px);
        display:grid; grid-template-columns:6% 10.7% 10.7% 10.7% 10.7% 10.7% 10.7% 10.7% 14% 5.1%;
        position:relative; z-index:10001; align-items:center; width:100%; max-width:none; height:var(--bar-height);
        margin:0 auto 4px; overflow:visible; box-sizing:border-box; padding:0 .25%;
        background:linear-gradient(180deg,#fbfdff 0%,#edf4fb 90%,#d7e7ef 100%);
        border:1px solid #e0e8ef; border-radius:0 0 12px 12px;
        box-shadow:0 3px 12px rgba(27,58,77,.08);
        animation:crisp-nav-enter .42s cubic-bezier(.2,.7,.25,1) both;
      }}
      /* The Streamlit HTML element is its own stacking layer. Lift its host too,
         otherwise the next page section paints over the open account menu. */
      div[data-testid="stElementContainer"]:has(.crisp-reference-navbar),
      div[data-testid="stHtml"]:has(.crisp-reference-navbar) {{ position:relative !important; z-index:10000 !important; overflow:visible !important; }}
      @keyframes crisp-nav-enter {{ from {{ opacity:0; }} to {{ opacity:1; }} }}
      @keyframes crisp-nav-active {{ from {{ transform:scale(.96); }} to {{ transform:scale(1); }} }}
      .crisp-reference-navbar .crisp-nav-brand {{
        position:relative; display:block; width:100%; height:100%; overflow:hidden; color:#16416a;
      }}
      .crisp-reference-navbar .crisp-nav-brand img {{ position:absolute; top:4%; left:16%; display:block; width:auto; max-width:none; height:92%; object-fit:contain; object-position:left center; clip-path:inset(0 63% 0 0); mix-blend-mode:multiply; transition:transform .25s ease; }}
      .crisp-reference-navbar .crisp-nav-brand:hover img {{ transform:scale(1.04); transform-origin:left center; }}
      .crisp-reference-navbar .crisp-nav-brand-fallback {{ font-size:clamp(18px,1.5vw,26px); font-weight:850; color:#064a3b; }}
      .crisp-reference-navbar .crisp-nav-pill {{
        justify-self:center; display:flex; align-items:center; justify-content:center; gap:.35em;
        width:91%; height:53%; box-sizing:border-box; padding:0 .25em;
        border-radius:999px; background:linear-gradient(180deg,#fff 0%,#f4f8fc 100%);
        border:1px solid rgba(205,219,231,.45); box-shadow:0 3px 10px rgba(32,62,86,.10);
        color:#182334; text-decoration:none; text-align:center; font-weight:600;
        font-size:clamp(8px,.72vw,14px); line-height:1.08; white-space:normal;
        transition:transform .2s ease, box-shadow .2s ease, filter .2s ease;
      }}
      .crisp-reference-navbar .crisp-nav-pill:hover {{ filter:brightness(.98); transform:translateY(-2px); box-shadow:0 5px 12px rgba(32,62,86,.16); }}
      .crisp-reference-navbar .crisp-nav-pill.active {{
        background:linear-gradient(180deg,#078356 0%,#006347 100%); color:#fff;
        border-color:#0a7557; box-shadow:0 2px 7px rgba(1,82,57,.25); animation:crisp-nav-active .28s ease-out both;
      }}
      .crisp-reference-navbar .crisp-nav-home {{ display:inline-flex; align-items:center; justify-content:center; width:1.35em; height:1.35em; overflow:hidden; border-radius:50%; font-size:1.15em; line-height:1; flex:0 0 auto; }}
      .crisp-reference-navbar .crisp-nav-home img {{ display:block; width:100%; height:100%; object-fit:cover; border-radius:50%; }}
      .crisp-reference-navbar .crisp-nav-launch {{
        justify-self:center; width:96%; height:53%; border-radius:999px;
        display:flex; align-items:center; justify-content:center; gap:.55em;
        background:linear-gradient(180deg,#005a4c 0%,#003e36 100%);
        border:1px solid #0c6958; box-shadow:0 3px 8px rgba(0,53,46,.22);
        color:#fff; text-decoration:none; text-align:center; font-weight:700;
        font-size:clamp(8px,.72vw,14px); white-space:nowrap;
      }}
      .crisp-reference-navbar .crisp-nav-launch {{ transition:transform .2s ease, box-shadow .2s ease, filter .2s ease; }}
      .crisp-reference-navbar .crisp-nav-launch:hover {{ filter:brightness(1.08); transform:translateY(-2px); box-shadow:0 5px 12px rgba(0,53,46,.28); }}
      .crisp-profile-menu {{ position:relative; justify-self:center; z-index:10002; }}
      .crisp-profile-menu summary {{ list-style:none; cursor:pointer; display:grid; place-items:center; width:clamp(32px,3vw,48px); height:clamp(32px,3vw,48px); border-radius:50%; color:#fff; font-weight:800; font-size:clamp(11px,.9vw,15px); background:linear-gradient(145deg,#0a8a5e,#034b3c); box-shadow:0 2px 8px #063c2e38; }}
      .crisp-profile-menu summary::-webkit-details-marker {{ display:none; }}
      .crisp-profile-panel {{ position:absolute; top:calc(100% + 12px); right:0; width:min(290px,86vw); padding:12px; border:1px solid #d8e7e1; border-radius:17px; background:rgba(255,255,255,.98); box-shadow:0 12px 36px #123b2d2e; color:#18342f; }}
      .crisp-profile-heading {{ display:flex; gap:10px; align-items:center; padding:6px 4px 13px; margin-bottom:6px; border-bottom:1px solid #e2ebe7; }}
      .crisp-profile-avatar {{ flex:0 0 44px; height:44px; display:grid; place-items:center; border-radius:50%; color:#fff; background:#087653; font-weight:800; }}
      .crisp-profile-heading div {{ min-width:0; display:flex; flex-direction:column; gap:2px; }}
      .crisp-profile-heading strong {{ font-size:13px; }} .crisp-profile-heading small,.crisp-profile-heading em {{ overflow:hidden; text-overflow:ellipsis; white-space:nowrap; font-size:11px; color:#64746f; font-style:normal; }}
      .crisp-profile-panel a {{ display:flex; align-items:center; gap:5px; padding:9px 8px; color:#203b37; text-decoration:none; border-radius:8px; font-size:13px; }}
      .crisp-profile-panel a:hover {{ background:#eef8f3; }} .crisp-profile-panel a b {{ margin-left:auto; font-size:18px; font-weight:400; }}
      .crisp-profile-panel .crisp-profile-logout {{ margin-top:7px; justify-content:center; color:#b42318; font-weight:700; background:#fff1f0; }}
      @media(max-width:760px) {{
        .crisp-reference-navbar {{ grid-template-columns:7% 10.4% 10.4% 10.4% 10.4% 10.4% 10.4% 10.4% 14% 6.2%; }}
        .crisp-reference-navbar .crisp-nav-pill {{ font-size:clamp(6px,.85vw,9px); width:96%; }}
        .crisp-reference-navbar .crisp-nav-launch {{ font-size:clamp(6px,.8vw,9px); }}
      }}
      @media(prefers-reduced-motion:reduce) {{
        .crisp-reference-navbar,.crisp-reference-navbar .crisp-nav-pill,.crisp-reference-navbar .crisp-nav-launch,.crisp-reference-navbar .crisp-nav-brand img {{ animation:none !important; transition:none !important; }}
      }}
    </style>
    <nav class="crisp-reference-navbar" aria-label="CRISP navigation">
      {brand_html}
      {links_html}
      <a class="crisp-nav-launch" href="{launch_href}" aria-label="Launch CRISP Software" title="Launch CRISP Software"><span aria-hidden="true">🚀</span><span>Launch CRISP Software</span></a>
      {profile_html}
    </nav>
    """
    generation = st.session_state.get("nav_component_generation", 0)
    return _nav_component(
        html=navbar_html,
        key=f"crisp_session_navbar_{generation}",
        default=None,
    )


def render_navbar():
    query_params = getattr(st, "query_params", {})
    query_nav = query_params.get("nav")
    query_account = query_params.get("account")
    launch_requested = query_params.get("launch") == "1"
    matched_query_nav = _match_nav(query_nav)
    if matched_query_nav:
        st.session_state.current_nav = matched_query_nav
        st.session_state.top_nav_radio = matched_query_nav
        st.session_state.account_view = None

    if launch_requested:
        st.session_state.account_view = None
        st.session_state.software_launched = True
        st.session_state.terms_accepted = False
        st.session_state.active_crisp_module = "Module 1"
        st.session_state.current_nav = "An Evolving Initiative"
        st.session_state.top_nav_radio = "An Evolving Initiative"

    if query_account == "logout":
        st.session_state.account_view = "logout"
    elif query_account:
        # Keep profile, settings, help, and administration screens dormant for now.
        st.session_state.account_view = None
    elif st.session_state.get("account_view") not in (None, "logout"):
        st.session_state.account_view = None

    if query_nav and "nav" in query_params:
        del query_params["nav"]
    if launch_requested and "launch" in query_params:
        del query_params["launch"]
    if query_account and "account" in query_params:
        del query_params["account"]

    selected_nav = _match_nav(st.session_state.get("top_nav_radio"))
    if not selected_nav:
        selected_nav = _match_nav(st.session_state.get("current_nav")) or NAV_ITEMS[0]

    nav_event = _render_reference_navbar(selected_nav)
    if isinstance(nav_event, dict):
        event_type = nav_event.get("type")
        event_value = nav_event.get("value")
        if event_type == "nav":
            selected_event_nav = _match_nav(event_value)
            if selected_event_nav:
                st.session_state.current_nav = selected_event_nav
                st.session_state.top_nav_radio = selected_event_nav
                st.session_state.account_view = None
        elif event_type == "launch":
            st.session_state.account_view = None
            st.session_state.software_launched = True
            st.session_state.terms_accepted = False
            st.session_state.active_crisp_module = "Module 1"
            st.session_state.current_nav = "An Evolving Initiative"
            st.session_state.top_nav_radio = "An Evolving Initiative"
        elif event_type == "account" and event_value == "logout":
            st.session_state.account_view = "logout"

        # Remount the component so its one-shot click value is cleared before
        # the next Streamlit rerun; the WebSocket session remains unchanged.
        st.session_state.nav_component_generation = st.session_state.get("nav_component_generation", 0) + 1
        st.rerun()

    st.session_state.current_nav = selected_nav
    return selected_nav
