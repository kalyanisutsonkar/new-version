"""EPA RAGS Part E screening equations for dermal contact with water."""

import math


EPA_INORGANIC_KP_CM_H = {
    "cadmium": 1.0e-3,
    "chromium (+6)": 2.0e-3,
    "chromium (+3)": 1.0e-3,
    "lead": 1.0e-4,
    "mercury (+2)": 1.0e-3,
    "methyl mercury": 1.0e-3,
    "nickel": 2.0e-4,
    "silver": 6.0e-4,
    "zinc": 6.0e-4,
}
EPA_OTHER_INORGANIC_KP_CM_H = 1.0e-3
EPA_RAGS_PART_E_SOURCE = "U.S. EPA RAGS Part E, Eq. 3.1–3.4, 3.8 and Exhibit 3-1"


def estimate_organic_kp(log_kow: float, molecular_weight_g_mol: float) -> float:
    """Estimate Kp (cm/hour) with EPA RAGS Part E Eq. 3.8."""
    if not math.isfinite(log_kow) or not math.isfinite(molecular_weight_g_mol):
        raise ValueError("Valid log Kow and molecular weight are required.")
    if molecular_weight_g_mol <= 0:
        raise ValueError("Molecular weight must be greater than zero.")
    log_kp = -2.80 + 0.66 * log_kow - 0.0056 * molecular_weight_g_mol
    return 10.0 ** log_kp


def estimate_organic_water_dermal_dose(
    concentration_mg_l: float,
    log_kow: float,
    molecular_weight_g_mol: float,
    skin_area_cm2: float,
    body_weight_kg: float,
    exposure_frequency_days_year: float,
    exposure_duration_years: float,
    averaging_time_days: float,
    event_minutes: float = 35.0,
    events_per_day: float = 1.0,
    fraction_absorbed: float = 1.0,
) -> dict:
    """Return EPA Part E organic-water DAD and the supporting calculation terms.

    FA defaults to 1 only for the transparent preliminary screen; EPA recommends
    chemical-specific FA values from its Appendix B when those are available.
    """
    vals = (concentration_mg_l, skin_area_cm2, body_weight_kg,
            exposure_frequency_days_year, exposure_duration_years,
            averaging_time_days, event_minutes, events_per_day, fraction_absorbed)
    if any(not math.isfinite(float(v)) or float(v) < 0 for v in vals):
        raise ValueError("Dermal exposure inputs must be finite and non-negative.")
    if body_weight_kg <= 0 or averaging_time_days <= 0:
        raise ValueError("Body weight and averaging time must be greater than zero.")
    kp = estimate_organic_kp(float(log_kow), float(molecular_weight_g_mol))
    tau = 0.105 * (10.0 ** (0.0056 * float(molecular_weight_g_mol)))
    b_ratio = kp * math.sqrt(float(molecular_weight_g_mol)) / 2.6
    if b_ratio <= 0.6:
        t_star = 2.4 * tau
    else:
        b_term = 2.0 * (1.0 + b_ratio) ** 2 / math.pi
        c_term = (1.0 + 3.0 * b_ratio + 3.0 * b_ratio**2) / (3.0 * (1.0 + b_ratio))
        t_star = 6.0 * tau * (b_term - math.sqrt(max(0.0, b_term**2 - c_term**2)))
    t_event_hr = float(event_minutes) / 60.0
    concentration_mg_cm3 = float(concentration_mg_l) / 1000.0
    if t_event_hr <= t_star:
        absorbed_per_event = (
            2.0 * fraction_absorbed * kp * concentration_mg_cm3
            * math.sqrt(6.0 * tau * t_event_hr / math.pi)
        )
    else:
        absorbed_per_event = (
            fraction_absorbed * kp * concentration_mg_cm3
            * (t_event_hr / (1.0 + b_ratio)
               + 2.0 * tau * (1.0 + 3.0 * b_ratio + 3.0 * b_ratio**2)
               / (1.0 + b_ratio)**2)
        )
    dad = (
        absorbed_per_event * float(events_per_day)
        * float(exposure_duration_years) * float(exposure_frequency_days_year)
        * float(skin_area_cm2) / (float(body_weight_kg) * float(averaging_time_days))
    )
    return {
        "dad_mg_kg_day": dad,
        "da_event_mg_cm2": absorbed_per_event,
        "kp_cm_hour": kp,
        "tau_event_hours": tau,
        "b": b_ratio,
        "t_star_hours": t_star,
        "event_duration_hours": t_event_hr,
        "fraction_absorbed": fraction_absorbed,
        "kp_method": "EPA RAGS Part E Eq. 3.8 estimate",
        "source": EPA_RAGS_PART_E_SOURCE,
    }


def estimate_inorganic_water_dermal_dose(
    chemical_name: str,
    concentration_mg_l: float,
    skin_area_cm2: float,
    body_weight_kg: float,
    exposure_frequency_days_year: float,
    exposure_duration_years: float,
    averaging_time_days: float,
    event_minutes: float = 35.0,
    events_per_day: float = 1.0,
) -> dict:
    """EPA Part E Eq. 3.4 screening estimate for inorganic contaminants."""
    key = chemical_name.lower()
    if "chromium" in key and any(token in key for token in ("hexavalent", "cr(vi)", "+6")):
        kp = EPA_INORGANIC_KP_CM_H["chromium (+6)"]
    elif "chromium" in key and any(token in key for token in ("trivalent", "cr(iii)", "+3")):
        kp = EPA_INORGANIC_KP_CM_H["chromium (+3)"]
    elif "lead" in key:
        kp = EPA_INORGANIC_KP_CM_H["lead"]
    elif "cadmium" in key:
        kp = EPA_INORGANIC_KP_CM_H["cadmium"]
    elif "nickel" in key:
        kp = EPA_INORGANIC_KP_CM_H["nickel"]
    elif "methylmercury" in key or "methyl mercury" in key:
        kp = EPA_INORGANIC_KP_CM_H["methyl mercury"]
    elif "mercury" in key:
        kp = EPA_INORGANIC_KP_CM_H["mercury (+2)"]
    elif "silver" in key:
        kp = EPA_INORGANIC_KP_CM_H["silver"]
    elif "zinc" in key:
        kp = EPA_INORGANIC_KP_CM_H["zinc"]
    else:
        kp = EPA_OTHER_INORGANIC_KP_CM_H
    if body_weight_kg <= 0 or averaging_time_days <= 0:
        raise ValueError("Body weight and averaging time must be greater than zero.")
    if any(float(v) < 0 for v in (concentration_mg_l, skin_area_cm2,
                                  exposure_frequency_days_year,
                                  exposure_duration_years, event_minutes,
                                  events_per_day)):
        raise ValueError("Dermal exposure inputs must be non-negative.")
    # RAGS equations use concentration in mg/cm3 (1 L = 1000 cm3).
    da_event = kp * (float(concentration_mg_l) / 1000.0) * (float(event_minutes) / 60.0)
    dad = (da_event * float(events_per_day) * float(exposure_duration_years)
           * float(exposure_frequency_days_year) * float(skin_area_cm2)
           / (float(body_weight_kg) * float(averaging_time_days)))
    return {
        "dad_mg_kg_day": dad,
        "da_event_mg_cm2": da_event,
        "kp_cm_hour": kp,
        "event_duration_hours": float(event_minutes) / 60.0,
        "kp_method": "EPA RAGS Part E Exhibit 3-1 default",
        "source": EPA_RAGS_PART_E_SOURCE,
    }
