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

## Layout

```
src/pct_des/
  g.py              global parameters + source tags (PARAM_INFO)
  patient.py        Patient (attributes only)
  model.py          Model: generators, PCT curve, stop decision, results
  trial.py          Trial: multiple runs, summary with 95% CI
  run.py            single_run / run_trial / compare
  distributions.py  seeded distributions with .sample()
app/streamlit_app.py
docs/parameters.md  parameter table (generated)
scripts/make_parameter_table.py
tests/test_model.py
archive/            previous version of the model
```

## Run

```bash
pip install -r requirements.txt
python run.py                          # baseline vs higher adherence, printed
streamlit run app/streamlit_app.py     # the app
python -m pytest -q                    # sanity checks
python scripts/make_parameter_table.py # regenerate docs/parameters.md after editing g.py
```
