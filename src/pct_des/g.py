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
    # Use site_params(site) (below) to load a hospital's values; setting `site`
    # alone only changes which arrival profile file is read.
    site = "WYT"  # MRI, NMG or WYT
    mean_arrivals_per_day = 29.6  # admissions on antibiotics; see SITES
    # "day_hour": busier and quieter hours from data/arrival_profile_<site>.csv (WYT's
    # file if the site has none), scaled so the average is mean_arrivals_per_day.
    # "constant": same rate at every hour.
    arrival_pattern = "day_hour"

    # --- PCT biology: curve types ---
    p_low_pct = 0.70  # "low from the start"; calibrated to TRE item 09
    p_nonresponder = 0.20  # of the high-PCT patients
    p_pre_peak = 0.30  # of the high-PCT patients, still rising at arrival

    # --- PCT biology: values ---
    low_pct_median = 0.16  # ug/L, low group (kept below 0.5); TRE item 09
    low_pct_sigma = 0.70  # SD of log(value)
    # Peak value for the high group, a lognormal kept >= 0.5. Shape parameters
    # of the truncated distribution (simulated first PCT >= 0.5 has median ~1.9),
    # calibrated to TRE items 09 and 10.
    high_pct_median = 1.2  # ug/L
    high_pct_sigma = 2.0
    # Calibrated so the simulated TRE item 12 (falling >20% at 12-48 h) matches
    # the data (median 34.8 h); that selection hides slow fallers.
    responder_half_life_median_h = 40.0
    responder_half_life_sigma = 0.45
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
    p_pct0_taken = 0.95  # admissions with any PCT (TRE item 00/03)
    p_first_pct_before_arrival = 0.0  # sampled before ED arrival: taken at t0 (TRE item 02)
    first_pct_median_h = 2.0  # arrival to first PCT, if after arrival
    first_pct_sigma = 0.8
    # Optional: time to first PCT as cumulative points [(hours, share), ...]
    # ending at share 1.0; sampled by linear interpolation. Replaces the
    # lognormal above when set (per site from TRE item 02; see SITE_PARAMS).
    first_pct_cdf = None
    p_repeat_2 = 0.50  # P(2nd test | 1st)
    p_repeat_3 = 0.40  # P(3rd test | 2nd)
    p_repeat_later = 0.30  # P(next test | 3rd or later)
    # Optional: repeat probabilities by first-PCT band (TRE item 05), e.g.
    # {"<0.25": (p2, p3, p_later), "0.25-0.5": (...), "0.5-2": (...), "2+": (...)}.
    # None = use p_repeat_2/3/later for everyone.
    p_repeat_by_band = None
    max_pct_tests = 7
    # When repeats happen:
    #   "blood_round": next morning blood round at least min_hours_between_tests later
    #   "gap": a gap drawn from a lognormal (TRE item 06), at any hour
    repeat_timing = "blood_round"
    min_hours_between_tests = 12.0
    blood_round_hour = 7
    test_gap_median_h = 24.0
    test_gap_sigma = 0.5
    # Lab turnaround, collected to reported (TRE item 08); night = 22:00-06:00
    lab_tat_median_min = 90.0
    lab_tat_sigma = 0.5
    lab_tat_median_min_night = 90.0
    lab_tat_sigma_night = 0.5

    # --- PCT stop rule ---
    pct_stop_threshold = 0.25  # ug/L; app toggles 0.25 / 0.5
    pct_stop_fall_frac = 0.80  # or a fall of this fraction from the observed peak

    # --- Reviews ---
    min_hours_to_first_review = 4.0
    ward_round_start_hour = 9
    ward_round_end_hour = 12

    # --- Behaviour ---
    # Result looked at, per review. 1.0 in the base case: trial adherence figures
    # (stop_adherence) already include advice that was missed, so applying
    # PRONTO's 64% as well would count it twice. Kept as a lever for
    # result-visibility scenarios (e.g. alerts).
    p_result_seen = 1.0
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


# ----------------------------------------------------------------------
# Hospitals
# ----------------------------------------------------------------------
# Admissions on antibiotics per day, by site (routine data).
SITES = {
    "MRI": {"mean_per_day": 26.0, "sd_per_day": 5.5},
    "NMG": {"mean_per_day": 19.7, "sd_per_day": 4.6},
    "WYT": {"mean_per_day": 29.6, "sd_per_day": 6.1},
}

# Parameters that differ by hospital: how each one works (arrivals, testing,
# lab). PCT biology and clinician behaviour are shared by all sites (biology
# pooled across sites; behaviour from the literature).
SITE_SPECIFIC = [
    "mean_arrivals_per_day",
    "p_pct0_taken", "p_first_pct_before_arrival", "first_pct_median_h", "first_pct_sigma",
    "first_pct_cdf",
    "p_repeat_2", "p_repeat_3", "p_repeat_later", "p_repeat_by_band",
    "test_gap_median_h", "test_gap_sigma", "blood_round_hour",
    "lab_tat_median_min", "lab_tat_sigma", "lab_tat_median_min_night", "lab_tat_sigma_night",
]

# TRE item 00 (counts), routine data, ~1,100 days per site. PCT tests and
# tested admissions count ward care only, before any ICU stay: the setting
# this model represents. All admissions are the denominator.
SITE_COUNTS = {
    "MRI": {"admissions": 28595, "pct_tests": 14071, "admissions_with_pct": 8130},
    "NMG": {"admissions": 21652, "pct_tests": 1796, "admissions_with_pct": 1356},
    "WYT": {"admissions": 32480, "pct_tests": 5803, "admissions_with_pct": 3783},
}

# All PCT tests including ICU and after ICU, and the share in each phase (%).
# For context only; not used by the model.
SITE_TESTS_ALL_PHASES = {
    "MRI": {"tests": 24388, "before_icu": 57.7, "in_icu": 26.1, "after_icu": 16.2},
    "NMG": {"tests": 4341, "before_icu": 41.4, "in_icu": 44.4, "after_icu": 14.0},
    "WYT": {"tests": None, "before_icu": 80.0, "in_icu": 11.4, "after_icu": 8.1},  # ~7,250 implied
}

# TRE item 03: share of all admissions with a first PCT within 24 h of arrival.
# Used as the testing rate: the model's first test is an early, admission test.
# About half of first tests come later in the stay (any PCT before ICU: MRI
# 28.4%, NMG 6.3%, WYT 11.6%); those are left out of the base case.
FIRST_PCT_WITHIN_24H = {"MRI": 0.153, "NMG": 0.018, "WYT": 0.053}

# TRE item 02: hours from arrival to first PCT, all tested admissions, whole
# stay (tests up to 2 h before arrival set to 0). NMG before-arrival share not
# given; assumed 0 (its p10 is 2.6 h). The lognormal fits describe the data
# poorly (an ED peak plus later tests), so the percentiles are used.
TIME_TO_FIRST_PCT = {
    "MRI": {"percent_before_arrival": 15, "meanlog": 1.7, "sdlog": 3.3, "p10": 0.02, "p25": 0.54, "p50": 18.2, "p75": 79.6, "p90": 190},
    "NMG": {"percent_before_arrival": 0, "meanlog": 3.7, "sdlog": 2.3, "p10": 2.6, "p25": 20.05, "p50": 67.7, "p75": 189, "p90": 403},
    "WYT": {"percent_before_arrival": 15, "meanlog": 2.2, "sdlog": 3.4, "p10": 0.02, "p25": 0.77, "p50": 38.8, "p75": 148, "p90": 348},
}


def first_pct_cdf_within_24h(site):
    """Time to first PCT among those tested within 24 h, as cumulative points.

    Share of tested patients whose first PCT is within 24 h = (within-24 h rate)
    / (any PCT before ICU rate); percentiles below 24 h are rescaled by it.
    """
    counts = SITE_COUNTS[site]
    w = FIRST_PCT_WITHIN_24H[site] / (counts["admissions_with_pct"] / counts["admissions"])
    # Tests before arrival sit at 0 h: a step at the start.
    at_zero = TIME_TO_FIRST_PCT[site]["percent_before_arrival"] / 100 / w
    points = [(0.0, 0.0), (0.0, at_zero)] if at_zero > 0 else [(0.0, 0.0)]
    for q in (10, 25, 50, 75, 90):
        hours = TIME_TO_FIRST_PCT[site][f"p{q}"]
        if hours < 24 and at_zero < q / 100 / w < 1:
            points.append((hours, (q / 100) / w))
    points.append((24.0, 1.0))
    return points

# TRE item 04: P(another test), all tested admissions, whole stay before ICU.
# Check: implied tests per tested patient 1.66 / 1.29 / 1.48 vs observed
# 1.73 / 1.32 / 1.53 (item 00).
REPEAT_TESTING = {
    "MRI": {"p_repeat_2": 0.34, "p_repeat_3": 0.45, "p_repeat_later": 0.52},
    "NMG": {"p_repeat_2": 0.18, "p_repeat_3": 0.34, "p_repeat_later": 0.45},
    "WYT": {"p_repeat_2": 0.27, "p_repeat_3": 0.38, "p_repeat_later": 0.51},
}

# TRE item 09: % of first PCTs by band (<0.25, 0.25-0.5, 0.5-2, 2+), all tested
# admissions before ICU. Biology is shared, so the model is calibrated to the
# pooled values (weighted by tested admissions): 51.4 / 15.1 / 17.6 / 15.9.
FIRST_PCT_BANDS = {
    "MRI": (51, 14, 18, 16),
    "NMG": (45, 17, 17, 18),
    "WYT": (52, 16, 16, 14),
}

# TRE item 10: first PCT among those >= 0.5 (ug/L).
FIRST_PCT_RAISED = {
    "MRI": {"meanlog": 1.0, "sdlog": 1.4, "p10": 0.61, "p25": 0.86, "p50": 1.8, "p75": 7.24, "p90": 29},
    "NMG": {"meanlog": 1.0, "sdlog": 1.4, "p10": 0.59, "p25": 0.84, "p50": 2.22, "p75": 7.22, "p90": 25.0},
    "WYT": {"meanlog": 0.96, "sdlog": 1.39, "p10": 0.59, "p25": 0.80, "p50": 1.73, "p75": 5.06, "p90": 23},
}

# TRE item 12: half-life (h) in patients with first PCT >= 0.5 whose PCT fell
# >20% at 12-48 h. MRI only (n = 244); NMG and WYT suppressed (too few). Used
# for all sites, as biology is shared.
HALF_LIFE = {"n": 244, "p10": 21, "p25": 26.5, "p50": 34.8, "p75": 49, "p90": 69.8}

# Values per site, added as the TRE outputs arrive. Anything not listed falls
# back to the g default.
SITE_PARAMS = {
    site: {
        "mean_arrivals_per_day": info["mean_per_day"],
        "p_pct0_taken": FIRST_PCT_WITHIN_24H[site],
        "first_pct_cdf": first_pct_cdf_within_24h(site),
        **REPEAT_TESTING[site],
    }
    for site, info in SITES.items()
}


def site_params(site):
    """The g values for one hospital, as a dict for g.update() or run_trial()."""
    if site not in SITE_PARAMS:
        raise KeyError(f"Unknown site {site!r}; choose from {list(SITE_PARAMS)}")
    unknown = set(SITE_PARAMS[site]) - set(SITE_SPECIFIC)
    if unknown:
        raise KeyError(f"Not site-specific parameters: {unknown}")
    return {"site": site, **SITE_PARAMS[site]}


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
    "p_low_pct": ("PCT biology", "proportion", "E", "Admissions",
                  "Calibrated so simulated first-PCT bands match TRE item 09 (pooled 51/15/18/16%)", False),
    "p_nonresponder": ("PCT biology", "proportion", "A", "-", "TRE item 11; Meisner 2002", False),
    "p_pre_peak": ("PCT biology", "proportion", "A", "-", "TRE item 13", False),
    "low_pct_median": ("PCT biology", "ug/L", "E", "Admissions", "Fitted: P(<0.25 | <0.5) = 77% (TRE item 09)", False),
    "low_pct_sigma": ("PCT biology", "SD log", "A", "-", "Not identifiable from bands; % below detection would help", False),
    "high_pct_median": ("PCT biology", "ug/L", "E", "Admissions",
                        "Calibrated to TRE items 09-10; simulated first PCT >= 0.5: median 1.9, p90 23 "
                        "(data ~1.85, ~26)", False),
    "high_pct_sigma": ("PCT biology", "SD log", "E", "Admissions", "As above: long tail", False),
    "responder_half_life_median_h": ("PCT biology", "hours", "E", "Admissions",
                                     "Calibrated to TRE item 12, MRI only (n 244; p10-p90 21, 26.5, 34.8, 49, 69.8 h); "
                                     "simulated item 12: 19.7, 25.6, 34.1, 44.4, 63.0. Literature ~24 h (Meisner 2002)", False),
    "responder_half_life_sigma": ("PCT biology", "SD log", "E", "Admissions", "As above", False),
    "nonresponder_daily_change": ("PCT biology", "fraction/day", "A", "-", "", False),
    "pre_peak_hours_min": ("PCT biology", "hours", "L", "-", "PCT peaks 12-24 h after insult", False),
    "pre_peak_hours_max": ("PCT biology", "hours", "L", "-", "As above", False),
    "pre_peak_start_frac": ("PCT biology", "fraction", "A", "-", "", False),
    "pct_floor": ("PCT biology", "ug/L", "A", "-", "", False),
    "pct_assay_cv": ("PCT biology", "CV", "A", "-", "Assay documentation", False),
    "abx_first_dose_median_min": ("Antibiotics", "minutes", "E", "ED", "PRONTO Table s19 (prescribed to given 27 min, plus assessment)", False),
    "abx_first_dose_sigma": ("Antibiotics", "SD log", "A", "-", "", False),
    "usual_duration_median_days": ("Antibiotics", "days", "L", "ED",
                                   "PRONTO Table 4: any antibiotic median 5 days (IQR 1-9). No course-length "
                                   "data in the TRE; sensitivity range 3-7 days", False),
    "usual_duration_sigma": ("Antibiotics", "SD log", "A", "-", "", False),
    "usual_duration_mult_low": ("Antibiotics", "multiplier", "A", "-", "Links usual course to curve type", False),
    "usual_duration_mult_responder": ("Antibiotics", "multiplier", "A", "-", "", False),
    "usual_duration_mult_nonresponder": ("Antibiotics", "multiplier", "A", "-", "", False),
    "max_duration_days": ("Antibiotics", "days", "A", "-", "", False),
    "pct_available": ("Testing", "on/off", "-", "-", "Off = no-PCT reference", True),
    "p_pct0_taken": ("Testing", "proportion", "E", "Admissions",
                     "Default: PRONTO trial 94.8%. Per site, TRE item 03 (first PCT within 24 h): "
                     "MRI 15.3%, NMG 1.8%, WYT 5.3%. Any PCT before ICU: 28.4%, 6.3%, 11.6%", True),
    "p_first_pct_before_arrival": ("Testing", "proportion", "A", "-", "TRE item 2 (percent_before_arrival)", False),
    "first_pct_median_h": ("Testing", "hours", "A", "-", "TRE item 2", False),
    "first_pct_sigma": ("Testing", "SD log", "A", "-", "TRE item 2", False),
    "first_pct_cdf": ("Testing", "points", "E", "Admissions",
                      "Per site: TRE item 2 percentiles, limited to first PCT within 24 h. "
                      "Median ~1.9 h MRI, ~0.7 h WYT, ~7.6 h NMG", False),
    "p_repeat_2": ("Testing", "proportion", "E", "Admissions", "Per site, TRE item 4 (whole stay): MRI 34%, NMG 18%, WYT 27%", True),
    "p_repeat_3": ("Testing", "proportion", "E", "Admissions", "Per site, TRE item 4 (whole stay): MRI 45%, NMG 34%, WYT 38%", True),
    "p_repeat_later": ("Testing", "proportion", "E", "Admissions", "Per site, TRE item 4 (whole stay): MRI 52%, NMG 45%, WYT 51%", True),
    "p_repeat_by_band": ("Testing", "dict", "A", "-", "TRE item 5; None = same for all bands", False),
    "max_pct_tests": ("Testing", "count", "A", "-", "", True),
    "repeat_timing": ("Testing", "-", "A", "-", "blood_round or gap; TRE items 6-7 decide", False),
    "min_hours_between_tests": ("Testing", "hours", "A", "-", "Used with blood_round timing", True),
    "test_gap_median_h": ("Testing", "hours", "A", "-", "Used with gap timing. TRE item 6", False),
    "test_gap_sigma": ("Testing", "SD log", "A", "-", "TRE item 6", False),
    "blood_round_hour": ("Testing", "hour of day", "A", "-", "TRE item 7", False),
    "lab_tat_median_min": ("Testing", "minutes", "A", "-", "TRE item 8 (daytime)", True),
    "lab_tat_sigma": ("Testing", "SD log", "A", "-", "TRE item 8 (daytime)", False),
    "lab_tat_median_min_night": ("Testing", "minutes", "A", "-", "TRE item 8 (22:00-06:00)", False),
    "lab_tat_sigma_night": ("Testing", "SD log", "A", "-", "TRE item 8 (22:00-06:00)", False),
    "pct_stop_threshold": ("Stop rule", "ug/L", "L", "Ward/ICU", "0.25 (ward trials, e.g. ProHOSP) or 0.5 (ICU trials)", True),
    "pct_stop_fall_frac": ("Stop rule", "fraction", "L", "Ward/ICU", ">=80% fall from peak", True),
    "min_hours_to_first_review": ("Reviews", "hours", "A", "-", "PRONTO: senior review median 3 h", False),
    "ward_round_start_hour": ("Reviews", "hour of day", "A", "-", "", False),
    "ward_round_end_hour": ("Reviews", "hour of day", "A", "-", "", False),
    "p_result_seen": ("Behaviour", "proportion", "A", "-",
                      "1.0: already inside stop_adherence (trial adherence counts missed advice). "
                      "PRONTO's 63.5% seen was early, in ED, not at ward reviews, so not applied; "
                      "kept as a lever for visibility scenarios", True),
    "stop_adherence": ("Behaviour", "proportion", "L", "Ward",
                       "Base case 50%; ward trials 35-77% (Airtable). Share of stop advice acted on, "
                       "including advice not seen", True),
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
            "Group": group, "Parameter": name, "Default": str(_DEFAULTS[name]),
            "Unit": unit, "Source": source, "Setting": setting,
            "Scenario lever": "yes" if lever else "", "Notes / where to refine": note,
        })
    return pd.DataFrame(rows)
