"""CRISP modules overview page."""

import os
from urllib.parse import quote

import streamlit as st
import streamlit.components.v1 as components

from components.helpers import get_base64_image, render_html
from config import BASE_DIR

_module_cards_component = components.declare_component(
    "crisp_module_cards",
    path=os.path.join(os.path.dirname(__file__), "..", "components", "module_cards_component"),
)


def render():
    hero_image = get_base64_image(os.path.join(BASE_DIR, "crisp_module.png"))
    risk_art = get_base64_image(os.path.join(BASE_DIR, "crips_module-risk.png"))
    priority_art = get_base64_image(os.path.join(BASE_DIR, "crisp_module-site.p-ng.webp"))
    module1_launch_href = f'?nav={quote("An Evolving Initiative", safe="")}&amp;launch=1'
    module2_launch_href = f'?nav={quote("An Evolving Initiative", safe="")}&amp;launch=1&amp;module=2'

    hero_background = (
        f"background-image:linear-gradient(90deg,rgba(255,255,255,.96) 0%,rgba(255,255,255,.87) 43%,rgba(255,255,255,.12) 100%),url('{hero_image}');"
        if hero_image
        else "background:linear-gradient(110deg,#f2faf5,#dceef4);"
    )

    icon_risk = '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M12 3 20 6v5.7c0 5.2-3.3 8.5-8 10.3-4.7-1.8-8-5.1-8-10.3V6l8-3Z"/><path d="m8.5 12.2 2.2 2.2 4.8-5"/></svg>'
    icon_priority = '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M4 20h16M6 16l4-4 3 2 5-7"/><path d="M15 7h3v3M6 17V11M10 17v-3M14 17v-2M18 17v-6"/></svg>'
    icon_bulb = '<svg viewBox="0 0 24 24" fill="none" aria-hidden="true"><path d="M9 18h6m-5 3h4m-2-19a7 7 0 0 0-4 12.7c.6.4 1 1 1 1.8h6c0-.8.4-1.4 1-1.8A7 7 0 0 0 12 2Z"/></svg>'
    risk_image_html = f'<img src="{risk_art}" alt="Risk assessment illustration" />' if risk_art else ""
    priority_image_html = f'<img src="{priority_art}" alt="Site prioritisation illustration" />' if priority_art else ""
    module_cards_html = f"""
    <style>
      @keyframes modulesReveal {{ from {{ opacity:0; filter:blur(2px); }} to {{ opacity:1; filter:blur(0); }} }}
      @keyframes modulesHeroEnter {{ from {{ opacity:0; transform:translateY(10px); }} to {{ opacity:1; transform:translateY(0); }} }}
      @keyframes modulesFadeUp {{ from {{ opacity:0; transform:translateY(14px); }} to {{ opacity:1; transform:translateY(0); }} }}
      .modules-page {{ width:100%; box-sizing:border-box; padding:0 clamp(12px,1.25vw,24px) 18px; color:#17352f; font-family:Inter,'Segoe UI',Arial,sans-serif; }}
      .modules-page * {{ box-sizing:border-box; }}
      .modules-hero {{ min-height:clamp(160px,15vw,225px); padding:clamp(22px,3vw,48px) clamp(20px,2.1vw,40px); display:flex; align-items:center; border-radius:0 0 20px 20px; overflow:hidden; background-position:center right; background-size:cover; border:1px solid #e1eee7; box-shadow:0 7px 20px rgba(10,70,51,.07); }}
      .modules-hero-copy {{ max-width:min(62%,760px); animation:modulesHeroEnter .65s cubic-bezier(.2,.7,.25,1) both; }}
      .modules-eyebrow {{ display:inline-flex; align-items:center; padding:6px 14px; border-radius:999px; background:linear-gradient(180deg,#d8f2e3,#bce6ce); color:#0d6142; font-size:clamp(10px,.76vw,13px); font-weight:800; letter-spacing:.035em; text-transform:uppercase; box-shadow:0 2px 8px rgba(16,95,62,.1); }}
      .modules-hero h1 {{ margin:10px 0 8px !important; color:#102e4b !important; font-size:clamp(27px,2.35vw,43px) !important; line-height:1.05 !important; letter-spacing:-.035em !important; font-weight:800 !important; }}
      .modules-hero p {{ margin:0 !important; color:#34495c !important; font-size:clamp(13px,.98vw,17px) !important; line-height:1.45 !important; text-align:left !important; }}
      .modules-grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:clamp(14px,1.1vw,22px); margin-top:16px; align-items:stretch; }}
      .module-card {{ min-width:0; height:clamp(360px,21.5vw,420px); min-height:360px; display:grid; grid-template-columns:minmax(150px,25%) minmax(0,1fr); overflow:hidden; border:1px solid #d7e8df; border-radius:20px; background:rgba(255,255,255,.96); box-shadow:0 5px 16px rgba(15,58,43,.10); animation:modulesReveal .7s cubic-bezier(.2,.7,.25,1) both; transition:transform .24s ease,box-shadow .24s ease,border-color .24s ease; }}
      .module-card:nth-child(2) {{ animation-delay:.16s; border-color:#d9e4f5; box-shadow:0 5px 16px rgba(29,78,135,.09); }}
      .module-card:hover {{ transform:translateY(-4px); box-shadow:0 13px 28px rgba(15,58,43,.15); border-color:#a8cfb8; }}
      .module-art {{ min-width:0; min-height:100%; overflow:hidden; background:#e5f5ec; }}
      .module-art.priority {{ background:#e8f0ff; }}
      .module-art img {{ display:block; width:100%; height:100%; min-height:0; object-fit:cover; object-position:center; transition:transform .45s cubic-bezier(.2,.7,.25,1); }}
      .module-card:hover .module-art img {{ transform:scale(1.035); }}
      .module-body {{ min-width:0; padding:clamp(16px,1.45vw,26px); display:flex; flex-direction:column; }}
      .module-top {{ display:flex; align-items:center; justify-content:space-between; gap:10px; margin-bottom:12px; }}
      .module-tag {{ display:inline-flex; align-items:center; gap:7px; padding:7px 12px; border-radius:999px; color:#116242; background:#e1f6e9; border:1px solid #c9ebd6; font-size:clamp(9px,.68vw,12px); font-weight:800; text-transform:uppercase; letter-spacing:.035em; }}
      .module-tag.priority {{ color:#28589e; background:#e8f0ff; border-color:#d4e2fb; }}
      .module-tag svg {{ width:16px; height:16px; stroke:currentColor; stroke-width:1.8; stroke-linecap:round; stroke-linejoin:round; }}
      .module-arrow {{ display:grid; place-items:center; flex:0 0 34px; width:34px; height:34px; border-radius:50%; color:#fff; font-size:20px; text-decoration:none; cursor:pointer; background:linear-gradient(145deg,#29a56d,#08734c); box-shadow:0 4px 10px rgba(11,111,72,.24); transition:transform .2s ease; }}
      .module-arrow:focus-visible {{ outline:3px solid #9bd8bb; outline-offset:3px; }}
      .module-card:hover .module-arrow {{ transform:translateX(3px); }}
      .module-arrow.priority {{ background:linear-gradient(145deg,#54a9e6,#2475c3); box-shadow:0 4px 10px rgba(36,117,195,.22); }}
      .module-heading {{ margin:0 0 10px !important; color:#152f4b !important; font-size:clamp(18px,1.4vw,25px) !important; line-height:1.2 !important; font-weight:800 !important; letter-spacing:-.02em !important; }}
      .module-description {{ margin:0 0 10px !important; color:#37475a !important; font-size:clamp(11px,.82vw,14px) !important; line-height:1.48 !important; text-align:left !important; }}
      .module-heading {{ animation:modulesFadeUp .55s .35s ease both; }}
      .module-description:nth-of-type(1) {{ animation:modulesFadeUp .55s .45s ease both; }}
      .module-description:nth-of-type(2) {{ animation:modulesFadeUp .55s .58s ease both; }}
      .module-chips {{ display:flex; flex-wrap:wrap; gap:8px; margin-top:auto; padding-top:12px; border-top:1px solid #e7eee9; }}
      .module-chip {{ display:inline-flex; align-items:center; gap:6px; padding:7px 10px; border-radius:999px; background:#edf8f1; color:#286348; font-size:clamp(9px,.68vw,12px); line-height:1.2; font-weight:650; }}
      .module-card:nth-child(2) .module-chip {{ background:#edf3ff; color:#315c97; }}
      .module-chip svg {{ width:16px; height:16px; flex:0 0 16px; stroke:currentColor; stroke-width:2; fill:none; stroke-linecap:round; stroke-linejoin:round; }}
      .module-chips {{ animation:modulesFadeUp .7s .7s ease both; }}
      .modules-note {{ margin-top:16px; padding:14px 20px; display:flex; align-items:center; gap:14px; color:#fff; background:linear-gradient(110deg,#075a43,#087b57); border:1px solid rgba(255,255,255,.18); border-radius:16px; box-shadow:0 6px 16px rgba(6,78,59,.2); animation:modulesFadeUp .7s .82s ease both; }}
      .modules-note-icon {{ display:grid; place-items:center; flex:0 0 38px; width:38px; height:38px; border-radius:50%; background:rgba(255,255,255,.14); color:#d9f4a3; }}
      .modules-note-icon svg {{ width:24px; height:24px; stroke:currentColor; stroke-width:1.8; stroke-linecap:round; stroke-linejoin:round; }}
      .modules-note p {{ flex:1; margin:0 !important; color:#fff !important; font-size:clamp(11px,.8vw,14px) !important; line-height:1.45 !important; text-align:left !important; font-weight:600 !important; }}
      .modules-note a {{ flex:0 0 auto; padding:8px 14px; border:1px solid rgba(255,255,255,.65); border-radius:999px; color:#fff !important; text-decoration:none; font-size:12px; font-weight:700; transition:background .2s ease,transform .2s ease; }}
      .modules-note a:hover {{ background:rgba(255,255,255,.14); transform:translateY(-1px); }}
      @media(max-width:900px) {{ .modules-grid {{ grid-template-columns:1fr; }} .module-card {{ height:auto; min-height:310px; }} .module-art img {{ min-height:310px; }} .modules-hero-copy {{ max-width:75%; }} }}
      @media(max-width:560px) {{ .modules-page {{ padding:0 10px 14px; }} .modules-hero {{ min-height:150px; padding:18px; background-position:62% center; }} .modules-hero-copy {{ max-width:100%; }} .modules-hero h1 {{ font-size:26px !important; }} .module-card {{ display:flex; flex-direction:column; height:auto; min-height:0; }} .module-art {{ height:155px; min-height:155px; }} .module-art img {{ min-height:155px; height:155px; object-position:center 38%; }} .module-body {{ padding:16px; }} .module-heading {{ font-size:19px !important; }} .modules-note {{ align-items:flex-start; padding:13px; }} .modules-note a {{ align-self:center; }} }}
      @media(prefers-reduced-motion:reduce) {{ .modules-page *, .modules-page *::before, .modules-page *::after {{ animation:none !important; transition:none !important; }} }}
    </style>

    <main class="modules-page">
      

      <section class="modules-grid" aria-label="CRISP modules">
        <article class="module-card">
          <div class="module-art">{risk_image_html}</div>
          <div class="module-body">
            <div class="module-top"><span class="module-tag">{icon_risk} Quantitative Evaluation</span><a class="module-arrow" href="{module1_launch_href}" aria-label="Open Module I Risk Assessment disclaimer" title="Open Module I">→</a></div>
            <h2 class="module-heading">Module I: Risk Assessment</h2>
            <p class="module-description">The Risk Assessment Module provides an interactive computational interface for conducting human health risk assessments of contaminated sites. Users can enter site-specific investigation data, configure the required assessment input, select the assessment approach and execute the risk assessment.</p>
            <p class="module-description">The module generates quantitative assessment results and associated visualisations to facilitate the examination and interpretation of site-specific human health risks.</p>
            <div class="module-chips">
              <span class="module-chip">{icon_risk} HQ / HI Computation</span>
              <span class="module-chip">{icon_risk} Carcinogenic Risk (CR)</span>
              <span class="module-chip">{icon_risk} Multi-Pathway Analysis</span>
            </div>
          </div>
        </article>

        <article class="module-card">
          <div class="module-art priority">{priority_image_html}</div>
          <div class="module-body">
            <div class="module-top"><span class="module-tag priority">{icon_priority} Comparative Ranking</span><a class="module-arrow priority" href="{module2_launch_href}" aria-label="Open Module II Site Prioritisation disclaimer" title="Open Module II">→</a></div>
            <h2 class="module-heading">Module II: Site Prioritisation</h2>
            <p class="module-description">CRISP incorporates a dedicated site prioritisation module to facilitate the comparative evaluation of multiple contaminated sites.</p>
            <p class="module-description">The prioritisation module operates as a separate decision-support component, using the implemented scoring methodology and associated criteria to evaluate and rank sites according to their relative priority for remediation. The framework is intended to translate site assessment information into comparative prioritisation outcomes, thereby supporting the identification of sites requiring relatively higher attention for remediation.</p>
            <div class="module-chips">
              <span class="module-chip">{icon_priority} Multi-Criteria Scoring</span>
              <span class="module-chip">{icon_priority} Comparative Site Ranking</span>
              <span class="module-chip">{icon_priority} Remediation Priority Matrix</span>
            </div>
          </div>
        </article>
      </section>

      <aside class="modules-note">
        <span class="modules-note-icon">{icon_bulb}</span>
        <p>The site prioritisation score and ranking are distinct from the individual human health risk indicators (HQ, HI and CR). They serve different purposes within the overall CRISP framework.</p>
        <a href="?nav=Scientific%20Framework%20%26%20Methodology">Learn More&nbsp; →</a>
      </aside>
    </main>
    """
    event = _module_cards_component(
        html=module_cards_html,
        key=f"crisp_module_cards_{st.session_state.get('module_cards_generation', 0)}",
        default=None,
    )
    if isinstance(event, dict):
        if event.get("type") in {"launch_module1", "launch_module2"}:
            st.session_state.software_launched = True
            st.session_state.terms_accepted = False
            st.session_state.active_crisp_module = "Module 2" if event.get("type") == "launch_module2" else "Module 1"
            st.session_state.current_nav = "An Evolving Initiative"
            st.session_state.top_nav_radio = "An Evolving Initiative"
        elif event.get("type") == "nav" and event.get("value"):
            st.session_state.current_nav = event["value"]
            st.session_state.top_nav_radio = event["value"]
        st.session_state.module_cards_generation = st.session_state.get("module_cards_generation", 0) + 1
        st.rerun()
