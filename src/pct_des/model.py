"""The HSMA `Model` class: one instance per run.

Patient pathway
---------------
arrival -> latent PCT curve and usual course length drawn once
        -> first antibiotic dose
        -> PCT tests taken (admission, then repeats on the blood round) -> lab result
        -> daily ward-round reviews: if the latest available result supports
           stopping, the clinician may see it and may act on it
        -> course ends at the first of: PCT-advised stop, usual length

Taking a test and making a decision are separate events: a result only counts
at a review held after it has been reported.

Random numbers: arrivals and biology use model-level streams, drawn a fixed
number of times per patient. Each patient also gets its own timing, testing and
behaviour streams. Together these keep the same patients (and the same arrival
times) in every scenario, so differences between scenarios come from the
scenario, not from chance.
"""

import math
from statistics import NormalDist
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import simpy

from .distributions import Exponential, Lognormal, bernoulli, truncated_lognormal_from_u
from .g import g
from .patient import Patient

MINS_PER_DAY = 24 * 60
HOURS_PER_WEEK = 168
DATA_DIR = Path(__file__).parents[2] / "data"
DAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]


def arrival_profile_file(site):
    """The site's own day x hour profile if there is one, otherwise WYT's."""
    own = DATA_DIR / f"arrival_profile_{site}.csv"
    return own if own.exists() else DATA_DIR / "arrival_profile_WYT.csv"


@lru_cache(maxsize=None)
def arrival_weights(site="WYT"):
    """Hour-of-week arrival weights (Mon 00:00 first), scaled to average 1."""
    ARRIVAL_PROFILE = arrival_profile_file(site)
    df = pd.read_csv(ARRIVAL_PROFILE)
    df["day_index"] = df["day"].map(DAYS.index)
    w = df.sort_values(["day_index", "hour"])["mean_arrivals"].to_numpy(dtype=float)
    if len(w) != HOURS_PER_WEEK:
        raise ValueError(f"{ARRIVAL_PROFILE} needs 168 rows (7 days x 24 hours)")
    return w / w.mean()


BANDS = [(0.25, "<0.25"), (0.5, "0.25-0.5"), (2.0, "0.5-2"), (math.inf, "2+")]


def pct_band(value):
    """First-PCT band, as in the TRE script (items 5 and 9)."""
    for upper, label in BANDS:
        if value < upper:
            return label


def is_night(t):
    """22:00-06:00, the TRE script's overnight period."""
    hour = (t % MINS_PER_DAY) / 60
    return hour >= 22 or hour < 6


def time_to_first_pct(u):
    """Hours from arrival to first PCT for a uniform draw u (inverse CDF)."""
    if g.first_pct_cdf:
        hours, shares = zip(*g.first_pct_cdf)
        return float(np.interp(u, shares, hours))
    return g.first_pct_median_h * math.exp(g.first_pct_sigma * NormalDist().inv_cdf(u))


def next_clock_time(t, hour):
    """First time at or after t (minutes) when the clock reads hour:00."""
    day = math.floor(t / MINS_PER_DAY)
    candidate = day * MINS_PER_DAY + hour * 60
    return candidate if candidate >= t else candidate + MINS_PER_DAY


def next_ward_round(t, rng):
    """Random time in the next ward-round window at or after t."""
    start, end = g.ward_round_start_hour * 60, g.ward_round_end_hour * 60
    day = math.floor(t / MINS_PER_DAY)
    clock = t - day * MINS_PER_DAY
    if clock < start:
        return day * MINS_PER_DAY + rng.uniform(start, end)
    if clock < end:
        return day * MINS_PER_DAY + rng.uniform(clock, end)
    return (day + 1) * MINS_PER_DAY + rng.uniform(start, end)


class Model:
    def __init__(self, run_number):
        self.env = simpy.Environment()
        self.run_number = run_number
        self.patient_counter = 0
        self.patients = []

        self.seed_seq = np.random.SeedSequence([g.master_seed, run_number])
        arrivals_ss, biology_ss = self.seed_seq.spawn(2)
        self.rng_arrivals = np.random.default_rng(arrivals_ss)
        # Relative arrival rate for each hour of the week (mean 1); flat if "constant".
        self.hourly_weights = (arrival_weights(g.site) if g.arrival_pattern == "day_hour"
                               else np.ones(HOURS_PER_WEEK))
        self.base_rate_per_min = g.mean_arrivals_per_day / MINS_PER_DAY
        self.max_rate_per_min = self.base_rate_per_min * self.hourly_weights.max()
        self.arrival_dist = Exponential(mean=1 / self.max_rate_per_min, rng=self.rng_arrivals)
        self.rng_biology = np.random.default_rng(biology_ss)

        self.results_df = pd.DataFrame()
        self.tests_df = pd.DataFrame()
        self.run_summary = {}

    # ------------------------------------------------------------------
    # Patient set-up
    # ------------------------------------------------------------------
    def sample_patient_biology(self, patient):
        """Draw the latent PCT curve and usual course length (fixed draw count)."""
        u_type, u_low, u_high, u_nonresp, u_prepeak, u_tpeak = self.rng_biology.random(6)
        z_half, z_usual = self.rng_biology.standard_normal(2)

        if u_type < g.p_low_pct:
            patient.curve_type = "low"
            patient.pct_peak = truncated_lognormal_from_u(
                u_low, g.low_pct_median, g.low_pct_sigma, upper=0.5)
        else:
            patient.curve_type = "nonresponder" if u_nonresp < g.p_nonresponder else "responder"
            patient.pct_peak = truncated_lognormal_from_u(
                u_high, g.high_pct_median, g.high_pct_sigma, lower=0.5)
            if u_prepeak < g.p_pre_peak:
                patient.t_peak_h = g.pre_peak_hours_min + u_tpeak * (
                    g.pre_peak_hours_max - g.pre_peak_hours_min)
            patient.half_life_h = g.responder_half_life_median_h * math.exp(
                g.responder_half_life_sigma * z_half)

        mult = {
            "low": g.usual_duration_mult_low,
            "responder": g.usual_duration_mult_responder,
            "nonresponder": g.usual_duration_mult_nonresponder,
        }[patient.curve_type]
        days = g.usual_duration_median_days * math.exp(g.usual_duration_sigma * z_usual) * mult
        patient.usual_duration_h = min(days, g.max_duration_days) * 24

        # Separate per-patient streams for timing, testing and behaviour
        child = np.random.SeedSequence([g.master_seed, self.run_number, patient.id])
        timing, testing, behaviour = child.spawn(3)
        patient.rng_timing = np.random.default_rng(timing)
        patient.rng_testing = np.random.default_rng(testing)
        patient.rng_behaviour = np.random.default_rng(behaviour)

    # ------------------------------------------------------------------
    # PCT: the hidden curve, and what the clinician can see
    # ------------------------------------------------------------------
    def pct_value_at(self, patient, t):
        """True (noise-free) PCT at time t (minutes)."""
        h = max(0.0, (t - patient.t_arrival) / 60)
        peak = patient.pct_peak
        if patient.curve_type == "low":
            return peak
        if h < patient.t_peak_h:  # still rising at arrival: log-linear climb to peak
            start = peak * g.pre_peak_start_frac
            return start * (peak / start) ** (h / patient.t_peak_h)
        dt = h - patient.t_peak_h
        if patient.curve_type == "responder":
            value = peak * 0.5 ** (dt / patient.half_life_h)
        else:
            value = peak * (1 + g.nonresponder_daily_change) ** (dt / 24)
        return max(value, min(g.pct_floor, peak))

    def advice_supports_stop(self, patient, now):
        """None = no result yet; True/False = do reported results support stopping?"""
        reported = [t for t in patient.tests if t["t_result"] is not None and t["t_result"] <= now]
        if not reported:
            return None
        reported.sort(key=lambda t: t["t_sample"])
        latest = reported[-1]["value"]
        if latest < g.pct_stop_threshold:
            return True
        if len(reported) >= 2:
            peak = max(t["value"] for t in reported)
            if latest <= peak * (1 - g.pct_stop_fall_frac):
                return True
        return False

    def decide_stop(self, patient):
        """Decision at a review. Continue advice is always followed."""
        now = self.env.now
        if self.advice_supports_stop(patient, now) is not True:
            return False
        patient.n_reviews_stop_advice += 1
        if patient.t_first_stop_advice_review is None:
            patient.t_first_stop_advice_review = now
        if not bernoulli(patient.rng_behaviour, g.p_result_seen):
            patient.n_stop_advice_not_seen += 1
            return False
        hours_on_abx = (now - patient.t_abx_start) / 60
        p_act = g.stop_adherence_early if hours_on_abx < g.early_period_h else g.stop_adherence
        if bernoulli(patient.rng_behaviour, p_act):
            return True
        patient.n_stop_advice_not_followed += 1
        return False

    # ------------------------------------------------------------------
    # Generators (SimPy processes)
    # ------------------------------------------------------------------
    def arrival_rate_at(self, t):
        """Arrivals per minute at time t, interpolated between hourly values.

        Each hourly value is the average over that hour, so it is placed at the
        middle of the hour (e.g. 09:30) and the rate is interpolated between midpoints.
        """
        x = t / 60 - 0.5  # hours since the first midpoint
        hour_of_week = int(x // 1) % HOURS_PER_WEEK
        frac = x % 1
        w = ((1 - frac) * self.hourly_weights[hour_of_week]
             + frac * self.hourly_weights[(hour_of_week + 1) % HOURS_PER_WEEK])
        return self.base_rate_per_min * w

    def generator_patient_arrivals(self):
        """Time-varying arrivals by thinning (HSMA DES book, time-dependent arrivals).

        Candidate arrivals come at the busiest hour's rate; each is kept with
        probability (rate now / busiest rate). Simulation time 0 is Monday 00:00.
        """
        window = g.arrival_window_days * MINS_PER_DAY
        while True:
            yield self.env.timeout(self.arrival_dist.sample())
            if self.env.now > window:
                return
            if self.rng_arrivals.random() > self.arrival_rate_at(self.env.now) / self.max_rate_per_min:
                continue
            self.patient_counter += 1
            p = Patient(self.patient_counter, self.env.now)
            self.sample_patient_biology(p)
            self.patients.append(p)
            self.env.process(self.antibiotic_journey(p))
            self.env.process(self.pct_testing(p))

    def antibiotic_journey(self, patient):
        first_dose = Lognormal(g.abx_first_dose_median_min, g.abx_first_dose_sigma,
                               patient.rng_timing).sample()
        yield self.env.timeout(first_dose)
        patient.t_abx_start = self.env.now
        patient.stop_event = self.env.event()
        self.env.process(self.review_cycle(patient))

        yield self.env.timeout(patient.usual_duration_h * 60) | patient.stop_event
        if patient.t_abx_stop is None:  # PCT did not stop it first
            patient.t_abx_stop = self.env.now
            patient.stop_reason = "usual_length"

    def pct_testing(self, patient):
        if not g.pct_available:
            return
        rng = patient.rng_testing
        # Fixed number of draws up front, so the same patient is treated alike
        # whatever the settings.
        u_taken, u_before, u_delay = rng.random(3)
        delay_h = time_to_first_pct(u_delay)
        if u_taken >= g.p_pct0_taken:
            return
        if u_before >= g.p_first_pct_before_arrival:
            yield self.env.timeout(delay_h * 60)

        n = 0
        while patient.t_abx_stop is None:
            n += 1
            true_value = self.pct_value_at(patient, self.env.now)
            measured = true_value * math.exp(rng.normal(0, g.pct_assay_cv))
            test = {"t_sample": self.env.now, "t_result": None, "value": measured}
            patient.tests.append(test)
            self.env.process(self.lab_result(patient, test))

            if n >= g.max_pct_tests:
                return
            if not bernoulli(rng, self.p_repeat(patient, n)):
                return
            yield self.env.timeout(self.time_to_next_test(rng))

    def p_repeat(self, patient, n_done):
        """P(another test | n_done tests so far), by first-PCT band if given."""
        step = min(n_done, 3) - 1  # 0: 2nd test, 1: 3rd, 2: 4th or later
        if g.p_repeat_by_band:
            return g.p_repeat_by_band[pct_band(patient.tests[0]["value"])][step]
        return (g.p_repeat_2, g.p_repeat_3, g.p_repeat_later)[step]

    def time_to_next_test(self, rng):
        """Minutes until the next sample."""
        if g.repeat_timing == "gap":
            return Lognormal(g.test_gap_median_h, g.test_gap_sigma, rng).sample() * 60
        earliest = self.env.now + g.min_hours_between_tests * 60
        return next_clock_time(earliest, g.blood_round_hour) - self.env.now

    def lab_result(self, patient, test):
        if is_night(test["t_sample"]):
            median, sigma = g.lab_tat_median_min_night, g.lab_tat_sigma_night
        else:
            median, sigma = g.lab_tat_median_min, g.lab_tat_sigma
        tat = Lognormal(median, sigma, patient.rng_testing).sample()
        yield self.env.timeout(tat)
        test["t_result"] = self.env.now
        if (patient.t_first_supporting_result is None and patient.t_abx_stop is None
                and self.advice_supports_stop(patient, self.env.now)):
            patient.t_first_supporting_result = self.env.now

    def review_cycle(self, patient):
        rng = patient.rng_timing
        t_review = next_ward_round(patient.t_arrival + g.min_hours_to_first_review * 60, rng)
        while True:
            yield self.env.timeout(max(0.0, t_review - self.env.now))
            if patient.t_abx_stop is not None:
                return
            patient.n_reviews += 1
            if self.decide_stop(patient):
                patient.t_abx_stop = self.env.now
                patient.stop_reason = "pct_advice"
                patient.stop_event.succeed()
                return
            next_midnight = (math.floor(self.env.now / MINS_PER_DAY) + 1) * MINS_PER_DAY
            t_review = next_ward_round(next_midnight, rng)

    # ------------------------------------------------------------------
    # Results
    # ------------------------------------------------------------------
    def calculate_run_results(self):
        rows = []
        for p in self.patients:
            stopped = p.t_abx_stop is not None
            duration_h = (p.t_abx_stop - p.t_abx_start) / 60 if stopped else np.nan
            support = p.t_first_supporting_result
            supported = support is not None and stopped and support <= p.t_abx_stop
            first_value = p.tests[0]["value"] if p.tests else np.nan
            rows.append({
                "Patient ID": p.id,
                "run_number": self.run_number,
                "curve_type": p.curve_type,
                "pct_peak_true": p.pct_peak,
                "first_pct_measured": first_value,
                "usual_duration_h": p.usual_duration_h,
                "abx_duration_h": duration_h,
                "abx_duration_days": duration_h / 24,
                "days_saved_vs_usual": (p.usual_duration_h - duration_h) / 24 if stopped else np.nan,
                "stop_reason": p.stop_reason if stopped else "censored",
                "n_tests": len(p.tests),
                "stop_supported_during_course": supported,
                "hours_abx_start_to_support": (support - p.t_abx_start) / 60 if supported else np.nan,
                "hours_on_abx_after_support": (p.t_abx_stop - support) / 60 if supported else np.nan,
                "n_reviews": p.n_reviews,
                "n_reviews_stop_advice": p.n_reviews_stop_advice,
                "n_stop_advice_not_seen": p.n_stop_advice_not_seen,
                "n_stop_advice_not_followed": p.n_stop_advice_not_followed,
            })
        self.results_df = pd.DataFrame(rows).set_index("Patient ID")
        self.tests_df = pd.DataFrame([
            {"Patient ID": p.id, "run_number": self.run_number, "test_number": i + 1,
             "t_arrival": p.t_arrival, "t_sample": t["t_sample"], "t_result": t["t_result"],
             "value": t["value"], "curve_type": p.curve_type}
            for p in self.patients for i, t in enumerate(p.tests)
        ], columns=["Patient ID", "run_number", "test_number", "t_arrival", "t_sample",
                    "t_result", "value", "curve_type"])
        df = self.results_df
        self.run_summary = summarise_patients(df)

    def run(self):
        self.env.process(self.generator_patient_arrivals())
        self.env.run(until=g.sim_duration_days * MINS_PER_DAY)
        self.calculate_run_results()
        return self.results_df


def summarise_patients(df):
    """Run-level outcome measures from a patient-level results table."""
    if df.empty:
        return {"n_patients": 0}
    sup = df[df["stop_supported_during_course"]]
    return {
        "n_patients": len(df),
        "mean_abx_days": df["abx_duration_days"].mean(),
        "median_abx_days": df["abx_duration_days"].median(),
        "mean_days_saved_vs_usual": df["days_saved_vs_usual"].mean(),
        "pct_stopped_by_pct": 100 * (df["stop_reason"] == "pct_advice").mean(),
        "pct_with_stop_support": 100 * df["stop_supported_during_course"].mean(),
        "mean_days_to_support": sup["hours_abx_start_to_support"].mean() / 24,
        "mean_hours_after_support": sup["hours_on_abx_after_support"].mean(),
        "median_hours_after_support": sup["hours_on_abx_after_support"].median(),
        "mean_tests_per_patient": df["n_tests"].mean(),
        "pct_censored": 100 * (df["stop_reason"] == "censored").mean(),
    }
