"""Streamlit app: each hospital as it is now, against a change to how it tests
or acts on PCT.

    streamlit run app/streamlit_app.py
"""

import base64
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "src"))

from pct_des import g, presets, run_scenario, site_params, sweep  # noqa: E402
from pct_des.g import (FIRST_PCT_BANDS, FIRST_PCT_WITHIN_24H, HALF_LIFE,  # noqa: E402
                       SITE_COUNTS, SITES, TIME_TO_FIRST_PCT)
from pct_des.scenarios import SITE_NAMES  # noqa: E402

# Validated palette (dataviz reference, light surface). Orange sits below 3:1
# contrast, so charts carry legends and the Tables tab repeats the numbers.
BLUE, ORANGE = "#257de0", "#f47230"
ADHERENCE_RAMP = {0.35: "#9ec5f4", 0.5: "#257de0", 0.77: "#174a87"}  # one hue, light to dark
INK, INK_2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
ARM = {"This hospital now": BLUE, "Scenario": ORANGE}

st.set_page_config(page_title="PCT decision making DES", layout="wide")
g.reset()
DEFAULTS = g.as_dict()


# ----------------------------------------------------------------------
# Running (cached on the settings)
# ----------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def cached_scenario(site, changes_json, params_json):
    out = run_scenario(site, json.loads(changes_json), json.loads(params_json))
    r = out["result"]
    return {
        "headline": out["headline"],
        "base_summary": r["baseline"]["summary"], "scen_summary": r["intervention"]["summary"],
        "difference": r["difference"],
        "base_patients": r["baseline"]["patients"], "scen_patients": r["intervention"]["patients"],
        "base_tests": r["baseline"]["tests"],
        "base_runs": r["baseline"]["runs"], "scen_runs": r["intervention"]["runs"],
    }


@st.cache_data(show_spinner=False)
def cached_sweep(site, runs):
    return sweep(site, params={"number_of_runs": runs})


def as_json(d):
    return json.dumps(d, sort_keys=True, default=float)


# ----------------------------------------------------------------------
# Charts
# ----------------------------------------------------------------------
def style(fig, x_title, y_title, height=360):
    fig.update_layout(
        template="plotly_white", height=height, margin=dict(l=10, r=10, t=40, b=10),
        font=dict(color=INK_2, size=13), plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(color=INK_2)),
        hoverlabel=dict(bgcolor="#ffffff", font=dict(color=INK)),
    )
    fig.update_xaxes(title=x_title, showgrid=False, linecolor=AXIS, tickcolor=AXIS)
    fig.update_yaxes(title=y_title, gridcolor=GRID, linecolor=AXIS, zeroline=False)
    return fig


def duration_histogram(base, scen):
    edges = list(range(0, 16))
    labels = [f"{a}-{a + 1}" for a in edges[:-1]]
    fig = go.Figure()
    for arm, df in (("This hospital now", base), ("Scenario", scen)):
        counts, _ = np.histogram(df["abx_duration_days"].dropna(), bins=edges)
        fig.add_bar(x=labels, y=100 * counts / max(len(df), 1), name=arm,
                    marker=dict(color=ARM[arm], cornerradius=4, line=dict(color="#ffffff", width=2)),
                    hovertemplate="<b>%{y:.1f}%</b> of admissions<br>" + arm + ", %{x} days<extra></extra>")
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.08)
    fig = style(fig, "Days on antibiotics", "% of admissions")
    fig.update_xaxes(type="category")
    return fig


def sweep_chart(df, site):
    fig = go.Figure()
    for adh, sub in df.groupby("adherence"):
        name = f"Acting on {adh:.0%} of stop advice"
        fig.add_scatter(x=100 * sub["coverage"], y=sub["mean_abx_days"], name=name, mode="lines+markers",
                        line=dict(color=ADHERENCE_RAMP.get(adh, BLUE), width=2), marker=dict(size=8),
                        hovertemplate="<b>%{y:.2f} days</b><br>" + name +
                                      ", %{x:.0f}% tested within 24 h<extra></extra>")
    short = {"MRI": "MRI", "NMG": "NMGH", "WYT": "WYT"}
    for i, (s, cov) in enumerate(sorted(FIRST_PCT_WITHIN_24H.items(), key=lambda kv: kv[1])):
        fig.add_vline(x=100 * cov, line=dict(color=AXIS, width=1, dash="dash"))
        fig.add_annotation(x=100 * cov, y=0.04 + 0.08 * (i % 2), yref="paper",
                           text=f"{short[s]} now ({100 * cov:.1f}%)", showarrow=False,
                           xanchor="left", xshift=4, font=dict(color=INK_2, size=11))
    return style(fig, "% of admissions with a PCT within 24 h", "Mean days on antibiotics per admission", height=420)


# ----------------------------------------------------------------------
# Scenario controls
# ----------------------------------------------------------------------
def scenario_controls(site, preset_name, preset_changes):
    """Sliders starting from the hospital's values with the preset applied."""
    start = {**DEFAULTS, **site_params(site), **preset_changes}
    key = f"{site}_{preset_name}_"
    c = {}
    st.markdown("**Testing**")
    c["p_pct0_taken"] = st.slider("% of admissions with a PCT within 24 h", 0.0, 100.0,
                                  100 * start["p_pct0_taken"], 0.1, key=key + "cov") / 100
    c["p_repeat_2"] = st.slider("% re-tested after the 1st test", 0.0, 100.0,
                                100 * start["p_repeat_2"], 1.0, key=key + "r2") / 100
    c["p_repeat_3"] = st.slider("% re-tested after the 2nd test", 0.0, 100.0,
                                100 * start["p_repeat_3"], 1.0, key=key + "r3") / 100
    c["p_repeat_later"] = st.slider("% re-tested after the 3rd+ test", 0.0, 100.0,
                                    100 * start["p_repeat_later"], 1.0, key=key + "rl") / 100
    st.markdown("**Acting on results**")
    adh = st.slider("% of stop advice acted on", 0.0, 100.0, 100 * start["stop_adherence"], 1.0,
                    key=key + "adh",
                    help="Literature range for ward trials: 35-77%. Includes advice that was not seen.") / 100
    c["stop_adherence"] = c["stop_adherence_early"] = adh
    c["pct_stop_threshold"] = st.radio("Stop threshold (ug/L), or an 80% fall from peak", [0.25, 0.5],
                                       index=[0.25, 0.5].index(start["pct_stop_threshold"]),
                                       horizontal=True, key=key + "thr")
    # Keep the preset's timing values (e.g. MRI's time to first test)
    for k in ("first_pct_cdf", "p_first_pct_before_arrival"):
        if k in preset_changes:
            c[k] = preset_changes[k]
    # Only pass what differs from the hospital now
    now = {**DEFAULTS, **site_params(site)}
    return {k: v for k, v in c.items() if v != now.get(k)}


def hospital_now_table(site):
    sp = {**DEFAULTS, **site_params(site)}
    counts = SITE_COUNTS[site]
    rows = [
        ("Admissions on antibiotics per day", f"{sp['mean_arrivals_per_day']:.1f} (SD {SITES[site]['sd_per_day']})"),
        ("With a PCT within 24 h", f"{100 * sp['p_pct0_taken']:.1f}%"),
        ("With any PCT before ICU", f"{100 * counts['admissions_with_pct'] / counts['admissions']:.1f}%"),
        ("Re-tested after 1st / 2nd / 3rd+ test",
         " / ".join(f"{100 * sp[k]:.0f}%" for k in ("p_repeat_2", "p_repeat_3", "p_repeat_later"))),
        ("Stop advice acted on", f"{100 * sp['stop_adherence']:.0f}%"),
        ("Usual course if PCT doesn't stop it", f"{sp['usual_duration_median_days']:.0f} days"),
    ]
    return pd.DataFrame(rows, columns=["", "Value"])


# ----------------------------------------------------------------------
# About the model: explainer and how each value was derived
# ----------------------------------------------------------------------
def derivation_table():
    d = DEFAULTS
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


# ----------------------------------------------------------------------
# Page
# ----------------------------------------------------------------------
def logo_bar():
    """Both logos at the same height on a white band, spaced out, above the title."""
    def tag(name, mime, alt):
        data = base64.b64encode((ROOT / "assets" / name).read_bytes()).decode()
        return f'<img src="data:{mime};base64,{data}" alt="{alt}" style="height:64px;width:auto;">'
    st.markdown(
        '<div style="display:flex;justify-content:space-between;align-items:center;'
        'padding:0.25rem 0 1rem 0;border-bottom:1px solid #e7e7e7;margin-bottom:0.5rem;">'
        + tag("uom.jpeg", "image/jpeg", "The University of Manchester")
        + tag("mft.png", "image/png", "Manchester University NHS Foundation Trust")
        + "</div>",
        unsafe_allow_html=True,
    )


logo_bar()
st.title("PCT-guided antibiotic decision making: a discrete-event simulation to inform implementation")
st.caption("Proof of concept, using routine data from three Manchester hospitals and published trials. "
           "Results show how the system behaves, not predictions. See **About the model**.")

with st.sidebar:
    st.header("Hospital")
    site = st.selectbox("Hospital", list(SITE_NAMES), index=list(SITE_NAMES).index("WYT"),
                        format_func=SITE_NAMES.get, label_visibility="collapsed")
    st.header("Scenario")
    preset_map = presets(site)
    preset_name = st.selectbox("Start from", list(preset_map), index=min(1, len(preset_map) - 1))
    runs = st.slider("Runs per scenario", 5, 50, 10,
                     help="More runs give narrower confidence intervals but take longer.")
    go_button = st.button("Run", type="primary", width="stretch")

tab_set, tab_res, tab_sweep, tab_about = st.tabs(
    ["Scenario", "Results", "Testing vs acting on advice", "About the model"])

with tab_set:
    c1, c2 = st.columns(2)
    with c1:
        st.subheader(f"{SITE_NAMES[site]} now")
        st.dataframe(hospital_now_table(site), hide_index=True, width="stretch")
        st.caption("Fixed: the hospital's routine data. Both arms simulate the same patients.")
    with c2:
        st.subheader("Scenario")
        st.caption(f"Starting from: {preset_name}. Adjust any lever.")
        changes = scenario_controls(site, preset_name, preset_map[preset_name])

if go_button:
    with st.spinner("Simulating..."):
        st.session_state["res"] = cached_scenario(site, as_json(changes), as_json({"number_of_runs": runs}))
        st.session_state["res_site"] = site
res = st.session_state.get("res")
res_site = st.session_state.get("res_site")

with tab_res:
    if res is None:
        st.info("Choose a hospital and scenario, then press **Run** in the sidebar.")
    else:
        h = res["headline"]
        st.subheader(f"{SITE_NAMES[res_site]}: scenario against the hospital now")
        r1 = st.columns(3)
        r1[0].metric("Days on antibiotics per admission", f"{h['scenario_mean_abx_days']:.2f}",
                     delta=f"{h['change_days_per_admission']:+.3f} "
                           f"(95% CI {h['change_lower_95']:+.3f} to {h['change_upper_95']:+.3f})",
                     delta_color="inverse", help=f"Now: {h['baseline_mean_abx_days']:.2f}")
        r1[1].metric("Antibiotic days saved per year", f"{h['abx_days_saved_per_year']:,.0f}",
                     help=f"At {h['admissions_per_year']:,.0f} admissions a year. 95% CI "
                          f"{h['abx_days_saved_per_year_lower_95']:,.0f} to "
                          f"{h['abx_days_saved_per_year_upper_95']:,.0f}")
        per_extra = h["days_saved_per_extra_tested"]
        r1[2].metric("Days saved per extra patient tested",
                     "-" if per_extra != per_extra else f"{per_extra:.2f}",
                     help=f"Tested within 24 h: {h['baseline_pct_tested']:.1f}% now, "
                          f"{h['scenario_pct_tested']:.1f}% in the scenario "
                          f"({h['extra_tested_per_year']:,.0f} extra patients a year).")
        r2 = st.columns(3)
        r2[0].metric("Courses stopped on PCT advice", f"{h['scenario_pct_stopped_by_pct']:.1f}%",
                     delta=f"{h['scenario_pct_stopped_by_pct'] - h['baseline_pct_stopped_by_pct']:+.1f} points",
                     help=f"Now: {h['baseline_pct_stopped_by_pct']:.1f}%")
        r2[1].metric("Days saved per 1,000 admissions", f"{h['abx_days_saved_per_1000']:.0f}",
                     help=f"95% CI {h['abx_days_saved_per_1000_lower_95']:.0f} to "
                          f"{h['abx_days_saved_per_1000_upper_95']:.0f}")
        r2[2].metric("Admissions tested within 24 h",
                     f"{h['scenario_pct_tested']:.1f}%",
                     delta=f"{h['scenario_pct_tested'] - h['baseline_pct_tested']:+.1f} points",
                     help=f"Now: {h['baseline_pct_tested']:.1f}%")
        st.markdown("**Days on antibiotics**")
        st.plotly_chart(duration_histogram(res["base_patients"], res["scen_patients"]), width="stretch")
        st.caption("Most admissions are never tested, so most courses run their usual length in both arms. "
                   "Confidence intervals show simulation variability only, not uncertainty in the inputs.")
        both = pd.concat([res["base_patients"].assign(arm="hospital_now"),
                          res["scen_patients"].assign(arm="scenario")])
        st.download_button("Download patient-level results (CSV)", both.to_csv(index=False),
                           "pct_des_patients.csv", "text/csv")

with tab_sweep:
    st.subheader("Which matters more: testing more patients, or acting on the result?")
    st.markdown(
        f"""
This chart answers the question for **{SITE_NAMES[site]}**. It runs the model many times, changing
two things:

- **Across (x-axis):** the share of admissions that get a PCT within 24 hours, from 0% to 100%.
- **The three lines:** how often clinicians act on advice to stop, at the low end (35%), the base
  case (50%) and the high end (77%) of ward trials.

**Lower is better:** the y-axis is the mean days on antibiotics per admission. Everything else, including
repeat testing, stays at this hospital's current level.

**How to read it:** find the dashed line for a hospital's testing now. Moving **right** along a line shows
what testing more patients would gain. Moving **down** to a darker line shows what acting on more stop
advice would gain at that level of testing.
"""
    )
    if st.button("Run the sweep (about 20 seconds)", key="sweep_btn"):
        with st.spinner("Running 24 combinations..."):
            st.session_state["sweep"] = (site, cached_sweep(site, max(5, runs // 2)))
    sw = st.session_state.get("sweep")
    if sw and sw[0] == site:
        df = sw[1]
        st.plotly_chart(sweep_chart(df, site), width="stretch")

        def at(cov, adh):
            sub = df[df["adherence"] == adh].sort_values("coverage")
            return float(np.interp(cov, sub["coverage"], sub["mean_abx_days"]))

        now = FIRST_PCT_WITHIN_24H[site]
        adh_gain_now = 1000 * (at(now, 0.35) - at(now, 0.77))
        test_gain_mri = 1000 * (at(now, 0.5) - at(FIRST_PCT_WITHIN_24H["MRI"], 0.5))
        test_gain_all = 1000 * (at(now, 0.5) - at(1.0, 0.5))
        adh_gain_all = 1000 * (at(1.0, 0.35) - at(1.0, 0.77))
        st.markdown(
            f"""
**What it shows for {SITE_NAMES[site]}** (antibiotic days per 1,000 admissions):

- At today's testing ({100 * now:.1f}% within 24 h), moving from the low to the high end of acting on
  advice saves about **{adh_gain_now:,.0f}** days.
- Testing as often as MRI ({100 * FIRST_PCT_WITHIN_24H['MRI']:.1f}%) saves about **{test_gain_mri:,.0f}**
  days; testing every admission saves about **{test_gain_all:,.0f}** (both at 50% acting on advice).
- With every admission tested, the same improvement in acting on advice is worth about
  **{adh_gain_all:,.0f}** days: acting on advice matters more once more patients are tested.
"""
        )
        with st.expander("The numbers behind the chart"):
            table = df.pivot(index="coverage", columns="adherence", values="mean_abx_days").round(2)
            table.index = [f"{100 * c:.0f}% tested" for c in table.index]
            table.columns = [f"Acting on {a:.0%} of stop advice" for a in table.columns]
            st.dataframe(table, width="stretch")

with tab_about:
    st.subheader("What the model does")
    st.markdown(
        """
This is a **discrete-event simulation**: it follows simulated patients one at a time through a hospital
stay and records what happens to their antibiotics. It was built as a test bed for **implementation
factors**: how often PCT is tested, and how often clinicians act on the result.

**Each simulated patient:**
1. **Arrives** as an emergency admission already started on antibiotics, at a rate and time of day
   matching the chosen hospital.
2. Has a **hidden PCT course**: low from the start, raised and falling with treatment, or raised and not
   falling. Some are still rising when they arrive.
3. **May get a PCT test** within 24 hours, at the hospital's own rate, and may be re-tested on later
   morning blood rounds.
4. **Has a decision at each daily ward round.** If the latest reported result meets the stop rule, the
   clinician acts on it with a set probability. Taking a test and acting on it are separate: a result
   only counts once it is reported and a ward round has happened.
5. **Stops antibiotics** when PCT advice is acted on, or at the end of their usual course, whichever is
   first.

**Comparing scenarios:** both arms simulate the same patients with the same random draws, so a difference
between them comes from the scenario, not chance. Each scenario is run many times and the results averaged
with 95% confidence intervals.

**Hospitals:** each hospital has its own admissions and testing practice. PCT biology and clinician
behaviour are shared, because there is no reason for them to differ between hospitals.
"""
    )
    st.subheader("Where each value comes from")
    st.caption("Routine data: aggregate values from routinely collected data in a trusted research "
               "environment (no linked antibiotic decisions). Calibrated: the model was tuned until its "
               "own output matched the routine data. Literature: published trials. Assumption: no data.")
    st.table(derivation_table().set_index("Area"))
    st.subheader("Limitations")
    st.markdown(
        """
- **No antibiotic decision data.** Acting on stop advice comes from trials, which probably overstate
  routine practice.
- **Usual course length is borrowed** from the PRONTO trial; it is the largest source of uncertainty.
- **Who gets tested:** the model assumes extra tests reach patients like those tested now.
- **Not modelled:** transfer to ICU, discharge before the course ends, first PCTs after 24 hours, and
  staff capacity.
- **Confidence intervals** reflect simulation variability only, not uncertainty in the inputs.
"""
    )
    st.caption("University of Manchester and Manchester University NHS Foundation Trust. Code: "
               "github.com/tomwhknight/pct_des (private).")
