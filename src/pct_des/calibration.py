"""The model's version of the TRE script's outputs (analysis/pct/01_pct_params.R).

Same definitions as the script, applied to simulated tests, so each TRE value
can sit next to the model's value:

    calibration_table(patients, tests)  -> long table: item, group, measure, n, model

Items 1, 16 (calendar, length of stay) are not modelled. Differences to keep in
mind when comparing:
- In the model, testing stops when antibiotics stop; in routine data it can go
  on for the rest of the stay. Compare repeat rates with item 4 limited to the
  antibiotic course if the TRE can give it.
- Tests "before arrival" sit exactly at arrival (as the script sets them).
"""

import math

import numpy as np
import pandas as pd

from .model import BANDS, is_night, pct_band

PROBS = [0.10, 0.25, 0.50, 0.75, 0.90]
MIN_N = 10  # mirror the script's small-number suppression


def _dist(values):
    """n, lognormal fit (positive values only) and percentiles, as in the script."""
    v = np.asarray(values, dtype=float)
    v = v[~np.isnan(v)]
    out = {"n": len(v)}
    pos = v[v > 0]
    if len(pos) >= MIN_N:
        logs = np.log(pos)
        out["meanlog"], out["sdlog"] = logs.mean(), logs.std(ddof=1)
    if len(v) >= MIN_N:
        for q in PROBS:
            out[f"p{int(q * 100)}"] = np.quantile(v, q)
    return out


def _pct(numerator, denominator):
    return {"n": denominator, "percent": 100 * numerator / denominator if denominator else np.nan}


def calibration_table(patients, tests):
    """Patients and tests from one or more runs (Trial.all_patients / all_tests)."""
    rows = []

    def add(item, group, stats):
        for measure, value in stats.items():
            if measure != "n":
                rows.append({"item": item, "group": group, "measure": measure,
                             "n": stats["n"], "model": value})

    key = ["run_number", "Patient ID"]
    t = tests.sort_values(key + ["t_sample"]).copy()
    t["hours_from_arrival"] = (t["t_sample"] - t["t_arrival"]) / 60
    by_pt = t.groupby(key)
    first = by_pt.first()
    n_tests = by_pt.size()
    n_adm = len(patients)

    # 00 counts
    add("00_counts", "", {"n": n_adm, "pct_tests_per_admission": len(t) / n_adm,
                          "percent_admissions_with_pct": 100 * len(first) / n_adm})

    # 02 time to first PCT; 03 within 24 h
    h = first["hours_from_arrival"]
    add("02_time_to_first_pct", "", {**_dist(h), "percent_before_arrival": 100 * (h == 0).mean()})
    add("03_first_pct_within_24h", "", _pct((h <= 24).sum(), n_adm))

    # 04 / 05 repeat testing
    steps = [("2nd|1st", 1, 2), ("3rd|2nd", 2, 3), ("4th+|3rd", 3, 4)]
    for label, k, k1 in steps:
        add("04_repeat_testing", label, _pct((n_tests >= k1).sum(), (n_tests >= k).sum()))
    band = first["value"].map(pct_band)
    for _, b in BANDS:
        nb = n_tests[band == b]
        for label, k, k1 in steps:
            add("05_repeat_testing_by_band", f"{label}, first {b}",
                _pct((nb >= k1).sum(), (nb >= k).sum()))

    # 06 gaps between tests; 07 hour of day
    gaps = by_pt["t_sample"].diff().dropna() / 60
    add("06_hours_between_tests", "", _dist(gaps))
    hour = ((t["t_sample"] % 1440) // 60).astype(int)
    for hr, share in (hour.value_counts(normalize=True).sort_index() * 100).items():
        rows.append({"item": "07_hour_of_day", "group": f"{hr:02d}", "measure": "percent",
                     "n": len(t), "model": share})

    # 08 turnaround, day and night
    tat = (t["t_result"] - t["t_sample"])
    night = t["t_sample"].map(is_night)
    add("08_turnaround", "day", _dist(tat[~night]))
    add("08_turnaround", "night", _dist(tat[night]))

    # 09 first PCT bands; 10 first PCT among raised
    for _, b in BANDS:
        add("09_first_pct_band", b, _pct((band == b).sum(), len(first)))
    add("09_first_pct_low", "below 0.05", _pct((first["value"] < 0.05).sum(), len(first)))
    add("09_first_pct_low", "under 0.5", _pct((first["value"] < 0.5).sum(), len(first)))
    raised = first[first["value"] >= 0.5]
    add("10_first_pct_raised", "", _dist(raised["value"]))

    # 11 change 12-48 h after the first test; 12 half-life in those falling
    change, half_lives = {"falling": 0, "within": 0, "rising": 0}, []
    # 13 / 14 among patients with 2+ tests and first >= 0.5
    group13, peak_not_first = 0, 0
    reach = {"<0.5": [], "<0.25": [], "80% below peak": []}
    raised_ids = set(raised.index)
    for pid, df in by_pt:
        if pid not in raised_ids:
            continue
        times = df["t_sample"].to_numpy() / 60
        vals = df["value"].to_numpy()
        later = np.where((times - times[0] >= 12) & (times - times[0] <= 48))[0]
        if len(later):
            j = later[0]
            ratio = vals[j] / vals[0]
            if ratio < 0.8:
                change["falling"] += 1
                half_lives.append((times[j] - times[0]) * math.log(2) / math.log(vals[0] / vals[j]))
            elif ratio > 1.2:
                change["rising"] += 1
            else:
                change["within"] += 1
        if len(vals) < 2:
            continue
        group13 += 1
        peak_not_first += int(vals.argmax() != 0)
        running_peak = np.maximum.accumulate(vals)
        hours = times - times[0]
        for target, hit in (("<0.5", vals < 0.5), ("<0.25", vals < 0.25),
                            ("80% below peak", vals <= 0.2 * running_peak)):
            hit = hit.copy()
            hit[0] = False if target == "80% below peak" else hit[0]
            idx = np.where(hit)[0]
            reach[target].append(hours[idx[0]] if len(idx) else np.nan)

    n11 = sum(change.values())
    for direction, k in change.items():
        add("11_change_12_to_48h", direction, _pct(k, n11))
    add("12_half_life", "", _dist(half_lives))
    add("13_peak_not_first", "", _pct(peak_not_first, group13))
    for target, hrs in reach.items():
        hrs = np.asarray(hrs, dtype=float)
        reached = hrs[~np.isnan(hrs)]
        add("14_reaching_targets", target, _pct(len(reached), len(hrs)))
        add("14_reaching_targets", target + " (hours from first test)", _dist(reached))

    # 15 first PCT by retesting
    one = first.loc[n_tests[n_tests == 1].index, "value"]
    more = first.loc[n_tests[n_tests >= 2].index, "value"]
    add("15_first_pct_by_retesting", "1 test", {"n": len(one), "median": one.median()})
    add("15_first_pct_by_retesting", "2+ tests", {"n": len(more), "median": more.median()})

    return pd.DataFrame(rows, columns=["item", "group", "measure", "n", "model"])
