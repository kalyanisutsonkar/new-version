import numpy as np
from data.toxicity_db import TOXICITY_DATABASE
from calculations.dermal_water import (
    estimate_inorganic_water_dermal_dose,
    estimate_organic_water_dermal_dose,
)


def _oral_slope_factor(chemical_name, tox):
    """Return an oral CSF only; do not reuse an inhalation slope factor orally."""
    if "oral_sf" in tox:
        value = tox.get("oral_sf")
    elif tox.get("sf_route") == "inhalation":
        value = None
    else:
        value = tox.get("sf")
    return float(value) if value is not None and float(value) > 0 else None

def compute_risk(user_inputs, m_soil, p_soil_ing, m_water, effective_site_id="CRISP-SITE-001",
                 p_water_dr=True,
                 bw=70.0, at_nc=10950.0, at_c=25550.0, ef=350.0, ed=30.0, ir_soil=100.0, ir_water=2.0):
    if bool(m_soil) == bool(m_water):
        raise ValueError("Select exactly one supported medium: soil or water.")
    if m_soil and not p_soil_ing:
        raise ValueError("The selected soil scenario must include soil ingestion.")
    if m_water and not p_water_dr:
        raise ValueError("The selected water scenario must include drinking-water ingestion.")
    combined_hi = 0.0
    combined_cr = 0.0
    eval_details = []
    evaluated_chems = []

    BW = float(bw) if float(bw) > 0 else 70.0
    AT_nc = float(at_nc) if float(at_nc) > 0 else 10950.0
    AT_c = float(at_c) if float(at_c) > 0 else 25550.0
    EF = float(ef) if float(ef) > 0 else 350.0
    ED = float(ed) if float(ed) > 0 else 30.0
    IR_soil = float(ir_soil) if float(ir_soil) > 0 else 100.0
    IR_water = float(ir_water) if float(ir_water) > 0 else 2.0

    for item in user_inputs:
        c_name = item["name"]
        c_conc = item["conc"]
        evaluated_chems.append(c_name)
        tox = TOXICITY_DATABASE.get(c_name, {"rfd": 0.001, "rfc": None, "sf": None})

        # Intake dose calculations
        if m_soil and p_soil_ing:
            cdi_oral = (c_conc * IR_soil * EF * ED * 1e-6) / (BW * AT_nc)
        elif m_water and p_water_dr:
            cdi_oral = (c_conc * IR_water * EF * ED) / (BW * AT_nc)
        else:
            raise ValueError(
                "Quantitative risk is currently supported for soil ingestion and drinking-water ingestion only. "
                "Air inhalation and dermal exposure require route-specific inputs and toxicity values."
            )

        rfd = tox["rfd"] if tox.get("rfd") else 0.001
        hq = cdi_oral / rfd if rfd > 0 else 0.0
        combined_hi += hq

        # Carcinogenic risk
        oral_sf = _oral_slope_factor(c_name, tox)
        if oral_sf:
            cr = (cdi_oral * (AT_nc / AT_c)) * oral_sf
            combined_cr += cr
        else:
            cr = 0.0

        eval_details.append({
            "chem": c_name,
            "conc": c_conc,
            "dose": cdi_oral,
            "hq": hq,
            "cr": cr,
            "rfd": rfd,
            "sf": oral_sf
        })

    dominant_medium = "Soil" if m_soil else ("Water" if m_water else "Air")
    priority_score = min(100.0, (combined_hi * 20.0) + (combined_cr * 1e5))
    max_cr = max([r['cr'] for r in eval_details]) if eval_details else combined_cr

    return {
        "site_id": effective_site_id,
        "combined_hi": combined_hi,
        "combined_cr": combined_cr,
        "max_cr": max_cr,
        "priority_score": priority_score,
        "details": eval_details,
        "evaluated_chems": list(dict.fromkeys(evaluated_chems)),
        "dominant_medium": dominant_medium
    }


def compute_risk_multi_medium(inputs_by_medium, active_media, effective_site_id="CRISP-SITE-001",
                              bw=70.0, at_nc=10950.0, at_c=25550.0, ef=350.0,
                              ed=30.0, ir_soil=100.0, ir_water=2.0,
                              air_et_hours=24.0, water_drinking=True,
                              water_dermal=False, water_dermal_properties=None,
                              water_skin_area_cm2=18000.0,
                              water_event_minutes=35.0, air_inhalation=True,
                              air_dermal=False):
    """Calculate supported routes and combine their dose-based risk estimates."""
    supported = {"soil", "water", "air"}
    active = set(active_media)
    if not active or not active <= supported:
        raise ValueError("Select a supported Soil, Water, or Air exposure pathway.")

    BW = float(bw) if float(bw) > 0 else 70.0
    AT_nc = float(at_nc) if float(at_nc) > 0 else 10950.0
    AT_c = float(at_c) if float(at_c) > 0 else 25550.0
    EF = float(ef) if float(ef) > 0 else 350.0
    ED = float(ed) if float(ed) > 0 else 30.0
    intake_rates = {"soil": float(ir_soil), "water": float(ir_water)}
    details = []
    total_hi = 0.0
    total_cr = 0.0
    chemical_totals = {}

    for medium in ("soil", "water"):
        if medium not in active:
            continue
        for item in inputs_by_medium.get(medium, []):
            name = item["name"]
            concentration = float(item["conc"])
            tox = TOXICITY_DATABASE.get(name, {})
            if medium == "water" and not water_drinking:
                continue
            rfd = tox.get("rfd")
            if rfd is None or float(rfd) <= 0:
                raise ValueError(f"No valid oral RfD is available for {name}.")
            ir_factor = 1e-6 if medium == "soil" else 1.0
            cdi_nc = concentration * intake_rates[medium] * ir_factor * EF * ED / (BW * AT_nc)
            hq = cdi_nc / float(rfd)
            oral_sf = _oral_slope_factor(name, tox)
            cr = (cdi_nc * (AT_nc / AT_c) * oral_sf) if oral_sf else 0.0
            total_hi += hq
            total_cr += cr
            aggregate = chemical_totals.setdefault(name, {"chem": name, "hq": 0.0, "cr": 0.0})
            aggregate["hq"] += hq
            aggregate["cr"] += cr
            details.append({
                "chem": name, "medium": medium.title(), "conc": concentration,
                "dose": cdi_nc, "hq": hq, "cr": cr, "rfd": float(rfd),
                "sf": oral_sf, "non_oral_sf_ignored": bool(tox.get("sf") and not oral_sf),
            })

    if "water" in active and water_dermal:
        dermal_properties = water_dermal_properties or {}
        for item in inputs_by_medium.get("water", []):
            name = item["name"]
            concentration = float(item["conc"])
            tox = TOXICITY_DATABASE.get(name, {})
            group = str(tox.get("group", "")).lower()
            if (any(token in group for token in ("metal", "inorganic", "nitrogen compound"))
                    or "methylmercury" in name.lower() or "methyl mercury" in name.lower()):
                dose_info = estimate_inorganic_water_dermal_dose(
                    chemical_name=name, concentration_mg_l=concentration,
                    skin_area_cm2=water_skin_area_cm2, body_weight_kg=BW,
                    exposure_frequency_days_year=EF, exposure_duration_years=ED,
                    averaging_time_days=AT_nc, event_minutes=water_event_minutes,
                )
                dose_info_c = estimate_inorganic_water_dermal_dose(
                    chemical_name=name, concentration_mg_l=concentration,
                    skin_area_cm2=water_skin_area_cm2, body_weight_kg=BW,
                    exposure_frequency_days_year=EF, exposure_duration_years=ED,
                    averaging_time_days=AT_c, event_minutes=water_event_minutes,
                )
                absgi = float(dermal_properties.get(name, {}).get("absgi", 1.0))
            else:
                props = dermal_properties.get(name, {})
                if props.get("molecular_weight_g_mol") is None or props.get("log_kow") is None:
                    raise ValueError(f"Molecular weight and log Kow are required to estimate water dermal permeability for {name}.")
                common = dict(
                    concentration_mg_l=concentration,
                    log_kow=float(props["log_kow"]),
                    molecular_weight_g_mol=float(props["molecular_weight_g_mol"]),
                    skin_area_cm2=water_skin_area_cm2, body_weight_kg=BW,
                    exposure_frequency_days_year=EF, exposure_duration_years=ED,
                    event_minutes=water_event_minutes,
                )
                dose_info = estimate_organic_water_dermal_dose(averaging_time_days=AT_nc, **common)
                dose_info_c = estimate_organic_water_dermal_dose(averaging_time_days=AT_c, **common)
                absgi = float(props.get("absgi", 1.0))
            if not 0 < absgi <= 1:
                raise ValueError(f"Gastrointestinal absorption fraction for {name} must be above 0 and at most 1.")
            rfd_oral = tox.get("rfd")
            if rfd_oral is None or float(rfd_oral) <= 0:
                raise ValueError(f"No oral reference dose is available to derive a dermal benchmark for {name}.")
            rfd_absorbed = float(rfd_oral) * absgi
            dermal_hq = dose_info["dad_mg_kg_day"] / rfd_absorbed
            oral_sf = _oral_slope_factor(name, tox)
            sf_absorbed = (oral_sf / absgi) if oral_sf else None
            dermal_cr = (dose_info_c["dad_mg_kg_day"] * sf_absorbed) if sf_absorbed else 0.0
            total_hi += dermal_hq
            total_cr += dermal_cr
            aggregate = chemical_totals.setdefault(name, {"chem": name, "hq": 0.0, "cr": 0.0})
            aggregate["hq"] += dermal_hq
            aggregate["cr"] += dermal_cr
            details.append({
                "chem": name, "medium": "Water dermal", "conc": concentration,
                "dose": dose_info["dad_mg_kg_day"], "hq": dermal_hq,
                "cr": dermal_cr, "rfd": rfd_absorbed,
                "sf": sf_absorbed, "dermal_parameters": dose_info,
                "absgi": absgi, "cr_assessed": sf_absorbed is not None,
            })

    for item in (inputs_by_medium.get("air", []) if "air" in active else []):
        name = item["name"]
        concentration = float(item["conc"])
        tox = TOXICITY_DATABASE.get(name, {})
        if air_inhalation:
            rfc = tox.get("rfc")
            iur = item.get("iur", tox.get("iur"))
            if rfc is None or float(rfc) <= 0 or iur is None or float(iur) <= 0:
                raise ValueError(f"Both a valid RfC and IUR are required for Air contaminant {name}.")
            ec_nc = concentration * float(air_et_hours) * EF * ED / (ED * 365.0 * 24.0)
            ec_c_ug = concentration * float(air_et_hours) * EF * ED / (70.0 * 365.0 * 24.0) * 1000.0
            hq = ec_nc / float(rfc)
            cr = ec_c_ug * float(iur)
            total_hi += hq
            total_cr += cr
            aggregate = chemical_totals.setdefault(name, {"chem": name, "hq": 0.0, "cr": 0.0})
            aggregate["hq"] += hq
            aggregate["cr"] += cr
            details.append({
                "chem": name, "medium": "Air", "conc": concentration,
                "dose": ec_nc, "ec_nc": ec_nc, "ec_c_ug": ec_c_ug,
                "hq": hq, "cr": cr, "rfc": float(rfc), "iur": float(iur),
            })
        if air_dermal:
            particle_conc = item.get("air_dermal_particle_conc")
            missing_input = particle_conc is None or float(particle_conc) <= 0
            details.append({
                "chem": name, "medium": "Airborne dermal",
                "conc": particle_conc, "hq": 0.0, "cr": 0.0,
                "calculation_status": (
                    "Not calculated — missing input" if missing_input
                    else "Not calculated — validated dermal model inputs are unavailable"
                ),
            })

    max_cr = max((item["cr"] for item in chemical_totals.values()), default=0.0)
    priority_score = min(100.0, (total_hi * 20.0) + (total_cr * 1e5))
    return {
        "site_id": effective_site_id, "combined_hi": total_hi, "combined_cr": total_cr,
        "max_cr": max_cr, "priority_score": priority_score, "details": details,
        "chemical_totals": list(chemical_totals.values()),
        "evaluated_chems": list(dict.fromkeys(item["chem"] for item in details)),
        "active_media": [medium.title() for medium in ("soil", "water", "air") if medium in active],
        "dominant_medium": " + ".join(medium.title() for medium in ("soil", "water", "air") if medium in active),
    }

def get_s_toxicity_score(p95_hq, p95_cr):
    """
    Computes S-toxicity (1-5) using worst-case rule between Non-carcinogenic (NCR) and Carcinogenic (CR)
    """
    # NCR (HQ or HI)
    if p95_hq <= 0.1:
        s_hq = 1
        hq_level = "Very Low / Negligible"
    elif p95_hq <= 1.0:
        s_hq = 2
        hq_level = "Low / Acceptable"
    elif p95_hq <= 5.0:
        s_hq = 3
        hq_level = "Moderate / Threshold"
    elif p95_hq <= 10.0:
        s_hq = 4
        hq_level = "High"
    else:
        s_hq = 5
        hq_level = "Very High / Critical"

    # CR
    if p95_cr <= 1e-6:
        s_cr = 1
        cr_level = "Very Low / Negligible"
    elif p95_cr <= 1e-5:
        s_cr = 2
        cr_level = "Low / Acceptable"
    elif p95_cr <= 1e-4:
        s_cr = 3
        cr_level = "Moderate / Threshold"
    elif p95_cr <= 1e-3:
        s_cr = 4
        cr_level = "High"
    else:
        s_cr = 5
        cr_level = "Very High / Critical"

    s_tox = max(s_hq, s_cr)
    overall_level = hq_level if s_tox == s_hq else cr_level
    return {
        "s_toxicity": s_tox,
        "s_hq": s_hq,
        "hq_level": hq_level,
        "s_cr": s_cr,
        "cr_level": cr_level,
        "overall_level": overall_level
    }

def compute_stochastic_monte_carlo(
    c_mean=0.015, c_sd=0.006,
    ir_mean=2.0, ir_sd=0.5,
    bw_mean=60.0, bw_sd=10.0,
    ef_min=180.0, ef_mode=350.0, ef_max=365.0,
    ed_min=10.0, ed_max=30.0,
    rfd=0.0005, sf=None,
    chem_name="Cadmium",
    n_iterations=10000, ir_conversion=1.0, random_seed=42,
    shared_exposure_samples=None
):
    rng = np.random.default_rng(random_seed)
    N = int(n_iterations)

    # 1. Contaminant concentration, C ~ Lognormal(mean, sd)
    m_c = max(float(c_mean), 1e-6)
    s_c = max(float(c_sd), 1e-6)
    v_c = s_c**2
    sig_c = np.sqrt(np.log(1.0 + v_c / (m_c**2)))
    mu_c = np.log(m_c) - 0.5 * (sig_c**2)
    C_sim = rng.lognormal(mu_c, sig_c, N)

    # 2. Ingestion rate, IR ~ Lognormal(mean, sd)
    m_ir = max(float(ir_mean), 1e-6)
    s_ir = max(float(ir_sd), 1e-6)
    v_ir = s_ir**2
    sig_ir = np.sqrt(np.log(1.0 + v_ir / (m_ir**2)))
    mu_ir = np.log(m_ir) - 0.5 * (sig_ir**2)
    IR_sim = rng.lognormal(mu_ir, sig_ir, N)

    # 3. Body weight, BW ~ Normal(mean, sd), truncated to reasonable human bounds
    BW_sim = np.clip(rng.normal(float(bw_mean), float(bw_sd), N), 3.0, 150.0)

    # 4. Exposure Frequency, EF ~ Triangular(min, mode, max)
    ef_min_val = float(ef_min)
    ef_mode_val = float(ef_mode)
    ef_max_val = float(ef_max)
    if ef_min_val >= ef_max_val:
        ef_max_val = ef_min_val + 1.0
    if not (ef_min_val <= ef_mode_val <= ef_max_val):
        ef_mode_val = (ef_min_val + ef_max_val) / 2.0
    EF_sim = rng.triangular(ef_min_val, ef_mode_val, ef_max_val, N)

    # 5. Exposure Duration, ED ~ Uniform(min, max)
    ed_min_val = float(ed_min)
    ed_max_val = float(ed_max)
    if ed_min_val >= ed_max_val:
        ed_max_val = ed_min_val + 1.0
    ED_sim = rng.uniform(ed_min_val, ed_max_val, N)

    if shared_exposure_samples is not None:
        IR_sim = shared_exposure_samples["ir"]
        BW_sim = shared_exposure_samples["bw"]
        EF_sim = shared_exposure_samples["ef"]
        ED_sim = shared_exposure_samples["ed"]

    rfd_val = float(rfd) if float(rfd) > 0 else 0.0005
    sf_val = float(sf) if sf is not None and np.isfinite(float(sf)) and float(sf) > 0 else 0.0

    # Iteration formulas for i = 1 to 10,000
    # HQ_i = (C_i * IR_i * EF_i * ED_i) / (BW_i * (ED_i * 365) * RfD)
    # Note: ED_i cancels out
    # Soil IR is entered in mg soil/day while concentration is mg/kg soil.
    # Convert ingested soil to kg/day before calculating dose.
    ir_to_kg = float(ir_conversion)
    HQ_sim = (C_sim * IR_sim * ir_to_kg * EF_sim) / (BW_sim * 365.0 * rfd_val)

    # CR_i = (C_i * IR_i * EF_i * ED_i * SF) / (BW_i * 25550)
    CR_sim = (C_sim * IR_sim * ir_to_kg * EF_sim * ED_sim * sf_val) / (BW_sim * 25550.0)

    # Deterministic Baseline (Single Point)
    det_C = m_c
    det_IR = m_ir
    det_BW = float(bw_mean)
    det_EF = ef_mode_val
    det_ED = ed_max_val
    det_HQ = (det_C * det_IR * ir_to_kg * det_EF) / (det_BW * 365.0 * rfd_val)
    det_CR = (det_C * det_IR * ir_to_kg * det_EF * det_ED * sf_val) / (det_BW * 25550.0)

    p50_hq = float(np.percentile(HQ_sim, 50))
    p95_hq = float(np.percentile(HQ_sim, 95))
    exc_hq = float(np.mean(HQ_sim > 1.0) * 100.0)
    det_hq_disp = float(det_HQ)
    det_cr_disp = float(det_CR)
    p50_cr = float(np.percentile(CR_sim, 50))
    p95_cr = float(np.percentile(CR_sim, 95))
    exc_cr_cpcb = float(np.mean(CR_sim > 1e-5) * 100.0)
    exc_cr_usepa = float(np.mean(CR_sim > 1e-4) * 100.0)

    tox_scores = get_s_toxicity_score(p95_hq, p95_cr)

    return {
        "chem_name": chem_name,
        "n_iterations": N,
        "det_hq": det_hq_disp,
        "p50_hq": p50_hq,
        "p95_hq": p95_hq,
        "exc_hq": exc_hq,
        "det_cr": det_cr_disp,
        "p50_cr": p50_cr,
        "p95_cr": p95_cr,
        "exc_cr_cpcb": exc_cr_cpcb,
        "exc_cr_usepa": exc_cr_usepa,
        "sim_hq": HQ_sim,
        "sim_cr": CR_sim,
        "s_toxicity": tox_scores
    }

def compute_stochastic_monte_carlo_multi(
    chems_list,
    ir_water_mean=2.0, ir_water_sd=0.5,
    ir_soil_mean=100.0, ir_soil_sd=25.0,
    bw_mean=60.0, bw_sd=10.0,
    ef_min=180.0, ef_mode=350.0, ef_max=365.0,
    ed_min=10.0, ed_max=30.0,
    m_water=True, m_soil=False,
    n_iterations=10000
):
    results_per_chem = []
    combined_hq_sim = np.zeros(n_iterations)
    combined_cr_sim = np.zeros(n_iterations)

    # One simulated receptor has the same body weight, intake rate, and
    # exposure pattern across chemicals. Concentrations remain independently
    # sampled for each chemical.
    shared_rng = np.random.default_rng(42)
    ir_mean_val = max(float(ir_soil_mean if m_soil else ir_water_mean), 1e-6)
    ir_sd_val = max(float(ir_soil_sd if m_soil else ir_water_sd), 1e-6)
    ir_sigma = np.sqrt(np.log1p((ir_sd_val ** 2) / (ir_mean_val ** 2)))
    ir_mu = np.log(ir_mean_val) - 0.5 * ir_sigma ** 2
    ef_min_val, ef_mode_val, ef_max_val = map(float, (ef_min, ef_mode, ef_max))
    if ef_min_val >= ef_max_val:
        ef_max_val = ef_min_val + 1.0
    if not ef_min_val <= ef_mode_val <= ef_max_val:
        ef_mode_val = (ef_min_val + ef_max_val) / 2.0
    ed_min_val, ed_max_val = float(ed_min), float(ed_max)
    if ed_min_val >= ed_max_val:
        ed_max_val = ed_min_val + 1.0
    shared_exposure_samples = {
        "ir": shared_rng.lognormal(ir_mu, ir_sigma, int(n_iterations)),
        "bw": np.clip(shared_rng.normal(float(bw_mean), float(bw_sd), int(n_iterations)), 3.0, 150.0),
        "ef": shared_rng.triangular(ef_min_val, ef_mode_val, ef_max_val, int(n_iterations)),
        "ed": shared_rng.uniform(ed_min_val, ed_max_val, int(n_iterations)),
    }


def compute_stochastic_monte_carlo_multi_medium(
    chems_by_medium, ir_soil_mean=100.0, ir_soil_sd=25.0,
    ir_water_mean=2.0, ir_water_sd=0.5, bw_mean=60.0, bw_sd=10.0,
    ef_min=180.0, ef_mode=350.0, ef_max=365.0,
    ed_min=10.0, ed_max=30.0, n_iterations=10000, random_seed=42,
    air_receptor_setting="Residential", residential_et_distribution="Fixed 24 hours/day",
    air_inhalation=True, air_dermal=False,
):
    """Shared-receptor Monte Carlo for soil/water ingestion and air inhalation."""
    active_media = [m for m in ("soil", "water", "air") if chems_by_medium.get(m)]
    if not active_media:
        raise ValueError("Provide at least one supported contaminant row.")
    if any(m not in {"soil", "water", "air"} for m in chems_by_medium):
        raise ValueError("Monte Carlo supports soil/water ingestion and air inhalation only.")
    N = int(n_iterations)
    if N <= 0:
        raise ValueError("n_iterations must be positive.")

    shared_rng = np.random.default_rng(random_seed)
    ef_min_val, ef_mode_val, ef_max_val = map(float, (ef_min, ef_mode, ef_max))
    if ef_min_val >= ef_max_val:
        ef_max_val = ef_min_val + 1.0
    if not ef_min_val <= ef_mode_val <= ef_max_val:
        ef_mode_val = (ef_min_val + ef_max_val) / 2.0
    ed_min_val, ed_max_val = float(ed_min), float(ed_max)
    if ed_min_val >= ed_max_val:
        ed_max_val = ed_min_val + 1.0
    shared_bw = np.clip(shared_rng.normal(float(bw_mean), float(bw_sd), N), 3.0, 150.0)
    shared_ef = shared_rng.triangular(ef_min_val, ef_mode_val, ef_max_val, N)
    shared_ed = shared_rng.uniform(ed_min_val, ed_max_val, N)
    shared_samples = {"bw": shared_bw, "ef": shared_ef, "ed": shared_ed}

    media_params = {
        "soil": (float(ir_soil_mean), float(ir_soil_sd), 1e-6),
        "water": (float(ir_water_mean), float(ir_water_sd), 1.0),
    }
    child_seeds = np.random.SeedSequence(random_seed + 1).spawn(sum(len(chems_by_medium.get(m, [])) for m in active_media) + len(active_media))
    seed_index = 0
    per_chem = []
    total_hi_sim = np.zeros(N)
    total_cr_sim = np.zeros(N)
    deterministic_hi = 0.0
    deterministic_cr = 0.0

    for medium in active_media:
        if medium == "air":
            continue
        ir_mean, ir_sd, conversion = media_params[medium]
        safe_mean, safe_sd = max(ir_mean, 1e-6), max(ir_sd, 1e-6)
        ir_sigma = np.sqrt(np.log1p((safe_sd ** 2) / (safe_mean ** 2)))
        ir_mu = np.log(safe_mean) - 0.5 * ir_sigma ** 2
        medium_samples = dict(shared_samples)
        medium_samples["ir"] = shared_rng.lognormal(ir_mu, ir_sigma, N)

        for item in chems_by_medium.get(medium, []):
            name = item["name"]
            tox = TOXICITY_DATABASE.get(name, {})
            rfd = tox.get("rfd")
            if rfd is None or float(rfd) <= 0:
                raise ValueError(f"No valid oral RfD is available for {name}.")
            oral_sf = _oral_slope_factor(name, tox)
            result = compute_stochastic_monte_carlo(
                c_mean=item["c_mean"], c_sd=item["c_sd"],
                ir_mean=ir_mean, ir_sd=ir_sd,
                bw_mean=bw_mean, bw_sd=bw_sd,
                ef_min=ef_min_val, ef_mode=ef_mode_val, ef_max=ef_max_val,
                ed_min=ed_min_val, ed_max=ed_max_val, rfd=float(rfd), sf=oral_sf,
                chem_name=name, n_iterations=N, ir_conversion=conversion,
                random_seed=int(child_seeds[seed_index].generate_state(1)[0]),
                shared_exposure_samples=medium_samples,
            )
            seed_index += 1
            result["medium"] = medium.title()
            per_chem.append(result)
            total_hi_sim += result["sim_hq"]
            total_cr_sim += result["sim_cr"]
            deterministic_hi += result["det_hq"]
            deterministic_cr += result["det_cr"]

    if chems_by_medium.get("air") and air_inhalation:
        air_rng = np.random.default_rng(random_seed + 97)
        if str(air_receptor_setting).lower() == "worker":
            air_et = np.full(N, 8.0)
        elif "triangular" in str(residential_et_distribution).lower():
            air_et = air_rng.triangular(12.0, 20.0, 24.0, N)
        else:
            air_et = np.full(N, 24.0)
        det_et = 8.0 if str(air_receptor_setting).lower() == "worker" else (18.6666666667 if "triangular" in str(residential_et_distribution).lower() else 24.0)
        det_ed = (ed_min_val + ed_max_val) / 2.0
        det_bw = max(float(bw_mean), 1e-6)

        for item in chems_by_medium["air"]:
            name = item["name"]
            tox = TOXICITY_DATABASE.get(name, {})
            rfc = tox.get("rfc")
            iur = item.get("iur", tox.get("iur"))
            if rfc is None or float(rfc) <= 0 or iur is None or float(iur) <= 0:
                raise ValueError(f"Both a valid RfC and IUR are required for Air contaminant {name}.")
            c_mean, c_sd = max(float(item["c_mean"]), 1e-12), max(float(item["c_sd"]), 1e-12)
            c_sigma = np.sqrt(np.log1p((c_sd ** 2) / (c_mean ** 2)))
            c_mu = np.log(c_mean) - 0.5 * c_sigma ** 2
            c_sim = air_rng.lognormal(c_mu, c_sigma, N)
            ec_nc_sim = c_sim * air_et * shared_ef * shared_ed / (shared_ed * 365.0 * 24.0)
            ec_c_ug_sim = c_sim * air_et * shared_ef * shared_ed / (70.0 * 365.0 * 24.0) * 1000.0
            hq_sim = ec_nc_sim / float(rfc)
            cr_sim = ec_c_ug_sim * float(iur)

            det_c = c_mean
            det_ef = ef_mode_val
            det_hq = (det_c * det_et * det_ef * det_ed / (det_ed * 365.0 * 24.0)) / float(rfc)
            det_cr = (det_c * det_et * det_ef * det_ed / (70.0 * 365.0 * 24.0) * 1000.0) * float(iur)
            per_chem.append({
                "chem_name": name, "medium": "Air", "n_iterations": N,
                "det_hq": float(det_hq), "p50_hq": float(np.percentile(hq_sim, 50)),
                "p95_hq": float(np.percentile(hq_sim, 95)),
                "exc_hq": float(np.mean(hq_sim > 1.0) * 100.0),
                "det_cr": float(det_cr), "p50_cr": float(np.percentile(cr_sim, 50)),
                "p95_cr": float(np.percentile(cr_sim, 95)),
                "exc_cr_cpcb": float(np.mean(cr_sim > 1e-5) * 100.0),
                "exc_cr_usepa": float(np.mean(cr_sim > 1e-4) * 100.0),
                "sim_hq": hq_sim, "sim_cr": cr_sim,
                "s_toxicity": get_s_toxicity_score(float(np.percentile(hq_sim, 95)), float(np.percentile(cr_sim, 95))),
            })
            total_hi_sim += hq_sim
            total_cr_sim += cr_sim
            deterministic_hi += float(det_hq)
            deterministic_cr += float(det_cr)

    if chems_by_medium.get("air") and air_dermal:
        for item in chems_by_medium["air"]:
            particle_conc = item.get("air_dermal_particle_conc")
            missing_input = particle_conc is None or float(particle_conc) <= 0
            status = (
                "Not calculated — missing input" if missing_input
                else "Not calculated — validated dermal model inputs are unavailable"
            )
            per_chem.append({
                "chem_name": item["name"], "medium": "Airborne dermal",
                "det_hq": 0.0, "p50_hq": 0.0, "p95_hq": 0.0, "exc_hq": 0.0,
                "det_cr": 0.0, "p50_cr": 0.0, "p95_cr": 0.0,
                "exc_cr_cpcb": 0.0, "exc_cr_usepa": 0.0,
                "calculation_status": status,
            })

    p50_hi = float(np.percentile(total_hi_sim, 50))
    p95_hi = float(np.percentile(total_hi_sim, 95))
    p50_cr = float(np.percentile(total_cr_sim, 50))
    p95_cr = float(np.percentile(total_cr_sim, 95))
    return {
        "per_chem": per_chem,
        "combined_hi": {"det": deterministic_hi, "p50": p50_hi, "p95": p95_hi,
                        "exc": float(np.mean(total_hi_sim > 1.0) * 100.0)},
        "combined_cr": {"det": deterministic_cr, "p50": p50_cr, "p95": p95_cr,
                        "exc_cpcb": float(np.mean(total_cr_sim > 1e-5) * 100.0),
                        "exc_usepa": float(np.mean(total_cr_sim > 1e-4) * 100.0)},
        "combined_s_toxicity": get_s_toxicity_score(p95_hi, p95_cr),
        "sim_hi": total_hi_sim, "sim_cr": total_cr_sim,
        "active_media": [m.title() for m in active_media],
    }
    child_seeds = np.random.SeedSequence(43).spawn(len(chems_list))
    for chem_idx, item in enumerate(chems_list):
        c_name = item.get("name", "Contaminant")
        c_mean = float(item.get("c_mean", 0.015))
        c_sd = float(item.get("c_sd", 0.006))

        tox = TOXICITY_DATABASE.get(c_name, {})
        rfd = tox.get("rfd", 0.0005) or 0.0005
        sf = _oral_slope_factor(c_name, tox) or 0.0

        # Decide IR based on active media
        if m_soil:
            ir_m = ir_soil_mean
            ir_s = ir_soil_sd
        else:
            ir_m = ir_water_mean
            ir_s = ir_water_sd

        # Independent streams prevent accidental identical random draws across
        # chemicals while retaining deterministic, repeatable runs.
        rng_seed = int(child_seeds[chem_idx].generate_state(1)[0])
        res = compute_stochastic_monte_carlo(
            c_mean=c_mean,
            c_sd=c_sd,
            ir_mean=ir_m,
            ir_sd=ir_s,
            bw_mean=bw_mean,
            bw_sd=bw_sd,
            ef_min=ef_min,
            ef_mode=ef_mode,
            ef_max=ef_max,
            ed_min=ed_min,
            ed_max=ed_max,
            rfd=rfd,
            sf=sf,
            chem_name=c_name,
            n_iterations=n_iterations,
            ir_conversion=(1e-6 if m_soil else 1.0),
            random_seed=rng_seed,
            shared_exposure_samples=shared_exposure_samples
        )
        results_per_chem.append(res)
        combined_hq_sim += res["sim_hq"]
        combined_cr_sim += res["sim_cr"]

    # Combined HI across contaminants
    comb_p50_hi = float(np.percentile(combined_hq_sim, 50))
    comb_p95_hi = float(np.percentile(combined_hq_sim, 95))
    comb_exc_hi = float(np.mean(combined_hq_sim > 1.0) * 100.0)
    comb_det_hi = sum(r["det_hq"] for r in results_per_chem)

    # Combined CR across contaminants
    comb_p50_cr = float(np.percentile(combined_cr_sim, 50))
    comb_p95_cr = float(np.percentile(combined_cr_sim, 95))
    comb_exc_cr_cpcb = float(np.mean(combined_cr_sim > 1e-5) * 100.0)
    comb_exc_cr_usepa = float(np.mean(combined_cr_sim > 1e-4) * 100.0)
    comb_det_cr = sum(r["det_cr"] for r in results_per_chem)

    comb_s_tox = get_s_toxicity_score(comb_p95_hi, comb_p95_cr)

    return {
        "per_chem": results_per_chem,
        "combined_hi": {
            "det": comb_det_hi,
            "p50": comb_p50_hi,
            "p95": comb_p95_hi,
            "exc": comb_exc_hi
        },
        "combined_cr": {
            "det": comb_det_cr,
            "p50": comb_p50_cr,
            "p95": comb_p95_cr,
            "exc_cpcb": comb_exc_cr_cpcb,
            "exc_usepa": comb_exc_cr_usepa
        },
        "combined_s_toxicity": comb_s_tox,
        "sim_hi": combined_hq_sim,
        "sim_cr": combined_cr_sim
    }


# ==========================================
# MODULE 2: SITE PRIORITIZATION (SPS & TBPS)
# ==========================================

def compute_s_population(r1=0, r2=0, r3=0, r4=0, method="ring", density=0):
    """
    Computes S-population (1-5 scale) using:
    Option 1: Distance Rings within 1-2 km radius
      0-250m: W=1.00, 250-500m: W=0.75, 500m-1km: W=0.50, 1-2km: W=0.25
    Option 2: Density (persons/km2)
    """
    if method == "ring":
        p_eff = (float(r1) * 1.00) + (float(r2) * 0.75) + (float(r3) * 0.50) + (float(r4) * 0.25)
        if p_eff <= 100:
            score = 1
            level = "Very Low (≤ 100 people)"
        elif p_eff <= 1000:
            score = 2
            level = "Low (101 – 1,000 people)"
        elif p_eff <= 5000:
            score = 3
            level = "Moderate (1,001 – 5,000 people)"
        elif p_eff <= 20000:
            score = 4
            level = "High (5,001 – 20,000 people)"
        else:
            score = 5
            level = "Very High (> 20,000 people)"
        return {
            "p_eff": p_eff,
            "score": score,
            "level": level,
            "method": "ring",
            "rings": {"r1": r1, "r2": r2, "r3": r3, "r4": r4}
        }
    else:
        d = float(density)
        if d <= 100:
            score = 1
            level = "Very Low (≤ 100 persons/km²)"
        elif d <= 500:
            score = 2
            level = "Low (101 – 500 persons/km²)"
        elif d <= 1500:
            score = 3
            level = "Moderate (501 – 1,500 persons/km²)"
        elif d <= 5000:
            score = 4
            level = "High (1,501 – 5,000 persons/km²)"
        else:
            score = 5
            level = "Very High (> 5,000 persons/km²)"
        p_eff = d * 12.566
        return {
            "p_eff": p_eff,
            "score": score,
            "level": level,
            "method": "density",
            "density": d
        }


def compute_s_pathway(gw_depth=1, gw_soil=1, sw=1, soil=1, air_vol=1, air_wind=1,
                      active_pathways=None, aggregation="max"):
    """
    Computes S-pathway (1-5 scale) across migration media:
    - Groundwater (P-gw) = (S-depth + S-soil) / 2
    - Surface Water (P-sw) = sw
    - Soil and direct contact (P-soil) = soil
    - Air Pathway (P-air) = (A-vol + A-wind) / 2
    """
    p_gw = (float(gw_depth) + float(gw_soil)) / 2.0
    p_sw = float(sw)
    p_soil = float(soil)
    p_air = (float(air_vol) + float(air_wind)) / 2.0

    pathway_scores = {
        "Groundwater": p_gw,
        "Surface Water": p_sw,
        "Soil & Direct Contact": p_soil,
        "Air Pathway": p_air
    }

    if active_pathways:
        selected_scores = [pathway_scores[k] for k in active_pathways if k in pathway_scores]
    else:
        selected_scores = list(pathway_scores.values())

    if not selected_scores:
        selected_scores = [1.0]

    if aggregation == "max":
        s_pathway = max(selected_scores)
    else:
        s_pathway = sum(selected_scores) / len(selected_scores)

    return {
        "s_pathway": s_pathway,
        "p_gw": p_gw,
        "p_sw": p_sw,
        "p_soil": p_soil,
        "p_air": p_air,
        "details": pathway_scores,
        "aggregation": aggregation
    }


def compute_s_vulnerability(v_demo=1, v_water=1, v_lulc=1):
    """
    S-vulnerability = (0.35 * V-demo) + (0.35 * V-water) + (0.30 * V-lulc)
    """
    s_vuln = (0.35 * float(v_demo)) + (0.35 * float(v_water)) + (0.30 * float(v_lulc))
    return {
        "s_vulnerability": s_vuln,
        "v_demo": float(v_demo),
        "v_water": float(v_water),
        "v_lulc": float(v_lulc)
    }


def compute_sps(s_tox, s_pop, s_pathway, s_vuln):
    """
    Calculates Site Prioritization Score (SPS):
    - Additive: (0.40 * S-tox) + (0.25 * S-pop) + (0.20 * S-pathway) + (0.15 * S-vuln)
    - Multiplicative: S-tox * {(0.50 * S-pop) + (0.30 * S-pathway) + (0.20 * S-vuln)}
    """
    sps_add = (0.40 * float(s_tox)) + (0.25 * float(s_pop)) + (0.20 * float(s_pathway)) + (0.15 * float(s_vuln))
    sps_mult = float(s_tox) * ((0.50 * float(s_pop)) + (0.30 * float(s_pathway)) + (0.20 * float(s_vuln)))
    return {
        "sps_additive": sps_add,
        "sps_multiplicative": sps_mult,
        "s_tox": float(s_tox),
        "s_pop": float(s_pop),
        "s_pathway": float(s_pathway),
        "s_vuln": float(s_vuln)
    }


def compute_multi_site_ranking(sites, sps_mode="additive"):
    """
    Rank sites by the selected SPS. For tied SPS groups, calculate TBPS as
    SPS + delta_tie, where delta_tie combines normalized toxicity (60%) and
    effective population (40%). The adjustment is used only inside a tie.
    """
    if not sites:
        return {"ranked_sites": [], "tox_max": 1.0, "p_max": 1.0, "sps_mode": sps_mode}

    for s in sites:
        hi_val = float(s.get("hi", 1.0))
        cr_val = float(s.get("cr", 1e-6))
        hi_ratio = hi_val / 10.0
        cr_ratio = cr_val / 1e-3
        s["tox_raw"] = max(hi_ratio, cr_ratio)
        s["p_eff"] = float(s.get("p_eff", 100.0))

    tox_max = max([s["tox_raw"] for s in sites])
    p_max = max([s["p_eff"] for s in sites])

    if tox_max <= 0:
        tox_max = 1.0
    if p_max <= 0:
        p_max = 1.0

    ranked = []
    for s in sites:
        norm_tox = s["tox_raw"] / tox_max
        norm_pop = s["p_eff"] / p_max
        delta_tie = (0.6 * norm_tox) + (0.4 * norm_pop)
        sps_val = float(s.get("sps_additive" if sps_mode == "additive" else "sps_multiplicative", s.get("sps", 25.0)))

        entry = dict(s)
        entry["norm_tox"] = norm_tox
        entry["norm_pop"] = norm_pop
        entry["tie_priority"] = delta_tie
        entry["delta_tie"] = 0.0
        entry["sps_used"] = sps_val
        entry["tbps"] = None
        entry["is_tied"] = False
        entry["tie_break_applied"] = False
        ranked.append(entry)

    ranked.sort(key=lambda x: (-x["sps_used"], x.get("name", "")))

    # Break ties only when the selected SPS values match. TBPS is used within
    # the tie group; outside a tie, the unadjusted SPS determines priority.
    start = 0
    while start < len(ranked):
        end = start + 1
        base_sps = ranked[start]["sps_used"]
        while end < len(ranked) and abs(ranked[end]["sps_used"] - base_sps) <= 1e-9:
            end += 1

        group = ranked[start:end]
        if len(group) > 1:
            for entry in group:
                entry["is_tied"] = True
                entry["tie_break_applied"] = True
                entry["delta_tie"] = entry["tie_priority"]
                entry["tbps"] = entry["sps_used"] + entry["delta_tie"]
            group.sort(key=lambda x: (-x["tbps"], x.get("name", "")))
        ranked[start:end] = group

        for idx in range(start, end):
            ranked[idx]["rank"] = idx + 1
        start = end

    return {
        "ranked_sites": ranked,
        "tox_max": tox_max,
        "p_max": p_max,
        "sps_mode": sps_mode
    }
