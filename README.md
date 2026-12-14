# PCT-guided antibiotic stopping: a DES test bed

A proof-of-concept discrete-event simulation (SimPy) with a Streamlit app for exploring how
implementation factors (testing, result visibility, adherence to stop advice) change antibiotic
duration under procalcitonin (PCT)-guided stopping on general medical wards.

Structure follows the HSMA DES book (https://des.hsma.co.uk/): a `g` class of global
parameters, `Patient`, `Model` and `Trial` classes, and separate run functions.

**Status:** most parameters are placeholders (see `docs/parameters.md`) until values fitted to
routine data are added. Results show how the system behaves, not predictions for a real ward.

## How it works

Each patient arrives on antibiotics with a hidden PCT curve (low from the start, responder, or
non-responder; some still rising at arrival) and a usual course length. PCT tests are taken at
admission and on later blood rounds; results are reported after a lab turnaround. At each daily
ward round, if the latest reported results meet the stop rule (below 0.25 or 0.5 ug/L, or a set
fall from the peak), the clinician may see the result and may act on it. Continue advice is always
followed. The course ends at the first of: PCT-advised stop, usual length.

Both scenarios simulate the same patients (common random numbers), so differences come from the
scenario, not chance.

## Hospitals

Three sites (MRI, NMG, WYT). Each has its own values for how it works (arrivals, PCT testing, lab
turnaround: `SITE_SPECIFIC` and `SITE_PARAMS` in `g.py`). PCT biology is shared (pooled across
sites) and clinician behaviour is shared (from the literature). So far only admissions per day
differ; the rest are filled in from the TRE outputs.

## Calibration

`calibration.py` applies the TRE script's definitions (analysis/pct/01_pct_params.R, items 00-15)
to the simulated tests, so each TRE value can sit next to the model's.

## Layout

```
src/pct_des/
  g.py              global parameters + source tags (PARAM_INFO)
  patient.py        Patient (attributes only)
  model.py          Model: generators, PCT curve, stop decision, results
  trial.py          Trial: multiple runs, summary with 95% CI
  run.py            single_run / run_trial / compare / run_sites
  calibration.py    model's version of the TRE outputs
  scenarios.py      presets (this hospital now, test like MRI, every admission tested), sweep
  distributions.py  seeded distributions with .sample()
app/streamlit_app.py
docs/parameters.md  parameter table (generated)
docs/results_test_like_mri.md  key scenario: WYT and NMGH test like MRI
scripts/run_test_like_mri.py   regenerates it
assets/                        UoM and MFT logos for the app
scripts/make_parameter_table.py
tests/test_model.py
archive/            previous version of the model
```

## Run

```bash
pip install -r requirements.txt
python run.py                          # baseline vs higher adherence, printed
python -c "import sys; sys.path.insert(0,'src'); from pct_des import run_sites; print(run_sites()['summary'])"
streamlit run app/streamlit_app.py     # the app
python -m pytest -q                    # sanity checks
python scripts/make_parameter_table.py # regenerate docs/parameters.md after editing g.py
```
