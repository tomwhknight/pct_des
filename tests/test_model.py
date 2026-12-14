"""Sanity checks: run with `python -m pytest` from the project folder."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

import numpy as np  # noqa: E402

from pct_des import g, single_run  # noqa: E402

SMALL = {"arrival_window_days": 14, "sim_duration_days": 40}


def run(**changes):
    df, summary = single_run(0, {**SMALL, **changes})
    return df, summary


def test_same_seed_same_results():
    a, _ = run()
    b, _ = run()
    assert a.equals(b)


def test_scenarios_share_patients():
    """Changing behaviour must not change who arrives or their biology."""
    a, _ = run(stop_adherence=0.2)
    b, _ = run(stop_adherence=0.9)
    cols = ["curve_type", "pct_peak_true", "usual_duration_h"]
    assert a[cols].equals(b[cols])


def test_higher_adherence_shortens_courses():
    _, low = run(stop_adherence=0.2, stop_adherence_early=0.2)
    _, high = run(stop_adherence=0.9, stop_adherence_early=0.9)
    assert high["mean_abx_days"] < low["mean_abx_days"]


def test_no_pct_means_usual_length_only():
    df, _ = run(pct_available=False)
    assert (df["stop_reason"] == "usual_length").all()
    assert (df["n_tests"] == 0).all()


def test_lenient_threshold_gives_more_stop_support():
    _, strict = run(pct_stop_threshold=0.25)
    _, lenient = run(pct_stop_threshold=0.5)
    assert lenient["pct_with_stop_support"] >= strict["pct_with_stop_support"]


def test_nobody_stops_before_starting_or_after_usual_length():
    df, _ = run()
    assert (df["abx_duration_h"] >= 0).all()
    assert (df["abx_duration_h"] <= df["usual_duration_h"] + 1e-6).all()
    assert (df["stop_reason"] != "censored").all()


def test_arrivals_follow_day_hour_profile():
    """Thinning keeps the average rate and reproduces the busier daytime hours."""
    from pct_des.model import Model, arrival_weights

    g.reset()
    g.update({"mean_arrivals_per_day": 100.0, "arrival_window_days": 56, "sim_duration_days": 56})
    m = Model(0)
    m.env.process(m.generator_patient_arrivals())
    m.env.run(until=g.sim_duration_days * 24 * 60)
    t = np.array([p.t_arrival for p in m.patients])
    g.reset()

    assert abs(len(t) / 56 - 100) < 5
    hour = (t // 60 % 24).astype(int)
    day_share = np.isin(hour, range(10, 20)).mean()
    expected = arrival_weights().reshape(7, 24)[:, 10:20].sum() / arrival_weights().sum()
    assert abs(day_share - expected) < 0.03


def test_site_params_load_and_override():
    from pct_des import run_trial, site_params

    assert site_params("NMG")["mean_arrivals_per_day"] == 19.7
    out = run_trial({"number_of_runs": 2, **SMALL}, site="NMG")
    assert out["params"]["mean_arrivals_per_day"] == 19.7
    out = run_trial({"number_of_runs": 2, "mean_arrivals_per_day": 5.0, **SMALL}, site="NMG")
    assert out["params"]["mean_arrivals_per_day"] == 5.0  # params beat site values
    assert g.mean_arrivals_per_day == g.as_dict()["mean_arrivals_per_day"]  # g reset after


def test_repeat_by_band_and_night_turnaround():
    from pct_des import run_trial

    no_repeat_if_low = {"<0.25": (0, 0, 0), "0.25-0.5": (0, 0, 0),
                        "0.5-2": (1, 1, 1), "2+": (1, 1, 1)}
    out = run_trial({"number_of_runs": 2, "p_repeat_by_band": no_repeat_if_low,
                     "lab_tat_median_min_night": 600.0, **SMALL})
    t = out["tests"]
    first = t[t.test_number == 1]
    low_ids = set(first.loc[first.value < 0.5, ["run_number", "Patient ID"]].itertuples(index=False))
    repeats = t[t.test_number > 1][["run_number", "Patient ID"]].itertuples(index=False)
    assert not low_ids & set(repeats)
    tat = t.t_result - t.t_sample
    night = ((t.t_sample % 1440) / 60).pipe(lambda h: (h >= 22) | (h < 6))
    assert tat[night].median() > 3 * tat[~night].median()


def test_calibration_table_runs():
    from pct_des import calibration_table, run_trial

    out = run_trial({"number_of_runs": 2, **SMALL})
    cal = calibration_table(out["patients"], out["tests"])
    pct = cal.query("item == '00_counts' and measure == 'percent_admissions_with_pct'").model.iloc[0]
    assert 85 < pct < 100
    bands = cal.query("item == '09_first_pct_band'").model.sum()
    assert abs(bands - 100) < 1e-6


def test_test_like_mri_copies_testing_only():
    from pct_des import run_scenario, testing_of

    changes = testing_of("MRI")
    assert changes["p_pct0_taken"] == 0.153
    out = run_scenario("NMG", changes, {"number_of_runs": 3, **SMALL})
    r = out["result"]
    # same patients, more testing, shorter or equal courses
    assert (r["difference"].loc["n_patients", "mean"]) == 0
    assert out["headline"]["scenario_tests_per_100"] > out["headline"]["baseline_tests_per_100"]
    assert out["headline"]["change_days_per_admission"] <= 0
