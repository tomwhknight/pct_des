"""How each model value was derived: one table for the app and the report."""

import numpy as np
import pandas as pd

from .g import FIRST_PCT_BANDS, HALF_LIFE, TIME_TO_FIRST_PCT, g, site_params
from .scenarios import SITE_NAMES


def derivation_table():
    d = g.as_dict()
    sp = {s: {**d, **site_params(s)} for s in SITE_NAMES}
    short = {"MRI": "MRI", "WYT": "WYT", "NMG": "NMGH"}

    def by_site(fmt):
        return " · ".join(f"{short[s]} {fmt(sp[s], s)}" for s in ("MRI", "WYT", "NMG"))
    bands = np.array([FIRST_PCT_BANDS[s] for s in SITE_NAMES], dtype=float)
    rows = [
        ("Admissions", "Admissions on antibiotics per day",
         by_site(lambda v, s: f"{v['mean_arrivals_per_day']:.1f}"),
         "Routine data: adults admitted through ED with antibiotics started in ED, ~1,100 days per site",
         "Routine data"),
        ("Admissions", "Busier and quieter hours and days",
         "Weekly pattern, busiest around midday",
         "Hourly ED arrivals by weekday at Wythenshawe (from an earlier emergency care model), used as a "
         "shape only and scaled to each hospital's admissions. Same shape for all three hospitals",
         "Routine data (proxy)"),
        ("Testing", "Admissions with a PCT within 24 h",
         by_site(lambda v, s: f"{100 * v['p_pct0_taken']:.1f}%"),
         "Routine data, ward care before any ICU stay. First tests after 24 h are left out: they are "
         "more likely to be reactive tests than tests to guide the course",
         "Routine data"),
        ("Testing", "Time from arrival to first PCT",
         by_site(lambda v, s: f"median {TIME_TO_FIRST_PCT[s]['p50']:.0f} h (all tests)"),
         "Routine data percentiles, limited to first tests within 24 h; 15% sampled before the recorded "
         "arrival at MRI and Wythenshawe",
         "Routine data"),
        ("Testing", "Chance of another test (after 1st / 2nd / 3rd+)",
         by_site(lambda v, s: "/".join(f"{100 * v[k]:.0f}" for k in ("p_repeat_2", "p_repeat_3", "p_repeat_later")) + "%"),
         "Routine data, whole stay before ICU. In the model testing stops when antibiotics stop",
         "Routine data"),
        ("Testing", "When repeat tests are taken",
         f"Morning blood round, {d['blood_round_hour']:02d}:00, at least {d['min_hours_between_tests']:.0f} h apart",
         "Assumption", "Assumption"),
        ("Testing", "Lab turnaround", f"median {d['lab_tat_median_min']:.0f} min",
         "Assumption (rarely matters: results are back before the next ward round)", "Assumption"),
        ("PCT values", "First PCT, by band (<0.25 / 0.25-0.5 / 0.5-2 / 2+ ug/L)",
         " / ".join(f"{x:.0f}" for x in 100 * bands.sum(0) / bands.sum()) + "% (pooled)",
         f"Model calibrated so its first tests match routine data: {100 * d['p_low_pct']:.0f}% of patients "
         "have a low PCT from the start; the rest have a raised peak with a long tail (median ~1.9 ug/L "
         "among those >= 0.5). Shared by all hospitals",
         "Routine data (calibrated)"),
        ("PCT values", "How fast PCT falls in patients who respond",
         f"half-life median {d['responder_half_life_median_h']:.0f} h",
         f"Calibrated to MRI routine data (n = {HALF_LIFE['n']}; observed median {HALF_LIFE['p50']} h in "
         "patients falling >20% at 12-48 h; that filter hides slow fallers). Literature: ~24 h",
         "Routine data (calibrated)"),
        ("PCT values", "Patients whose PCT does not fall / still rising at arrival",
         f"{100 * d['p_nonresponder']:.0f}% / {100 * d['p_pre_peak']:.0f}% of those with a raised PCT",
         "Assumption", "Assumption"),
        ("Decisions", "Stop rule",
         f"PCT < {d['pct_stop_threshold']} ug/L (or 0.5), or a fall of {100 * d['pct_stop_fall_frac']:.0f}% from peak",
         "Algorithms used in ward trials of PCT-guided stopping", "Literature"),
        ("Decisions", "When decisions are made",
         f"Daily ward round {d['ward_round_start_hour']:02d}:00-{d['ward_round_end_hour']:02d}:00",
         "Assumption: a result only counts at a ward round after it is reported", "Assumption"),
        ("Decisions", "Stop advice acted on",
         f"{100 * d['stop_adherence']:.0f}% (range 35-77%)",
         "Ward trials in a systematic review. Includes advice that was not seen", "Literature"),
        ("Decisions", "Continue advice followed", "100%",
         "Clinicians rarely stop early against PCT advice", "Literature / assumption"),
        ("Antibiotics", "Usual course if PCT does not stop it",
         f"median {d['usual_duration_median_days']:.0f} days (longer if PCT stays high, shorter if low)",
         "PRONTO trial (ED, any antibiotic, median 5 days). No course-length data in the routine data; "
         "the largest source of uncertainty", "Literature"),
        ("Antibiotics", "Arrival to first dose", f"median {d['abx_first_dose_median_min']:.0f} min",
         "PRONTO trial", "Literature"),
    ]
    return pd.DataFrame(rows, columns=["Area", "What", "Value", "How it was derived", "Source"])
