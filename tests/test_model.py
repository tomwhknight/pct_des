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
