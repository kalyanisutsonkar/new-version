import streamlit as st
import json
import hashlib
from html import escape
import numpy as np
from components.helpers import render_html
from data.toxicity_db import TOXICITY_DATABASE
from reports.export_reports import generate_module2_pdf_report
from calculations.risk import (
    get_s_toxicity_score,
    compute_s_population,
    compute_s_pathway,
    compute_s_vulnerability,
    compute_sps,
    compute_multi_site_ranking,
    compute_stochastic_monte_carlo_multi_medium,
)


def _select_default_pathway(matrix_key, pathway_key):
    if st.session_state.get(matrix_key):
        st.session_state[pathway_key] = True


def _render_criterion_score(label, options, score_labels, key, placeholder):
    score_key = f"{key}__score"
    current_value = st.session_state.get(key)
    if score_key not in st.session_state and current_value in options:
        # Preserve a criterion already chosen before the field was updated to
        # display its compact score label.
        st.session_state[score_key] = options.index(current_value) + 1

    def update_score_from_criterion():
        chosen = st.session_state.get(key)
        if chosen is None:
            st.session_state[score_key] = None
        elif chosen in options:
            st.session_state[score_key] = options.index(chosen) + 1

    score = st.session_state.get(score_key)
    if score:
        score_display = score_labels[score - 1]
        st.session_state[key] = score_display
        select_options = options + [score_display]
        selected_index = len(options)
    else:
        select_options = options
        selected_index = None

    st.selectbox(
        label,
        select_options,
        index=selected_index,
        placeholder=placeholder,
        key=key,
        on_change=update_score_from_criterion,
    )
    score = st.session_state.get(score_key)
    selected_criterion = options[score - 1] if score else None
    return selected_criterion, score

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


def render_module_2():
    render_html("""
    <div class="apple-card" style="margin-top:10px; padding:28px 32px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
            <div>
                <span class="pill-safe" style="font-size:0.75rem; text-transform:uppercase; letter-spacing:0.04em;">Module II — Decision Support</span>
                <h1 style="color:#064E3B; font-size:1.65rem; font-weight:800; letter-spacing:-0.02em; margin:6px 0 2px 0;">
                    Site Prioritization & Multi-Site Ranking (SPS & TBPS)
                </h1>
                <div style="font-size:0.86rem; color:#4B5563; line-height:1.6;">
                    Multi-criteria prioritization combining toxicological hazard, receptor population, migration pathways, and site vulnerability for risk-informed remediation hierarchy.
                </div>
            </div>
            <span class="pill-safe" style="background:#DCFCE7; color:#166534; font-weight:700; padding:4px 14px; border-radius:9999px; font-size:0.80rem;">Active Session</span>
        </div>
        <div class="card-divider" style="margin-top:16px;"></div>
    </div>
    """)

    effective_site_id = st.session_state.get("input_site_id", "").strip() or "CRISP-SITE-001"

    # Number of Sites selector
    if "mod2_num_sites" not in st.session_state:
        st.session_state.mod2_num_sites = 2

    col_ns_sel, _ = st.columns([1.5, 3.5])
    with col_ns_sel:
        st.markdown("<div style='font-size:0.90rem; font-weight:700; color:#1E293B; margin-bottom:4px;'>Number of Sites to Prioritize & Rank</div>", unsafe_allow_html=True)
        num_sites_input = st.number_input(
            "Number of Sites",
            min_value=1,
            max_value=10,
            value=int(st.session_state.mod2_num_sites),
            step=1,
            label_visibility="collapsed",
            key="input_mod2_num_sites"
        )
        st.session_state.mod2_num_sites = num_sites_input

    render_html('<div class="card-divider" style="margin:20px 0 16px 0;"></div>')

    # Determine default S-toxicity and risk values for Site #1 from prior calculations
    default_s_tox = 1
    default_hi_val = None
    default_cr_val = None

    if "mod2_stochastic_results_0" in st.session_state and st.session_state.mod2_stochastic_results_0:
        m2_stoch_res = st.session_state.mod2_stochastic_results_0
        if "combined_s_toxicity" in m2_stoch_res:
            default_s_tox = m2_stoch_res["combined_s_toxicity"]["s_toxicity"]
        default_hi_val = float(m2_stoch_res.get("combined_hi", {}).get("p95", 0.0))
        default_cr_val = float(m2_stoch_res.get("combined_cr", {}).get("p95", 0.0))
    elif "mod2_stochastic_results" in st.session_state and st.session_state.mod2_stochastic_results:
        m2_stoch_res = st.session_state.mod2_stochastic_results
        if "combined_s_toxicity" in m2_stoch_res:
            default_s_tox = m2_stoch_res["combined_s_toxicity"]["s_toxicity"]
        default_hi_val = float(m2_stoch_res.get("combined_hi", {}).get("p95", 0.0))
        default_cr_val = float(m2_stoch_res.get("combined_cr", {}).get("p95", 0.0))
    elif "stochastic_results" in st.session_state and st.session_state.stochastic_results:
        stoch_res = st.session_state.stochastic_results
        if "combined_s_toxicity" in stoch_res:
            default_s_tox = stoch_res["combined_s_toxicity"]["s_toxicity"]
        default_hi_val = float(stoch_res.get("combined_hi", {}).get("p95", 0.0))
        default_cr_val = float(stoch_res.get("combined_cr", {}).get("p95", 0.0))
    elif "assessment_results" in st.session_state and st.session_state.assessment_results:
        det_res = st.session_state.assessment_results
        default_hi_val = float(det_res.get("combined_hi", 0.0))
        default_cr_val = float(det_res.get("combined_cr", 0.0))
        s_tox_calc = get_s_toxicity_score(default_hi_val, default_cr_val)
        default_s_tox = s_tox_calc["s_toxicity"]

    # Module II currently scores ingestion exposures, so require a supplied RfD.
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
    sites_data_list = []
    incomplete_site_requirements = {}

    # Selectbox options
    GW_DEPTH_OPTS = [
        "1 — Deep water table (>30 m bgl) [Very Low]",
        "2 — 15 – 30 m bgl (Deep aquifer) [Low]",
        "3 — 10 – 15 m bgl (Moderate depth) [Moderate]",
        "4 — 5 – 10 m bgl (Shallow aquifer) [High]",
        "5 — < 5 m bgl (Very shallow / surface table) [Very High]"
    ]
    GW_SOIL_OPTS = [
        "1 — Heavy Clay / Massive Basalt (K < 10⁻⁷ m/s) [Very Low]",
        "2 — Silty Clay / Clay Loam (10⁻⁷ to 10⁻⁶ m/s) [Low]",
        "3 — Silt / Loam / Weathered Rock (10⁻⁶ to 10⁻⁵ m/s) [Moderate]",
        "4 — Sandy Loam / Fine Sand (10⁻⁵ to 10⁻⁴ m/s) [High]",
        "5 — Coarse Sand / Gravel / Karst (K > 10⁻⁴ m/s) [Very High]"
    ]
    SW_OPTS = [
        "1 — Outside flood zone or >2000 m from water body [Very Low]",
        "2 — 1000 – 2000 m from water body, slope <2% [Low]",
        "3 — 500 – 1000 m from water body, slope 2%–5% [Moderate]",
        "4 — <500 m from water body, slope >5% [High]",
        "5 — <100 m from water body or active floodplain [Very High]"
    ]
    SOIL_OPTS = [
        "1 — Sub-surface >2.0 m deep [Very Low]",
        "2 — 0.5 m to 2.0 m depth [Low]",
        "3 — 0.15 m to 0.5 m depth [Moderate]",
        "4 — 0 m to 0.15 m (shallow surface) [High]",
        "5 — 0 m Exposed on surface / dumped [Very High]"
    ]
    AIR_VOL_OPTS = [
        "1 — Non-volatile",
        "2 — SVOCs (10⁻⁶–10⁻³ mm Hg)",
        "3 — VOCs (10⁻³–1 mm Hg)",
        "4 — VOCs (1–10 mm Hg)",
        "5 — VVOCs (>10 mm Hg)"
    ]
    AIR_WIND_OPTS = [
        "1 — < 1.5 m/s",
        "2 — 1.5 – 3.0 m/s",
        "3 — 3.0 – 4.5 m/s",
        "4 — 4.5 – 6.0 m/s",
        "5 — > 6.0 m/s"
    ]
    V_DEMO_OPTS = [
        "<15% combined proportion of children (<16 years), elderly (>60 years), and women of reproductive age (21–40 years)",
        "15%–25% combined proportion of children (<16 years), elderly (>60 years), and women of reproductive age (21–40 years)",
        "25%–35% combined proportion of children (<16 years), elderly (>60 years), and women of reproductive age (21–40 years)",
        "35%–45% combined proportion of children (<16 years), elderly (>60 years), and women of reproductive age (21–40 years)",
        ">45% combined proportion of children (<16 years), elderly (>60 years), and women of reproductive age (21–40 years)"
    ]
    V_WATER_OPTS = [
        "100% piped municipal water (0% ground/surface water)",
        ">80% piped municipal water, <20% ground/surface water",
        "40% to 80% piped municipal water, 20% to 60% ground/surface water",
        ">80% households rely on ground/surface water",
        "100% households use ground/surface water (zero alternative)"
    ]
    V_LULC_OPTS = [
        "Industrial estate, sensitive receptors > 2 km away",
        "Scattered industrial/agriculture, sensitive receptors > 2 km away",
        "Residential, school, hospital within 500 m to 1000 m",
        "Dense residential, primary school, hospital within 500 m, eco 1–2 km",
        "Dense residential, primary school, hospital, farmland and eco within 500 m"
    ]
    V_DEMO_SCORE_LABELS = [
        "1 — Very low proportion",
        "2 — Low proportion",
        "3 — Moderate proportion",
        "4 — High proportion",
        "5 — Very high proportion",
    ]
    V_WATER_SCORE_LABELS = [
        "1 — No ground/surface water reliance",
        "2 — Very low ground/surface water reliance",
        "3 — Moderate ground/surface water reliance",
        "4 — High ground/surface water reliance",
        "5 — Very high ground/surface water reliance",
    ]
    V_LULC_SCORE_LABELS = [
        "1 — Low land-use sensitivity",
        "2 — Low to moderate land-use sensitivity",
        "3 — Moderate land-use sensitivity",
        "4 — High land-use sensitivity",
        "5 — Very high land-use sensitivity",
    ]
    PATHWAY_SCORE_LABELS = [
        "1 — Very Low",
        "2 — Low",
        "3 — Moderate",
        "4 — High",
        "5 — Very High",
    ]
    TOXICITY_SCORE_LABELS = [
        "1 — Very Low",
        "2 — Low",
        "3 — Moderate",
        "4 — High",
        "5 — Critical",
    ]

    # RENDER EACH SITE ACCORDION / CARD
    for site_idx in range(st.session_state.mod2_num_sites):
        site_num = site_idx + 1
        site_missing_requirements = []
        is_current_eval_site = (site_idx == 0)
        default_name = (effective_site_id if effective_site_id else f"Site-{site_num}") if is_current_eval_site else f"Site-{chr(64 + site_num) if site_num <= 26 else site_num}"

        render_html(f"""
        <div style="background:#FFFFFF; border:1px solid #E2E8F0; border-left:4px solid #064E3B; border-radius:12px; padding:16px 20px; margin-top:16px; margin-bottom:12px; box-shadow:0 1px 3px rgba(0,0,0,0.04);">
            <div style="display:flex; justify-content:space-between; align-items:center;">
                <span style="font-size:1.05rem; font-weight:800; color:#064E3B;">📍 Site #{site_num} Configuration & Parameters</span>
                <span class="{'pill-safe' if is_current_eval_site else 'pill-neutral'}" style="font-size:0.75rem;">{'Current Evaluated Site' if is_current_eval_site else f'Comparison Site {site_num}'}</span>
            </div>
        </div>
        """)

        # HI and CR are read-only risk outputs. Use a completed site simulation,
        # or the current site's existing Module I assessment when available.
        site_stoch_res = st.session_state.get(f"mod2_stochastic_results_{site_idx}", None)
        if site_stoch_res:
            site_hi_val = float(site_stoch_res.get("combined_hi", {}).get("p95", 0.0))
            site_cr_val = float(site_stoch_res.get("combined_cr", {}).get("p95", 0.0))
        elif is_current_eval_site:
            site_hi_val = default_hi_val
            site_cr_val = default_cr_val
        else:
            site_hi_val = None
            site_cr_val = None

        site_name = st.text_input(
            f"Site Identifier / Name #{site_num} (Required)",
            value=default_name,
            placeholder="Enter a unique site name",
            key=f"mod2_sitename_{site_idx}"
        )

        # Contaminated matrices and applicable migration pathways are site-specific.
        # Start with no media selected so users must explicitly identify contamination.
        render_html('<div class="card-divider" style="margin:16px 0;"></div>')
        st.markdown("**Contaminated Matrices & Pathway Selection**")
        render_html('<div style="font-size:0.84rem; color:#6E6E73; margin-bottom:12px;">Select one or more contaminated media. Applicable exposure pathways will display dynamically below.</div>')
        matrix_cols = st.columns(3)
        selected_matrices = []
        selected_pathways = []
        soil_ingestion_selected = False
        water_drinking = False
        air_inhalation = False
        air_receptor_setting = "Residential"
        air_et_distribution = "Fixed 24 hours/day"
        with matrix_cols[0]:
            with st.container(border=True):
                soil_selected = st.checkbox(
                    "Soil",
                    value=False,
                    key=f"mod2_matrix_soil_v2_{site_idx}",
                    on_change=_select_default_pathway,
                    args=(f"mod2_matrix_soil_v2_{site_idx}", f"mod2_pathway_soil_v3_{site_idx}"),
                )
                if soil_selected:
                    selected_matrices.append("Soil")
                    render_html("<div style='font-size:0.80rem; font-weight:700; color:#064E3B; margin-top:8px; margin-bottom:4px;'>Soil Exposure Pathway:</div>")
                    soil_ingestion_selected = st.checkbox("Soil Ingestion", value=True, key=f"mod2_pathway_soil_v3_{site_idx}")
                    if soil_ingestion_selected:
                        selected_pathways.append("Soil & Direct Contact")
        with matrix_cols[1]:
            with st.container(border=True):
                water_selected = st.checkbox(
                    "Water",
                    value=False,
                    key=f"mod2_matrix_water_v2_{site_idx}",
                    on_change=_select_default_pathway,
                    args=(f"mod2_matrix_water_v2_{site_idx}", f"mod2_pathway_water_dr_v3_{site_idx}"),
                )
                water_route_selected = False
                if water_selected:
                    selected_matrices.append("Water")
                    render_html("<div style='font-size:0.80rem; font-weight:700; color:#0D9488; margin-top:8px; margin-bottom:4px;'>Water Exposure Pathways:</div>")
                    water_type = st.selectbox(
                        f"Water body type #{site_num}",
                        ["Groundwater", "Surface Water"],
                        key=f"mod2_water_type_{site_idx}",
                        help="Choose the water pathway that matches the measured contamination."
                    )
                    water_drinking = st.checkbox("Drinking Water Intake", value=True, key=f"mod2_pathway_water_dr_v3_{site_idx}")
                    water_route_selected = water_drinking
                    if water_drinking:
                        selected_pathways.append(water_type)
        with matrix_cols[2]:
            with st.container(border=True):
                air_selected = st.checkbox(
                    "Air",
                    value=False,
                    key=f"mod2_matrix_air_v2_{site_idx}",
                    on_change=_select_default_pathway,
                    args=(f"mod2_matrix_air_v2_{site_idx}", f"mod2_pathway_air_inh_v3_{site_idx}"),
                )
                if air_selected:
                    selected_matrices.append("Air")
                    render_html("<div style='font-size:0.80rem; font-weight:700; color:#1565A8; margin-top:8px; margin-bottom:4px;'>Air Exposure Pathways:</div>")
                    air_inhalation = st.checkbox("Inhalation of Vapors/Particulates", value=True, key=f"mod2_pathway_air_inh_v3_{site_idx}")
                    if air_inhalation:
                        selected_pathways.append("Air Pathway")

        # =========================================================================
        # 1. S-TOXICITY SUB-SCORE (S-tox) - FULL WIDTH / ONE BY ONE (ALL SITES)
        # =========================================================================
        with st.container(border=True):
            st.markdown(f"""
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                <span style="font-weight:700; color:#064E3B; font-size:0.95rem;">1. S-Toxicity Sub-Score (S-tox) — Site #{site_num}</span>
                <span class="pill-danger" style="font-size:0.75rem;">Hazard Potential</span>
            </div>
            """, unsafe_allow_html=True)

            tox_mode = st.radio(
                f"Toxicity Mode #{site_num}",
                ["Default (Stochastic Monte Carlo Simulation)"],
                index=0,
                horizontal=True,
                key=f"mod2_tox_mode_{site_idx}"
            )

            if "Default" in tox_mode:
                # STOCHASTIC MONTE CARLO ENGINE EMBEDDED INSIDE THIS SITE
                st.markdown(f"**Stochastic Model — Exposure Probability Distributions (Site #{site_num})**")
                render_html("""
                <div style="font-size:0.84rem; color:#6E6E73; margin-bottom:12px;">
                    Specify statistical distributions for population receptors. A 10,000-iteration Monte Carlo simulation will generate realistic risk percentiles (P50, P95) and exceedance probabilities.
                </div>
                """)

                m2_stoch_param_mode = st.radio(
                    f"Distribution Parameter Mode #{site_num}",
                    ["Default (Standard Reference Distributions — Frozen)", "Custom (Site-Specific Probability Distributions — Editable)"],
                    index=0,
                    horizontal=True,
                    key=f"mod2_stoch_param_config_mode_{site_idx}"
                )
                is_m2_custom = (m2_stoch_param_mode == "Custom (Site-Specific Probability Distributions — Editable)")
                is_m2_default = (m2_stoch_param_mode == "Default (Standard Reference Distributions — Frozen)")

                # Stochastic calculations use adult reference distributions;
                # the age-group selector is intentionally hidden.
                m2_stoch_age_choice = "Group 1: Adult (≥ 18 yrs)"
                m2_stoch_std = AGE_GROUP_STANDARDS[m2_stoch_age_choice]
                m2_age_slug = "adult" if "Adult" in m2_stoch_age_choice else ("child" if "Children" in m2_stoch_age_choice else "youth")

                if is_m2_default:
                    render_html(f"""
                    <div style="background:#F8FAFC; border:1px solid #E2E8F0; border-left:4px solid #064E3B; border-radius:8px; padding:10px 16px; margin-bottom:14px; font-size:0.82rem; color:#334155;">
                        🔒 <b>Default Distributions Locked:</b> Standard statistical exposure distributions for <b>{m2_stoch_std['label']}</b> are loaded ({m2_stoch_std['source']}). Switch to <i>Custom</i> mode to modify parameters.
                    </div>
                    """)
                else:
                    render_html(f"""
                    <div style="background:#EFF6FF; border:1px solid #BFDBFE; border-left:4px solid #3B82F6; border-radius:8px; padding:10px 16px; margin-bottom:14px; font-size:0.82rem; color:#1D4ED8;">
                        ✏️ <b>Custom Distributions Active:</b> Pre-populated from <b>{m2_stoch_std['label']}</b> standards. You can edit means, standard deviations, and bounds below.
                    </div>
                    """)

                col_m2_sp1, col_m2_sp2, col_m2_sp3 = st.columns(3)

                with col_m2_sp1:
                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Body Weight (BW) — Normal</span>", unsafe_allow_html=True)
                        m2_stoch_bw_mean = st.number_input(
                            f"BW Mean (kg) #{site_num}",
                            min_value=5.0, max_value=150.0,
                            value=float(m2_stoch_std["bw"]), step=1.0,
                            disabled=(not is_m2_custom),
                            key=f"mod2_bw_mean_{site_idx}_{m2_age_slug}_{'c' if is_m2_custom else 'd'}",
                            help=f"Mean {m2_stoch_std['label']} body weight: {m2_stoch_std['bw']} kg"
                        )
                        m2_stoch_bw_sd = st.number_input(
                            f"BW SD (kg) #{site_num}",
                            min_value=0.5, max_value=40.0,
                            value=float(m2_stoch_std["bw_sd"]), step=0.5,
                            disabled=(not is_m2_custom),
                            key=f"mod2_bw_sd_{site_idx}_{m2_age_slug}_{'c' if is_m2_custom else 'd'}",
                            help=f"SD of {m2_stoch_std['label']} body weight: {m2_stoch_std['bw_sd']} kg"
                        )
                    if air_selected and air_inhalation:
                        with st.container(border=True):
                            st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Residential Air Exposure Time</span>", unsafe_allow_html=True)
                            air_et_distribution = st.selectbox(
                                f"Residential ET #{site_num}",
                                ["Fixed 24 hours/day", "Triangular (12, 20, 24 hours/day)"],
                                index=0, disabled=not is_m2_custom,
                                key=f"mod2_air_et_distribution_{site_idx}_{'c' if is_m2_custom else 'd'}",
                            )
                            st.number_input(
                                f"Air ET (hours/day) #{site_num}", min_value=0.0, max_value=24.0,
                                value=20.0 if "Triangular" in air_et_distribution else 24.0,
                                disabled=True, key=f"mod2_air_et_display_{site_idx}_{'c' if is_m2_custom else 'd'}",
                            )
                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Exposure Duration (ED) — Uniform</span>", unsafe_allow_html=True)
                        m2_stoch_ed_min = st.number_input(
                            f"ED Min (years) #{site_num}",
                            min_value=1.0, max_value=50.0,
                            value=float(m2_stoch_std["ed_min"]), step=1.0,
                            disabled=(not is_m2_custom),
                            key=f"mod2_ed_min_{site_idx}_{m2_age_slug}_{'c' if is_m2_custom else 'd'}",
                            help=f"Minimum exposure duration: {m2_stoch_std['ed_min']} years"
                        )
                        m2_stoch_ed_max = st.number_input(
                            f"ED Max (years) #{site_num}",
                            min_value=1.0, max_value=70.0,
                            value=float(m2_stoch_std["ed_max"]), step=1.0,
                            disabled=(not is_m2_custom),
                            key=f"mod2_ed_max_{site_idx}_{m2_age_slug}_{'c' if is_m2_custom else 'd'}",
                            help=f"Maximum exposure duration: {m2_stoch_std['ed_max']} years"
                        )

                with col_m2_sp2:
                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Exposure Frequency (EF) — Triangular</span>", unsafe_allow_html=True)
                        m2_stoch_ef_min = st.number_input(
                            f"EF Min (days/yr) #{site_num}",
                            min_value=1.0, max_value=365.0,
                            value=float(m2_stoch_std["ef_min"]), step=5.0,
                            disabled=(not is_m2_custom),
                            key=f"mod2_ef_min_{site_idx}_{m2_age_slug}_{'c' if is_m2_custom else 'd'}",
                            help="Minimum exposure frequency (default: 180 days/year)"
                        )
                        m2_stoch_ef_mode = st.number_input(
                            f"EF Mode / Most Likely (days/yr) #{site_num}",
                            min_value=1.0, max_value=365.0,
                            value=float(m2_stoch_std["ef_mode"]), step=5.0,
                            disabled=(not is_m2_custom),
                            key=f"mod2_ef_mode_{site_idx}_{m2_age_slug}_{'c' if is_m2_custom else 'd'}",
                            help="Most likely exposure frequency (default: 350 days/year)"
                        )
                        m2_stoch_ef_max = st.number_input(
                            f"EF Max (days/yr) #{site_num}",
                            min_value=1.0, max_value=365.0,
                            value=float(m2_stoch_std["ef_max"]), step=1.0,
                            disabled=(not is_m2_custom),
                            key=f"mod2_ef_max_{site_idx}_{m2_age_slug}_{'c' if is_m2_custom else 'd'}",
                            help="Maximum exposure frequency (default: 365 days/year)"
                        )

                with col_m2_sp3:
                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Ingestion & Inhalation Rates</span>", unsafe_allow_html=True)
                        m2_stoch_ir_mean = float(m2_stoch_std["ir_soil"])
                        m2_stoch_ir_sd = float(m2_stoch_std["ir_soil_sd"])
                        if soil_selected:
                            m2_stoch_ir_mean = st.number_input(
                                f"Soil IR Mean (mg/day) #{site_num}",
                                min_value=1.0, max_value=1000.0,
                                value=float(m2_stoch_std["ir_soil"]), step=5.0,
                                disabled=(not is_m2_custom),
                                key=f"mod2_ir_soil_mean_{site_idx}_{m2_age_slug}_{'c' if is_m2_custom else 'd'}",
                                help=f"Mean {m2_stoch_std['label']} soil ingestion rate: {m2_stoch_std['ir_soil']} mg/day"
                            )
                            m2_stoch_ir_sd = st.number_input(
                                f"Soil IR SD (mg/day) #{site_num}",
                                min_value=0.5, max_value=500.0,
                                value=float(m2_stoch_std["ir_soil_sd"]), step=5.0,
                                disabled=(not is_m2_custom),
                                key=f"mod2_ir_soil_sd_{site_idx}_{m2_age_slug}_{'c' if is_m2_custom else 'd'}",
                                help=f"SD of {m2_stoch_std['label']} soil ingestion: {m2_stoch_std['ir_soil_sd']} mg/day"
                            )

                    m2_stoch_water_ir_mean = float(m2_stoch_std["ir_water"])
                    m2_stoch_water_ir_sd = float(m2_stoch_std["ir_water_sd"])
                    if water_selected:
                        with st.container(border=True):
                            st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#0D9488;'>Water Ingestion Rate (IR) — Lognormal</span>", unsafe_allow_html=True)
                            m2_stoch_water_ir_mean = st.number_input(
                                f"Water IR Mean (L/day) #{site_num}",
                                min_value=0.1, max_value=10.0,
                                value=float(m2_stoch_std["ir_water"]), step=0.1,
                                disabled=(not is_m2_custom),
                                key=f"mod2_ir_water_mean_{site_idx}_{m2_age_slug}_{'c' if is_m2_custom else 'd'}",
                            )
                            m2_stoch_water_ir_sd = st.number_input(
                                f"Water IR SD (L/day) #{site_num}",
                                min_value=0.01, max_value=5.0,
                                value=float(m2_stoch_std["ir_water_sd"]), step=0.05,
                                disabled=(not is_m2_custom),
                                key=f"mod2_ir_water_sd_{site_idx}_{m2_age_slug}_{'c' if is_m2_custom else 'd'}",
                            )

                    with st.container(border=True):
                        st.markdown("<span style='font-size:0.84rem; font-weight:700; color:#064E3B;'>Averaging Time (AT) — Guidelines</span>", unsafe_allow_html=True)
                        render_html("""
                        <div style="font-size:0.82rem; color:#475569; line-height:1.6; margin-top:4px;">
                            <b>• Non-carcinogenic:</b> AT<sub>nc</sub> = ED<sub>i</sub> × 365 days (dynamic per iteration)<br/>
                            <b>• Carcinogenic:</b> AT<sub>c</sub> = 70 × 365 = 25,550 days (fixed lifetime standard)<br/>
                            <b>• Toxicity Benchmarks:</b> RfD, RfC and SF preloaded from database
                        </div>
                        """)
                        if air_selected and air_inhalation:
                            st.caption("Air: ATnc = EDᵢ × 365 × 24 hours · ATca = 613,200 hours")

                render_html('<div class="card-divider" style="margin:16px 0;"></div>')

                # Each selected medium gets its own contaminant count.
                mod2_media_options = [
                    ("soil", "Soil", "mg/kg", soil_selected and soil_ingestion_selected),
                    ("water", "Water", "mg/L", water_selected and water_drinking),
                    ("air", "Air", "mg/m³", air_selected and air_inhalation),
                ]
                mod2_selected_media = [item for item in mod2_media_options if item[3]]
                mod2_confirmed_counts = {}
                if mod2_selected_media:
                    st.markdown(f"**Number of Contaminants by Medium — Site #{site_num}**")
                    render_html('<div style="font-size:0.84rem; color:#6E6E73; margin-bottom:8px;">Choose a separate contaminant count for Soil, Water, and Air as applicable.</div>')
                    for medium_key, medium_label, _, _ in mod2_selected_media:
                        count_key = f"mod2_num_chems_{medium_key}_{site_idx}"
                        confirmed_key = f"mod2_num_chems_confirmed_{medium_key}_{site_idx}"
                        st.session_state.setdefault(count_key, 1)
                        st.session_state.setdefault(confirmed_key, False)
                        with st.container(border=True):
                            st.markdown(f"**{medium_label} contaminants**")
                            if not st.session_state[confirmed_key]:
                                col_num, col_confirm, _ = st.columns([1.5, 2.2, 4.3])
                                with col_num:
                                    selected_count = st.number_input(
                                        f"{medium_label} count #{site_num}", min_value=1, max_value=20,
                                        value=int(st.session_state[count_key]), step=1,
                                        key=f"input_mod2_num_chems_{medium_key}_{site_idx}_v2",
                                    )
                                with col_confirm:
                                    if st.button("Show Concentration Rows", type="primary", key=f"btn_mod2_confirm_chems_{medium_key}_{site_idx}_v2"):
                                        st.session_state[count_key] = selected_count
                                        st.session_state[confirmed_key] = True
                                        st.rerun()
                            else:
                                col_status, col_change, _ = st.columns([2.5, 1.5, 4])
                                with col_status:
                                    render_html(f'<div style="background:#F0FDF4;border:1px solid #BBF7D0;border-radius:10px;padding:9px 14px;font-weight:700;color:#166534;">{medium_label}: {st.session_state[count_key]} contaminants configured</div>')
                                with col_change:
                                    if st.button("Change Count", key=f"btn_mod2_reset_chems_{medium_key}_{site_idx}_v2"):
                                        st.session_state[confirmed_key] = False
                                        st.rerun()
                        mod2_confirmed_counts[medium_key] = bool(st.session_state[confirmed_key])
                else:
                    st.info("Select Soil, Water, or Air above to configure contaminant counts and concentration rows.")

                key_chems_conf = bool(mod2_selected_media) and all(mod2_confirmed_counts.values())
                if key_chems_conf:
                    render_html('<div class="card-divider" style="margin:16px 0;"></div>')
                    render_html(f'<div class="apple-section-title">Contaminant Concentration Input — Site #{site_num}</div>')

                    render_html(f"""
                    <div class="apple-card" style="margin-bottom:12px;">
                        <div class="card-top-bar">
                            <span style="font-size:0.86rem; font-weight:700; color:#1D1D1F;">SITE: {escape(site_name)}</span>
                            <span class="pill-safe">Stochastic Simulation</span>
                        </div>
                        <div class="card-title">Enter Chemical Concentrations</div>
                        <div class="card-subtitle">Each medium has its own contaminant list and count. Enter mean concentration and standard deviation using the unit shown.</div>
                        <div class="card-divider"></div>
                    </div>
                    """)

                    mod2_chem_inputs_by_medium = {"soil": [], "water": [], "air": []}
                    mod2_selected_names_by_medium = {"soil": [], "water": [], "air": []}
                    for medium_key, medium_label, concentration_unit, _ in mod2_selected_media:
                        medium_count = st.session_state[f"mod2_num_chems_{medium_key}_{site_idx}"]
                        st.markdown(f"#### {medium_label} contaminants ({medium_count})")
                        for i in range(medium_count):
                            with st.container(border=True):
                                chem_selected = st.selectbox(
                                    f"{medium_label} contaminant {i+1} #{site_num}",
                                    options=air_chem_names if medium_key == "air" else chem_names,
                                    index=None,
                                    placeholder=f"Select a {medium_label.lower()} contaminant",
                                    key=f"mod2_chem_select_{medium_key}_v4_{site_idx}_{i}"
                                )
                                mod2_selected_names_by_medium[medium_key].append(chem_selected)
                                air_iur_choice = None
                                if medium_key == "air" and chem_selected:
                                    air_tox = TOXICITY_DATABASE[chem_selected]
                                    if air_tox.get("iur_range"):
                                        low, high = air_tox["iur_range"]
                                        air_iur_choice = st.selectbox(
                                            f"Benzene IUR choice (required before carcinogenic risk calculation) · #{site_num}_{i+1}",
                                            options=[low, high], format_func=lambda value: f"{value:.2e} (µg/m³)⁻¹",
                                            index=None,
                                            placeholder="Choose a value from the supplied range",
                                            key=f"mod2_air_iur_choice_{site_idx}_{i}_v1",
                                        )
                                    else:
                                        air_iur_choice = float(air_tox["iur"])
                                c_mean_val = st.number_input(
                                    f"Mean concentration ({concentration_unit}) #{site_num}_{i+1}",
                                    min_value=1e-12 if medium_key == "air" else 0.0001, value=None,
                                    placeholder="Enter measured mean",
                                    step=0.000001 if medium_key == "air" else 0.001,
                                    format="%.6g" if medium_key == "air" else "%.4f",
                                    key=f"mod2_chem_mean_{medium_key}_v5_{site_idx}_{i}",
                                    disabled=not bool(chem_selected),
                                )
                                c_sd_val = st.number_input(
                                    f"Standard deviation ({concentration_unit}) #{site_num}_{i+1}",
                                    min_value=1e-12 if medium_key == "air" else 0.0001, value=None,
                                    placeholder="Enter standard deviation",
                                    step=0.000001 if medium_key == "air" else 0.001,
                                    format="%.6g" if medium_key == "air" else "%.4f",
                                    key=f"mod2_chem_sd_{medium_key}_v5_{site_idx}_{i}",
                                    disabled=not bool(chem_selected),
                                )
                                mod2_chem_inputs_by_medium[medium_key].append({
                                    "name": chem_selected,
                                    "c_mean": c_mean_val,
                                    "c_sd": c_sd_val,
                                    **({"iur": air_iur_choice} if medium_key == "air" else {}),
                                })

                    mod2_active_media = [medium for medium, enabled in (("soil", soil_selected and soil_ingestion_selected), ("water", water_selected and water_drinking), ("air", air_selected and air_inhalation)) if enabled]

                    col_calc, _ = st.columns([2.8, 2.2])
                    contaminants_ready = key_chems_conf and all(
                        bool(mod2_selected_names_by_medium[medium[0]])
                        and all(mod2_selected_names_by_medium[medium[0]])
                        and all(item.get("c_mean") is not None and item.get("c_sd") is not None
                                for item in mod2_chem_inputs_by_medium[medium[0]])
                        for medium in mod2_selected_media
                    )
                    unique_chemicals = all(
                        len({name for name in mod2_selected_names_by_medium[medium[0]] if name})
                        == len([name for name in mod2_selected_names_by_medium[medium[0]] if name])
                        for medium in mod2_selected_media
                    )
                    supported_m2_exposure = bool(mod2_active_media)
                    if not contaminants_ready:
                        st.caption("Confirm each selected medium’s count, then select every contaminant and enter its mean and standard deviation.")
                    if not unique_chemicals:
                        st.caption("Do not repeat a contaminant within the same medium; a contaminant may appear in more than one medium.")
                    if selected_matrices and not supported_m2_exposure:
                        st.warning("Select a supported pathway (soil ingestion, drinking-water intake, or air inhalation) to calculate risk and enable site scoring.")
                    air_iur_choices_ready = all(
                        item.get("iur") is not None and float(item["iur"]) > 0
                        for item in mod2_chem_inputs_by_medium["air"]
                    ) if air_selected else True
                    sim_signature_payload = {
                        "site": site_name,
                        "media": {"soil": soil_selected, "water": water_selected, "air": air_selected},
                        "pathways": selected_pathways,
                        "chemicals": mod2_chem_inputs_by_medium,
                        "parameter_mode": m2_stoch_param_mode,
                        "parameters": [m2_stoch_ir_mean, m2_stoch_ir_sd,
                                       m2_stoch_water_ir_mean, m2_stoch_water_ir_sd,
                                       m2_stoch_bw_mean, m2_stoch_bw_sd,
                                       m2_stoch_ef_min, m2_stoch_ef_mode,
                                       m2_stoch_ef_max, m2_stoch_ed_min,
                                       m2_stoch_ed_max, air_receptor_setting,
                                       air_et_distribution],
                    }
                    sim_signature = hashlib.sha256(
                        json.dumps(sim_signature_payload, sort_keys=True, default=str).encode("utf-8")
                    ).hexdigest()
                    sim_signature_key = f"mod2_stochastic_results_signature_{site_idx}"
                    stored_sim_signature = st.session_state.get(sim_signature_key)
                    if st.session_state.get(f"mod2_stochastic_results_{site_idx}") and stored_sim_signature != sim_signature:
                        st.info("Simulation inputs changed. Recalculate to refresh the site risk values.")
                        st.session_state[f"mod2_stochastic_results_{site_idx}"] = None
                        if is_current_eval_site:
                            site_stoch_res = None
                            site_hi_val = default_hi_val
                            site_cr_val = default_cr_val
                        else:
                            site_stoch_res = None
                            site_hi_val = None
                            site_cr_val = None
                    with col_calc:
                        calc_clicked = st.button(
                            f"🚀 Run 10,000-Iteration Monte Carlo Simulation (Site #{site_num})",
                            type="primary",
                            key=f"mod2_btn_run_calculations_{site_idx}",
                            disabled=(not contaminants_ready or not supported_m2_exposure or not unique_chemicals or not air_iur_choices_ready)
                        )

                    if calc_clicked:
                        sim_res = compute_stochastic_monte_carlo_multi_medium(
                            chems_by_medium={medium: mod2_chem_inputs_by_medium[medium] for medium in mod2_active_media},
                            ir_water_mean=m2_stoch_water_ir_mean,
                            ir_water_sd=m2_stoch_water_ir_sd,
                            ir_soil_mean=m2_stoch_ir_mean,
                            ir_soil_sd=m2_stoch_ir_sd,
                            bw_mean=m2_stoch_bw_mean,
                            bw_sd=m2_stoch_bw_sd,
                            ef_min=m2_stoch_ef_min,
                            ef_mode=m2_stoch_ef_mode,
                            ef_max=m2_stoch_ef_max,
                            ed_min=m2_stoch_ed_min,
                            ed_max=m2_stoch_ed_max,
                            n_iterations=10000,
                            air_receptor_setting=air_receptor_setting,
                            residential_et_distribution=air_et_distribution
                        )
                        st.session_state[f"mod2_stochastic_results_{site_idx}"] = sim_res
                        st.session_state[sim_signature_key] = sim_signature
                        if is_current_eval_site:
                            st.session_state.mod2_stochastic_results = sim_res
                        st.rerun()

                    # Display Monte Carlo Simulation KPI Summary for this site
                    res_key = f"mod2_stochastic_results_{site_idx}"
                    if res_key in st.session_state and st.session_state[res_key] and st.session_state.get(sim_signature_key) == sim_signature:
                        m2_res = st.session_state[res_key]
                        p50_hi = m2_res.get("combined_hi", {}).get("p50", 0.0)
                        p95_hi = m2_res.get("combined_hi", {}).get("p95", 0.0)
                        p95_cr = m2_res.get("combined_cr", {}).get("p95", 0.0)
                        s_tox_res = m2_res.get("combined_s_toxicity", {})
                        stox_val = s_tox_res.get("s_toxicity", 1)

                        render_html(f"""
                        <div style="background:#F0FDF4; border:1px solid #BBF7D0; border-left:4px solid #16A34A; border-radius:10px; padding:12px 18px; margin:16px 0; font-size:0.86rem; color:#166534;">
                            ✅ <b>10,000-Iteration Monte Carlo Simulation Completed:</b> Calculated 95th percentile risk factors for <b>{' + '.join(m2_res.get('active_media', []))}</b> exposure (HI: <b>{p95_hi:.2f}</b>, CR: <b>{p95_cr:.2e}</b>, S-Toxicity: <b>{stox_val}/5</b>) have been automatically mapped into <b>Site #{site_num} ({escape(site_name)})</b>.
                        </div>
                        """)

                        per_chemical_results = m2_res.get("per_chem", [])
                        if per_chemical_results:
                            st.markdown("**Contaminant-specific risk results**")
                            st.caption("Individual contaminant and medium HQ and carcinogenic risk percentiles. Combined HI and carcinogenic risk across selected media are summarized below.")
                            results_table = [
                                {
                                    "Contaminant": result.get("chem_name", "Contaminant"),
                                    "Medium": result.get("medium", ""),
                                    "HQ (P50)": f"{result.get('p50_hq', 0.0):.3g}",
                                    "HQ (P95)": f"{result.get('p95_hq', 0.0):.3g}",
                                    "Carcinogenic Risk (P50)": f"{result.get('p50_cr', 0.0):.3e}",
                                    "Carcinogenic Risk (P95)": f"{result.get('p95_cr', 0.0):.3e}",
                                }
                                for result in per_chemical_results
                            ]
                            st.dataframe(results_table, hide_index=True, use_container_width=True)

                        col_k1, col_k2, col_k3, col_k4 = st.columns(4)
                        with col_k1:
                            render_html(f"""
                            <div class="kpi-card" style="background:#FFFFFF; border:1px solid #E2E8F0; border-radius:10px; padding:12px; text-align:center;">
                                <div style="font-size:0.75rem; font-weight:700; color:#6B7280; text-transform:uppercase;">Median P50 HI</div>
                                <div style="font-size:1.4rem; font-weight:800; color:#064E3B; margin-top:2px;">{p50_hi:.2f}</div>
                                <div style="font-size:0.70rem; color:#059669; font-weight:600;">{'HI ≤ 1' if p50_hi <= 1 else 'HI > 1'}</div>
                            </div>
                            """)
                        with col_k2:
                            hi_color = "#DC2626" if p95_hi > 1 else "#059669"
                            render_html(f"""
                            <div class="kpi-card" style="background:#FFFFFF; border:1px solid #E2E8F0; border-radius:10px; padding:12px; text-align:center;">
                                <div style="font-size:0.75rem; font-weight:700; color:#6B7280; text-transform:uppercase;">95th Percentile P95 HI</div>
                                <div style="font-size:1.4rem; font-weight:800; color:{hi_color}; margin-top:2px;">{p95_hi:.2f}</div>
                                <div style="font-size:0.70rem; color:{hi_color}; font-weight:600;">{'Hazard Likely (>1)' if p95_hi > 1 else 'Within Limits (≤1)'}</div>
                            </div>
                            """)
                        with col_k3:
                            cr_color = "#DC2626" if p95_cr > 1e-5 else "#059669"
                            render_html(f"""
                            <div class="kpi-card" style="background:#FFFFFF; border:1px solid #E2E8F0; border-radius:10px; padding:12px; text-align:center;">
                                <div style="font-size:0.75rem; font-weight:700; color:#6B7280; text-transform:uppercase;">Carcinogenic Risk P95 CR</div>
                                <div style="font-size:1.4rem; font-weight:800; color:{cr_color}; margin-top:2px;">{p95_cr:.2e}</div>
                                <div style="font-size:0.70rem; color:{cr_color}; font-weight:600;">{'Exceeds 10⁻⁵' if p95_cr > 1e-5 else 'Below Threshold'}</div>
                            </div>
                            """)
                        with col_k4:
                            render_html(f"""
                            <div class="kpi-card" style="background:#FFFFFF; border:1px solid #E2E8F0; border-radius:10px; padding:12px; text-align:center;">
                                <div style="font-size:0.75rem; font-weight:700; color:#6B7280; text-transform:uppercase;">S-Toxicity Score</div>
                                <div style="font-size:1.4rem; font-weight:800; color:#064E3B; margin-top:2px;">{stox_val} / 5</div>
                                <div style="font-size:0.70rem; color:#4B5563; font-weight:600;">Site #{site_num} Toxic Hazard</div>
                            </div>
                            """)

                if site_hi_val is not None and site_cr_val is not None:
                    calc_tox = get_s_toxicity_score(site_hi_val, site_cr_val)
                    site_s_tox = int(calc_tox["s_toxicity"])
                    render_html(f"""
                    <div style="background:#F8FAFC; border:1px solid #E2E8F0; border-left:3px solid #064E3B; border-radius:8px; padding:10px 14px; margin-top:12px; font-size:0.83rem; color:#334155;">
                        🔒 <b>Default S-Toxicity Locked:</b> Automatically evaluated from the available risk assessment results.<br/>
                        <span style="font-size:1.1rem; font-weight:800; color:#064E3B;">Score: {site_s_tox} / 5</span>
                    </div>
                    """)
                else:
                    site_s_tox = None
                    render_html("""
                    <div style="background:#FFFBEB; border:1px solid #F3C66B; border-left:3px solid #D97706; border-radius:8px; padding:10px 14px; margin-top:12px; font-size:0.82rem; color:#854D0E;">
                        Complete the site Monte Carlo calculation to generate HI, CR, and the default S-Toxicity score.
                    </div>
                    """)
            else:
                stox_options = [
                    "1 — Very Low (≤0.1 HQ, ≤10⁻⁶ CR)",
                    "2 — Low (0.1–1.0 HQ, 10⁻⁶–10⁻⁵ CR)",
                    "3 — Moderate (1–5 HQ, 10⁻⁵–10⁻⁴ CR)",
                    "4 — High (5–10 HQ, 10⁻⁴–10⁻³ CR)",
                    "5 — Critical (>10 HQ, >10⁻³ CR)"
                ]
                site_s_tox_sel, site_s_tox = _render_criterion_score(
                    f"Select Custom S-Toxicity Score #{site_num}",
                    stox_options,
                    TOXICITY_SCORE_LABELS,
                    f"mod2_stox_custom_v2_{site_idx}",
                    "Select a toxicity score",
                )
                if site_s_tox_sel:
                    render_html(f"""
                    <div style="background:#F0FDF4; border:1px solid #BBF7D0; border-radius:8px; padding:8px 12px; margin-top:8px; font-size:0.80rem; color:#166534;">
                        <b>Custom S-Toxicity:</b> <span style="font-weight:800; font-size:0.90rem;">{site_s_tox} / 5</span>
                    </div>
                    """)
                else:
                    site_s_tox = None
                    render_html("""
                    <div style="background:#F8FAFC; border:1px dashed #CBD5E1; border-radius:8px; padding:8px 12px; margin-top:8px; font-size:0.80rem; color:#64748B;">
                        ℹ️ Please select a custom toxicity score above.
                    </div>
                    """)

        # =========================================================================
        # 2. S-POPULATION SUB-SCORE (S-pop) - FULL WIDTH / ONE BY ONE
        # =========================================================================
        with st.container(border=True):
            st.markdown(f"""
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                <span style="font-weight:700; color:#064E3B; font-size:0.95rem;">2. S-Population Sub-Score (S-pop) — Site #{site_num}</span>
                <span class="pill-safe" style="font-size:0.75rem;">Receptor Exposure</span>
            </div>
            """, unsafe_allow_html=True)
            pop_method = st.radio(
                f"Population Method #{site_num}",
                ["Distance Rings (0–2 km)"],
                index=0,
                horizontal=True,
                key=f"mod2_pop_method_{site_idx}"
            )
            if "Rings" in pop_method:
                col_pr1, col_pr2 = st.columns(2)
                with col_pr1:
                    r1_val = st.number_input(
                        f"0–250 m #{site_num}",
                        min_value=0,
                        value=None,
                        placeholder="Enter population in 0–250 m",
                        step=50,
                        key=f"r1_{site_idx}"
                    )
                    r2_val = st.number_input(
                        f"250–500 m #{site_num}",
                        min_value=0,
                        value=None,
                        placeholder="Enter population in 250–500 m",
                        step=50,
                        key=f"r2_{site_idx}"
                    )
                with col_pr2:
                    r3_val = st.number_input(
                        f"500m–1km #{site_num}",
                        min_value=0,
                        value=None,
                        placeholder="Enter population in 500m–1km",
                        step=50,
                        key=f"r3_{site_idx}"
                    )
                    r4_val = st.number_input(
                        f"1–2km #{site_num}",
                        min_value=0,
                        value=None,
                        placeholder="Enter population in 1–2km",
                        step=50,
                        key=f"r4_{site_idx}"
                    )
                if (r1_val is not None) and (r2_val is not None) and (r3_val is not None) and (r4_val is not None):
                    pop_res = compute_s_population(r1=r1_val, r2=r2_val, r3=r3_val, r4=r4_val, method="ring")
                    site_s_pop = pop_res["score"]
                    site_p_eff = pop_res["p_eff"]
                    render_html(f"""
                    <div style="background:#F0FDF4; border:1px solid #BBF7D0; border-radius:8px; padding:8px 12px; margin-top:8px; font-size:0.80rem; color:#166534;">
                        <b>Effective Population (P-eff):</b> <b>{site_p_eff:,.0f} people</b> ({pop_res['level']})<br/>
                        <b>Active S-Population:</b> <span style="font-weight:800; font-size:0.90rem;">{site_s_pop} / 5</span>
                    </div>
                    """)
                else:
                    site_s_pop = None
                    site_p_eff = None
                    render_html("""
                    <div style="background:#F8FAFC; border:1px dashed #CBD5E1; border-radius:8px; padding:8px 12px; margin-top:8px; font-size:0.80rem; color:#64748B;">
                        ℹ️ Please enter population values for all distance rings above to calculate S-Population.
                    </div>
                    """)
            else:
                dens_val = st.number_input(
                    f"Density (persons/km²) #{site_num}",
                    min_value=0,
                    value=None,
                    placeholder="Enter population density",
                    step=50,
                    key=f"dens_{site_idx}"
                )
                if dens_val is not None:
                    pop_res = compute_s_population(density=dens_val, method="density")
                    site_s_pop = pop_res["score"]
                    site_p_eff = pop_res["p_eff"]
                    render_html(f"""
                    <div style="background:#F0FDF4; border:1px solid #BBF7D0; border-radius:8px; padding:8px 12px; margin-top:8px; font-size:0.80rem; color:#166534;">
                        <b>Effective Population (P-eff):</b> <b>{site_p_eff:,.0f} people</b> ({pop_res['level']})<br/>
                        <b>Active S-Population:</b> <span style="font-weight:800; font-size:0.90rem;">{site_s_pop} / 5</span>
                    </div>
                    """)
                else:
                    site_s_pop = None
                    site_p_eff = None
                    render_html("""
                    <div style="background:#F8FAFC; border:1px dashed #CBD5E1; border-radius:8px; padding:8px 12px; margin-top:8px; font-size:0.80rem; color:#64748B;">
                        ℹ️ Please enter population density above to calculate S-Population.
                    </div>
                    """)

        # =========================================================================
        # 3. S-PATHWAY SUB-SCORE (S-pathway) - FULL WIDTH / ONE BY ONE
        # =========================================================================
        with st.container(border=True):
            st.markdown(f"""
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                <span style="font-weight:700; color:#064E3B; font-size:0.95rem;">3. S-Pathway Sub-Score (S-pathway) — Site #{site_num}</span>
                <span class="pill-safe" style="font-size:0.75rem;">Migration Potential</span>
            </div>
            """, unsafe_allow_html=True)
            p_gw_d = p_gw_s = p_sw = p_soil = p_air_v = p_air_w = None
            gw_d_score = gw_s_score = sw_score = soil_score = air_v_score = air_w_score = None
            if selected_pathways:
                st.caption("Enter migration parameters for the selected pathways:")
                if "Groundwater" in selected_pathways:
                    col_gw1, col_gw2 = st.columns(2)
                    with col_gw1:
                        p_gw_d, gw_d_score = _render_criterion_score(
                            f"Water Table Depth (S-depth) #{site_num}", GW_DEPTH_OPTS, PATHWAY_SCORE_LABELS,
                            f"mod2_gwd_{site_idx}", "Select a criterion"
                        )
                    with col_gw2:
                        p_gw_s, gw_s_score = _render_criterion_score(
                            f"Soil Type & Permeability (S-soil) #{site_num}", GW_SOIL_OPTS, PATHWAY_SCORE_LABELS,
                            f"mod2_gws_{site_idx}", "Select a criterion"
                        )
                if "Surface Water" in selected_pathways:
                    p_sw, sw_score = _render_criterion_score(
                        f"Surface Water Proximity (P-sw) #{site_num}", SW_OPTS, PATHWAY_SCORE_LABELS,
                        f"mod2_sw_{site_idx}", "Select a criterion"
                    )
                if "Soil & Direct Contact" in selected_pathways:
                    p_soil, soil_score = _render_criterion_score(
                        f"Soil Contamination Depth (P-soil) #{site_num}", SOIL_OPTS, PATHWAY_SCORE_LABELS,
                        f"mod2_soil_{site_idx}", "Select a criterion"
                    )
                if "Air Pathway" in selected_pathways:
                    col_a1, col_a2 = st.columns(2)
                    with col_a1:
                        p_air_v, air_v_score = _render_criterion_score(
                            f"Volatility (A-vol) #{site_num}", AIR_VOL_OPTS, PATHWAY_SCORE_LABELS,
                            f"mod2_airv_{site_idx}", "Select a criterion"
                        )
                    with col_a2:
                        p_air_w, air_w_score = _render_criterion_score(
                            f"Wind Speed (A-wind) #{site_num}", AIR_WIND_OPTS, PATHWAY_SCORE_LABELS,
                            f"mod2_airw_{site_idx}", "Select a criterion"
                        )

            pathway_inputs_ready = (
                ("Groundwater" not in selected_pathways or (p_gw_d and p_gw_s))
                and ("Surface Water" not in selected_pathways or p_sw)
                and ("Soil & Direct Contact" not in selected_pathways or p_soil)
                and ("Air Pathway" not in selected_pathways or (p_air_v and p_air_w))
            )
            if selected_pathways and pathway_inputs_ready:
                pathway_res = compute_s_pathway(
                    gw_depth=gw_d_score or 1,
                    gw_soil=gw_s_score or 1,
                    sw=sw_score or 1,
                    soil=soil_score or 1,
                    air_vol=air_v_score or 1,
                    air_wind=air_w_score or 1,
                    active_pathways=selected_pathways,
                    aggregation="max"
                )
                site_s_pathway = pathway_res["s_pathway"]
                active_details = " | ".join(
                    f"{label}: {pathway_res['details'][label]:.1f}" for label in selected_pathways
                )
                render_html(f"""
                <div style="background:#F0FDF4; border:1px solid #BBF7D0; border-radius:8px; padding:8px 12px; margin-top:8px; font-size:0.80rem; color:#166534;">
                    <b>Selected pathway scores:</b> {active_details}<br/>
                    <b>Active S-Pathway:</b> <span style="font-weight:800; font-size:0.90rem;">{site_s_pathway:.2f} / 5</span>
                </div>
                """)
            else:
                site_s_pathway = None
                if not selected_matrices:
                    message = "Select one or more contaminated matrices above to enable pathway scoring."
                elif not selected_pathways:
                    message = "Choose at least one applicable pathway for the selected contaminated matrices."
                else:
                    message = "Complete the migration parameters for each selected pathway to calculate S-Pathway."
                render_html(f"""
                <div style="background:#F8FAFC; border:1px dashed #CBD5E1; border-radius:8px; padding:8px 12px; margin-top:8px; font-size:0.80rem; color:#64748B;">
                    ℹ️ {message}
                </div>
                """)

        # =========================================================================
        # 4. S-VULNERABILITY SUB-SCORE (S-vuln) - FULL WIDTH / ONE BY ONE
        # =========================================================================
        with st.container(border=True):
            st.markdown(f"""
            <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:8px;">
                <span style="font-weight:700; color:#064E3B; font-size:0.95rem;">4. S-Vulnerability Sub-Score (S-vuln) — Site #{site_num}</span>
                <span class="pill-safe" style="font-size:0.75rem;">Receptor Sensitivity</span>
            </div>
            """, unsafe_allow_html=True)
            v_demo_s, v_d_val = _render_criterion_score(
                f"Demographics V-demo #{site_num}", V_DEMO_OPTS, V_DEMO_SCORE_LABELS,
                f"mod2_vdemo_v2_{site_idx}", "Select a criterion"
            )
            v_water_s, v_w_val = _render_criterion_score(
                f"Water Reliance V-water #{site_num}", V_WATER_OPTS, V_WATER_SCORE_LABELS,
                f"mod2_vwater_v2_{site_idx}", "Select a criterion"
            )
            v_lulc_s, v_l_val = _render_criterion_score(
                f"Land Use & Proximity V-lulc #{site_num}", V_LULC_OPTS, V_LULC_SCORE_LABELS,
                f"mod2_vlulc_v2_{site_idx}", "Select a criterion"
            )

            if v_demo_s and v_water_s and v_lulc_s:
                vuln_res = compute_s_vulnerability(v_demo=v_d_val, v_water=v_w_val, v_lulc=v_l_val)
                site_s_vuln = vuln_res["s_vulnerability"]

                render_html(f"""
                <div style="background:#F0FDF4; border:1px solid #BBF7D0; border-radius:8px; padding:8px 12px; margin-top:8px; font-size:0.80rem; color:#166534;">
                    <b>V-demo:</b> {v_d_val} | <b>V-water:</b> {v_w_val} | <b>V-lulc:</b> {v_l_val}<br/>
                    <b>Active S-Vulnerability:</b> <span style="font-weight:800; font-size:0.90rem;">{site_s_vuln:.2f} / 5</span>
                </div>
                """)
            else:
                site_s_vuln = None
                render_html("""
                <div style="background:#F8FAFC; border:1px dashed #CBD5E1; border-radius:8px; padding:8px 12px; margin-top:8px; font-size:0.80rem; color:#64748B;">
                    ℹ️ Please select all 3 receptor sensitivity factors above to calculate S-Vulnerability.
                </div>
                """)

        # Calculate SPS for this site only if all required sub-scores are populated
        is_site_ready = (
            bool(site_name.strip())
            and (site_s_tox is not None)
            and (site_s_pop is not None)
            and (site_s_pathway is not None)
            and (site_s_vuln is not None)
        )
        if not site_name.strip():
            site_missing_requirements.append("Enter a unique site name")
        if site_s_tox is None:
            site_missing_requirements.append("S-Toxicity: complete or reuse the site risk assessment")
        if site_s_pop is None:
            site_missing_requirements.append("Population: enter values for all distance rings")
        if site_s_pathway is None:
            if not selected_matrices:
                site_missing_requirements.append("Select at least one contaminated matrix and its exposure pathway")
            else:
                site_missing_requirements.append("Complete the migration criteria for each selected pathway")
        if site_s_vuln is None:
            site_missing_requirements.append("Select all three vulnerability criteria")
        if is_site_ready:
            site_sps_calc = compute_sps(s_tox=site_s_tox, s_pop=site_s_pop, s_pathway=site_s_pathway, s_vuln=site_s_vuln)
            site_sps_add = site_sps_calc["sps_additive"]
            site_sps_mult = site_sps_calc["sps_multiplicative"]

            sites_data_list.append({
                "name": site_name,
                "hi": float(site_hi_val),
                "cr": float(site_cr_val),
                "p_eff": float(site_p_eff),
                "sps_additive": site_sps_add,
                "sps_multiplicative": site_sps_mult,
                "s_tox": float(site_sps_calc["s_tox"]),
                "s_pop": float(site_sps_calc["s_pop"]),
                "s_pathway": float(site_sps_calc["s_pathway"]),
                "s_vuln": float(site_sps_calc["s_vuln"]),
                "matrices": ", ".join(selected_matrices),
                "pathways": ", ".join(selected_pathways),
                "population_inputs": (
                    f"0–250 m: {r1_val}; 250–500 m: {r2_val}; 500 m–1 km: {r3_val}; 1–2 km: {r4_val}"
                    if "Rings" in pop_method else f"Population density: {dens_val} persons/km²"
                ),
                "pathway_inputs": "; ".join(
                    f"{label}: {value}" for label, value in (
                        ("Water-table depth", p_gw_d), ("Soil permeability", p_gw_s),
                        ("Surface-water proximity", p_sw), ("Soil contamination depth", p_soil),
                        ("Air volatility", p_air_v), ("Wind speed", p_air_w),
                    ) if value
                ),
                "vulnerability_inputs": f"Demographics: {v_demo_s}; Water Dependency: {v_water_s}; Land use/proximity: {v_lulc_s}",
                "sps": site_sps_add,
                "is_complete": True
            })
        else:
            incomplete_site_requirements[site_num] = site_missing_requirements
            sites_data_list.append({
                "name": site_name,
                "is_complete": False
            })

    # Check if all sites have all parameters filled
    all_sites_ready = (len(sites_data_list) == st.session_state.mod2_num_sites) and all(s.get("is_complete", False) for s in sites_data_list)
    normalized_site_names = [str(site.get("name", "")).strip().casefold() for site in sites_data_list]
    if len(set(normalized_site_names)) != len(normalized_site_names):
        all_sites_ready = False
        st.error("Site names must be unique so each priority rank can be identified clearly.")

    if all_sites_ready:
        # Multiplicative SPS is the base for the requested TBPS equation (maximum 25).
        ranking_results = compute_multi_site_ranking(sites_data_list, sps_mode="multiplicative")
        ranked_sites = ranking_results["ranked_sites"]

        table_rows_html = ""
        for row_index, s in enumerate(ranked_sites):
            rank_num = s["rank"]
            rank_badge = f'<span class="pill-safe" style="font-weight:800;">Priority {rank_num}</span>'
            name_display = f"<b>{escape(s['name'])}</b>"
            tie_note = '<div style="font-size:0.72rem; color:#A16207; margin-top:3px;">Equal SPS · tie-break used</div>' if s.get("tie_break_applied") else ""
            tbps_cell = f'{float(s["tbps"]):.4f}' if s.get("tie_break_applied") else "—"
            table_rows_html += f"""
                        <tr class="module2-priority-row" style="--row-index:{row_index};">
                            <td style="text-align:center;">{rank_badge}</td>
                            <td>{name_display}{tie_note}</td>
                            <td style="text-align:left; font-weight:800; color:#1E3A8A;">{s['sps_multiplicative']:.2f} / 25</td>
                            <td style="text-align:right; font-weight:800; color:#92400E;">{tbps_cell}</td>
                        </tr>
            """

        tie_groups = []
        row_index = 0
        while row_index < len(ranked_sites):
            if not ranked_sites[row_index].get("tie_break_applied"):
                row_index += 1
                continue
            group = [ranked_sites[row_index]]
            tied_sps = float(ranked_sites[row_index]["sps_multiplicative"])
            row_index += 1
            while row_index < len(ranked_sites) and abs(float(ranked_sites[row_index]["sps_multiplicative"]) - tied_sps) <= 1e-9:
                group.append(ranked_sites[row_index])
                row_index += 1
            tie_groups.append(group)

        tie_conclusion_items = []
        for group in tie_groups:
            first, second = group[0], group[1]
            if abs(float(first.get("tie_priority", 0)) - float(second.get("tie_priority", 0))) <= 1e-9:
                resolution = "the Δtie values are also equal, so the names are shown alphabetically; the available scores do not distinguish their priority"
            else:
                resolution = (
                    f"{escape(first['name'])} ranks ahead with the higher TBPS "
                    f"({float(first.get('tbps', 0)):.4f} vs {float(second.get('tbps', 0)):.4f})"
                )
            group_rows = "".join(
                f"<tr><td>{escape(item['name'])}</td>"
                f"<td>{float(item.get('norm_tox', 0)):.3f}</td>"
                f"<td>{float(item.get('norm_pop', 0)):.3f}</td>"
                f"<td>{float(item['delta_tie']):.4f}</td>"
                f"<td><b>{float(item['tbps']):.4f}</b></td></tr>"
                for item in group
            )
            tie_conclusion_items.append(f"""
            <section style="padding:14px 0; border-bottom:1px solid #FDE68A;">
                <div style="font-weight:750; color:#78350F;">Tie group · SPS {float(first['sps_multiplicative']):.2f} / 25</div>
                <div style="font-size:0.82rem; margin:4px 0 10px;">{resolution}. Ranking is based on TBPS within this equal-SPS group.</div>
                <div style="overflow-x:auto;">
                  <table style="width:100%; border-collapse:collapse; font-size:0.78rem;">
                    <thead><tr style="text-align:left; color:#78350F;">
                      <th style="padding:6px;">Site</th><th style="padding:6px;">Norm. toxicity</th>
                      <th style="padding:6px;">Norm. population</th><th style="padding:6px;">Δtie</th><th style="padding:6px;">TBPS</th>
                    </tr></thead><tbody>{group_rows}</tbody>
                  </table>
                </div>
                <div style="font-size:0.76rem; margin-top:8px;">Δtie = 0.6 × normalized toxicity + 0.4 × normalized effective population. This adjustment affects the order of these tied sites only.</div>
            </section>
            """)
        tied_analysis_html = (
            '<div class="module2-tie-conclusion" style="background:#FFFBEB; border:1px solid #FDE68A; border-left:4px solid #D97706; border-radius:10px; padding:14px 16px; margin-top:10px; color:#854D0E; line-height:1.55;">'
            '<div style="font-size:0.95rem; font-weight:800;">Tie-break analysis & conclusion</div>'
            + "".join(tie_conclusion_items)
            + "</div>"
            if tie_conclusion_items else ""
        )
        render_html(f"""
        <style>
          @keyframes module2RowEnter {{ from {{ opacity:0; transform:translateY(14px); }} to {{ opacity:1; transform:translateY(0); }} }}
          .module2-priority-row {{ animation:module2RowEnter .55s calc(var(--row-index) * 100ms) ease both; }}
          .module2-tie-conclusion {{ animation:module2RowEnter .55s .18s ease both; }}
          @media(prefers-reduced-motion:reduce) {{ .module2-priority-row,.module2-tie-conclusion {{ animation:none !important; }} }}
        </style>
        <div class="apple-card" style="margin-top:16px;">
            <div style="display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap; margin-bottom:8px;">
                <span style="font-size:1rem; font-weight:800; color:#064E3B;">Module 2 (Site Prioritization for Remediation)</span>
                <span class="pill-safe">Priority based on SPS; TBPS resolves ties</span>
            </div>
            <div style="overflow-x:auto;">
                <table class="apple-table" style="width:100%; table-layout:fixed; border-collapse:collapse;">
                    <colgroup>
                        <col style="width:16%;" />
                        <col style="width:28%;" />
                        <col style="width:40%;" />
                        <col style="width:16%;" />
                    </colgroup>
                    <thead>
                        <tr>
                            <th style="text-align:center;">Priority</th>
                            <th>Site</th>
                            <th style="text-align:left;">Site Prioritization Score (SPS)</th>
                            <th style="text-align:right;">TBPS</th>
                        </tr>
                    </thead>
                    <tbody>
                        {table_rows_html}
                    </tbody>
                </table>
            </div>
            <div style="font-size:0.73rem; color:#64748B; margin-top:8px;">* TBPS is shown for tied sites only; non-tied sites are ranked by SPS.</div>
            <div style="background:#F0FDF4; border:1px solid #BBF7D0; border-left:4px solid #059669; border-radius:9px; padding:10px 14px; margin:12px 0 8px; color:#334155; font-size:0.82rem; line-height:1.55;">
                <b>Interpretation:</b> A higher Site Prioritization Score (SPS) indicates higher relative priority. When two or more sites have equal SPS, TBPS = SPS + Δtie breaks the tie; Δtie uses normalized toxicity (60%) and effective population (40%). The adjustment is applied only within tied groups and does not change the displayed SPS. Priority is comparative and is not a remediation threshold.
            </div>
        </div>
        """)

        if tie_groups:
            if "mod2_tie_analysis_open" not in st.session_state:
                st.session_state.mod2_tie_analysis_open = False
            tie_button_label = "Hide tie-break analysis" if st.session_state.mod2_tie_analysis_open else "View tie-break analysis"
            if st.button(tie_button_label, key="mod2_toggle_tie_analysis", type="secondary"):
                st.session_state.mod2_tie_analysis_open = not st.session_state.mod2_tie_analysis_open
            if st.session_state.mod2_tie_analysis_open:
                render_html(tied_analysis_html)
        else:
            st.session_state.mod2_tie_analysis_open = False

        st.download_button(
            "Download Module II Site Prioritization (PDF)",
            data=generate_module2_pdf_report(ranked_sites),
            file_name="CRISP_Module_II_Site_Prioritization.pdf",
            mime="application/pdf",
            key="download_module2_prioritization_pdf",
        )
    else:
        # Show the exact remaining requirements for each incomplete site.
        unconfigured_count = sum(1 for s in sites_data_list if not s.get("is_complete", False))
        missing_sites_html = "".join(
            f"<li style='margin:5px 0;'><b>Site #{site_num}:</b> {escape('; '.join(requirements))}</li>"
            for site_num, requirements in incomplete_site_requirements.items()
        )
        duplicate_names = len(set(normalized_site_names)) != len(normalized_site_names)
        duplicate_note = (
            "<li style='margin:5px 0;'>Give every site a unique name before the ranking can be displayed.</li>"
            if duplicate_names else ""
        )
        heading = (
            "Resolve the duplicate site names" if duplicate_names and unconfigured_count == 0
            else f"Complete the required inputs for {unconfigured_count} site{'s' if unconfigured_count != 1 else ''}"
        )
        render_html(f"""
        <div style="background:#F8FAFC; border:1px solid #CBD5E1; border-left:4px solid #0F766E; border-radius:12px; padding:16px 20px; margin-top:20px; margin-bottom:16px;">
            <div style="font-size:1rem; font-weight:750; color:#064E3B; margin-bottom:6px;">
                📋 {heading}
            </div>
            <div style="font-size:0.84rem; color:#475569; line-height:1.6;">
                The site ranking appears after every site has a valid S-Toxicity, S-Population, S-Pathway and S-Vulnerability score.
                <ul style="margin:8px 0 0; padding-left:20px;">{missing_sites_html}{duplicate_note}</ul>
            </div>
        </div>
        """)
