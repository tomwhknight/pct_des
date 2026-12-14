"""Streamlit app: compare a baseline and an intervention scenario.

    streamlit run app/streamlit_app.py
"""

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))

from pct_des import compare, g, parameter_table  # noqa: E402
from pct_des.g import SITES  # noqa: E402

# Validated categorical slots (dataviz reference palette, light surface).
# Orange/aqua sit below 3:1 contrast, so every chart has a legend or direct
# labels and the Tables tab gives the same numbers.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK_2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
ARM_COLOURS = {"Baseline": BLUE, "Intervention": ORANGE}

st.set_page_config(page_title="PCT stopping test bed", layout="wide")
g.reset()
DEFAULTS = g.as_dict()


# ----------------------------------------------------------------------
# Widgets
# ----------------------------------------------------------------------
def scenario_controls(key, defaults):
    """Scenario levers for one arm. Returns a dict of g parameters."""
    p = {}
    p["pct_available"] = st.checkbox("PCT testing available", defaults["pct_available"], key=key + "avail")
    off = not p["pct_available"]

    st.markdown("**Stop rule**")
    p["pct_stop_threshold"] = st.radio(
        "Absolute threshold (ug/L)", [0.25, 0.5], horizontal=True, disabled=off,
        index=[0.25, 0.5].index(defaults["pct_stop_threshold"]), key=key + "thr")
    p["pct_stop_fall_frac"] = st.slider(
        "...or fall from peak of at least", 0.5, 0.95, defaults["pct_stop_fall_frac"], 0.05,
        disabled=off, key=key + "fall")

    st.markdown("**Testing**")
    p["p_pct0_taken"] = st.slider("Admission PCT taken", 0.0, 1.0, defaults["p_pct0_taken"], 0.05,
                                  disabled=off, key=key + "p0")
    p["p_repeat_2"] = st.slider("Repeat after 1st test", 0.0, 1.0, defaults["p_repeat_2"], 0.05,
                                disabled=off, key=key + "r2")
    p["p_repeat_3"] = st.slider("Repeat after 2nd test", 0.0, 1.0, defaults["p_repeat_3"], 0.05,
                                disabled=off, key=key + "r3")
    p["p_repeat_later"] = st.slider("Repeat after 3rd+ test", 0.0, 1.0, defaults["p_repeat_later"], 0.05,
                                    disabled=off, key=key + "rl")
    p["min_hours_between_tests"] = st.select_slider(
        "Minimum hours between tests", [12.0, 24.0, 48.0], defaults["min_hours_between_tests"],
        disabled=off, key=key + "gap")
    p["lab_tat_median_min"] = st.slider("Lab turnaround, median (min)", 20.0, 360.0,
                                        defaults["lab_tat_median_min"], 10.0, disabled=off, key=key + "tat")

    st.markdown("**Behaviour**")
    p["p_result_seen"] = st.slider("Result seen at review", 0.0, 1.0, defaults["p_result_seen"], 0.01,
                                   disabled=off, key=key + "seen")
    p["stop_adherence"] = st.slider("Act on stop advice", 0.0, 1.0, defaults["stop_adherence"], 0.05,
                                    disabled=off, key=key + "adh")
    p["stop_adherence_early"] = st.slider(
        "Act on stop advice early in the course", 0.0, 1.0, defaults["stop_adherence_early"], 0.05,
        disabled=off, key=key + "adh_e")
    p["early_period_h"] = st.slider("'Early' means the first ... hours", 0.0, 120.0,
                                    defaults["early_period_h"], 12.0, disabled=off, key=key + "early")
    st.caption("Continue advice is always followed; the course still ends at the usual length.")
    return p


def shared_controls():
    """Population and biology: the same in both arms."""
    p = {}
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Curve types**")
        p["p_low_pct"] = st.slider("Low from the start", 0.0, 1.0, DEFAULTS["p_low_pct"], 0.05)
        p["p_nonresponder"] = st.slider("Non-responders (of high PCT)", 0.0, 1.0, DEFAULTS["p_nonresponder"], 0.05)
        p["p_pre_peak"] = st.slider("Still rising at arrival (of high PCT)", 0.0, 1.0, DEFAULTS["p_pre_peak"], 0.05)
    with c2:
        st.markdown("**PCT values**")
        p["high_pct_median"] = st.slider("Peak PCT, median (ug/L)", 0.5, 20.0, DEFAULTS["high_pct_median"], 0.5)
        p["responder_half_life_median_h"] = st.slider(
            "Half-life in responders (h)", 12.0, 72.0, DEFAULTS["responder_half_life_median_h"], 2.0)
        p["pct_assay_cv"] = st.slider("Measurement noise (CV)", 0.0, 0.3, DEFAULTS["pct_assay_cv"], 0.01)
    with c3:
        st.markdown("**Usual care**")
        p["usual_duration_median_days"] = st.slider(
            "Usual course, median (days)", 2.0, 10.0, DEFAULTS["usual_duration_median_days"], 0.5)
        p["usual_duration_mult_nonresponder"] = st.slider(
            "Non-responders' course x", 1.0, 3.0, DEFAULTS["usual_duration_mult_nonresponder"], 0.1)
        p["usual_duration_mult_low"] = st.slider(
            "Low-PCT patients' course x", 0.3, 1.5, DEFAULTS["usual_duration_mult_low"], 0.1)
    return p


# ----------------------------------------------------------------------
# Charts
# ----------------------------------------------------------------------
def style(fig, x_title, y_title, height=360, legend=True):
    fig.update_layout(
        template="plotly_white", height=height, margin=dict(l=10, r=10, t=40, b=10),
        font=dict(color=INK_2, size=13), plot_bgcolor="#ffffff", paper_bgcolor="#ffffff",
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(color=INK_2)),
        hoverlabel=dict(bgcolor="#ffffff", font=dict(color=INK)),
    )
    fig.update_xaxes(title=x_title, showgrid=False, linecolor=AXIS, tickcolor=AXIS)
    fig.update_yaxes(title=y_title, gridcolor=GRID, linecolor=AXIS, zeroline=False)
    return fig


def grouped_histogram(base, intv, column, edges, x_title, labels):
    fig = go.Figure()
    for arm, df in (("Baseline", base), ("Intervention", intv)):
        values = df[column].dropna()
        counts, _ = np.histogram(values, bins=edges)
        pct = 100 * counts / max(len(df), 1)
        fig.add_bar(
            x=labels, y=pct, name=arm, marker=dict(color=ARM_COLOURS[arm], cornerradius=4,
                                                    line=dict(color="#ffffff", width=2)),
            hovertemplate="<b>%{y:.1f}%</b> of patients<br>" + arm + ", %{x}<extra></extra>",
        )
    fig.update_layout(barmode="group", bargap=0.25, bargroupgap=0.08)
    fig = style(fig, x_title, "% of patients")
    fig.update_xaxes(type="category")
    return fig


def bars_by_curve_type(base, intv):
    fig = go.Figure()
    order = ["low", "responder", "nonresponder"]
    names = ["Low from the start", "Responder", "Non-responder"]
    for arm, df in (("Baseline", base), ("Intervention", intv)):
        means = df.groupby("curve_type")["abx_duration_days"].mean().reindex(order)
        fig.add_bar(
            x=names, y=means.values, name=arm,
            marker=dict(color=ARM_COLOURS[arm], cornerradius=4, line=dict(color="#ffffff", width=2)),
            hovertemplate="<b>%{y:.2f} days</b><br>" + arm + ", %{x}<extra></extra>",
        )
    fig.update_layout(barmode="group", bargap=0.3, bargroupgap=0.08)
    return style(fig, "", "Mean days on antibiotics")


def example_curves(params):
    """Illustrative PCT curve for each type at median parameter values."""
    g.reset()
    g.update(params)
    hours = np.arange(0, 121, 2)
    peak = g.high_pct_median
    half = g.responder_half_life_median_h
    responder = np.maximum(peak * 0.5 ** (hours / half), g.pct_floor)
    nonresp = peak * (1 + g.nonresponder_daily_change) ** (hours / 24)
    tp = (g.pre_peak_hours_min + g.pre_peak_hours_max) / 2
    start = peak * g.pre_peak_start_frac
    rising = np.where(hours < tp, start * (peak / start) ** (hours / tp),
                      np.maximum(peak * 0.5 ** ((hours - tp) / half), g.pct_floor))
    low = np.full_like(hours, g.low_pct_median, dtype=float)
    g.reset()

    fig = go.Figure()
    series = [("Responder", responder, BLUE, "solid"), ("Responder, rising at arrival", rising, BLUE, "dot"),
              ("Non-responder", nonresp, ORANGE, "solid"), ("Low from the start", low, AQUA, "solid")]
    for name, y, colour, dash in series:
        fig.add_scatter(x=hours, y=y, name=name, mode="lines", line=dict(color=colour, width=2, dash=dash),
                        hovertemplate="<b>%{y:.2f} ug/L</b> " + name + "<extra></extra>")
    for thr in (0.25, 0.5):
        fig.add_hline(y=thr, line=dict(color=AXIS, width=1, dash="dash"))
        fig.add_annotation(x=hours[-1], y=math.log10(thr), text=f"stop threshold {thr}", showarrow=False,
                           xanchor="right", yanchor="bottom", font=dict(color=INK_2, size=11))
    fig.update_layout(hovermode="x unified")
    fig = style(fig, "Hours after arrival", "PCT (ug/L, log scale)", height=400)
    fig.update_yaxes(type="log")
    return fig


# ----------------------------------------------------------------------
# Running
# ----------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def run_comparison(base_json, intv_json):
    result = compare(json.loads(base_json), json.loads(intv_json))
    return result


def metric_row(result):
    b = result["baseline"]["summary"]["mean"]
    d = result["difference"]
    items = [
        ("Days on antibiotics", "mean_abx_days", "{:.2f}", "inverse"),
        ("Stopped on PCT (%)", "pct_stopped_by_pct", "{:.1f}", "normal"),
        ("Hours after stop advised", "mean_hours_after_support", "{:.1f}", "inverse"),
        ("Days saved", "mean_days_saved_vs_usual", "{:.2f}", "normal"),
    ]
    cols = st.columns(len(items))
    for col, (label, key, fmt, direction) in zip(cols, items):
        intv_value = result["intervention"]["summary"].loc[key, "mean"]
        delta = d.loc[key]
        col.metric(label, fmt.format(intv_value),
                   delta=f"{delta['mean']:+.2f} (95% CI {delta['lower_95']:+.2f} to {delta['upper_95']:+.2f})",
                   delta_color=direction,
                   help=f"{LABELS[key]}. Intervention shown; baseline {fmt.format(b[key])}. "
                        "Change is intervention minus baseline, paired by run.")


LABELS = {
    "n_patients": "Patients per run",
    "mean_abx_days": "Mean days on antibiotics",
    "median_abx_days": "Median days on antibiotics",
    "mean_days_saved_vs_usual": "Days saved vs usual course",
    "pct_stopped_by_pct": "Stopped on PCT advice (%)",
    "pct_with_stop_support": "Stop supported during course (%)",
    "mean_days_to_support": "Days from first dose to stop support",
    "mean_hours_after_support": "Hours on antibiotics after support (mean)",
    "median_hours_after_support": "Hours on antibiotics after support (median)",
    "mean_tests_per_patient": "PCT tests per patient",
    "pct_censored": "Still on antibiotics at end (%)",
}


def comparison_table(result):
    b, i, d = (result["baseline"]["summary"], result["intervention"]["summary"], result["difference"])
    out = pd.DataFrame({
        "Baseline": b["mean"], "Intervention": i["mean"], "Difference": d["mean"],
        "Difference 95% CI": [f"{lo:.2f} to {hi:.2f}" for lo, hi in zip(d["lower_95"], d["upper_95"])],
    })
    out.index = [LABELS.get(k, k) for k in out.index]
    return out.round(2)


# ----------------------------------------------------------------------
# Page
# ----------------------------------------------------------------------
st.title("PCT-guided antibiotic stopping: implementation test bed")
st.caption("Proof of concept. Most parameters are placeholders until routine data are fitted, "
           "so results show how the system behaves, not predictions for a real ward.")

with st.sidebar:
    st.header("Simulation")
    sim = {
        "number_of_runs": st.slider("Runs per scenario", 3, 50, 10),
        "site": st.selectbox("Site", list(SITES), index=list(SITES).index(DEFAULTS["site"]),
                             format_func={"MRI": "MRI", "NMG": "NMGH", "WYT": "Wythenshawe"}.get),
    }
    site_info = SITES[sim["site"]]
    sim |= {
        "mean_arrivals_per_day": st.slider(
            "Admissions on antibiotics per day", 5.0, 60.0, site_info["mean_per_day"], 0.1,
            key="arrivals_" + sim["site"],
            help=f"Routine data for this site: mean {site_info['mean_per_day']}, "
                 f"SD {site_info['sd_per_day']} per day."),
        "arrival_pattern": st.radio(
            "Arrival pattern", ["day_hour", "constant"], horizontal=True,
            format_func={"day_hour": "By day and hour", "constant": "Constant"}.get,
            help="'By day and hour' uses Wythenshawe's weekly ED arrival shape (used for all sites "
                 "for now), scaled to admissions per day."),
        "arrival_window_days": st.slider("Days of admissions", 7, 90, DEFAULTS["arrival_window_days"], 7),
        "master_seed": st.number_input("Random seed", value=DEFAULTS["master_seed"], step=1),
    }
    sim["sim_duration_days"] = sim["arrival_window_days"] + 30
    go_button = st.button("Run scenarios", type="primary", use_container_width=True)

tab_scen, tab_pop, tab_res, tab_tab, tab_par = st.tabs(
    ["Scenarios", "Population & biology", "Results", "Tables", "Parameters"])

with tab_scen:
    st.write("Set the implementation levers for each arm. Both arms simulate the same patients.")
    col_b, col_i = st.columns(2)
    with col_b:
        st.subheader("Baseline")
        base = scenario_controls("b_", DEFAULTS)
    with col_i:
        st.subheader("Intervention")
        intv_defaults = {**DEFAULTS, "stop_adherence": 0.8, "stop_adherence_early": 0.8}
        intv = scenario_controls("i_", intv_defaults)

with tab_pop:
    st.write("These describe the patients and are shared by both arms.")
    shared = shared_controls()
    st.markdown("**Example PCT curves at these settings**")
    st.plotly_chart(example_curves(shared), use_container_width=True)
    st.caption("Each simulated patient gets their own peak, half-life and noise around these shapes. "
               "Dashed lines: the two stop thresholds.")

if go_button:
    base_params = {**sim, **shared, **base}
    intv_params = {**sim, **shared, **intv}
    with st.spinner("Simulating..."):
        st.session_state["result"] = run_comparison(
            json.dumps(base_params, sort_keys=True, default=float),
            json.dumps(intv_params, sort_keys=True, default=float))

result = st.session_state.get("result")

with tab_res:
    if result is None:
        st.info("Set the scenarios, then press **Run scenarios** in the sidebar.")
    else:
        metric_row(result)
        pb, pi = result["baseline"]["patients"], result["intervention"]["patients"]
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Days on antibiotics**")
            edges = list(range(0, 16))
            labels = [f"{a}-{a + 1}" for a in edges[:-1]]
            st.plotly_chart(grouped_histogram(pb, pi, "abx_duration_days", edges, "Days", labels),
                            use_container_width=True)
        with c2:
            st.markdown("**Time on antibiotics after PCT first supported stopping**")
            edges = [0, 12, 24, 48, 72, 96, 144, 400]
            labels = ["<12 h", "12-24 h", "1-2 d", "2-3 d", "3-4 d", "4-6 d", "6+ d"]
            st.plotly_chart(grouped_histogram(pb, pi, "hours_on_abx_after_support", edges, "", labels),
                            use_container_width=True)
            st.caption("Percent of all patients; patients whose PCT never supported stopping are not shown.")
        st.markdown("**Mean days on antibiotics by PCT curve type**")
        st.plotly_chart(bars_by_curve_type(pb, pi), use_container_width=True)

with tab_tab:
    if result is None:
        st.info("Run the scenarios to see tables.")
    else:
        st.markdown("**Outcomes: mean across runs**")
        st.dataframe(comparison_table(result), use_container_width=True)
        st.markdown("**Run-by-run results**")
        c1, c2 = st.columns(2)
        c1.caption("Baseline")
        c1.dataframe(result["baseline"]["runs"].round(2), use_container_width=True)
        c2.caption("Intervention")
        c2.dataframe(result["intervention"]["runs"].round(2), use_container_width=True)
        both = pd.concat([result["baseline"]["patients"].assign(arm="baseline"),
                          result["intervention"]["patients"].assign(arm="intervention")])
        st.download_button("Download patient-level results (CSV)", both.to_csv(index=False),
                           "pct_des_patients.csv", "text/csv")

with tab_par:
    st.write("Every parameter, its default, and where the value comes from. "
             "Source: E = empirical, L = literature, A = assumption.")
    st.dataframe(parameter_table(), use_container_width=True, hide_index=True, height=600)
