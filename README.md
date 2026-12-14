# PCT-guided antibiotic decision making: a discrete-event simulation to inform implementation

A proof-of-concept discrete-event simulation (DES) of procalcitonin (PCT)-guided antibiotic
stopping for emergency medical admissions, with an interactive Streamlit app. It is a test bed for
**implementation factors**: how many patients are tested, how often they are re-tested, and how
often clinicians act on advice to stop.

The model is informed by aggregate routine data from three Manchester hospitals (Manchester Royal
Infirmary, North Manchester General and Wythenshawe) and by published trials.

**Try the interactive app:** https://pctdes-xb78v8abnnxc52heko4lc4.streamlit.app/

> **Proof of concept.** Results show how the system behaves under stated assumptions; they are not
> predictions. The routine data contain no antibiotic decisions, so how often stop advice is acted
> on, and the usual course length, come from the literature.

## Main finding

If Wythenshawe and North Manchester tested PCT as often as MRI (15.3% of admissions within 24 h,
against 5.3% and 1.8% now), the model estimates about **1,600 and 1,400 fewer antibiotic days a
year** respectively: roughly **1.5 days saved for each extra patient tested**. The saving per
admission is small (0.15 to 0.20 days) because most admissions would still not be tested. If every
admission were tested, mean antibiotic duration would fall by about 29%. Estimates depend most on
the assumed usual course length and on how often advice is acted on. Full results and sensitivity
analyses: [`docs/results_test_like_mri.md`](docs/results_test_like_mri.md).

## How the model works

![Model process](docs/figures/fig1_model_process.png)

Each simulated patient is an emergency admission already on antibiotics, arriving at the
hospital's own rate by hour and weekday. They have a hidden PCT course: low throughout, falling with
treatment, or not falling. Some are tested within 24 hours at the hospital's observed rate and may
be re-tested on later morning blood rounds. At each daily ward round, if the latest reported result
meets the stop rule (PCT < 0.25 ug/L or a fall of at least 80% from peak), the clinician acts on it
with a set probability. Otherwise the course runs to its usual length.

Both arms of a comparison simulate the same patients with the same random draws, so differences
come from the scenario, not chance. Results are averaged over many runs with 95% confidence
intervals (simulation variability only, not uncertainty in the inputs).

Hospitals differ only in admissions and testing practice. PCT biology is pooled across hospitals
and calibrated to routine data; clinician behaviour is shared and taken from the literature. Every
parameter, its value and how it was derived: [`docs/figures/fig2_parameters.md`](docs/figures/fig2_parameters.md).

## Data

The repository contains **only aggregate values** (counts over about three years, percentages and
percentiles) produced in a trusted research environment, plus an hourly arrival profile. No
patient-level data are included. Patient-level outputs from the app are simulated.

## Run it

```bash
pip install -r requirements.txt
streamlit run app/streamlit_app.py      # interactive app
python scripts/run_test_like_mri.py     # main scenario and sensitivity analyses
python scripts/make_figures.py          # report figures
python -m pytest -q                     # checks
```

The app lets you choose a hospital, start from "this hospital now", "test like MRI" or "every
admission tested", adjust testing and acting on advice, and see antibiotic days saved. A second tab
shows whether testing more patients or acting on more advice matters more.

## Layout

The code follows the [HSMA DES framework](https://des.hsma.co.uk/): a `g` class of parameters,
`Patient`, `Model` and `Trial` classes, and separate run functions.

```
src/pct_des/
  g.py              parameters, hospital values from routine data
  patient.py        Patient
  model.py          Model: arrivals, PCT course, testing, ward-round decisions
  trial.py          Trial: multiple runs, summary with 95% CI
  run.py            single_run / run_trial / compare / run_sites
  scenarios.py      presets and the testing vs acting-on-advice sweep
  calibration.py    model's version of the routine-data outputs
  derivation.py     table of how each value was derived
app/streamlit_app.py
scripts/            main scenario, figures, parameter table
docs/               results, figures, parameters
data/               hourly arrival profile
tests/
```

## Limitations

- No antibiotic decision data: acting on stop advice (50%, range 35-77%) comes from ward trials,
  which probably overstate routine practice.
- The usual course length (median 5 days) is borrowed from the PRONTO trial and is the largest
  source of uncertainty.
- Extra tests are assumed to reach patients like those tested now.
- Not modelled: transfer to ICU, discharge before the course ends, first PCTs after 24 hours, and
  staff capacity.

## Affiliation

The University of Manchester and Manchester University NHS Foundation Trust.
