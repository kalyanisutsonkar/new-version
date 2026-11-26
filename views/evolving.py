import os
import json
import hashlib
from html import escape

import streamlit as st
from components.helpers import render_html, format_plain_friendly, get_base64_image
from config import BASE_DIR
from data.toxicity_db import TOXICITY_DATABASE
from data.health_db import HEALTH_IMPLICATIONS_DATABASE, get_health_implication_for_chem
from data.remediation_db import GROUNDWATER_REMEDIATION_DATABASE, get_groundwater_remedy_for_chem
from calculations.risk import compute_risk, compute_stochastic_monte_carlo_multi, get_s_toxicity_score, compute_s_population, compute_s_pathway, compute_s_vulnerability, compute_sps, compute_multi_site_ranking
from reports.export_reports import generate_module1_pdf_report
from views.module2 import render_module_2


AGE_GROUP_STANDARDS = {

    "Group 1: Children (0 – 6 yrs)": {
        "label": "Children (0 – 6 yrs)",
        "bw": 15.0, "bw_sd": 3.0,
        "ir_water": 1.0, "ir_water_sd": 0.3,
        "ir_soil": 100.0, "ir_soil_sd": 50.0,
        "sa": 6600.0, "sa_sd": 1200.0,
        "ef_min": 180.0, "ef_mode": 350.0, "ef_max": 365.0, "ef_det": 350.0,
        "ed_min": 1.0, "ed_max": 6.0, "ed_det": 6.0,
        "source": "ICMR (Indian Anthropometric Standards) / USEPA Exposure Factors Handbook (2011)"
    },
    "Group 2: Youth / Adolescent (6 – 18 yrs)": {
        "label": "Youth / Adolescent (6 – 18 yrs)",
        "bw": 40.0, "bw_sd": 8.0,
        "ir_water": 1.5, "ir_water_sd": 0.4,
        "ir_soil": 60.0, "ir_soil_sd": 30.0,
        "sa": 13500.0, "sa_sd": 2000.0,
        "ef_min": 180.0, "ef_mode": 350.0, "ef_max": 365.0, "ef_det": 350.0,
        "ed_min": 6.0, "ed_max": 12.0, "ed_det": 12.0,
        "source": "ICMR (Indian Anthropometric Standards) / USEPA Exposure Factors Handbook (2011)"
    },
    "Group 3: Adult (≥ 18 yrs)": {
        "label": "Adult (≥ 18 yrs)",
        "bw": 60.0, "bw_sd": 10.0,
        "ir_water": 2.0, "ir_water_sd": 0.5,
        "ir_soil": 50.0, "ir_soil_sd": 25.0,
        "sa": 18000.0, "sa_sd": 2500.0,
        "ef_min": 180.0, "ef_mode": 350.0, "ef_max": 365.0, "ef_det": 350.0,
        "ed_min": 10.0, "ed_max": 30.0, "ed_det": 30.0,
        "source": "ICMR (Indian Anthropometric Standards) / USEPA Exposure Factors Handbook (2011)"
    }
}


def _select_default_pathway(matrix_key, pathway_key):
    if st.session_state.get(matrix_key):
        st.session_state[pathway_key] = True


def _render_evolving_hero():
    background = get_base64_image(os.path.join(BASE_DIR, "bg_crisp_overview.png"))
    mark = get_base64_image(os.path.join(BASE_DIR, "crsip_over_img2.webp"))
    background_style = (
        f"background-image:url('{background}');"
        if background
        else "background:linear-gradient(110deg,#d8f0df,#d6edf6);"
    )
    mark_html = f'<img class="evolving-hero-mark" src="{mark}" alt="" />' if mark else ""
    render_html(f"""
    <style>
      .evolving-hero {{ height:clamp(150px,12.9vw,220px); width:100%; position:relative; overflow:hidden; display:flex; align-items:center; isolation:isolate; }}
      .evolving-hero-bg {{ position:absolute; inset:0; z-index:-1; {background_style} background-size:100% 100%; background-position:center; }}
      .evolving-hero-brand {{ display:flex; align-items:center; margin-left:9.5%; padding-bottom:14px; }}
      .evolving-hero-mark {{ width:clamp(82px,7.7vw,138px); height:clamp(90px,8.2vw,148px); object-fit:contain; margin-right:2.4vw; mix-blend-mode:multiply; }}
      .evolving-hero-wordmark {{ color:#043d32; font-size:clamp(70px,7vw,120px); font-weight:850; letter-spacing:-.065em; line-height:.95; margin-right:2.4vw; white-space:nowrap; }}
      .evolving-hero-copy {{ border-left:2px solid #0a4d3d; padding-left:1.2vw; }}
      .evolving-hero-copy h1 {{ color:#073f35 !important; font-size:clamp(18px,1.62vw,29px) !important; font-weight:800 !important; line-height:1.12 !important; margin:0 0 .4vw !important; }}
      .evolving-hero-copy p {{ display:inline-block; color:#17462e !important; background:#bce79f; border-radius:20px; padding:.34vw .9vw; margin:0 !important; font-size:clamp(9px,.72vw,13px) !important; font-weight:700 !important; white-space:nowrap; }}
      .evolving-hero-tagline {{ position:absolute; left:38%; bottom:5%; margin:0; color:#1e463f; font-size:clamp(14px,.92vw,18px); letter-spacing:.04em; white-space:nowrap; }}
      @media(max-width:760px) {{ .evolving-hero {{height:130px}} .evolving-hero-brand {{margin-left:4%}} .evolving-hero-mark {{width:54px;height:65px;margin-right:5px}} .evolving-hero-wordmark {{font-size:42px;margin-right:8px}} .evolving-hero-copy {{padding-left:8px}} .evolving-hero-copy h1 {{font-size:12px !important}} .evolving-hero-copy p {{font-size:7px !important;white-space:normal}} .evolving-hero-tagline {{left:30%;font-size:10px}} }}
    </style>
    <section class="evolving-hero"><div class="evolving-hero-bg" aria-hidden="true"></div><div class="evolving-hero-brand">{mark_html}<div class="evolving-hero-wordmark">CRISP</div><div class="evolving-hero-copy"><h1>Contaminated Site<br>Risk Screening Platform</h1><p>A Source – Pathway – Receptor based Risk Assessment Tool</p></div></div><p class="evolving-hero-tagline">Assess&nbsp; • &nbsp;Prioritize&nbsp; • &nbsp;Mitigate</p></section>
    """)

def render():

    if "software_launched" not in st.session_state:
        st.session_state.software_launched = False
    if "terms_accepted" not in st.session_state:
        st.session_state.terms_accepted = False

    _render_evolving_hero()

    # STEP 1: INITIATIVE OVERVIEW
    if not st.session_state.software_launched:
        render_html("""
        <div class="apple-card" style="margin-top:16px; padding:32px 36px;">
            <div class="card-title" style="margin-bottom:14px;">
                An Evolving Initiative – The Beginning of CRISP
            </div>
            <div class="card-divider"></div>

            <div style="font-size:0.95rem; line-height:1.8; color:#1D1D1F; text-align:justify;">
                <p style="margin-bottom:14px;">
                    CRISP V1.0 represents a significant foundational step towards providing an integrated scientific decision-support platform for contaminated-site risk assessment and prioritisation. It is an initial effort to bring established scientific methodologies and computational approaches together within a unified and accessible platform. The present version establishes the foundational framework through two principal modules: Human Health Risk Assessment and Contaminated Site Prioritisation.
                </p>

                <p style="margin-bottom:14px;">
                    CRISP V1.0 is designed as a post-investigation risk assessment tool. It operates on available site-specific investigation data, including contaminant concentrations and relevant exposure-related parameters, to evaluate potential human health risks and support the comparative prioritisation of contaminated sites. The current version does not undertake preliminary site screening, identification of contaminated sites, contaminant delineation or sampling programme design. These activities remain within the scope of field investigation and site characterisation.
                </p>

                <p style="margin-bottom:14px; font-weight:600;">
                    While the current release provides the essential functionalities of the platform, CRISP is envisaged as an evolving initiative rather than a static software application. The platform will be progressively reviewed, refined and expanded through subsequent versions, with additional modules, enhanced functionalities and methodological improvements introduced periodically.
                </p>

                <div style="background:linear-gradient(135deg,#064E3B 0%,#047857 100%); border:1px solid #065F46; border-left:4px solid #10B981; border-radius:10px; padding:9px 12px; margin-top:12px;">
                    <div style="font-size:0.78rem; color:#FFFFFF; line-height:1.5; margin:0; font-weight:500; text-align:left;">
                        CRISP is intended to support scientific evaluation and risk-informed decision-making. Its outputs should be interpreted alongside site-specific investigation findings, applicable regulatory requirements and professional judgement.
                    </div>
                </div>
            </div>
        </div>
        """)

    # STEP 2: DISCLAIMER GATE
    elif not st.session_state.terms_accepted:
        render_html("""
        <div class="apple-card" style="margin-top:10px; padding:32px 36px;">
            <div class="card-top-bar" style="margin-bottom:12px;">
                <span class="pill-danger" style="background:#FEE2E2; color:#991B1B; font-weight:700; padding:4px 12px; border-radius:9999px; font-size:0.75rem; letter-spacing:0.04em; text-transform:uppercase;">Mandatory Acknowledgment</span>
            </div>
            <div class="card-title" style="font-size:1.4rem; font-weight:800; color:#064E3B; margin-bottom:10px;">
                Disclaimer & Terms of Use
            </div>
            <div class="card-subtitle" style="font-size:0.92rem; color:#4B5563; line-height:1.6; margin-bottom:20px;">
                Please read and acknowledge the following regulatory statement before proceeding to the software engine.
            </div>
            <div class="card-divider" style="margin-bottom:22px;"></div>

            <div style="font-size:0.92rem; line-height:1.8; color:#374151; text-align:justify;">
                <div style="margin-bottom:18px;">
                    <div style="font-weight:700; color:#064E3B; font-size:0.98rem; margin-bottom:6px;">1. Purpose and Decision-Support Scope</div>
                    <p style="margin:0;">
                        CRISP (Contaminated Site Risk Intelligence and Site Prioritization Engine) is a scientific decision-support tool developed by the CSIR–National Environmental Engineering Research Institute (CSIR-NEERI) in collaboration with the National Institute of Technology Calicut (NIT Calicut). It is intended solely to assist researchers, environmental professionals, and regulatory authorities in preliminary human health risk screening and risk-based site prioritization.
                    </p>
                </div>

                <div style="margin-bottom:18px;">
                    <div style="font-weight:700; color:#064E3B; font-size:0.98rem; margin-bottom:6px;">2. No Substitute for Professional or Regulatory Assessment</div>
                    <p style="margin:0;">
                        The risk estimates, prioritization scores, and uncertainty ranges generated by CRISP are quantitative approximations derived from user-supplied site data, default exposure parameters, and computational assumptions. Outputs do not constitute definitive predictions of actual health outcomes, clinical diagnoses, or legally binding regulatory determinations. All results must be interpreted alongside comprehensive site-specific investigations, applicable national/state environmental regulations (such as CPCB/MoEFCC guidelines), and qualified professional judgment.
                    </p>
                </div>

                <div style="margin-bottom:18px;">
                    <div style="font-weight:700; color:#064E3B; font-size:0.98rem; margin-bottom:6px;">3. User Responsibility and Data Accuracy</div>
                    <p style="margin:0;">
                        The reliability of CRISP outputs depends entirely on the accuracy, completeness, and representativeness of the input data entered by the user. Users bear sole responsibility for verifying input parameters, selecting appropriate exposure scenarios, and validating results prior to making remediation, policy, or financial decisions.
                    </p>
                </div>

                <div style="margin-bottom:18px;">
                    <div style="font-weight:700; color:#064E3B; font-size:0.98rem; margin-bottom:6px;">4. Intellectual Property and Permitted Use</div>
                    <p style="margin:0;">
                        All software architecture, algorithms, source code, user interface designs, and documentation associated with CRISP are the intellectual property of CSIR-NEERI and NIT Calicut. Users are granted a non-exclusive, non-transferable right to use the platform for scientific, academic, and regulatory evaluation purposes. Unauthorized reproduction, reverse engineering, redistribution, or commercial exploitation of the software or its underlying code is strictly prohibited without prior written permission.
                    </p>
                </div>

                <div style="margin-bottom:18px;">
                    <div style="font-weight:700; color:#064E3B; font-size:0.98rem; margin-bottom:6px;">5. Limitation of Liability</div>
                    <p style="margin:0;">
                        While due scientific care has been exercised in developing CRISP, CSIR-NEERI, NIT Calicut, and the development team make no warranties, express or implied, regarding the completeness, accuracy, or fitness for a particular purpose of the software outputs. In no event shall the institutions or developers be liable for any direct, indirect, incidental, or consequential damages, regulatory actions, or losses arising from the use of or reliance on this platform.
                    </p>
                </div>
            </div>
        </div>
        """)

        _, controls_col, _ = st.columns([0.02, 0.96, 0.02], gap="small")
        with controls_col:
            agree_chk = st.checkbox(
                "I have read, understood, and agree to the Disclaimer and Terms of Use.",
                key="terms_agree_checkbox",
            )
            _, button_group, _ = st.columns([1, 2, 1], gap="small")
            with button_group:
                col_accept, col_decline = st.columns(2, gap="small")
                with col_accept:
                    btn_accept = st.button(
                        "Accept & Launch CRISP",
                        disabled=(not agree_chk),
                        type="primary",
                        key="btn_accept_terms",
                        use_container_width=True,
                    )
                    if btn_accept:
                        st.session_state.terms_accepted = True
                        st.rerun()
                with col_decline:
                    if st.button(
                        "Decline / Exit",
                        key="btn_back_to_initiative",
                        use_container_width=True,
                    ):
                        st.session_state.software_launched = False
                        st.rerun()

            render_html('<div style="font-size:0.80rem; color:#86868B; margin-top:8px;">Access to the risk assessment calculation modules is permitted only upon formal user acceptance.</div>')

    # STEP 3: SOFTWARE CALCULATION ENGINE
    else:
        st.markdown('<div class="crisp-engine-page-marker"></div>', unsafe_allow_html=True)
        if "active_crisp_module" not in st.session_state:
            st.session_state.active_crisp_module = "Module 1"

        # Dedicated Module Switcher Tabs inside the Engine
        col_m_tab1, col_m_tab2 = st.columns(2)
        with col_m_tab1:
            is_m1 = (st.session_state.active_crisp_module == "Module 1")
            if st.button(
                "🧪  Module I: Human Health Risk Assessment Engine",
                key="tab_engine_mod1",
                use_container_width=True,
                type="primary" if is_m1 else "secondary"
            ):
                st.session_state.active_crisp_module = "Module 1"
                st.rerun()

        with col_m_tab2:
            is_m2 = (st.session_state.active_crisp_module == "Module 2")
            if st.button(
                "🎯  Module II: Site Prioritization & Decision Support (SPS & TBPS)",
                key="tab_engine_mod2",
                use_container_width=True,
                type="primary" if is_m2 else "secondary"
            ):
                st.session_state.active_crisp_module = "Module 2"
                st.rerun()

        render_html('<div style="margin-bottom:14px;"></div>')

        if st.session_state.active_crisp_module == "Module 2":
            render_module_2()
            return

        # SOFTWARE MAIN INTERFACE - Clean Header with Module 1 as main heading
        render_html("""
        <div class="apple-card" style="margin-top:10px; padding:28px 32px;">
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                <h1 style="color:#064E3B; font-size:1.65rem; font-weight:800; letter-spacing:-0.02em; margin:0;">
                    Module 1 — Risk Assessment Engine
                </h1>
                <span class="pill-safe" style="background:#DCFCE7; color:#166534; font-weight:700; padding:4px 14px; border-radius:9999px; font-size:0.80rem;">Active Session</span>
            </div>
            <div style="color:#374151; font-size:1.0rem; font-weight:600; margin-bottom:4px;">
                Site Configuration & Hazard Parameters
            </div>
            <div style="color:#6B7280; font-size:0.88rem; line-height:1.5;">
                Configure site georeferencing, active environmental media, exposure pathways, and measured chemical concentrations.
            </div>
            <div class="card-divider" style="margin-top:16px;"></div>
        </div>
        """)

        # 4 SITE IDENTIFICATION FIELDS (Clean Apple Card Grid)
        with st.container(border=True):
            col_id1, col_id2 = st.columns(2)
            with col_id1:
                site_id_code = st.text_input(
                    "01. Site Identification Code (Required)",
                    value="",
                    placeholder="e.g. CRISP-SITE-001 or REG-WZ-2026",
                    key="input_site_id",
                    help="Mandatory unique site identifier code"
                )
                effective_site_id = site_id_code.strip() if site_id_code.strip() else "CRISP-SITE-001"

                site_loc = st.text_input(
                    "03. Site Location",
                    value="",
                    placeholder="Enter site location / city / district (e.g. Industrial Area Phase-II, Nagpur)",
                    key="input_site_loc"
                )

            with col_id2:
                site_desc = st.text_input(
                    "02. Site Description",
                    value="",
                    placeholder="Enter brief description of industrial operations / contamination source",
                    key="input_site_desc"
                )

                land_use = st.text_input(
                    "04. Current Land Use",
                    value="",
                    placeholder="Enter land use scenario (e.g. Industrial, Commercial, Residential, Agricultural)",
                    key="input_site_landuse"
                )

        render_html('<div class="card-divider"></div>')

        # CONTAMINATED MATRICES & EXPOSURE PATHWAYS
        st.markdown("**Contaminated Matrices & Pathway Selection**")
        render_html('<div style="font-size:0.84rem; color:#6E6E73; margin-bottom:12px;">Select one or more contaminated media. Applicable exposure pathways will display dynamically below.</div>')

        col_m1, col_m2, col_m3 = st.columns(3)

        with col_m1:
            with st.container(border=True):
                m_soil = st.checkbox(
                    "Soil",
                    value=False,
                    key="chk_m_soil_v2",
                    on_change=_select_default_pathway,
                    args=("chk_m_soil_v2", "chk_p_soil_ing_v3"),
                )
                if m_soil:
                    render_html("<div style='font-size:0.80rem; font-weight:700; color:#064E3B; margin-top:8px; margin-bottom:4px;'>Soil Exposure Pathway:</div>")
                    p_soil_ing = st.checkbox("Soil Ingestion", value=True, key="chk_p_soil_ing_v3")
                else:
                    p_soil_ing = False

        with col_m2:
            with st.container(border=True):
                m_water = st.checkbox(
                    "Water",
                    value=False,
                    key="chk_m_water_v2",
                    on_change=_select_default_pathway,
                    args=("chk_m_water_v2", "chk_p_water_dr_v3"),
                )
                if m_water:
                    render_html("<div style='font-size:0.80rem; font-weight:700; color:#0D9488; margin-top:8px; margin-bottom:4px;'>Water Exposure Pathways:</div>")
                    p_water_dr = st.checkbox("Drinking Water Intake", value=True, key="chk_p_water_dr_v3")
                    p_water_derm = st.checkbox("Dermal Absorption", value=False, key="chk_p_water_derm_v3")
                else:
                    p_water_dr = False
                    p_water_derm = False

        with col_m3:
            with st.container(border=True):
                m_air = st.checkbox(
                    "Air",
                    value=False,
                    key="chk_m_air_v2",
                    on_change=_select_default_pathway,
                    args=("chk_m_air_v2", "chk_p_air_inh_v3"),
                )
                if m_air:
                    render_html("<div style='font-size:0.80rem; font-weight:700; color:#1565A8; margin-top:8px; margin-bottom:4px;'>Air Exposure Pathways:</div>")
                    p_air_inh = st.checkbox("Inhalation of Vapors/Particulates", value=True, key="chk_p_air_inh_v3")
                    p_air_derm = st.checkbox("Dermal Contact (Airborne)", value=False, key="chk_p_air_derm_v3")
                else:
                    p_air_inh = False
                    p_air_derm = False

        render_html('<div class="card-divider"></div>')

        active_exposure_pathways = []
        if m_soil and p_soil_ing:
            active_exposure_pathways.append("Soil Ingestion")
        if m_water and p_water_dr:
            active_exposure_pathways.append("Drinking Water Intake")
        if m_water and p_water_derm:
            active_exposure_pathways.append("Dermal Absorption")
        if m_air and p_air_inh:
            active_exposure_pathways.append("Inhalation of Vapors/Particulates")
        if m_air and p_air_derm:
            active_exposure_pathways.append("Dermal Contact (Airborne)")

        selected_media_count = sum(bool(x) for x in (m_soil, m_water, m_air))
        supported_exposure = (
            selected_media_count == 1
            and len(active_exposure_pathways) == 1
            and active_exposure_pathways[0] in {"Soil Ingestion", "Drinking Water Intake"}
        )

        if not active_exposure_pathways:
            render_html("""
            <div class="required-selection-card">
                <div class="required-selection-heading">
                    <span class="required-selection-badge">REQUIRED FOR RESULTS</span>
                    Select a contaminated matrix and at least one pathway
                </div>
                <div class="required-selection-copy">
                    Choose Soil, Water, or Air above, then confirm an applicable exposure pathway. Results stay unavailable until a pathway is active.
                </div>
            </div>
            """)
            # Do not leave an old result visible after the user clears all media/pathways.
            st.session_state.assessment_results = None
            st.session_state.stochastic_results = None
        elif not supported_exposure:
            st.warning(
                "Current quantitative equations support one medium and one route at a time: "
                "soil ingestion or drinking-water ingestion. Air, dermal, and combined-medium "
                "scenarios are not calculated because route-specific exposure factors or toxicity values are not configured."
            )

        # RISK ASSESSMENT MODEL SELECTOR
        st.markdown("**Risk Assessment Model**")
        _def_text = (
            "A deterministic assessment estimates risk for a single hypothetical individual, "
            "whereas a stochastic Monte Carlo approach is essential for community-scale site "
            "prioritization as it accounts for natural variability in contaminant concentrations "
            "and human anthropometric/intake parameters across the exposed population."
        )
        render_html(f"""
        <div style="background:#ECFDF5; border:1px solid rgba(5,150,105,0.25); border-left:4px solid #059669;
                    border-radius:10px; padding:12px 16px; margin:10px 0 8px 0;">
            <div style="color:#047857; font-size:0.86rem; line-height:1.65; font-style:italic;">
                {_def_text}
            </div>
        </div>
        """)
        model_type = st.radio(
            "Assessment Methodology",
            [
                "Deterministic Model — Single-point input parameters and risk estimates.",
                "Stochastic Model — Probability distributions and Monte Carlo simulation."
            ],
            index=0,
            horizontal=False,
            label_visibility="collapsed",
            key="model_type_radio"
        )

        # RISK ASSESSMENT MODEL DEFINITION + HEADING
        is_stochastic = "Stochastic" in model_type
        if is_stochastic:
            _accent_color = "#2563EB"
            _bg_color = "#EFF6FF"
            _border_color = "rgba(59,130,246,0.25)"
            _model_heading = "Stochastic Risk Assessment — Guided Workflow"
        else:
            _accent_color = "#059669"
            _bg_color = "#ECFDF5"
            _border_color = "rgba(5,150,105,0.25)"
            _model_heading = "Deterministic Risk Assessment — Guided Workflow"

        # Heading always shown
        render_html(f"""
        <div style="font-size:1.08rem; font-weight:700; color:#1D1D1F; margin:14px 0 2px 0; letter-spacing:-0.01em;">
            {_model_heading}
        </div>
        """)

        # Workflow diagram — always visible right below the heading
        

        # STOCHASTIC NOTIFICATION IF SELECTED
        if is_stochastic:
            render_html("""
            <div style="background:#EFF6FF; border:1px solid rgba(59,130,246,0.3); border-left:4px solid #2563EB; border-radius:10px; padding:16px 20px; margin:14px 0;">
                <div style="font-weight:700; color:#1E3A8A; font-size:0.94rem; margin-bottom:4px;">Stochastic Probabilistic Assessment Active</div>
                <div style="color:#3B82F6; font-size:0.88rem; line-height:1.6;">
                    Monte Carlo simulation will evaluate probability distributions across 10,000 iterations for chemical concentrations and exposure parameters to determine 5th, 50th, and 95th percentile risk estimates.
                </div>
            </div>
            """)

        render_html('<div class="card-divider"></div>')

        # EXPOSURE PARAMETERS & FORMULA FIELDS (DETERMINISTIC vs STOCHASTIC)
        if not is_stochastic:
            st.markdown("**Exposure Factors & Intake Equation Parameters**")
            render_html("""
            <div style="font-size:0.84rem; color:#6E6E73; margin-bottom:12px;">
                Configure receptor parameters for Chronic Daily Intake (CDI), Hazard Quotient (HQ), and Carcinogenic Risk (CR) equations.
            </div>
            """)

            param_mode = st.radio(
                "Parameter Configuration Mode (Required)",
                ["Default (Standard Reference Values — Frozen)", "Custom (Site-Specific Exposure Factors — Editable)"],
                index=None,
                horizontal=True,
                key="det_param_config_mode"
            )
            is_custom = (param_mode == "Custom (Site-Specific Exposure Factors — Editable)")
            is_default = (param_mode == "Default (Standard Reference Values — Frozen)")
            age_group_selected = False

            if not is_default and not is_custom:
                render_html("""
                <div class="required-selection-card">
                    <div class="required-selection-heading">
                        <span class="required-selection-badge">ACTION REQUIRED · STEP 1</span>
                        Choose how exposure parameters will be provided
                    </div>
                    <div class="required-selection-copy">
                        Select <b>Default</b> to use standard reference values, or <b>Custom</b> to enter site-specific values. Risk results cannot be calculated until this choice is made.
                    </div>
                </div>
                """)
                val_bw = 60.0
                val_ed = 30.0
                val_ef = 350.0
                val_ir_soil = float(AGE_GROUP_STANDARDS["Group 3: Adult (≥ 18 yrs)"]["ir_soil"])
                val_ir_water = float(AGE_GROUP_STANDARDS["Group 3: Adult (≥ 18 yrs)"]["ir_water"])
                val_at_nc = 10950.0
                val_at_c = 25550.0
            else:
                if is_default:
                    col_det_age, _ = st.columns([1.3, 1.2])
                    with col_det_age:
                        age_group_choice = st.selectbox(
                            "Target Receptor Age Group (Required)",
                            [
                                "Group 3: Adult (≥ 18 yrs)",
                                "Group 1: Children (0 – 6 yrs)",
                                "Group 2: Youth / Adolescent (6 – 18 yrs)"
                            ],
                            index=None,
                            placeholder="Select a receptor age group",
                            key="det_age_group_select_v2"
                        )
                    age_group_selected = age_group_choice is not None
                    if not age_group_selected:
                        render_html('<div class="required-inline-note"><b>Required next:</b> Choose the target receptor age group to load its reference parameters before calculating risk.</div>')
                        age_group_choice = "Group 3: Adult (≥ 18 yrs)"
                else:
                    age_group_choice = "Group 3: Adult (≥ 18 yrs)"
                    age_group_selected = True

                cur_std = AGE_GROUP_STANDARDS[age_group_choice]
                age_key_slug = "adult" if "Adult" in age_group_choice else ("child" if "Children" in age_group_choice else "youth")

                if is_default:
                    render_html(f"""
                    <div style="background:#F8FAFC; border:1px solid #E2E8F0; border-left:4px solid #064E3B; border-radius:8px; padding:10px 16px; margin-bottom:14px; font-size:0.82rem; color:#334155;">
                        🔒 <b>Default Parameters Locked:</b> Standard ICMR / USEPA reference values for <b>{cur_std['label']}</b> are loaded ({cur_std['source']}). Switch to <i>Custom</i> mode to modify parameters for your site.
                    </div>
                    """)
                else:
                    render_html(f"""
                    <div style="background:#F0FDF4; border:1px solid #BBF7D0; border-left:4px solid #16A34A; border-radius:8px; padding:10px 16px; margin-bottom:14px; font-size:0.82rem; color:#15803D;">
                        ✏️ <b>Custom Mode Active:</b> Preloaded with standard values for <b>{cur_std['label']}</b>. You can now adjust body weights, intake rates, and exposure durations below.
                    </div>
                    """)

                # Parameter Input Fields in a 3-column clean grid
                col_p1, col_p2, col_p3 = st.columns(3)

                with col_p1:
                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Receptor & Body Weight</span>", unsafe_allow_html=True)
                        val_bw = st.number_input(
                            "Body Weight, BW (kg)",
                            min_value=1.0, max_value=200.0,
                            value=float(cur_std["bw"]), step=1.0,
                            disabled=(not is_custom),
                            key=f"param_bw_{age_key_slug}_{'c' if is_custom else 'd'}",
                            help=f"Standard {cur_std['label']} body weight: {cur_std['bw']} kg"
                        )
                        val_ed = st.number_input(
                            "Exposure Duration, ED (years)",
                            min_value=1.0, max_value=100.0,
                            value=float(cur_std["ed_det"]), step=1.0,
                            disabled=(not is_custom),
                            key=f"param_ed_{age_key_slug}_{'c' if is_custom else 'd'}",
                            help=f"Standard {cur_std['label']} exposure duration: {cur_std['ed_det']} years"
                        )

                with col_p2:
                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Frequency & Intake Rates</span>", unsafe_allow_html=True)
                        val_ef = st.number_input(
                            "Exposure Frequency, EF (days/yr)",
                            min_value=1.0, max_value=365.0,
                            value=float(cur_std["ef_det"]), step=5.0,
                            disabled=(not is_custom),
                            key=f"param_ef_{age_key_slug}_{'c' if is_custom else 'd'}",
                            help="Standard exposure frequency: 350 days/year"
                        )
                        if m_soil:
                            val_ir_soil = st.number_input(
                                "Soil Ingestion Rate, IR_soil (mg/day)",
                                min_value=1.0, max_value=1000.0,
                                value=float(cur_std["ir_soil"]), step=5.0,
                                disabled=(not is_custom),
                                key=f"param_ir_soil_{age_key_slug}_{'c' if is_custom else 'd'}",
                                help=f"Standard {cur_std['label']} soil ingestion: {cur_std['ir_soil']} mg/day"
                            )
                        else:
                            val_ir_soil = float(cur_std["ir_soil"])

                        if m_water:
                            val_ir_water = st.number_input(
                                "Water Intake Rate, IR_water (L/day)",
                                min_value=0.1, max_value=10.0,
                                value=float(cur_std["ir_water"]), step=0.1,
                                disabled=(not is_custom),
                                key=f"param_ir_water_{age_key_slug}_{'c' if is_custom else 'd'}",
                                help=f"Standard {cur_std['label']} drinking water intake: {cur_std['ir_water']} L/day"
                            )
                        else:
                            val_ir_water = float(cur_std["ir_water"])

                with col_p3:
                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Averaging Time</span>", unsafe_allow_html=True)
                        val_at_nc = st.number_input(
                            "Averaging Time (Non-Carcinogenic), AT_nc (days)",
                            min_value=365.0, max_value=36500.0,
                            value=float(val_ed * 365.0), step=365.0,
                            disabled=(not is_custom),
                            key=f"param_at_nc_{age_key_slug}_{'c' if is_custom else 'd'}",
                            help=f"AT_nc = ED × 365 days = {val_ed:.0f} × 365 = {val_ed * 365.0:,.0f} days"
                        )
                        val_at_c = st.number_input(
                            "Averaging Time (Carcinogenic), AT_c (days)",
                            min_value=365.0, max_value=36500.0,
                            value=25550.0, step=365.0,
                            disabled=(not is_custom),
                            key=f"param_at_c_{age_key_slug}_{'c' if is_custom else 'd'}",
                            help="AT_c = 70 years × 365 days = 25,550 days"
                        )
        else:
            # STOCHASTIC PROBABILITY DISTRIBUTION PARAMETERS
            st.markdown("**Stochastic Model — Exposure Probability Distributions (Community / Study Area)**")
            render_html("""
            <div style="font-size:0.84rem; color:#6E6E73; margin-bottom:12px;">
                Specify statistical distributions for population receptors. A 10,000-iteration Monte Carlo simulation will generate realistic risk percentiles (P50, P95) and exceedance probabilities.
            </div>
            """)

            stoch_param_mode = st.radio(
                "Distribution Parameter Mode (Required)",
                ["Default (Standard Reference Distributions — Frozen)", "Custom (Site-Specific Probability Distributions — Editable)"],
                index=None,
                horizontal=True,
                key="stoch_param_config_mode"
            )
            is_stoch_custom = (stoch_param_mode == "Custom (Site-Specific Probability Distributions — Editable)")
            is_stoch_default = (stoch_param_mode == "Default (Standard Reference Distributions — Frozen)")

            if not is_stoch_default and not is_stoch_custom:
                render_html("""
                <div class="required-selection-card">
                    <div class="required-selection-heading">
                        <span class="required-selection-badge">ACTION REQUIRED · STEP 1</span>
                        Choose how exposure distributions will be provided
                    </div>
                    <div class="required-selection-copy">
                        Select <b>Default</b> to use standard reference distributions, or <b>Custom</b> to enter site-specific distributions. Monte Carlo results require this choice.
                    </div>
                </div>
                """)
                stoch_bw_mean = 60.0
                stoch_bw_sd = 10.0
                stoch_ed_min = 1.0
                stoch_ed_max = 30.0
                stoch_ef_min = 180.0
                stoch_ef_mode = 350.0
                stoch_ef_max = 365.0
                stoch_sa_mean = 18000.0
                stoch_sa_sd = 2000.0
                stoch_ir_mean = 50.0 if m_soil else 2.0
                stoch_ir_sd = 20.0 if m_soil else 0.5
            else:
                # Stochastic calculations use the adult reference distributions;
                # keep the age-group selector out of the user interface.
                stoch_age_choice = "Group 3: Adult (≥ 18 yrs)"
                stoch_std = AGE_GROUP_STANDARDS[stoch_age_choice]
                stoch_age_slug = "adult" if "Adult" in stoch_age_choice else ("child" if "Children" in stoch_age_choice else "youth")

                if is_stoch_default:
                    render_html(f"""
                    <div style="background:#F8FAFC; border:1px solid #E2E8F0; border-left:4px solid #2563EB; border-radius:8px; padding:10px 16px; margin-bottom:14px; font-size:0.82rem; color:#334155;">
                        🔒 <b>Default Distributions Locked:</b> Standard statistical exposure distributions for <b>{stoch_std['label']}</b> are loaded ({stoch_std['source']}). Switch to <i>Custom</i> mode to modify parameters.
                    </div>
                    """)
                else:
                    render_html(f"""
                    <div style="background:#EFF6FF; border:1px solid #BFDBFE; border-left:4px solid #3B82F6; border-radius:8px; padding:10px 16px; margin-bottom:14px; font-size:0.82rem; color:#1D4ED8;">
                        ✏️ <b>Custom Distributions Active:</b> Pre-populated from <b>{stoch_std['label']}</b> standards. You can edit means, standard deviations, and bounds below.
                    </div>
                    """)

                col_sp1, col_sp2, col_sp3 = st.columns(3)

                with col_sp1:
                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Body Weight (BW) — Normal</span>", unsafe_allow_html=True)
                        stoch_bw_mean = st.number_input(
                            " Mean (kg)",
                            min_value=5.0, max_value=150.0,
                            value=float(stoch_std["bw"]), step=1.0,
                            disabled=(not is_stoch_custom),
                            key=f"stoch_bw_mean_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                            help=f"Mean {stoch_std['label']} body weight: {stoch_std['bw']} kg"
                        )
                        stoch_bw_sd = st.number_input(
                            " SD (kg)",
                            min_value=0.5, max_value=40.0,
                            value=float(stoch_std["bw_sd"]), step=0.5,
                            disabled=(not is_stoch_custom),
                            key=f"stoch_bw_sd_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                            help=f"SD of {stoch_std['label']} body weight: {stoch_std['bw_sd']} kg"
                        )

                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Exposure Duration (ED) — Uniform</span>", unsafe_allow_html=True)
                        stoch_ed_min = st.number_input(
                            "ED Min (years)",
                            min_value=1.0, max_value=50.0,
                            value=float(stoch_std["ed_min"]), step=1.0,
                            disabled=(not is_stoch_custom),
                            key=f"stoch_ed_min_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                            help=f"Minimum exposure duration: {stoch_std['ed_min']} years"
                        )
                        stoch_ed_max = st.number_input(
                            "ED Max (years)",
                            min_value=1.0, max_value=70.0,
                            value=float(stoch_std["ed_max"]), step=1.0,
                            disabled=(not is_stoch_custom),
                            key=f"stoch_ed_max_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                            help=f"Maximum exposure duration: {stoch_std['ed_max']} years"
                        )

                with col_sp2:
                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Exposure Frequency (EF) — Triangular</span>", unsafe_allow_html=True)
                        stoch_ef_min = st.number_input(
                            "EF Min (days/yr)",
                            min_value=1.0, max_value=365.0,
                            value=float(stoch_std["ef_min"]), step=5.0,
                            disabled=(not is_stoch_custom),
                            key=f"stoch_ef_min_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                            help="Minimum exposure frequency (default: 180 days/year)"
                        )
                        stoch_ef_mode = st.number_input(
                            "EF Mode / Most Likely (days/yr)",
                            min_value=1.0, max_value=365.0,
                            value=float(stoch_std["ef_mode"]), step=5.0,
                            disabled=(not is_stoch_custom),
                            key=f"stoch_ef_mode_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                            help="Most likely exposure frequency (default: 350 days/year)"
                        )
                        stoch_ef_max = st.number_input(
                            "EF Max (days/yr)",
                            min_value=1.0, max_value=365.0,
                            value=float(stoch_std["ef_max"]), step=1.0,
                            disabled=(not is_stoch_custom),
                            key=f"stoch_ef_max_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                            help="Maximum exposure frequency (default: 365 days/year)"
                        )

                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Dermal Area (SA) — Normal</span>", unsafe_allow_html=True)
                        stoch_sa_mean = st.number_input(
                            "SA Mean (cm²)",
                            min_value=500.0, max_value=35000.0,
                            value=float(stoch_std["sa"]), step=100.0,
                            disabled=(not is_stoch_custom),
                            key=f"stoch_sa_mean_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                            help=f"Mean exposed dermal surface area for {stoch_std['label']}: {stoch_std['sa']} cm²"
                        )
                        stoch_sa_sd = st.number_input(
                            "SA SD (cm²)",
                            min_value=50.0, max_value=5000.0,
                            value=float(stoch_std["sa_sd"]), step=50.0,
                            disabled=(not is_stoch_custom),
                            key=f"stoch_sa_sd_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                            help=f"SD of exposed skin area: {stoch_std['sa_sd']} cm²"
                        )

                with col_sp3:
                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Ingestion Rate (IR) — Lognormal</span>", unsafe_allow_html=True)
                        if m_soil:
                            stoch_ir_mean = st.number_input(
                                "Soil IR Mean (mg/day)",
                                min_value=1.0, max_value=1000.0,
                                value=float(stoch_std["ir_soil"]), step=5.0,
                                disabled=(not is_stoch_custom),
                                key=f"stoch_ir_soil_mean_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                                help=f"Mean {stoch_std['label']} soil ingestion rate: {stoch_std['ir_soil']} mg/day"
                            )
                            stoch_ir_sd = st.number_input(
                                "Soil IR SD (mg/day)",
                                min_value=0.5, max_value=500.0,
                                value=float(stoch_std["ir_soil_sd"]), step=5.0,
                                disabled=(not is_stoch_custom),
                                key=f"stoch_ir_soil_sd_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                                help=f"SD of {stoch_std['label']} soil ingestion: {stoch_std['ir_soil_sd']} mg/day"
                            )
                        else:
                            stoch_ir_mean = st.number_input(
                                "Water IR Mean (L/day)",
                                min_value=0.1, max_value=10.0,
                                value=float(stoch_std["ir_water"]), step=0.1,
                                disabled=(not is_stoch_custom),
                                key=f"stoch_ir_water_mean_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                                help=f"Mean {stoch_std['label']} water ingestion rate: {stoch_std['ir_water']} L/day"
                            )
                            stoch_ir_sd = st.number_input(
                                "Water IR SD (L/day)",
                                min_value=0.01, max_value=5.0,
                                value=float(stoch_std["ir_water_sd"]), step=0.05,
                                disabled=(not is_stoch_custom),
                                key=f"stoch_ir_water_sd_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                                help=f"SD of {stoch_std['label']} water ingestion: {stoch_std['ir_water_sd']} L/day"
                            )

                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Averaging Time (AT) — Guidelines</span>", unsafe_allow_html=True)
                        render_html(f"""
                        <div style="font-size:0.82rem; color:#475569; line-height:1.6; margin-top:4px;">
                            <b>• Non-carcinogenic:</b> AT<sub>nc</sub> = ED<sub>i</sub> × 365 days (dynamic per iteration)<br/>
                            <b>• Carcinogenic:</b> AT<sub>c</sub> = 70 × 365 = 25,550 days (fixed lifetime standard)<br/>
                            <b>• Toxicity Benchmarks:</b> RfD, RfC and SF preloaded from database
                        </div>
                        """)
        render_html('<div class="card-divider"></div>')

        # COMPACT NUMBER OF CONTAMINANTS SELECTOR
        if "num_chems_confirmed" not in st.session_state:
            st.session_state.num_chems_confirmed = False
        if "num_chems" not in st.session_state:
            st.session_state.num_chems = 1

        if not st.session_state.num_chems_confirmed:
            st.markdown("**Number of Contaminants**")
            render_html('<div style="font-size:0.84rem; color:#6E6E73; margin-bottom:8px;">Enter the number of chemical contaminants detected at this site:</div>')

            col_num, col_conf, _ = st.columns([1.5, 2, 4.5])
            with col_num:
                new_num = st.number_input(
                    "Count",
                    min_value=1,
                    max_value=20,
                    value=st.session_state.num_chems,
                    step=1,
                    label_visibility="collapsed",
                    key="input_num_chems"
                )
            with col_conf:
                if st.button("Proceed to Enter Concentrations", type="primary", key="btn_confirm_chems"):
                    st.session_state.num_chems = new_num
                    st.session_state.num_chems_confirmed = True
                    st.rerun()
        else:
            col_stat, col_edit, _ = st.columns([2.5, 1.5, 4])
            with col_stat:
                render_html(f"""
                <div style="background:#FBFBFD; border:1px solid rgba(0,0,0,0.08); border-radius:10px; padding:8px 16px; display:flex; align-items:center; justify-content:space-between;">
                    <span style="font-weight:700; color:#1D1D1F; font-size:0.88rem;">Contaminants Configured:</span>
                    <span class="pill-safe">{st.session_state.num_chems} Contaminants Active</span>
                </div>
                """)
            with col_edit:
                if st.button("Change Count", key="btn_reset_num_chems"):
                    st.session_state.num_chems_confirmed = False
                    st.rerun()

        # ONLY PROCEED TO INPUTS WHEN CONFIRMED
        if st.session_state.num_chems_confirmed:
            render_html('<div class="card-divider"></div>')

            # (Workflow diagram now rendered above, right after heading)

            # CONTAMINANT CONCENTRATION INPUT CARD
            render_html('<div class="apple-section-title">Contaminant Concentration Input</div>')

            mode_badge = "Stochastic Simulation" if is_stochastic else "Deterministic Screening"
            render_html(f"""
            <div class="apple-card" style="margin-bottom:12px;">
                <div class="card-top-bar">
                    <span style="font-size:0.86rem; font-weight:700; color:#1D1D1F;">SITE: {escape(effective_site_id)}</span>
                    <span class="pill-safe">{mode_badge}</span>
                </div>
                <div class="card-title">Enter Chemical Concentrations</div>
                <div class="card-subtitle">Enter measured concentrations from site analytical testing. Toxicological reference factors (RfD, RfC, SF) are pre-loaded.</div>
                <div class="card-divider"></div>
            </div>
            """)

            chem_names = list(TOXICITY_DATABASE.keys())
            user_inputs = []
            stoch_chem_inputs = []

            for i in range(st.session_state.num_chems):
                with st.container(border=True):
                    if not is_stochastic:
                        col_c1, col_c2 = st.columns([2, 1.2])
                        with col_c1:
                            chem_selected = st.selectbox(
                                f"Contaminant {i+1} (Required)",
                                options=chem_names,
                                index=None,
                                placeholder="Select a contaminant",
                                key=f"chem_select_v2_{i}"
                            )
                        with col_c2:
                            conc_val = st.number_input(
                                    f"Concentration ({'mg/kg' if m_soil else 'mg/L' if m_water else 'mg/m³'})",
                                min_value=0.0,
                                value=0.0,
                                step=1.0,
                                format="%.2f",
                                key=f"chem_conc_{i}"
                            )
                        user_inputs.append({"name": chem_selected, "conc": conc_val})
                    else:
                        # Stochastic: Mean and SD for Lognormal distribution
                        col_c1, col_c2, col_c3 = st.columns([2, 1.2, 1.2])
                        with col_c1:
                            chem_selected = st.selectbox(
                                f"Contaminant {i+1} (Required)",
                                options=chem_names,
                                index=None,
                                placeholder="Select a contaminant",
                                key=f"chem_select_stoch_v2_{i}"
                            )
                        with col_c2:
                            is_cadmium = bool(chem_selected and "cadmium" in chem_selected.lower())
                            default_mean = 0.015 if i == 0 and is_cadmium else 0.05
                            c_mean_val = st.number_input(
                                f"Mean Concentration ({'mg/kg' if m_soil else 'mg/L' if m_water else 'mg/m³'})",
                                min_value=0.0001,
                                value=default_mean,
                                step=0.001,
                                format="%.4f",
                                key=f"chem_mean_{i}",
                                help="Mean concentration for lognormal distribution"
                            )
                        with col_c3:
                            default_sd = 0.006 if i == 0 and is_cadmium else 0.02
                            c_sd_val = st.number_input(
                                f"Standard Deviation, SD",
                                min_value=0.0001,
                                value=default_sd,
                                step=0.001,
                                format="%.4f",
                                key=f"chem_sd_{i}",
                                help="Standard deviation for lognormal distribution"
                            )
                        stoch_chem_inputs.append({
                            "name": chem_selected,
                            "c_mean": c_mean_val,
                            "c_sd": c_sd_val
                        })

            render_html('<div class="card-divider"></div>')

            signature_payload = {
                "site": effective_site_id,
                "model": model_type,
                "pathways": active_exposure_pathways,
                "media": {"soil": m_soil, "water": m_water, "air": m_air},
                "chemicals": stoch_chem_inputs if is_stochastic else user_inputs,
                "parameter_mode": stoch_param_mode if is_stochastic else param_mode,
                "parameters": (
                    [stoch_bw_mean, stoch_bw_sd, stoch_ed_min, stoch_ed_max,
                     stoch_ef_min, stoch_ef_mode, stoch_ef_max,
                     stoch_ir_mean, stoch_ir_sd]
                    if is_stochastic else
                    [val_bw, val_ed, val_ef, val_at_nc, val_at_c,
                     val_ir_soil, val_ir_water]
                ),
            }
            current_assessment_signature = hashlib.sha256(
                json.dumps(signature_payload, sort_keys=True, default=str).encode("utf-8")
            ).hexdigest()

            parameter_mode_ready = (is_stoch_default or is_stoch_custom) if is_stochastic else (is_default or is_custom)
            receptor_ready = True if is_stochastic or not is_default else age_group_selected
            selected_chemicals = stoch_chem_inputs if is_stochastic else user_inputs
            contaminants_selected = (
                st.session_state.num_chems_confirmed
                and bool(selected_chemicals)
                and all(item.get("name") for item in selected_chemicals)
            )
            contaminants_unique = len({item.get("name") for item in selected_chemicals if item.get("name")}) == len(
                [item for item in selected_chemicals if item.get("name")]
            )
            readiness_items = [
                ("Choose a supported contaminated matrix and exposure pathway", supported_exposure),
                ("Select a parameter mode", parameter_mode_ready),
            ]
            if not is_stochastic and is_default:
                readiness_items.append(("Select the target receptor age group", receptor_ready))
            readiness_items.extend([
                ("Confirm the number of contaminants", st.session_state.num_chems_confirmed),
                ("Select a contaminant in every row", contaminants_selected),
                ("Use each contaminant only once", contaminants_unique),
            ])
            calculation_ready = all(is_ready for _, is_ready in readiness_items)

            if not calculation_ready:
                checklist_rows = "".join(
                    f"<li style='margin:4px 0; color:{'#166534' if is_ready else '#92400E'};'>"
                    f"<b>{'✓' if is_ready else '○'}</b> {escape(label)}</li>"
                    for label, is_ready in readiness_items
                )
                render_html(f"""
                <div style="background:#F8FAFC; border:1px solid #CBD5E1; border-left:4px solid #0F766E; border-radius:10px; padding:12px 16px; margin:12px 0;">
                    <div style="font-weight:750; color:#064E3B; margin-bottom:6px;">Complete these steps to calculate the assessment</div>
                    <ul style="margin:0; padding-left:20px; font-size:0.84rem; line-height:1.5;">{checklist_rows}</ul>
                </div>
                """)

            # CALCULATE BUTTON - Balanced Apple Width
            col_calc, _ = st.columns([2.0, 2.5])
            with col_calc:
                calc_label = "🚀 Run 10,000-Iteration Monte Carlo Simulation" if is_stochastic else "Click to Calculate HQ, HI and CR"
                calc_clicked = st.button(
                    calc_label,
                    type="primary",
                    key="btn_run_calculations",
                    disabled=not calculation_ready,
                )

            if calc_clicked:
                if not active_exposure_pathways:
                    st.error("Select at least one contaminated matrix and exposure pathway before calculating risk.")
                    st.session_state.assessment_results = None
                    st.session_state.stochastic_results = None
                elif not is_stochastic:
                    if not is_default and not is_custom:
                        st.error("⚠️ Please select Parameter Configuration Mode (Default or Custom) before calculating risk.")
                        st.session_state.assessment_results = None
                    elif is_default and not age_group_selected:
                        st.error("⚠️ Please select a Target Receptor Age Group before calculating risk.")
                        st.session_state.assessment_results = None
                    elif any(not item.get("name") for item in user_inputs):
                        st.error("⚠️ Please select a contaminant for every configured row before calculating risk.")
                        st.session_state.assessment_results = None
                    elif len({item.get("name") for item in user_inputs}) != len(user_inputs):
                        st.error("⚠️ Each contaminant may be selected only once in this assessment.")
                        st.session_state.assessment_results = None
                    else:
                        st.session_state.assessment_results = compute_risk(
                            user_inputs=user_inputs,
                            m_soil=m_soil,
                            p_soil_ing=p_soil_ing,
                            m_water=m_water,
                            p_water_dr=p_water_dr,
                            effective_site_id=effective_site_id,
                            bw=val_bw,
                            at_nc=val_at_nc,
                            at_c=val_at_c,
                            ef=val_ef,
                            ed=val_ed,
                            ir_soil=val_ir_soil,
                            ir_water=val_ir_water
                        )
                        st.session_state.assessment_results_signature = current_assessment_signature
                        st.session_state.stochastic_results = None
                else:
                    if not is_stoch_default and not is_stoch_custom:
                        st.error("⚠️ Please select Distribution Parameter Mode (Default or Custom) before running Monte Carlo simulation.")
                        st.session_state.stochastic_results = None
                    elif any(not item.get("name") for item in stoch_chem_inputs):
                        st.error("⚠️ Please select a contaminant for every configured row before running the simulation.")
                        st.session_state.stochastic_results = None
                    elif len({item.get("name") for item in stoch_chem_inputs}) != len(stoch_chem_inputs):
                        st.error("⚠️ Each contaminant may be selected only once in this simulation.")
                        st.session_state.stochastic_results = None
                    else:
                        # Run 10,000 iterations Stochastic Model
                        st.session_state.stochastic_results = compute_stochastic_monte_carlo_multi(
                            chems_list=stoch_chem_inputs,
                            ir_water_mean=stoch_ir_mean if not m_soil else 2.0,
                            ir_water_sd=stoch_ir_sd if not m_soil else 0.5,
                            ir_soil_mean=stoch_ir_mean if m_soil else 100.0,
                            ir_soil_sd=stoch_ir_sd if m_soil else 25.0,
                            bw_mean=stoch_bw_mean,
                            bw_sd=stoch_bw_sd,
                            ef_min=stoch_ef_min,
                            ef_mode=stoch_ef_mode,
                            ef_max=stoch_ef_max,
                            ed_min=stoch_ed_min,
                            ed_max=stoch_ed_max,
                            m_water=m_water or (not m_soil),
                            m_soil=m_soil,
                            n_iterations=10000
                        )
                        st.session_state.stochastic_results_signature = current_assessment_signature
                        st.session_state.assessment_results = None

            active_result = (
                st.session_state.get("stochastic_results")
                if is_stochastic else st.session_state.get("assessment_results")
            )
            active_result_signature = (
                st.session_state.get("stochastic_results_signature")
                if is_stochastic else st.session_state.get("assessment_results_signature")
            )
            if active_result and active_result_signature != current_assessment_signature:
                st.info("Assessment inputs changed. Recalculate to refresh these results.")

            # DISPLAY STOCHASTIC MONTE CARLO RESULTS
            if active_exposure_pathways and is_stochastic and (is_stoch_default or is_stoch_custom) and st.session_state.get("stochastic_results") and st.session_state.get("stochastic_results_signature") == current_assessment_signature:
                s_res = st.session_state.stochastic_results
                per_chem = s_res["per_chem"]
                comb_hi = s_res["combined_hi"]
                comb_cr = s_res["combined_cr"]
                s_tox_info = s_res["combined_s_toxicity"]

                render_html('<div class="apple-section-title">Final Comparison After 10,000 Iterations (i = 1 to 10,000)</div>')

                # Render HTML Comparison Table matching user's exact specification
                table_rows_html = ""
                for r in per_chem:
                    c_name_short = r["chem_name"].split(" (")[0]

                    # HQ / HI row
                    det_hq_str = f"{r['det_hq']:.2f} (At/below screening value)" if r['det_hq'] <= 1.0 else f"{r['det_hq']:.2f} (Above screening value)"
                    p50_hq_str = f"{r['p50_hq']:.2f}"
                    p95_hq_str = f"<span class='pill-danger'>{r['p95_hq']:.2f} (Above screening value)</span>" if r['p95_hq'] > 1.0 else f"<span class='pill-safe'>{r['p95_hq']:.2f} (At/below screening value)</span>"
                    exc_hq_str = f"<b>{r['exc_hq']:.1f}%</b> estimated above HQ = 1"

                    table_rows_html += f"""
                    <tr>
                        <td style="font-weight:700; color:#064E3B;">HQ / HI ({c_name_short})</td>
                        <td>{det_hq_str}</td>
                        <td>{p50_hq_str}</td>
                        <td>{p95_hq_str}</td>
                        <td>{exc_hq_str}</td>
                    </tr>
                    """

                    # CR row
                    det_cr_str = f"{r['det_cr']:.2e}".replace("e-05", " × 10⁻⁵").replace("e-04", " × 10⁻⁴").replace("e-06", " × 10⁻⁶").replace("e-03", " × 10⁻³")
                    p50_cr_str = f"{r['p50_cr']:.2e}".replace("e-05", " × 10⁻⁵").replace("e-04", " × 10⁻⁴").replace("e-06", " × 10⁻⁶").replace("e-03", " × 10⁻³")
                    p95_tag = " (Crosses 10⁻⁴)" if r['p95_cr'] > 1e-4 else ""
                    p95_cr_str = f"<span class='{'pill-danger' if r['p95_cr'] > 1e-4 else 'pill-safe'}'>{r['p95_cr']:.2e}{p95_tag}</span>".replace("e-05", " × 10⁻⁵").replace("e-04", " × 10⁻⁴").replace("e-06", " × 10⁻⁶").replace("e-03", " × 10⁻³")
                    exc_cr_str = f"<b>{r['exc_cr_cpcb']:.1f}%</b> exceed 10⁻⁵ (CPCB)<br/><b>{r['exc_cr_usepa']:.1f}%</b> exceed 10⁻⁴ (USEPA)"

                    table_rows_html += f"""
                    <tr>
                        <td style="font-weight:700; color:#1E3A8A;">CR ({c_name_short})</td>
                        <td>{det_cr_str}</td>
                        <td>{p50_cr_str}</td>
                        <td>{p95_cr_str}</td>
                        <td>{exc_cr_str}</td>
                    </tr>
                    """

                # Main Apple comparison table
                render_html(f"""
                <div class="apple-card" style="padding:24px 28px;">
                    <div class="card-top-bar">
                        <span class="card-category">Probabilistic vs Deterministic Benchmark</span>
                        <span class="pill-safe">10,000 Iterations Evaluated</span>
                    </div>
                    <table class="apple-table" style="margin-top:10px;">
                        <thead>
                            <tr>
                                <th>Metric (Intake Pathway)</th>
                                <th>Deterministic (Single Point)</th>
                                <th>Stochastic P50 (Median)</th>
                                <th>Stochastic P95 (95th Percentile)</th>
                                <th>Exceedance Probability</th>
                            </tr>
                        </thead>
                        <tbody>
                            {table_rows_html}
                        </tbody>
                    </table>
                </div>
                """)

                # 4-COLUMN APPLE KPI TILES FOR STOCHASTIC
                p50_hi_val = comb_hi["p50"]
                p95_hq_val = comb_hi["p95"]
                p95_cr_val = comb_cr["p95"]
                exc_hq_val = comb_hi["exc"]
                s_tox_score = s_tox_info["s_toxicity"]
                s_tox_level = s_tox_info["overall_level"]

                render_html(f"""
                <div class="apple-card">
                    <div class="card-top-bar">
                        <span class="card-category">Stochastic Population Health Risk Summary</span>
                        <span class="pill-danger">High-Percentile Exposure (P95)</span>
                    </div>
                    <div class="apple-kpi-grid">
                        <div class="apple-kpi-tile">
                            <div class="kpi-label">Median Hazard Index (P50 HI)</div>
                            <div class="kpi-value" style="color:#064E3B;">
                                {p50_hi_val:.2f}
                            </div>
                            <div class="kpi-subtext">
                                <span class="pill-safe">Median Risk Level</span><br/>
                                50% of population below this level
                            </div>
                        </div>
                        <div class="apple-kpi-tile">
                            <div class="kpi-label">95th Percentile Hazard Index (P95 HI)</div>
                            <div class="kpi-value" style="color:{'#DC2626' if p95_hq_val > 1.0 else '#064E3B'};">
                                {p95_hq_val:.2f}
                            </div>
                            <div class="kpi-subtext">
                                {'<span class="pill-danger">Above screening benchmark</span>' if p95_hq_val > 1.0 else '<span class="pill-safe">At/below screening benchmark</span>'}<br/>
                                95% of simulated values are at or below this estimate
                            </div>
                        </div>
                        <div class="apple-kpi-tile">
                            <div class="kpi-label">Population Exceedance (HQ > 1)</div>
                            <div class="kpi-value" style="color:{'#DC2626' if exc_hq_val > 10.0 else '#D97706'};">
                                {exc_hq_val:.1f}%
                            </div>
                            <div class="kpi-subtext">
                                <span class="pill-danger">Estimated exceedance</span><br/>
                                Simulated share above HQ = 1
                            </div>
                        </div>
                        <div class="apple-kpi-tile">
                            <div class="kpi-label">Module 2 S-Toxicity Score</div>
                            <div class="kpi-value" style="color:#991B1B;">
                                {s_tox_score} / 5
                            </div>
                            <div class="kpi-subtext">
                                <span class="pill-danger">{s_tox_level}</span><br/>
                                Worst-case rule (P95 HQ vs CR)
                            </div>
                        </div>
                    </div>
                </div>
                """)

                cr_interpretation = (
                    "below the lower end of the commonly used 10⁻⁶ to 10⁻⁴ risk-management range"
                    if p95_cr_val < 1e-6 else
                    "within the commonly used 10⁻⁶ to 10⁻⁴ risk-management range"
                    if p95_cr_val <= 1e-4 else
                    "above the commonly used 10⁻⁶ to 10⁻⁴ risk-management range"
                )
                render_html(f"""
                <div style="background:#F8FAFC; border:1px solid #DCE5E1; border-left:4px solid #0F766E; border-radius:10px; padding:12px 16px; margin:10px 0 14px; color:#334155; font-size:0.84rem; line-height:1.6;">
                    <b>How to read these estimates:</b> HQ and HI values above 1 exceed the non-cancer screening benchmark and warrant review; values at or below 1 do not indicate zero risk. The P95 is the 95th percentile of the simulated results. The P95 carcinogenic risk is {cr_interpretation}. These are model-based screening estimates, not predictions of individual health outcomes.
                </div>
                """)

                st.download_button(
                    "Download Module I Risk Assessment (PDF)",
                    data=generate_module1_pdf_report(
                        s_res, effective_site_id, "Stochastic", active_exposure_pathways
                    ),
                    file_name="CRISP_Module_I_Stochastic_Risk_Assessment.pdf",
                    mime="application/pdf",
                    key="download_module1_stochastic_pdf",
                )



            # DISPLAY DETERMINISTIC RESULTS IF AVAILABLE
            elif active_exposure_pathways and not is_stochastic and (is_default or is_custom) and st.session_state.get("assessment_results") and st.session_state.get("assessment_results_signature") == current_assessment_signature:
                res = st.session_state.assessment_results

                render_html('<div class="apple-section-title">1. Quantitative Risk Assessment Results (HQ, HI, CR)</div>')

                max_hq = max([r['hq'] for r in res['details']]) if res.get('details') else 0.0
                max_cr = res.get('max_cr', res.get('combined_cr', 0.0))
                hi_value = res.get('combined_hi', 0.0)
                cr_interpretation = (
                    "below the lower end of the commonly used 10⁻⁶ to 10⁻⁴ risk-management range"
                    if max_cr < 1e-6 else
                    "within the commonly used 10⁻⁶ to 10⁻⁴ risk-management range"
                    if max_cr <= 1e-4 else
                    "above the commonly used 10⁻⁶ to 10⁻⁴ risk-management range"
                )
                det_s_tox_dict = get_s_toxicity_score(res.get('combined_hi', 0.0), max_cr)
                det_s_tox_score = det_s_tox_dict['s_toxicity']
                det_s_tox_level = det_s_tox_dict['overall_level']
                max_hq_chem = ""
                for r in res.get('details', []):
                    if abs(r['hq'] - max_hq) < 1e-6:
                        max_hq_chem = r['chem'].split(" (")[0]
                        break

                # 4-COLUMN APPLE KPI TILES
                render_html(f"""
                <div class="apple-card">
                    <div class="card-top-bar">
                        <span class="card-category">US EPA RAGS Quantitative Summary</span>
                        <span class="pill-safe">Deterministic Metrics</span>
                    </div>
                    <div class="apple-kpi-grid">
                        <div class="apple-kpi-tile">
                            <div class="kpi-label">Hazard Quotient (Max HQ)</div>
                            <div class="kpi-value" style="color:{'#DC2626' if max_hq >= 1.0 else '#064E3B'};">
                                {max_hq:.3f}
                            </div>
                            <div class="kpi-subtext">
                                {'<span class="pill-danger">Above screening benchmark (≥ 1.0)</span>' if max_hq >= 1.0 else '<span class="pill-safe">At/below screening benchmark</span>'}<br/>
                                <b>{max_hq_chem}</b>
                            </div>
                        </div>
                        <div class="apple-kpi-tile">
                            <div class="kpi-label">Combined Hazard Index (HI)</div>
                            <div class="kpi-value" style="color:{'#DC2626' if res.get('combined_hi', 0.0) > 1.0 else '#064E3B'};">
                                {res.get('combined_hi', 0.0):.3f}
                            </div>
                            <div class="kpi-subtext">
                                {'<span class="pill-danger">Above screening benchmark (> 1.0)</span>' if hi_value > 1.0 else '<span class="pill-safe">At/below screening benchmark</span>'}<br/>
                                Sum of non-carcinogenic HQs
                            </div>
                        </div>
                        <div class="apple-kpi-tile">
                            <div class="kpi-label">Carcinogenic Risk (Max CR)</div>
                            <div class="kpi-value" style="color:{'#DC2626' if max_cr > 1e-4 else '#064E3B'};">
                                {max_cr:.2e}
                            </div>
                            <div class="kpi-subtext">
                                {'<span class="pill-danger">Above risk-management range</span>' if max_cr > 1e-4 else '<span class="pill-safe">Within or below risk-management range</span>'}<br/>
                                Commonly used range: 10⁻⁶ to 10⁻⁴
                            </div>
                        </div>
                        
                    </div>
                </div>
                """)

                render_html(f"""
                <div style="background:#F8FAFC; border:1px solid #DCE5E1; border-left:4px solid #0F766E; border-radius:10px; padding:12px 16px; margin:10px 0 14px; color:#334155; font-size:0.84rem; line-height:1.6;">
                    <b>How to read these estimates:</b> HQ and HI values above 1 exceed the non-cancer screening benchmark and warrant review; values at or below 1 do not indicate zero risk. The maximum carcinogenic risk is {cr_interpretation}. The commonly used risk-management range is 10⁻⁶ to 10⁻⁴. These are screening estimates based on the entered data and selected assumptions, not predictions of individual health outcomes.
                </div>
                """)

                st.download_button(
                    "Download Module I Risk Assessment (PDF)",
                    data=generate_module1_pdf_report(
                        res, effective_site_id, "Deterministic", active_exposure_pathways
                    ),
                    file_name="CRISP_Module_I_Deterministic_Risk_Assessment.pdf",
                    mime="application/pdf",
                    key="download_module1_deterministic_pdf",
                )
