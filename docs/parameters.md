# Parameters

Generated from `src/pct_des/g.py` by `scripts/make_parameter_table.py`. Edit `g.py`, not this file.

**Source:** E = empirical (your data or a trial's data), L = literature, A = assumption.
**Setting:** where the number comes from (ED, ICU, Ward). "TRE item n" refers to the routine-data
extraction list; those values replace the placeholder when available.
**Scenario lever:** can differ between baseline and intervention in the app.


## Arrivals

| Parameter | Default | Unit | Source | Setting | Scenario lever | Notes / where to refine |
|---|---|---|---|---|---|---|
| site | WYT | - | - | - |  | MRI, NMG or WYT |
| mean_arrivals_per_day | 29.6 | patients/day | E | Admissions |  | Admissions on antibiotics per day (routine data): WYT 29.6 (SD 6.1), MRI 26.0 (5.5), NMG 19.7 (4.6) |
| arrival_pattern | day_hour | - | E | ED |  | Shape only: hourly ED arrivals by weekday at WYT, from the emergency care DES (data/arrival_profile_WYT.csv). All ED attendances, not only admissions; also used for MRI and NMG until their own profiles exist |

## PCT biology

| Parameter | Default | Unit | Source | Setting | Scenario lever | Notes / where to refine |
|---|---|---|---|---|---|---|
| p_low_pct | 0.6 | proportion | E | ED |  | PRONTO Table s14: ~60% <0.5 ug/L. TRE item 9 |
| p_nonresponder | 0.2 | proportion | A | - |  | TRE item 11; Meisner 2002 |
| p_pre_peak | 0.3 | proportion | A | - |  | TRE item 13 |
| low_pct_median | 0.1 | ug/L | A | - |  | TRE item 9 |
| low_pct_sigma | 0.7 | SD log | A | - |  | TRE item 9 |
| high_pct_median | 2.5 | ug/L | E | ED |  | Fitted to PRONTO bands 0.5-1.9 / >=2. TRE item 10 |
| high_pct_sigma | 1.3 | SD log | E | ED |  | As above |
| responder_half_life_median_h | 24.0 | hours | L | - |  | Meisner 2002 (~24 h). TRE item 12 |
| responder_half_life_sigma | 0.35 | SD log | A | - |  | TRE item 12 |
| nonresponder_daily_change | 0.0 | fraction/day | A | - |  |  |
| pre_peak_hours_min | 6.0 | hours | L | - |  | PCT peaks 12-24 h after insult |
| pre_peak_hours_max | 24.0 | hours | L | - |  | As above |
| pre_peak_start_frac | 0.5 | fraction | A | - |  |  |
| pct_floor | 0.05 | ug/L | A | - |  |  |
| pct_assay_cv | 0.1 | CV | A | - |  | Assay documentation |

## Antibiotics

| Parameter | Default | Unit | Source | Setting | Scenario lever | Notes / where to refine |
|---|---|---|---|---|---|---|
| abx_first_dose_median_min | 60.0 | minutes | E | ED |  | PRONTO Table s19 (prescribed to given 27 min, plus assessment) |
| abx_first_dose_sigma | 0.6 | SD log | A | - |  |  |
| usual_duration_median_days | 5.0 | days | E | ED |  | PRONTO Table 4: any antibiotic median 5 days |
| usual_duration_sigma | 0.5 | SD log | A | - |  |  |
| usual_duration_mult_low | 0.8 | multiplier | A | - |  | Links usual course to curve type |
| usual_duration_mult_responder | 1.0 | multiplier | A | - |  |  |
| usual_duration_mult_nonresponder | 1.5 | multiplier | A | - |  |  |
| max_duration_days | 14.0 | days | A | - |  |  |

## Testing

| Parameter | Default | Unit | Source | Setting | Scenario lever | Notes / where to refine |
|---|---|---|---|---|---|---|
| pct_available | True | on/off | - | - | yes | Off = no-PCT reference |
| p_pct0_taken | 0.95 | proportion | E | ED | yes | PRONTO Table 2: 94.8%. TRE item 3 |
| first_pct_median_h | 2.0 | hours | A | - |  | TRE item 2 |
| first_pct_sigma | 0.8 | SD log | A | - |  | TRE item 2 |
| p_repeat_2 | 0.5 | proportion | A | - | yes | TRE item 4 |
| p_repeat_3 | 0.4 | proportion | A | - | yes | TRE item 4 |
| p_repeat_later | 0.3 | proportion | A | - | yes | TRE item 4 |
| max_pct_tests | 7 | count | A | - | yes |  |
| min_hours_between_tests | 12.0 | hours | A | - | yes | TRE item 6 |
| blood_round_hour | 7 | hour of day | A | - |  | TRE item 7 |
| lab_tat_median_min | 90.0 | minutes | A | - | yes | TRE item 8 |
| lab_tat_sigma | 0.5 | SD log | A | - |  | TRE item 8 |

## Stop rule

| Parameter | Default | Unit | Source | Setting | Scenario lever | Notes / where to refine |
|---|---|---|---|---|---|---|
| pct_stop_threshold | 0.25 | ug/L | L | Ward/ICU | yes | 0.25 (ward trials, e.g. ProHOSP) or 0.5 (ICU trials) |
| pct_stop_fall_frac | 0.8 | fraction | L | Ward/ICU | yes | >=80% fall from peak |

## Reviews

| Parameter | Default | Unit | Source | Setting | Scenario lever | Notes / where to refine |
|---|---|---|---|---|---|---|
| min_hours_to_first_review | 4.0 | hours | A | - |  | PRONTO: senior review median 3 h |
| ward_round_start_hour | 9 | hour of day | A | - |  |  |
| ward_round_end_hour | 12 | hour of day | A | - |  |  |

## Behaviour

| Parameter | Default | Unit | Source | Setting | Scenario lever | Notes / where to refine |
|---|---|---|---|---|---|---|
| p_result_seen | 0.64 | proportion | L | ED | yes | PRONTO Table 2: 63.5% seen |
| stop_adherence | 0.5 | proportion | L | Ward | yes | Base case 50%; ward trials 35-77% (Airtable) |
| stop_adherence_early | 0.5 | proportion | L | ICU | yes | ADAPT-Sepsis: lower adherence to early stop advice |
| early_period_h | 48.0 | hours | A | - | yes |  |

## Simulation

| Parameter | Default | Unit | Source | Setting | Scenario lever | Notes / where to refine |
|---|---|---|---|---|---|---|
| master_seed | 42 | - | - | - |  |  |
| number_of_runs | 10 | - | - | - |  |  |
| arrival_window_days | 28 | days | - | - |  |  |
| sim_duration_days | 60 | days | - | - |  |  |
