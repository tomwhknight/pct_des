"""Separate run functions, kept outside the classes.

    single_run(run_number, params)   -> one replication
    run_trial(params)                -> g.number_of_runs replications
    compare(baseline, intervention)  -> both scenarios on the same patients

`params` is a dict of g attributes to change from their defaults.
"""

from .g import g
from .model import Model
from .trial import Trial, summarise_runs


def single_run(run_number=0, params=None):
    g.reset()
    g.update(params)
    model = Model(run_number)
    model.run()
    return model.results_df, model.run_summary


def run_trial(params=None):
    g.reset()
    g.update(params)
    trial = Trial()
    trial.run_trial()
    out = {
        "runs": trial.df_trial_results,
        "summary": trial.summary(),
        "patients": trial.all_patients(),
        "params": g.as_dict(),
    }
    g.reset()
    return out


def compare(baseline=None, intervention=None):
    """Run both scenarios. Runs are paired (same seeds, same patients), so the
    difference is summarised run by run."""
    base = run_trial(baseline)
    intv = run_trial(intervention)
    diff = intv["runs"] - base["runs"]
    return {
        "baseline": base,
        "intervention": intv,
        "difference": summarise_runs(diff),
    }
