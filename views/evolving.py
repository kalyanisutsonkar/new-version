import os
import json
import hashlib
from html import escape

import numpy as np
import streamlit as st
from components.helpers import render_html, format_plain_friendly, get_base64_image
from config import BASE_DIR
from data.toxicity_db import TOXICITY_DATABASE
from data.health_db import HEALTH_IMPLICATIONS_DATABASE, get_health_implication_for_chem
from data.remediation_db import GROUNDWATER_REMEDIATION_DATABASE, get_groundwater_remedy_for_chem
from calculations.risk import compute_risk, compute_risk_multi_medium, compute_stochastic_monte_carlo_multi, compute_stochastic_monte_carlo_multi_medium, get_s_toxicity_score, compute_s_population, compute_s_pathway, compute_s_vulnerability, compute_sps, compute_multi_site_ranking
from reports.export_reports import generate_module1_pdf_report
from views.module2 import render_module_2


AGE_GROUP_STANDARDS = {

    "Group 3: Children (0 – 6 yrs)": {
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
    "Group 1: Adult (≥ 18 yrs)": {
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
                else:
                    p_water_dr = False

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
                else:
                    p_air_inh = False

        render_html('<div class="card-divider"></div>')

        active_exposure_pathways = []
        supported_exposure_pathways = []
        if m_soil and p_soil_ing:
            active_exposure_pathways.append("Soil Ingestion")
            supported_exposure_pathways.append("Soil Ingestion")
        if m_water and p_water_dr:
            active_exposure_pathways.append("Drinking Water Intake")
            supported_exposure_pathways.append("Drinking Water Intake")
        if m_air and p_air_inh:
            active_exposure_pathways.append("Inhalation of Vapors/Particulates")
            supported_exposure_pathways.append("Inhalation of Vapors/Particulates")

        supported_exposure = bool(supported_exposure_pathways)

        if not supported_exposure:
            render_html("""
            <div class="required-selection-card">
                <div class="required-selection-heading">
                    <span class="required-selection-badge">REQUIRED FOR RESULTS</span>
                    Select a contaminated matrix and at least one supported pathway
                </div>
                <div class="required-selection-copy">
                    Select Soil Ingestion, Drinking Water Intake, or Air Inhalation to produce risk results.
                </div>
            </div>
            """)

        # Do not leave an old result visible after the user clears all media/pathways.
        if not supported_exposure:
            st.session_state.assessment_results = None
            st.session_state.stochastic_results = None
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
        air_et_hours_det = 24.0
        air_receptor_setting = "Residential"
        air_et_distribution = "Fixed 24 hours/day"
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
                val_ir_soil = float(AGE_GROUP_STANDARDS["Group 1: Adult (≥ 18 yrs)"]["ir_soil"])
                val_ir_water = float(AGE_GROUP_STANDARDS["Group 1: Adult (≥ 18 yrs)"]["ir_water"])
                val_at_nc = 10950.0
                val_at_c = 25550.0
            else:
                if is_default:
                    col_det_age, _ = st.columns([1.3, 1.2])
                    with col_det_age:
                        age_group_choice = st.selectbox(
                            "Target Receptor Age Group (Required)",
                            [
                                "Group 1: Adult (≥ 18 yrs)",
                                "Group 2: Youth / Adolescent (6 – 18 yrs)",
                                "Group 3: Children (0 – 6 yrs)"
                            ],
                            index=None,
                            placeholder="Select a receptor age group",
                            key="det_age_group_select_v3"
                        )
                    age_group_selected = age_group_choice is not None
                    if not age_group_selected:
                        render_html('<div class="required-inline-note"><b>Required next:</b> Choose the target receptor age group to load its reference parameters before calculating risk.</div>')
                        age_group_choice = "Group 1: Adult (≥ 18 yrs)"
                else:
                    age_group_choice = "Group 1: Adult (≥ 18 yrs)"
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
                        if m_air and p_air_inh:
                            st.number_input(
                                "Air ET (hours/day)", min_value=0.0, max_value=24.0,
                                value=24.0, disabled=True,
                                key=f"air_et_det_v2_{'c' if is_custom else 'd'}",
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
                        if m_air and p_air_inh:
                            st.caption(f"Air averaging times: ATnc = {val_ed * 365.0 * 24.0:,.0f} hours · ATca = 613,200 hours")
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
                stoch_ir_soil_mean, stoch_ir_soil_sd = 100.0, 50.0
                stoch_ir_water_mean, stoch_ir_water_sd = 2.0, 0.5
            else:
                # Stochastic calculations use the adult reference distributions;
                # keep the age-group selector out of the user interface.
                stoch_age_choice = "Group 1: Adult (≥ 18 yrs)"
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
                    if m_air and p_air_inh:
                        with st.container(border=True):
                            st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Residential Air Exposure Time</span>", unsafe_allow_html=True)
                            air_et_distribution = st.selectbox(
                                "Residential ET", ["Fixed 24 hours/day", "Triangular (12, 20, 24 hours/day)"],
                                index=0, disabled=not is_stoch_custom,
                                key=f"air_et_distribution_stoch_{'c' if is_stoch_custom else 'd'}_v2",
                            )
                            st.number_input(
                                "Air ET (hours/day)", min_value=0.0, max_value=24.0,
                                value=20.0 if "Triangular" in air_et_distribution else 24.0,
                                disabled=True, key=f"air_et_stoch_{'c' if is_stoch_custom else 'd'}_v2",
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

                with col_sp3:
                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Ingestion Rates (IR) — Lognormal</span>", unsafe_allow_html=True)
                        if m_soil:
                            stoch_ir_soil_mean = st.number_input(
                                "Soil IR Mean (mg/day)",
                                min_value=1.0, max_value=1000.0,
                                value=float(stoch_std["ir_soil"]), step=5.0,
                                disabled=(not is_stoch_custom),
                                key=f"stoch_ir_soil_mean_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                                help=f"Mean {stoch_std['label']} soil ingestion rate: {stoch_std['ir_soil']} mg/day"
                            )
                            stoch_ir_soil_sd = st.number_input(
                                "Soil IR SD (mg/day)",
                                min_value=0.5, max_value=500.0,
                                value=float(stoch_std["ir_soil_sd"]), step=5.0,
                                disabled=(not is_stoch_custom),
                                key=f"stoch_ir_soil_sd_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                                help=f"SD of {stoch_std['label']} soil ingestion: {stoch_std['ir_soil_sd']} mg/day"
                            )
                        else:
                            stoch_ir_soil_mean, stoch_ir_soil_sd = 100.0, 50.0
                        if m_water:
                            stoch_ir_water_mean = st.number_input(
                                "Water IR Mean (L/day)",
                                min_value=0.1, max_value=10.0,
                                value=float(stoch_std["ir_water"]), step=0.1,
                                disabled=(not is_stoch_custom),
                                key=f"stoch_ir_water_mean_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                                help=f"Mean {stoch_std['label']} water ingestion rate: {stoch_std['ir_water']} L/day"
                            )
                            stoch_ir_water_sd = st.number_input(
                                "Water IR SD (L/day)",
                                min_value=0.01, max_value=5.0,
                                value=float(stoch_std["ir_water_sd"]), step=0.05,
                                disabled=(not is_stoch_custom),
                                key=f"stoch_ir_water_sd_{stoch_age_slug}_{'c' if is_stoch_custom else 'd'}",
                                help=f"SD of {stoch_std['label']} water ingestion: {stoch_std['ir_water_sd']} L/day"
                            )
                        else:
                            stoch_ir_water_mean, stoch_ir_water_sd = float(stoch_std["ir_water"]), float(stoch_std["ir_water_sd"])

                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Averaging Time (AT) — Guidelines</span>", unsafe_allow_html=True)
                        render_html(f"""
                        <div style="font-size:0.82rem; color:#475569; line-height:1.6; margin-top:4px;">
                            <b>• Non-carcinogenic:</b> AT<sub>nc</sub> = ED<sub>i</sub> × 365 days (dynamic per iteration)<br/>
                            <b>• Carcinogenic:</b> AT<sub>c</sub> = 70 × 365 = 25,550 days (fixed lifetime standard)<br/>
                            <b>• Toxicity Benchmarks:</b> RfD, RfC and SF preloaded from database
                        </div>
                        """)
                        if m_air and p_air_inh:
                            st.caption("Air averaging time: ATnc = EDᵢ × 365 × 24 hours · ATca = 613,200 hours. RfC and IUR are shown with each Air contaminant.")

        render_html('<div class="card-divider"></div>')

        # Configure contaminant counts independently for every selected medium.
        media_options = [
            ("soil", "Soil", "mg/kg", m_soil and p_soil_ing),
            ("water", "Water", "mg/L", m_water and p_water_dr),
            ("air", "Air", "mg/m³", m_air and p_air_inh),
        ]
        selected_media = [media for media in media_options if media[3]]
        user_inputs_by_medium = {"soil": [], "water": [], "air": []}
        stoch_inputs_by_medium = {"soil": [], "water": [], "air": []}
        selected_names_by_medium = {"soil": [], "water": [], "air": []}
        confirmed_media_counts = {}

        if selected_media:
            st.markdown("**Number of Contaminants by Medium**")
            render_html('<div style="font-size:0.84rem; color:#6E6E73; margin-bottom:8px;">Choose the detected contaminant count separately for each selected medium.</div>')

            for medium_key, medium_label, _, _ in selected_media:
                count_key = f"num_chems_{medium_key}"
                confirmed_key = f"num_chems_{medium_key}_confirmed"
                st.session_state.setdefault(count_key, 1)
                st.session_state.setdefault(confirmed_key, False)
                with st.container(border=True):
                    st.markdown(f"**{medium_label} contaminants**")
                    if not st.session_state[confirmed_key]:
                        col_num, col_confirm, _ = st.columns([1.5, 2.2, 4.3])
                        with col_num:
                            selected_count = st.number_input(
                                f"{medium_label} contaminant count", min_value=1, max_value=20,
                                value=int(st.session_state[count_key]), step=1,
                                key=f"input_num_chems_{medium_key}_v2",
                            )
                        with col_confirm:
                            if st.button("Show Concentration Rows", type="primary", key=f"btn_confirm_chems_{medium_key}_v2"):
                                st.session_state[count_key] = selected_count
                                st.session_state[confirmed_key] = True
                                st.rerun()
                    else:
                        col_status, col_change, _ = st.columns([2.5, 1.5, 4])
                        with col_status:
                            render_html(f'<div style="background:#F0FDF4;border:1px solid #BBF7D0;border-radius:10px;padding:9px 14px;font-weight:700;color:#166534;">{medium_label}: {st.session_state[count_key]} contaminants configured</div>')
                        with col_change:
                            if st.button("Change Count", key=f"btn_reset_num_chems_{medium_key}_v2"):
                                st.session_state[confirmed_key] = False
                                st.rerun()
                confirmed_media_counts[medium_key] = bool(st.session_state[confirmed_key])

        if not selected_media:
            st.info("Select Soil, Water, or Air above to configure its contaminant count and concentration rows.")

        counts_confirmed = bool(selected_media) and all(confirmed_media_counts.values())
        if counts_confirmed:
            render_html('<div class="card-divider"></div>')
            render_html('<div class="apple-section-title">Contaminant Concentration Input</div>')
            mode_badge = "Stochastic Simulation" if is_stochastic else "Deterministic Screening"
            render_html(f"""
            <div class="apple-card" style="margin-bottom:12px;">
                <div class="card-top-bar">
                    <span style="font-size:0.86rem; font-weight:700; color:#1D1D1F;">SITE: {escape(effective_site_id)}</span>
                    <span class="pill-safe">{mode_badge}</span>
                </div>
                <div class="card-title">Enter Chemical Concentrations</div>
                <div class="card-subtitle">Each selected medium has its own contaminant count and rows. Enter concentrations using the unit shown for that medium.</div>
                <div class="card-divider"></div>
            </div>
            """)

            # Only offer chemicals with an oral RfD for the supported
            # soil/water ingestion pathways; don't permit implicit defaults.
            chem_names = [
                name for name, tox in TOXICITY_DATABASE.items()
                if tox.get("rfd") is not None and float(tox["rfd"]) > 0
            ]
            air_chem_names = [
                name for name, tox in TOXICITY_DATABASE.items()
                if tox.get("rfc") is not None and float(tox["rfc"]) > 0
                and ((tox.get("iur") is not None and float(tox["iur"]) > 0)
                     or tox.get("iur_range") is not None)
            ]
            for medium_key, medium_label, concentration_unit, _ in selected_media:
                medium_count = st.session_state[f"num_chems_{medium_key}"]
                st.markdown(f"#### {medium_label} contaminants ({medium_count})")
                for i in range(medium_count):
                    with st.container(border=True):
                        chem_selected = st.selectbox(
                            f"{medium_label} contaminant {i+1} (Required)",
                            options=(
                                air_chem_names if medium_key == "air" and p_air_inh
                                else list(TOXICITY_DATABASE) if medium_key == "air"
                                else chem_names
                            ),
                            index=None,
                            placeholder=f"Select a {medium_label.lower()} contaminant",
                            key=f"chem_select_{'stoch_' if is_stochastic else ''}{medium_key}_v4_{i}",
                        )
                        selected_names_by_medium[medium_key].append(chem_selected)
                        air_iur_choice = None
                        if medium_key == "air" and chem_selected and p_air_inh:
                            air_tox = TOXICITY_DATABASE[chem_selected]
                            if air_tox.get("iur_range"):
                                low, high = air_tox["iur_range"]
                                air_iur_choice = st.selectbox(
                                    f"Benzene IUR choice (required before carcinogenic risk calculation) · contaminant {i+1}",
                                    options=[low, high], format_func=lambda value: f"{value:.2e} (µg/m³)⁻¹",
                                    index=None,
                                    placeholder="Choose a value from the supplied range",
                                    key=f"air_iur_choice_{'stoch_' if is_stochastic else ''}{i}_v1",
                                )
                            else:
                                air_iur_choice = float(air_tox["iur"])
                        if is_stochastic:
                            c_mean_val = st.number_input(
                                f"Mean concentration ({concentration_unit})",
                                min_value=0.0001, value=0.05, step=0.001, format="%.4f",
                                key=f"chem_mean_{medium_key}_{i}_v4",
                                help=f"Mean measured {medium_label.lower()} concentration.",
                            )
                            c_sd_val = st.number_input(
                                f"Standard deviation ({concentration_unit})",
                                min_value=0.0001, value=0.02, step=0.001, format="%.4f",
                                key=f"chem_sd_{medium_key}_{i}_v4",
                                help=f"Standard deviation of the measured {medium_label.lower()} concentration.",
                            )
                            stoch_inputs_by_medium[medium_key].append({
                                "name": chem_selected, "c_mean": c_mean_val, "c_sd": c_sd_val,
                                **({"iur": air_iur_choice} if medium_key == "air" else {}),
                            })
                        else:
                            conc_val = st.number_input(
                                f"Concentration ({concentration_unit})",
                                min_value=0.0, value=0.0,
                                step=0.000001 if medium_key == "air" else 1.0,
                                format="%.6g" if medium_key == "air" else "%.2f",
                                key=f"chem_conc_{medium_key}_{i}_v4",
                            )
                            user_inputs_by_medium[medium_key].append({
                                "name": chem_selected, "conc": conc_val,
                                **({"iur": air_iur_choice} if medium_key == "air" else {}),
                            })

        active_calculation_media = [medium for medium, enabled in (("soil", m_soil and p_soil_ing), ("water", m_water and p_water_dr), ("air", m_air and p_air_inh)) if enabled]
        user_inputs = [item for medium in active_calculation_media for item in user_inputs_by_medium[medium]]
        stoch_chem_inputs = [item for medium in active_calculation_media for item in stoch_inputs_by_medium[medium]]
        selected_chemical_names = [name for medium in active_calculation_media for name in selected_names_by_medium[medium]]
        deterministic_inputs_ready = all(
            all(item.get("name") for item in user_inputs_by_medium[medium])
            for medium in active_calculation_media
        )
        stochastic_inputs_ready = all(
            all(item.get("name") and item.get("c_mean") is not None and item.get("c_sd") is not None
                for item in stoch_inputs_by_medium[medium])
            for medium in active_calculation_media
        )

        if counts_confirmed:
            render_html('<div class="card-divider"></div>')

            signature_payload = {
                "site": effective_site_id,
                "model": model_type,
                "pathways": supported_exposure_pathways,
                "media": {"soil": m_soil, "water": m_water, "air": m_air},
                "chemicals": stoch_inputs_by_medium if is_stochastic else user_inputs_by_medium,
                "parameter_mode": stoch_param_mode if is_stochastic else param_mode,
                "parameters": (
                    [stoch_bw_mean, stoch_bw_sd, stoch_ed_min, stoch_ed_max,
                     stoch_ef_min, stoch_ef_mode, stoch_ef_max,
                     stoch_ir_soil_mean, stoch_ir_soil_sd,
                     stoch_ir_water_mean, stoch_ir_water_sd,
                     air_receptor_setting, air_et_distribution]
                    if is_stochastic else
                    [val_bw, val_ed, val_ef, val_at_nc, val_at_c,
                     val_ir_soil, val_ir_water, air_et_hours_det, air_receptor_setting]
                ),
            }
            current_assessment_signature = hashlib.sha256(
                json.dumps(signature_payload, sort_keys=True, default=str).encode("utf-8")
            ).hexdigest()

            parameter_mode_ready = (is_stoch_default or is_stoch_custom) if is_stochastic else (is_default or is_custom)
            receptor_ready = True if is_stochastic or not is_default else age_group_selected
            contaminants_selected = (
                counts_confirmed
                and all(
                    bool(selected_names_by_medium[medium_key])
                    and all(selected_names_by_medium[medium_key])
                    for medium_key, _, _, _ in selected_media
                )
            )
            if m_air and p_air_inh:
                air_rows = stoch_inputs_by_medium["air"] if is_stochastic else user_inputs_by_medium["air"]
                air_iur_choices_ready = all(
                    item.get("iur") is not None and float(item["iur"]) > 0
                    for item in air_rows
                )
            else:
                air_iur_choices_ready = True
            contaminants_unique = all(
                len(set(names)) == len(names)
                for medium_key, _, _, _ in selected_media
                for names in [selected_names_by_medium[medium_key]]
            )
            readiness_items = [
                ("Choose a supported contaminated matrix and exposure pathway", supported_exposure),
                ("Select a parameter mode", parameter_mode_ready),
            ]
            if not is_stochastic and is_default:
                readiness_items.append(("Select the target receptor age group", receptor_ready))
            readiness_items.extend([
                ("Confirm a separate contaminant count for every selected medium", counts_confirmed),
                ("Select a contaminant in every medium-specific row", contaminants_selected),
                ("Choose an IUR value for any ranged Air benchmark", air_iur_choices_ready),
                ("Use each contaminant only once within each medium", contaminants_unique),
                ("Enter concentration values for all rows", stochastic_inputs_ready if is_stochastic else deterministic_inputs_ready),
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
                calc_label = "🚀 Run 10,000-Iteration Monte Carlo Simulation" if is_stochastic else "Click to Calculate HQ, HI and Carcinogenic Risk"
                calc_clicked = st.button(
                    calc_label,
                    type="primary",
                    key="btn_run_calculations",
                    disabled=not calculation_ready,
                )

            if calc_clicked:
                if not supported_exposure:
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
                    else:
                        st.session_state.assessment_results = compute_risk_multi_medium(
                            inputs_by_medium=user_inputs_by_medium,
                            active_media=active_calculation_media,
                            effective_site_id=effective_site_id,
                            bw=val_bw,
                            at_nc=val_at_nc,
                            at_c=val_at_c,
                            ef=val_ef,
                            ed=val_ed,
                            ir_soil=val_ir_soil,
                            ir_water=val_ir_water,
                            air_et_hours=air_et_hours_det,
                            water_drinking=p_water_dr,
                            air_inhalation=p_air_inh,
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
                    else:
                        st.session_state.stochastic_results = compute_stochastic_monte_carlo_multi_medium(
                            chems_by_medium={medium: stoch_inputs_by_medium[medium] for medium in active_calculation_media},
                            ir_water_mean=stoch_ir_water_mean,
                            ir_water_sd=stoch_ir_water_sd,
                            ir_soil_mean=stoch_ir_soil_mean,
                            ir_soil_sd=stoch_ir_soil_sd,
                            bw_mean=stoch_bw_mean,
                            bw_sd=stoch_bw_sd,
                            ef_min=stoch_ef_min,
                            ef_mode=stoch_ef_mode,
                            ef_max=stoch_ef_max,
                            ed_min=stoch_ed_min,
                            ed_max=stoch_ed_max,
                            n_iterations=10000,
                            air_receptor_setting=air_receptor_setting,
                            residential_et_distribution=air_et_distribution,
                            air_inhalation=p_air_inh,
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
            if supported_exposure and is_stochastic and (is_stoch_default or is_stoch_custom) and st.session_state.get("stochastic_results") and st.session_state.get("stochastic_results_signature") == current_assessment_signature:
                s_res = st.session_state.stochastic_results
                per_chem = s_res["per_chem"]
                comb_hi = s_res["combined_hi"]
                comb_cr = s_res["combined_cr"]

                render_html('<div class="apple-section-title">Final Comparison After 10,000 Iterations (i = 1 to 10,000)</div>')

                # Render HTML Comparison Table matching user's exact specification
                table_rows_html = ""
                sim_hi_total_for_table = np.asarray(s_res.get("sim_hi", []), dtype=float)
                sim_cr_total_for_table = np.asarray(s_res.get("sim_cr", []), dtype=float)
                hi_p95_index_for_table = (
                    int(np.abs(sim_hi_total_for_table - float(comb_hi["p95"])).argmin())
                    if sim_hi_total_for_table.size else None
                )
                cr_p95_index_for_table = (
                    int(np.abs(sim_cr_total_for_table - float(comb_cr["p95"])).argmin())
                    if sim_cr_total_for_table.size else None
                )

                def _format_monte_carlo_share(item, risk_key, total_samples, sample_index):
                    samples = np.asarray(item.get(risk_key, []), dtype=float)
                    if sample_index is None or samples.shape != total_samples.shape:
                        return "—"
                    total_at_index = float(total_samples[sample_index])
                    if total_at_index <= 0:
                        return "0.0%"
                    share = max(0.0, min(100.0, float(samples[sample_index]) / total_at_index * 100.0))
                    return f"{share:.2f}%"

                for r in per_chem:
                    c_name_short = r["chem_name"].split(" (")[0]
                    medium_label = r.get("medium", "")
                    row_context = f"{c_name_short} — {medium_label}" if medium_label else c_name_short

                    if r.get("calculation_status"):
                        skipped_status = escape(str(r["calculation_status"]))
                        table_rows_html += f"""
                        <tr>
                            <td style="font-weight:700; color:#475569;">HQ / CR ({escape(row_context)})</td>
                            <td><b>0.0 / 0.0</b></td>
                            <td colspan="5"><span class="pill-safe">{skipped_status}</span></td>
                        </tr>
                        """
                        continue

                    # HQ / HI row
                    det_hq_str = f"{r['det_hq']:.2f} (At/below screening value)" if r['det_hq'] <= 1.0 else f"{r['det_hq']:.2f} (Above screening value)"
                    p50_hq_str = f"{r['p50_hq']:.2f}"
                    p95_hq_str = f"<span class='pill-danger'>{r['p95_hq']:.2f} (Above screening value)</span>" if r['p95_hq'] > 1.0 else f"<span class='pill-safe'>{r['p95_hq']:.2f} (At/below screening value)</span>"
                    exc_hq_str = f"<b>{r['exc_hq']:.1f}%</b> estimated above HQ = 1"
                    ncr_share_str = _format_monte_carlo_share(
                        r, "sim_hq", sim_hi_total_for_table, hi_p95_index_for_table
                    )

                    table_rows_html += f"""
                    <tr>
                        <td style="font-weight:700; color:#064E3B;">HQ ({escape(row_context)})</td>
                        <td>{det_hq_str}</td>
                        <td>{p50_hq_str}</td>
                        <td>{p95_hq_str}</td>
                        <td>{exc_hq_str}</td>
                        <td>—</td>
                        <td>{ncr_share_str}</td>
                    </tr>
                    """

                    # CR row
                    det_cr_str = f"{r['det_cr']:.2e}".replace("e-05", " × 10⁻⁵").replace("e-04", " × 10⁻⁴").replace("e-06", " × 10⁻⁶").replace("e-03", " × 10⁻³")
                    p50_cr_str = f"{r['p50_cr']:.2e}".replace("e-05", " × 10⁻⁵").replace("e-04", " × 10⁻⁴").replace("e-06", " × 10⁻⁶").replace("e-03", " × 10⁻³")
                    p95_tag = " (Crosses 10⁻⁴)" if r['p95_cr'] > 1e-4 else ""
                    p95_cr_str = f"<span class='{'pill-danger' if r['p95_cr'] > 1e-4 else 'pill-safe'}'>{r['p95_cr']:.2e}{p95_tag}</span>".replace("e-05", " × 10⁻⁵").replace("e-04", " × 10⁻⁴").replace("e-06", " × 10⁻⁶").replace("e-03", " × 10⁻³")
                    exc_cr_str = f"<b>{r['exc_cr_cpcb']:.1f}%</b> exceed 10⁻⁵ (CPCB)<br/><b>{r['exc_cr_usepa']:.1f}%</b> exceed 10⁻⁴ (USEPA)"
                    cr_share_str = _format_monte_carlo_share(
                        r, "sim_cr", sim_cr_total_for_table, cr_p95_index_for_table
                    )

                    table_rows_html += f"""
                    <tr>
                        <td style="font-weight:700; color:#1E3A8A;">CR ({escape(row_context)})</td>
                        <td>{det_cr_str}</td>
                        <td>{p50_cr_str}</td>
                        <td>{p95_cr_str}</td>
                        <td>{exc_cr_str}</td>
                        <td>{cr_share_str}</td>
                        <td>—</td>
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
                                <th>CR Contribution Share</th>
                                <th>NCR/HI Contribution Share</th>
                            </tr>
                        </thead>
                        <tbody>
                            {table_rows_html}
                        </tbody>
                    </table>
                    <div style="color:#64748B; font-size:0.78rem; margin-top:8px;">Contribution shares use the Monte Carlo iteration nearest the combined P95; CR shares appear on CR rows and NCR/HI shares on HQ rows.</div>
                </div>
                """)

                # Parallel stochastic summaries for non-carcinogenic and carcinogenic risk.
                p50_hi_val = comb_hi["p50"]
                p95_hq_val = comb_hi["p95"]
                p50_cr_val = comb_cr["p50"]
                p95_cr_val = comb_cr["p95"]
                exc_hq_val = comb_hi["exc"]
                exc_cr_cpcb_val = comb_cr["exc_cpcb"]
                exc_cr_usepa_val = comb_cr["exc_usepa"]
                render_html(f"""
                <div class="apple-card">
                    <div class="card-top-bar">
                        <span class="card-category">Stochastic Population Health Risk Summary</span>
                        <span class="pill-danger">High-Percentile Exposure (P95)</span>
                    </div>
                    <div style="font-weight:750; color:#064E3B; margin:4px 0 8px;">Non-carcinogenic risk (NCR / HI)</div>
                    <div class="apple-kpi-grid" style="grid-template-columns:repeat(3,minmax(0,1fr));">
                        <div class="apple-kpi-tile">
                            <div class="kpi-label">Median Hazard Index (P50 HI)</div>
                            <div class="kpi-value" style="color:{'#DC2626' if p50_hi_val > 1.0 else '#064E3B'};">
                                {p50_hi_val:.2f}
                            </div>
                            <div class="kpi-subtext">
                                <span class="{'pill-danger' if p50_hi_val > 1.0 else 'pill-safe'}">{'Median above screening benchmark' if p50_hi_val > 1.0 else 'Median at/below screening benchmark'}</span><br/>
                                50% of simulated values are at or below this estimate
                            </div>
                        </div>
                        <div class="apple-kpi-tile">
                            <div class="kpi-label">95th Percentile Non-Carcinogenic Risk (P95 HI)</div>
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
                                <span class="{'pill-danger' if exc_hq_val > 0 else 'pill-safe'}">{'Estimated exceedance' if exc_hq_val > 0 else 'No simulated exceedance'}</span><br/>
                                Simulated share above HQ = 1
                            </div>
                        </div>
                    </div>
                    <div style="font-weight:750; color:#064E3B; margin:18px 0 8px; padding-top:14px; border-top:1px solid #E5E7EB;">Carcinogenic risk (CR)</div>
                    <div class="apple-kpi-grid" style="grid-template-columns:repeat(3,minmax(0,1fr));">
                        <div class="apple-kpi-tile">
                            <div class="kpi-label">Median Carcinogenic Risk (P50 CR)</div>
                            <div class="kpi-value" style="color:#5B467F;">{p50_cr_val:.3e}</div>
                            <div class="kpi-subtext">
                                <span class="{'pill-danger' if p50_cr_val > 1e-4 else 'pill-safe'}">{'Median above 10⁻⁴ range' if p50_cr_val > 1e-4 else ('Median below 10⁻⁶ range' if p50_cr_val < 1e-6 else 'Median within risk-management range')}</span><br/>
                                50% of simulated values are at or below this estimate
                            </div>
                        </div>
                        <div class="apple-kpi-tile">
                            <div class="kpi-label">95th Percentile Carcinogenic Risk (P95 CR)</div>
                            <div class="kpi-value" style="color:{'#DC2626' if p95_cr_val > 1e-4 else '#064E3B'};">
                                {p95_cr_val:.3e}
                            </div>
                            <div class="kpi-subtext">
                                <span class="{'pill-danger' if p95_cr_val > 1e-4 else 'pill-safe'}">{'Above 10⁻⁴ risk range' if p95_cr_val > 1e-4 else ('Below 10⁻⁶ range' if p95_cr_val < 1e-6 else 'Within 10⁻⁶ to 10⁻⁴ range')}</span><br/>
                                95% of simulated values are at or below this estimate
                            </div>
                        </div>
                        <div class="apple-kpi-tile">
                            <div class="kpi-label">Population Exceedance (CR)</div>
                            <div class="kpi-value" style="color:{'#DC2626' if exc_cr_cpcb_val > 0 else '#064E3B'};">{exc_cr_cpcb_val:.1f}%</div>
                            <div class="kpi-subtext">
                                <span class="{'pill-danger' if exc_cr_cpcb_val > 0 else 'pill-safe'}">Above 10⁻⁵ (CPCB)</span><br/>
                                {exc_cr_usepa_val:.1f}% above 10⁻⁴ (USEPA)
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

                # Decompose the representative Monte Carlo iteration nearest
                # the combined P95 so pathway contributions sum to that total.
                sim_hi_total = np.asarray(s_res.get("sim_hi", []), dtype=float)
                sim_cr_total = np.asarray(s_res.get("sim_cr", []), dtype=float)
                pathway_simulations = {}
                for item in per_chem:
                    if item.get("calculation_status"):
                        continue
                    medium_name = str(item.get("medium", "")).strip().lower()
                    if "dermal" in medium_name:
                        continue
                    if medium_name in {"soil", "water", "drinking water intake", "soil ingestion"}:
                        route = "Ingestion"
                    elif "air" in medium_name or "inhal" in medium_name:
                        route = "Inhalation"
                    else:
                        continue
                    hq_samples = np.asarray(item.get("sim_hq", []), dtype=float)
                    cr_samples = np.asarray(item.get("sim_cr", []), dtype=float)
                    if hq_samples.shape != sim_hi_total.shape or cr_samples.shape != sim_cr_total.shape:
                        continue
                    if route not in pathway_simulations:
                        pathway_simulations[route] = {
                            "hq": np.zeros_like(sim_hi_total),
                            "cr": np.zeros_like(sim_cr_total),
                        }
                    pathway_simulations[route]["hq"] += hq_samples
                    pathway_simulations[route]["cr"] += cr_samples

                def _nearest_p95_index(samples, p95):
                    return int(np.abs(samples - float(p95)).argmin()) if samples.size else None

                hi_p95_index = _nearest_p95_index(sim_hi_total, comb_hi["p95"])
                cr_p95_index = _nearest_p95_index(sim_cr_total, comb_cr["p95"])
                stochastic_pathway_values = {
                    route: {
                        "hq": float(values["hq"][hi_p95_index]) if hi_p95_index is not None else 0.0,
                        "cr": float(values["cr"][cr_p95_index]) if cr_p95_index is not None else 0.0,
                    }
                    for route, values in pathway_simulations.items()
                }
                hi_p95_total_at_index = float(sim_hi_total[hi_p95_index]) if hi_p95_index is not None else 0.0
                cr_p95_total_at_index = float(sim_cr_total[cr_p95_index]) if cr_p95_index is not None else 0.0

                def _stochastic_share_label(value, total, decimals=4):
                    if total <= 0 or value <= 0:
                        return "0%"
                    percent = max(0.0, min(100.0, value / total * 100.0))
                    if percent >= 1.0:
                        return f"{percent:.1f}%"
                    shown = f"{percent:.{decimals}f}".rstrip("0").rstrip(".")
                    return f"<{10 ** -decimals:.{decimals}f}%" if float(shown or 0) == 0 else f"{shown}%"

                route_order = sorted(
                    stochastic_pathway_values,
                    key=lambda route: (
                        -max(
                            stochastic_pathway_values[route]["hq"] / hi_p95_total_at_index if hi_p95_total_at_index > 0 else 0.0,
                            stochastic_pathway_values[route]["cr"] / cr_p95_total_at_index if cr_p95_total_at_index > 0 else 0.0,
                        ),
                        route,
                    ),
                )
                route_colors = {"Ingestion": "#D97757", "Inhalation": "#2E9D7B"}
                stochastic_contribution_rows = ""
                for route in route_order:
                    hq_contribution = stochastic_pathway_values[route]["hq"]
                    cr_contribution = stochastic_pathway_values[route]["cr"]
                    hq_share = max(0.0, min(100.0, hq_contribution / hi_p95_total_at_index * 100.0)) if hi_p95_total_at_index > 0 else 0.0
                    cr_share = max(0.0, min(100.0, cr_contribution / cr_p95_total_at_index * 100.0)) if cr_p95_total_at_index > 0 else 0.0
                    stochastic_contribution_rows += f"""
                    <div style="padding:13px 0; border-bottom:1px solid #EEF1F4;">
                        <div style="font-size:1rem; font-weight:750; color:#111827; margin-bottom:8px;">{route}</div>
                        <div style="display:grid; grid-template-columns:42px minmax(0,1fr) 66px; align-items:center; gap:10px; margin:5px 0;">
                            <span style="color:#64748B; font-weight:650;">CR</span>
                            <div style="height:12px; border-radius:999px; background:#EEF1F4; overflow:hidden;"><div style="height:100%; width:{cr_share:.6f}%; border-radius:999px; background:#7157A5;"></div></div>
                            <span style="text-align:right; font-weight:700;">{_stochastic_share_label(cr_contribution, cr_p95_total_at_index, 6)}</span>
                        </div>
                        <div style="margin-left:52px; color:#64748B; font-size:0.80rem;">Pathway CR contribution: {cr_contribution:.3e}</div>
                        <div style="display:grid; grid-template-columns:42px minmax(0,1fr) 66px; align-items:center; gap:10px; margin:9px 0 5px;">
                            <span style="color:#64748B; font-weight:650;">NCR</span>
                            <div style="height:12px; border-radius:999px; background:#EEF1F4; overflow:hidden;"><div style="height:100%; width:{hq_share:.6f}%; border-radius:999px; background:{route_colors[route]};"></div></div>
                            <span style="text-align:right; font-weight:700;">{_stochastic_share_label(hq_contribution, hi_p95_total_at_index, 4)}</span>
                        </div>
                        <div style="margin-left:52px; color:#64748B; font-size:0.80rem;">Pathway HQ contribution: {hq_contribution:.3g}</div>
                    </div>
                    """

                largest_stoch_hq = max(stochastic_pathway_values.items(), key=lambda entry: entry[1]["hq"]) if stochastic_pathway_values and hi_p95_total_at_index > 0 else None
                largest_stoch_cr = max(stochastic_pathway_values.items(), key=lambda entry: entry[1]["cr"]) if stochastic_pathway_values and cr_p95_total_at_index > 0 else None
                stochastic_interpretation = []
                if largest_stoch_cr:
                    stochastic_interpretation.append(f"{largest_stoch_cr[0]} contributes the largest share of CR at the combined P95 ({_stochastic_share_label(largest_stoch_cr[1]['cr'], cr_p95_total_at_index, 6)}).")
                if largest_stoch_hq:
                    stochastic_interpretation.append(f"{largest_stoch_hq[0]} contributes the largest share of HI at the combined P95 ({_stochastic_share_label(largest_stoch_hq[1]['hq'], hi_p95_total_at_index, 4)}).")
                stochastic_interpretation_text = " ".join(stochastic_interpretation) or "No positive CR or HQ contribution was calculated for the selected pathways."
                render_html(f"""
                <div style="background:#FFFFFF; border:1px solid #DCE5E1; border-radius:16px; padding:20px 24px; margin:16px 0 12px; box-shadow:0 8px 24px rgba(15,23,42,0.05);">
                    <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px;">
                        <div style="font-size:1.08rem; font-weight:750; color:#12372D;">Risk contribution by pathway (Carcinogenic &amp; Non-Carcinogenic)</div>
                        <div style="display:flex; flex-wrap:wrap; gap:8px;">
                            <span style="background:#F2ECFA; color:#5B467F; border:1px solid #D8CBEA; border-radius:999px; padding:5px 11px; font-weight:700;">P95 CR = {p95_cr_val:.3e}</span>
                            <span class="{'pill-danger' if p95_hq_val > 1 else 'pill-safe'}">P95 HI = {p95_hq_val:.3g} · {'Above screening benchmark of 1' if p95_hq_val > 1 else 'At/below screening benchmark of 1'}</span>
                        </div>
                    </div>
                    <div style="color:#64748B; font-size:0.88rem; margin-top:7px;">Shares are decomposed from the simulated iterations nearest the combined P95 for each risk measure.</div>
                    {stochastic_contribution_rows or '<div style="padding:16px 0; color:#64748B;">No supported pathway contributions are available to display.</div>'}
                    <div style="border-top:1px solid #E5E7EB; padding-top:11px; margin-top:8px; color:#334155; line-height:1.5;">
                        <b>Interpretation:</b> {stochastic_interpretation_text}
                    </div>
                </div>
                """)

                render_html(f"""
                <div style="background:#F8FAFC; border:1px solid #DCE5E1; border-left:4px solid #0F766E; border-radius:10px; padding:12px 16px; margin:10px 0 14px; color:#334155; font-size:0.84rem; line-height:1.6;">
                    <b>How to read these estimates:</b> HQ and HI values above 1 exceed the non-carcinogenic  screening benchmark and warrant review; values at or below 1 do not indicate zero risk. The P95 is the 95th percentile of the simulated results. The P95 carcinogenic risk is {cr_interpretation}. These are model-based screening estimates, not predictions of individual health outcomes.
                </div>
                """)

                st.download_button(
                    "Export Module 1 Risk Assessment Result as PDF",
                    data=generate_module1_pdf_report(
                        s_res, effective_site_id, "Stochastic", supported_exposure_pathways,
                        assessment_details={
                            "Parameter mode": stoch_param_mode,
                            "Receptor group": "Group 1: Adult (≥ 18 yrs)",
                            "Body weight distribution": f"Normal: mean {stoch_bw_mean:g} kg; SD {stoch_bw_sd:g} kg",
                            "Exposure duration distribution": f"Uniform: {stoch_ed_min:g}–{stoch_ed_max:g} years",
                            "Exposure frequency distribution": f"Triangular: min {stoch_ef_min:g}, most likely {stoch_ef_mode:g}, max {stoch_ef_max:g} days/year",
                            "Soil ingestion rate": f"Lognormal: mean {stoch_ir_soil_mean:g}, SD {stoch_ir_soil_sd:g} mg/day" if m_soil else None,
                            "Water intake rate": f"Lognormal: mean {stoch_ir_water_mean:g}, SD {stoch_ir_water_sd:g} L/day" if m_water else None,
                            "Air exposure time": f"{air_et_distribution}; {air_receptor_setting}" if m_air and p_air_inh else None,
                            "Measured contaminant concentrations": "; ".join(
                                f"{medium.title()}: {item.get('name') or 'Unselected'} — mean {item.get('c_mean', 0):g}, SD {item.get('c_sd', 0):g} "
                                f"({'mg/kg' if medium == 'soil' else 'mg/L' if medium == 'water' else 'mg/m³'})"
                                for medium in active_calculation_media for item in stoch_inputs_by_medium[medium]
                            ),
                        },
                    ),
                    file_name="CRISP_Module_I_Stochastic_Risk_Assessment.pdf",
                    mime="application/pdf",
                    key="download_module1_stochastic_pdf",
                )



            # DISPLAY DETERMINISTIC RESULTS IF AVAILABLE
            elif supported_exposure and not is_stochastic and (is_default or is_custom) and st.session_state.get("assessment_results") and st.session_state.get("assessment_results_signature") == current_assessment_signature:
                res = st.session_state.assessment_results

                render_html('<div class="apple-section-title"> Quantitative Risk Assessment Results (HQ, HI & Carcinogenic Risk)</div>')

                total_cr = res.get('combined_cr', 0.0)
                hi_value = res.get('combined_hi', 0.0)
                cr_interpretation = (
                    "below the lower end of the commonly used 10⁻⁶ to 10⁻⁴ risk-management range"
                    if total_cr < 1e-6 else
                    "within the commonly used 10⁻⁶ to 10⁻⁴ risk-management range"
                    if total_cr <= 1e-4 else
                    "above the commonly used 10⁻⁶ to 10⁻⁴ risk-management range"
                )
                contaminant_rows = ""
                result_details = res.get('details', [])
                for item in result_details:
                    chemical = escape(str(item.get('chem', 'Contaminant')))
                    pathway_label = escape(str(item.get('medium', res.get('dominant_medium', 'Selected pathway'))))
                    hq = float(item.get('hq', 0.0))
                    cr = float(item.get('cr', 0.0))
                    calculation_status = item.get("calculation_status")
                    hq_class = 'pill-danger' if hq >= 1.0 else 'pill-safe'
                    hq_status = 'Above screening benchmark' if hq >= 1.0 else 'At/below screening benchmark'
                    cr_class = 'pill-danger' if cr > 1e-4 else 'pill-safe'
                    if calculation_status:
                        hq_cell = f"<b>{hq:.1f}</b>&nbsp; <span class='pill-safe'>{escape(str(calculation_status))}</span>"
                        cr_cell = f"<b>{cr:.1f}</b>&nbsp; <span class='pill-safe'>{escape(str(calculation_status))}</span>"
                    elif item.get("medium") == "Water dermal" and not item.get("cr_assessed", True):
                        hq_cell = f"<b>{hq:.3g}</b>&nbsp; <span class='{hq_class}'>{hq_status}</span>"
                        cr_cell = "<span class='pill-safe'>Not assessed · no oral cancer slope factor</span>"
                    else:
                        hq_cell = f"<b>{hq:.3g}</b>&nbsp; <span class='{hq_class}'>{hq_status}</span>"
                        cr_cell = f"<b>{cr:.3e}</b>&nbsp; <span class=\"{cr_class}\">{'Above 10⁻⁴ range' if cr > 1e-4 else 'At/below 10⁻⁴ range'}</span>"
                    dermal_detail = ""
                    if item.get("medium") == "Water dermal":
                        dermal_parameters = item.get("dermal_parameters", {})
                        dermal_detail = (
                            f"<br/><small>Dermally absorbed dose: {float(item.get('dose', 0.0)):.3e} mg/kg-day"
                            f" · Kp: {float(dermal_parameters.get('kp_cm_hour', 0.0)):.3e} cm/hour"
                            f" · EPA RAGS Part E</small>"
                        )
                    contaminant_rows += f"""
                    <tr>
                      <td style="font-weight:700;color:#064E3B;">{chemical}</td>
                      <td>{pathway_label}{dermal_detail}</td>
                      <td>{hq_cell}</td>
                      <td>{cr_cell}</td>
                    </tr>
                    """

                render_html(f"""
                <div class="apple-card">
                    <div class="card-top-bar">
                        <span class="card-category">Contaminant-wise Risk Results</span>
                        <span class="pill-safe">{len({str(item.get('chem', '')) for item in result_details})} contaminants · {escape(str(res.get('dominant_medium', 'Selected medium')))} assessment</span>
                    </div>
                    <table class="apple-table" style="margin-top:10px;">
                      <thead><tr><th>Contaminant</th><th>Exposure pathway</th><th>Non-carcinogenic risk (HQ)</th><th>Carcinogenic Risk (CR)</th></tr></thead>
                      <tbody>{contaminant_rows}</tbody>
                    </table>
                    <div class="apple-kpi-grid" style="grid-template-columns:repeat(2,minmax(0,1fr));margin-top:18px;">
                        <div class="apple-kpi-tile">
                            <div class="kpi-label">Total non-carcinogenic risk (NCR / HI)</div>
                            <div class="kpi-value" style="color:{'#DC2626' if hi_value > 1.0 else '#064E3B'};">{hi_value:.3g}</div>
                            <div class="kpi-subtext">HI = sum of contaminant HQ values</div>
                        </div>
                        <div class="apple-kpi-tile">
                            <div class="kpi-label">Total carcinogenic risk (TCR)</div>
                            <div class="kpi-value" style="color:{'#DC2626' if total_cr > 1e-4 else '#064E3B'};">{total_cr:.3e}</div>
                            <div class="kpi-subtext">TCR = sum of contaminant CR values</div>
                        </div>
                    </div>
                </div>
                """)

                # Show non-carcinogenic and carcinogenic pathway contributions together.
                pathway_hq = {}
                pathway_cr = {}
                pathway_colors = {
                    "Ingestion": "#D97757",
                    "Inhalation": "#2E9D7B",
                }
                for item in result_details:
                    if item.get("calculation_status"):
                        continue
                    medium_name = str(item.get("medium", "")).strip().lower()
                    if "dermal" in medium_name:
                        continue
                    if medium_name in {"soil", "water", "drinking water intake", "soil ingestion"}:
                        category = "Ingestion"
                    elif "air" in medium_name or "inhal" in medium_name:
                        category = "Inhalation"
                    else:
                        continue
                    pathway_hq[category] = pathway_hq.get(category, 0.0) + max(0.0, float(item.get("hq", 0.0)))
                    pathway_cr[category] = pathway_cr.get(category, 0.0) + max(0.0, float(item.get("cr", 0.0)))

                def _share_label(part, whole, decimals=4):
                    if whole <= 0 or part <= 0:
                        return "0%"
                    percent = max(0.0, min(100.0, part / whole * 100.0))
                    if percent >= 1.0:
                        return f"{percent:.1f}%"
                    shown = f"{percent:.{decimals}f}".rstrip("0").rstrip(".")
                    return f"<{10 ** -decimals:.{decimals}f}%" if float(shown or 0) == 0 else f"{shown}%"

                pathway_names = set(pathway_hq) | set(pathway_cr)
                ordered_pathways = sorted(
                    pathway_names,
                    key=lambda name: (
                        -max(
                            pathway_hq.get(name, 0.0) / hi_value if hi_value > 0 else 0.0,
                            pathway_cr.get(name, 0.0) / total_cr if total_cr > 0 else 0.0,
                        ),
                        name,
                    ),
                )
                contribution_rows = ""
                for route_name in ordered_pathways:
                    hq_value = pathway_hq.get(route_name, 0.0)
                    cr_value = pathway_cr.get(route_name, 0.0)
                    hq_percent = max(0.0, min(100.0, hq_value / hi_value * 100.0)) if hi_value > 0 else 0.0
                    cr_percent = max(0.0, min(100.0, cr_value / total_cr * 100.0)) if total_cr > 0 else 0.0
                    hq_color = pathway_colors[route_name]
                    contribution_rows += f"""
                    <div style="padding:13px 0; border-bottom:1px solid #EEF1F4;">
                        <div style="font-size:1rem; font-weight:750; color:#111827; margin-bottom:8px;">{route_name}</div>
                        <div style="display:grid; grid-template-columns:42px minmax(0,1fr) 66px; align-items:center; gap:10px; margin:5px 0;">
                            <span style="color:#64748B; font-weight:650;">CR</span>
                            <div style="height:12px; border-radius:999px; background:#EEF1F4; overflow:hidden;"><div style="height:100%; width:{cr_percent:.6f}%; border-radius:999px; background:#7157A5;"></div></div>
                            <span style="text-align:right; font-weight:700;">{_share_label(cr_value, total_cr, 6)}</span>
                        </div>
                        <div style="margin-left:52px; color:#64748B; font-size:0.80rem;">Pathway CR contribution: {cr_value:.3e}</div>
                        <div style="display:grid; grid-template-columns:42px minmax(0,1fr) 66px; align-items:center; gap:10px; margin:9px 0 5px;">
                            <span style="color:#64748B; font-weight:650;">NCR</span>
                            <div style="height:12px; border-radius:999px; background:#EEF1F4; overflow:hidden;"><div style="height:100%; width:{hq_percent:.6f}%; border-radius:999px; background:{hq_color};"></div></div>
                            <span style="text-align:right; font-weight:700;">{_share_label(hq_value, hi_value, 4)}</span>
                        </div>
                        <div style="margin-left:52px; color:#64748B; font-size:0.80rem;">Pathway HQ contribution: {hq_value:.3g}</div>
                    </div>
                    """

                largest_hq = max(pathway_hq.items(), key=lambda entry: entry[1]) if hi_value > 0 and pathway_hq else None
                largest_cr = max(pathway_cr.items(), key=lambda entry: entry[1]) if total_cr > 0 and pathway_cr else None
                interpretation_parts = []
                if largest_cr:
                    interpretation_parts.append(f"{largest_cr[0]} contributes the largest share of carcinogenic risk ({_share_label(largest_cr[1], total_cr, 6)}).")
                if largest_hq:
                    interpretation_parts.append(f"{largest_hq[0]} contributes the largest share of non-carcinogenic HI ({_share_label(largest_hq[1], hi_value, 4)}).")
                interpretation = " ".join(interpretation_parts) or "No positive CR or HQ contribution was calculated for the selected pathways."
                hi_badge_text = "Above screening benchmark of 1" if hi_value > 1 else "At/below screening benchmark of 1"
                cr_badge_text = "Above 10⁻⁴ benchmark" if total_cr > 1e-4 else "At/below 10⁻⁴ benchmark"
                render_html(f"""
                <div style="background:#FFFFFF; border:1px solid #DCE5E1; border-radius:16px; padding:20px 24px; margin:16px 0 12px; box-shadow:0 8px 24px rgba(15,23,42,0.05);">
                    <div style="display:flex; flex-wrap:wrap; align-items:center; justify-content:space-between; gap:12px;">
                        <div style="font-size:1.08rem; font-weight:750; color:#12372D;">Risk contribution by pathway (Carcinogenic &amp; Non-Carcinogenic)</div>
                        <div style="display:flex; flex-wrap:wrap; gap:8px;">
                            <span style="background:#F2ECFA; color:#5B467F; border:1px solid #D8CBEA; border-radius:999px; padding:5px 11px; font-weight:700;">Total CR = {total_cr:.3e} · {cr_badge_text}</span>
                            <span class="{'pill-danger' if hi_value > 1 else 'pill-safe'}">HI = {hi_value:.3g} · {hi_badge_text}</span>
                        </div>
                    </div>
                    <div style="color:#64748B; font-size:0.88rem; margin-top:7px;">Shares are calculated from the current assessment's pathway CR and HQ values.</div>
                    {contribution_rows or '<div style="padding:16px 0; color:#64748B;">No supported pathway contributions are available to display.</div>'}
                    <div style="border-top:1px solid #E5E7EB; padding-top:11px; margin-top:8px; color:#334155; line-height:1.5;">
                        <b>Interpretation:</b> {interpretation}
                    </div>
                </div>
                """)

                render_html(f"""
                <div style="background:#F8FAFC; border:1px solid #DCE5E1; border-left:4px solid #0F766E; border-radius:10px; padding:12px 16px; margin:10px 0 14px; color:#334155; font-size:0.84rem; line-height:1.6;">
                    <b>How to read these estimates:</b> Individual HQs and the combined HI above 1 exceed the non-cancer screening benchmark and warrant review; values at or below 1 do not indicate zero risk. The total carcinogenic risk (TCR) is {cr_interpretation}. The commonly used risk-management range is 10⁻⁶ to 10⁻⁴. These are screening estimates based on the entered data and selected assumptions, not predictions of individual health outcomes.
                </div>
                """)

                st.download_button(
                    "Export Module 1 Risk Assessment Result as PDF",
                    data=generate_module1_pdf_report(
                        res, effective_site_id, "Deterministic", supported_exposure_pathways,
                        assessment_details={
                            "Parameter mode": param_mode,
                            "Receptor age group": age_group_choice,
                            "Body weight (BW)": f"{val_bw:g} kg",
                            "Exposure duration (ED)": f"{val_ed:g} years",
                            "Exposure frequency (EF)": f"{val_ef:g} days/year",
                            "Soil ingestion rate": f"{val_ir_soil:g} mg/day" if m_soil else None,
                            "Water intake rate": f"{val_ir_water:g} L/day" if m_water else None,
                            "Non-carcinogenic averaging time": f"{val_at_nc:g} days",
                            "Carcinogenic averaging time": f"{val_at_c:g} days",
                            "Air exposure time": f"{air_et_hours_det:g} hours/day; {air_receptor_setting}" if m_air and p_air_inh else None,
                            "Measured contaminant concentrations": "; ".join(
                                f"{medium.title()}: {item.get('name') or 'Unselected'} — {item.get('conc', 0):g} "
                                f"({'mg/kg' if medium == 'soil' else 'mg/L' if medium == 'water' else 'mg/m³'})"
                                for medium in active_calculation_media for item in user_inputs_by_medium[medium]
                            ),
                        },
                    ),
                    file_name="CRISP_Module_I_Deterministic_Risk_Assessment.pdf",
                    mime="application/pdf",
                    key="download_module1_deterministic_pdf",
                )
