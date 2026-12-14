"""Separate run functions, kept outside the classes.

    single_run(run_number, params, site)   -> one replication
    run_trial(params, site)                -> g.number_of_runs replications
    compare(baseline, intervention, site)  -> both scenarios on the same patients
    run_sites(params)                      -> run_trial for every hospital

`params` is a dict of g attributes to change from their defaults. `site` loads
that hospital's values first (g.site_params); `params` then override them.
"""

import pandas as pd

from .calibration import calibration_table
from .g import SITE_PARAMS, g, site_params
from .model import Model
from .trial import Trial, summarise_runs


def _settings(params, site):
    return {**(site_params(site) if site else {}), **(params or {})}


def single_run(run_number=0, params=None, site=None):
    g.reset()
    g.update(_settings(params, site))
    model = Model(run_number)
    model.run()
    return model.results_df, model.run_summary


def run_trial(params=None, site=None):
    g.reset()
    g.update(_settings(params, site))
    trial = Trial()
    trial.run_trial()
    out = {
        "runs": trial.df_trial_results,
        "summary": trial.summary(),
        "patients": trial.all_patients(),
        "tests": trial.all_tests(),
        "params": g.as_dict(),
    }
    g.reset()
    return out


def compare(baseline=None, intervention=None, site=None):
    """Run both scenarios. Runs are paired (same seeds, same patients), so the
    difference is summarised run by run."""
    base = run_trial(baseline, site)
    intv = run_trial(intervention, site)
    diff = intv["runs"] - base["runs"]
    return {
        "baseline": base,
        "intervention": intv,
        "difference": summarise_runs(diff),
    }


def run_sites(params=None):
    """Run the same scenario at every hospital.

    Returns {"results": {site: run_trial output}, "summary": mean outcomes by
    site, "calibration": the model's TRE-style outputs by site}.
    """
    results = {site: run_trial(params, site) for site in SITE_PARAMS}
    summary = pd.DataFrame({site: r["summary"]["mean"] for site, r in results.items()})
    calibration = pd.concat(
        {site: calibration_table(r["patients"], r["tests"]) for site, r in results.items()},
        names=["site"]).reset_index(level=0)
    return {"results": results, "summary": summary, "calibration": calibration}
