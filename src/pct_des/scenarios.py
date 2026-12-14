"""Scenarios: each hospital as it is now, and changes to how it tests.

    TESTING_KEYS                    the parameters that make up "how a hospital tests"
    presets(site)                   named scenarios for one hospital
    run_scenario(site, changes)     baseline vs scenario, paired, with headline numbers
    sweep(site, coverage, adherence) mean days on antibiotics over a grid

Every scenario starts from the hospital's own values (g.site_params) and is
reported as a change from that baseline. Both arms simulate the same patients
(same seeds), so each run gives a paired difference.
"""

import pandas as pd

from .g import SITES, site_params
from .run import compare, run_trial

SITE_NAMES = {"MRI": "MRI", "NMG": "North Manchester", "WYT": "Wythenshawe"}

# "How a hospital tests": who gets a first PCT within 24 h, when, and repeats.
TESTING_KEYS = [
    "p_pct0_taken", "p_first_pct_before_arrival", "first_pct_cdf",
    "p_repeat_2", "p_repeat_3", "p_repeat_later", "p_repeat_by_band",
]


def testing_of(site):
    """That hospital's testing values (falling back to g defaults if not set)."""
    from .g import g

    values = site_params(site)
    return {k: values.get(k, getattr(g, k)) for k in TESTING_KEYS}


def presets(site):
    """Named scenarios for one hospital: {name: parameter changes}."""
    out = {"This hospital now": {}}
    if site != "MRI":
        out["Test like MRI"] = testing_of("MRI")
    out["Every admission tested (upper bound)"] = {"p_pct0_taken": 1.0}
    return out


def admissions_per_year(site):
    return SITES[site]["mean_per_day"] * 365


def headline(result, site):
    """The numbers that matter, from a compare() result."""
    b = result["baseline"]["summary"]["mean"]
    s = result["intervention"]["summary"]["mean"]
    d = result["difference"]
    days = d.loc["mean_abx_days"]
    per_year = admissions_per_year(site)
    tested_b = 100 * (result["baseline"]["patients"]["n_tests"] > 0).mean()
    tested_s = 100 * (result["intervention"]["patients"]["n_tests"] > 0).mean()
    extra = (tested_s - tested_b) / 100  # extra share of admissions tested
    return {
        "site": site,
        "baseline_mean_abx_days": b["mean_abx_days"],
        "scenario_mean_abx_days": s["mean_abx_days"],
        "change_days_per_admission": days["mean"],
        "change_lower_95": days["lower_95"],
        "change_upper_95": days["upper_95"],
        "abx_days_saved_per_1000": -1000 * days["mean"],
        "abx_days_saved_per_1000_lower_95": -1000 * days["upper_95"],
        "abx_days_saved_per_1000_upper_95": -1000 * days["lower_95"],
        "abx_days_saved_per_year": -per_year * days["mean"],
        "abx_days_saved_per_year_lower_95": -per_year * days["upper_95"],
        "abx_days_saved_per_year_upper_95": -per_year * days["lower_95"],
        "baseline_pct_stopped_by_pct": b["pct_stopped_by_pct"],
        "scenario_pct_stopped_by_pct": s["pct_stopped_by_pct"],
        "baseline_tests_per_100": 100 * b["mean_tests_per_patient"],
        "scenario_tests_per_100": 100 * s["mean_tests_per_patient"],
        "admissions_per_year": per_year,
        "baseline_pct_tested": tested_b,
        "scenario_pct_tested": tested_s,
        "extra_tested_per_year": extra * per_year,
        # Days saved per extra patient tested (NaN if testing does not rise)
        "days_saved_per_extra_tested": -days["mean"] / extra if extra > 0.001 else float("nan"),
    }


def run_scenario(site, changes, params=None):
    """Baseline (the hospital now, plus `params`) vs the same with `changes`.

    `params` applies to both arms (e.g. a sensitivity setting or run count).
    Returns {"result": compare() output, "headline": dict}.
    """
    params = params or {}
    result = compare(params, {**params, **changes}, site=site)
    return {"result": result, "headline": headline(result, site)}


def sweep(site, coverage=(0.0, 0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0),
          adherence=(0.35, 0.5, 0.77), params=None):
    """Mean days on antibiotics for each (% tested within 24 h, stop adherence).

    Coverage changes only the share tested; timing and repeats stay the
    hospital's own. Common random numbers keep the curves smooth: a patient
    tested at 10% coverage is also tested at 30%.
    """
    params = params or {}
    rows = []
    for adh in adherence:
        for cov in coverage:
            r = run_trial({**params, "p_pct0_taken": cov, "stop_adherence": adh,
                           "stop_adherence_early": adh}, site=site)
            m = r["summary"]
            rows.append({"site": site, "coverage": cov, "adherence": adh,
                         "mean_abx_days": m.loc["mean_abx_days", "mean"],
                         "lower_95": m.loc["mean_abx_days", "lower_95"],
                         "upper_95": m.loc["mean_abx_days", "upper_95"],
                         "pct_stopped_by_pct": m.loc["pct_stopped_by_pct", "mean"]})
    return pd.DataFrame(rows)
