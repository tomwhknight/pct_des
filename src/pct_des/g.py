"""Global parameters (the HSMA `g` class).

`g` is never instantiated: code reads `g.attribute` directly. Every value here
is a placeholder or a literature/borrowed value until routine data from the TRE
replaces it. The source and setting of each value is recorded in PARAM_INFO
below, which also drives docs/parameters.md and the app's parameter table.

Time units inside the model are MINUTES from t=0 (Monday 00:00). Parameters are
given in the unit named in their suffix (_h, _min, _days) and converted where used.
"""


class g:
    # --- Simulation controls ---
    master_seed = 42
    number_of_runs = 10
    arrival_window_days = 28  # patients arrive during this window
    sim_duration_days = 60  # model keeps running so every course can finish

    # --- Arrivals ---
    site = "WYT"  # MRI, NMG or WYT; sets the arrival profile file used
    mean_arrivals_per_day = 29.6  # admissions on antibiotics; see SITES
    # "day_hour": busier and quieter hours from data/arrival_profile_<site>.csv (WYT's
    # file if the site has none), scaled so the average is mean_arrivals_per_day.
    # "constant": same rate at every hour.
    arrival_pattern = "day_hour"

    # --- PCT biology: curve types ---
    p_low_pct = 0.60  # "low from the start"
    p_nonresponder = 0.20  # of the high-PCT patients
    p_pre_peak = 0.30  # of the high-PCT patients, still rising at arrival

    # --- PCT biology: values ---
    low_pct_median = 0.10  # ug/L, low group (kept below 0.5)
    low_pct_sigma = 0.70  # SD of log(value)
    high_pct_median = 2.5  # ug/L, peak value for high group (kept >= 0.5)
    high_pct_sigma = 1.30
    responder_half_life_median_h = 24.0
    responder_half_life_sigma = 0.35
    nonresponder_daily_change = 0.0  # 0 = flat, 0.1 = rises 10%/day
    pre_peak_hours_min = 6.0
    pre_peak_hours_max = 24.0
    pre_peak_start_frac = 0.5  # value at arrival as a fraction of the peak
    pct_floor = 0.05  # ug/L, lowest value a curve falls to
    pct_assay_cv = 0.10  # measurement noise

    # --- Antibiotics: usual care ---
    abx_first_dose_median_min = 60.0  # arrival to first dose
    abx_first_dose_sigma = 0.6
    usual_duration_median_days = 5.0  # course ends here if PCT hasn't stopped it
    usual_duration_sigma = 0.5
    usual_duration_mult_low = 0.8
    usual_duration_mult_responder = 1.0
    usual_duration_mult_nonresponder = 1.5
    max_duration_days = 14.0

    # --- PCT testing ---
    pct_available = True  # False = no-PCT reference arm
    p_pct0_taken = 0.95
    first_pct_median_h = 2.0  # arrival to admission PCT sample
    first_pct_sigma = 0.8
    p_repeat_2 = 0.50  # P(2nd test | 1st)
    p_repeat_3 = 0.40  # P(3rd test | 2nd)
    p_repeat_later = 0.30  # P(next test | 3rd or later)
    max_pct_tests = 7
    min_hours_between_tests = 12.0
    blood_round_hour = 7  # repeats are drawn on the morning blood round
    lab_tat_median_min = 90.0
    lab_tat_sigma = 0.5

    # --- PCT stop rule ---
    pct_stop_threshold = 0.25  # ug/L; app toggles 0.25 / 0.5
    pct_stop_fall_frac = 0.80  # or a fall of this fraction from the observed peak

    # --- Reviews ---
    min_hours_to_first_review = 4.0
    ward_round_start_hour = 9
    ward_round_end_hour = 12

    # --- Behaviour ---
    p_result_seen = 0.64  # result looked at, per review
    stop_adherence = 0.50  # act on stop advice
    stop_adherence_early = 0.50  # used instead while the course is younger than early_period_h
    early_period_h = 48.0
    # Continue advice is always followed (adherence 100%): nobody stops early
    # against PCT; the course still ends at the usual length.

    @classmethod
    def reset(cls):
        """Restore every parameter to its default."""
        for name, value in _DEFAULTS.items():
            setattr(cls, name, value)

    @classmethod
    def update(cls, params: dict | None):
        """Set several parameters at once (used by the run function and app)."""
        for name, value in (params or {}).items():
            if name not in _DEFAULTS:
                raise KeyError(f"Unknown parameter: {name}")
            setattr(cls, name, value)

    @classmethod
    def as_dict(cls) -> dict:
        return {name: getattr(cls, name) for name in _DEFAULTS}


# Admissions on antibiotics per day, by site (routine data). Not a g parameter:
# the app uses it to fill in mean_arrivals_per_day when a site is chosen.
SITES = {
    "MRI": {"mean_per_day": 26.0, "sd_per_day": 5.5},
    "NMG": {"mean_per_day": 19.7, "sd_per_day": 4.6},
    "WYT": {"mean_per_day": 29.6, "sd_per_day": 6.1},
}


_DEFAULTS = {
    k: v for k, v in vars(g).items()
    if not k.startswith("_") and not isinstance(v, classmethod)
}


# Source: E = empirical (your data), L = literature, A = assumption.
# Setting: where the number comes from. "TRE" = to be replaced from routine data.
# lever = changes between scenarios in the app (otherwise shared by both arms).
PARAM_INFO = {
    "site": ("Arrivals", "-", "-", "-", "MRI, NMG or WYT", False),
    "mean_arrivals_per_day": ("Arrivals", "patients/day", "E", "Admissions",
                              "Admissions on antibiotics per day (routine data): WYT 29.6 (SD 6.1), "
                              "MRI 26.0 (5.5), NMG 19.7 (4.6)", False),
    "arrival_pattern": ("Arrivals", "-", "E", "ED",
                        "Shape only: hourly ED arrivals by weekday at WYT, from the emergency care DES "
                        "(data/arrival_profile_WYT.csv). All ED attendances, not only admissions; "
                        "also used for MRI and NMG until their own profiles exist", False),
    "p_low_pct": ("PCT biology", "proportion", "E", "ED", "PRONTO Table s14: ~60% <0.5 ug/L. TRE item 9", False),
    "p_nonresponder": ("PCT biology", "proportion", "A", "-", "TRE item 11; Meisner 2002", False),
    "p_pre_peak": ("PCT biology", "proportion", "A", "-", "TRE item 13", False),
    "low_pct_median": ("PCT biology", "ug/L", "A", "-", "TRE item 9", False),
    "low_pct_sigma": ("PCT biology", "SD log", "A", "-", "TRE item 9", False),
    "high_pct_median": ("PCT biology", "ug/L", "E", "ED", "Fitted to PRONTO bands 0.5-1.9 / >=2. TRE item 10", False),
    "high_pct_sigma": ("PCT biology", "SD log", "E", "ED", "As above", False),
    "responder_half_life_median_h": ("PCT biology", "hours", "L", "-", "Meisner 2002 (~24 h). TRE item 12", False),
    "responder_half_life_sigma": ("PCT biology", "SD log", "A", "-", "TRE item 12", False),
    "nonresponder_daily_change": ("PCT biology", "fraction/day", "A", "-", "", False),
    "pre_peak_hours_min": ("PCT biology", "hours", "L", "-", "PCT peaks 12-24 h after insult", False),
    "pre_peak_hours_max": ("PCT biology", "hours", "L", "-", "As above", False),
    "pre_peak_start_frac": ("PCT biology", "fraction", "A", "-", "", False),
    "pct_floor": ("PCT biology", "ug/L", "A", "-", "", False),
    "pct_assay_cv": ("PCT biology", "CV", "A", "-", "Assay documentation", False),
    "abx_first_dose_median_min": ("Antibiotics", "minutes", "E", "ED", "PRONTO Table s19 (prescribed to given 27 min, plus assessment)", False),
    "abx_first_dose_sigma": ("Antibiotics", "SD log", "A", "-", "", False),
    "usual_duration_median_days": ("Antibiotics", "days", "E", "ED", "PRONTO Table 4: any antibiotic median 5 days", False),
    "usual_duration_sigma": ("Antibiotics", "SD log", "A", "-", "", False),
    "usual_duration_mult_low": ("Antibiotics", "multiplier", "A", "-", "Links usual course to curve type", False),
    "usual_duration_mult_responder": ("Antibiotics", "multiplier", "A", "-", "", False),
    "usual_duration_mult_nonresponder": ("Antibiotics", "multiplier", "A", "-", "", False),
    "max_duration_days": ("Antibiotics", "days", "A", "-", "", False),
    "pct_available": ("Testing", "on/off", "-", "-", "Off = no-PCT reference", True),
    "p_pct0_taken": ("Testing", "proportion", "E", "ED", "PRONTO Table 2: 94.8%. TRE item 3", True),
    "first_pct_median_h": ("Testing", "hours", "A", "-", "TRE item 2", False),
    "first_pct_sigma": ("Testing", "SD log", "A", "-", "TRE item 2", False),
    "p_repeat_2": ("Testing", "proportion", "A", "-", "TRE item 4", True),
    "p_repeat_3": ("Testing", "proportion", "A", "-", "TRE item 4", True),
    "p_repeat_later": ("Testing", "proportion", "A", "-", "TRE item 4", True),
    "max_pct_tests": ("Testing", "count", "A", "-", "", True),
    "min_hours_between_tests": ("Testing", "hours", "A", "-", "TRE item 6", True),
    "blood_round_hour": ("Testing", "hour of day", "A", "-", "TRE item 7", False),
    "lab_tat_median_min": ("Testing", "minutes", "A", "-", "TRE item 8", True),
    "lab_tat_sigma": ("Testing", "SD log", "A", "-", "TRE item 8", False),
    "pct_stop_threshold": ("Stop rule", "ug/L", "L", "Ward/ICU", "0.25 (ward trials, e.g. ProHOSP) or 0.5 (ICU trials)", True),
    "pct_stop_fall_frac": ("Stop rule", "fraction", "L", "Ward/ICU", ">=80% fall from peak", True),
    "min_hours_to_first_review": ("Reviews", "hours", "A", "-", "PRONTO: senior review median 3 h", False),
    "ward_round_start_hour": ("Reviews", "hour of day", "A", "-", "", False),
    "ward_round_end_hour": ("Reviews", "hour of day", "A", "-", "", False),
    "p_result_seen": ("Behaviour", "proportion", "L", "ED", "PRONTO Table 2: 63.5% seen", True),
    "stop_adherence": ("Behaviour", "proportion", "L", "Ward", "Base case 50%; ward trials 35-77% (Airtable)", True),
    "stop_adherence_early": ("Behaviour", "proportion", "L", "ICU", "ADAPT-Sepsis: lower adherence to early stop advice", True),
    "early_period_h": ("Behaviour", "hours", "A", "-", "", True),
    "master_seed": ("Simulation", "-", "-", "-", "", False),
    "number_of_runs": ("Simulation", "-", "-", "-", "", False),
    "arrival_window_days": ("Simulation", "days", "-", "-", "", False),
    "sim_duration_days": ("Simulation", "days", "-", "-", "", False),
}

_missing = set(_DEFAULTS) - set(PARAM_INFO)
assert not _missing, f"PARAM_INFO missing: {_missing}"


def parameter_table():
    """One row per parameter with its default value and source tags."""
    import pandas as pd

    rows = []
    for name, (group, unit, source, setting, note, lever) in PARAM_INFO.items():
        rows.append({
            "Group": group, "Parameter": name, "Default": _DEFAULTS[name],
            "Unit": unit, "Source": source, "Setting": setting,
            "Scenario lever": "yes" if lever else "", "Notes / where to refine": note,
        })
    return pd.DataFrame(rows)
