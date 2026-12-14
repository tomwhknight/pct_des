"""The HSMA `Trial` class: runs the model g.number_of_runs times."""

import numpy as np
import pandas as pd

from .g import g
from .model import Model


class Trial:
    def __init__(self):
        self.df_trial_results = pd.DataFrame()
        self.df_trial_results.index.name = "Run Number"
        self.patient_results = []
        self.test_results = []

    def run_trial(self):
        rows = {}
        for run in range(g.number_of_runs):
            model = Model(run)
            model.run()
            rows[run] = model.run_summary
            self.patient_results.append(model.results_df.reset_index())
            self.test_results.append(model.tests_df)
        self.df_trial_results = pd.DataFrame.from_dict(rows, orient="index")
        self.df_trial_results.index.name = "Run Number"
        return self.df_trial_results

    def summary(self):
        """Mean across runs with a 95% confidence interval."""
        return summarise_runs(self.df_trial_results)

    def print_trial_results(self):
        print(self.summary().round(2))

    def all_patients(self):
        return pd.concat(self.patient_results, ignore_index=True)

    def all_tests(self):
        """One row per PCT test, all runs."""
        return pd.concat(self.test_results, ignore_index=True)


def summarise_runs(df_runs):
    n = len(df_runs)
    mean = df_runs.mean()
    sd = df_runs.std(ddof=1) if n > 1 else df_runs.mean() * np.nan
    half = _t95(n) * sd / np.sqrt(n) if n > 1 else sd
    return pd.DataFrame({"mean": mean, "lower_95": mean - half, "upper_95": mean + half, "sd": sd})


def _t95(n):
    """Two-sided 95% t critical value for n-1 degrees of freedom."""
    table = {1: 12.71, 2: 4.30, 3: 3.18, 4: 2.78, 5: 2.57, 6: 2.45, 7: 2.36, 8: 2.31,
             9: 2.26, 10: 2.23, 15: 2.13, 20: 2.09, 30: 2.04}
    dof = max(n - 1, 1)
    for k in sorted(table):
        if dof <= k:
            return table[k]
    return 1.96
