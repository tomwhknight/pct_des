# Parked: scenario design and Streamlit app

Status: agreed in outline 2026-12-14, not built. Come back to this after the
TRE values are in and the model is calibrated.

## Why it matters

Routine data show low and very different PCT use: admissions with any PCT are
MRI 28.4%, NMG 6.3%, WYT 11.6% (TRE item 00). With these values, raising stop
adherence from 50% to 80% shortens mean antibiotic courses by only 0.02-0.10
days, against 0.36 days if nearly everyone is tested. How many patients get
tested is the biggest lever, and it differs most between hospitals.

## Scenario design (for the analysis/report)

Each hospital's own data is its baseline; every scenario is reported as a
change from that hospital's baseline, not as a raw comparison between hospitals
(case mix differs too).

1. **This hospital now**: each site with its own values (the calibration
   reference).
2. **Test like MRI**: NMG and WYT get MRI's testing rate, keeping their own
   arrivals and lab times. The strongest scenario: the target is already
   achieved locally.
3. **Every admission tested**: a theoretical maximum (what PCT could ever
   do), labelled clearly as an upper bound, not a target.
4. **Sweep**: % tested (0-100%) crossed with stop adherence; each hospital
   marked on the curve. Shows the value of each extra 10% tested and whether
   adherence only matters once testing is high.
5. **Repeat testing** as a separate lever from first-test coverage.

Decided against: a "trial-level testing" preset. Trial protocols do not
reflect routine care, so it is meaningless here. Adherence is a slider with
the literature range (35-77%) marked, with no "trial" preset.

### Who gets tested (targeting)

The model picks tested patients at random. In practice low-testing sites
probably test the sickest; extra tests would then go to less-sick patients
(often low PCT, who might stop sooner). Plan: add a targeting setting
(probability of testing rises with PCT/severity); random as base case,
targeted as sensitivity analysis. Evidence check: if MRI (high testing) has a
lower share of raised first PCTs than NMG (TRE item 09 by site), that supports
targeting.

Common random numbers already help here: each patient's testing draw is fixed,
so patients tested at 10% coverage are also tested at 30%; raising coverage
only adds patients.

### To build

- `run_scenarios(site)`: presets 1-3 with 95% CI for the change from baseline
- `sweep(site, testing=[...], adherence=[...])`: grid of results per site
- targeting parameter, default random
- an analysis script that saves the report tables

## Streamlit app

Split of jobs: analysis scripts produce the report's numbers; the app is the
test bed for exploring and showing stakeholders. Both call the same model
functions.

- Pick a hospital first; its baseline loads and is locked.
- Intervention side starts as a copy, with presets (Test like MRI; Every
  admission tested) then sliders: % tested, repeats, % seen, adherence, lab
  turnaround. Everything shown as a change from this hospital now.
- Tabs: Results; Where each hospital sits (sweep curve, sites marked);
  Calibration (TRE vs model by site); Parameters; Technical (shared biology).

Order: model functions, then analysis script, then app.
