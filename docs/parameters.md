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
| p_low_pct | 0.7 | proportion | E | Admissions |  | Calibrated so simulated first-PCT bands match TRE item 09 (pooled 51/15/18/16%) |
| p_nonresponder | 0.2 | proportion | A | - |  | TRE item 11; Meisner 2002 |
| p_pre_peak | 0.3 | proportion | A | - |  | TRE item 13 |
| low_pct_median | 0.16 | ug/L | E | Admissions |  | Fitted: P(<0.25 | <0.5) = 77% (TRE item 09) |
| low_pct_sigma | 0.7 | SD log | A | - |  | Not identifiable from bands; % below detection would help |
| high_pct_median | 1.2 | ug/L | E | Admissions |  | Calibrated to TRE items 09-10; simulated first PCT >= 0.5: median 1.9, p90 23 (data ~1.85, ~26) |
| high_pct_sigma | 2.0 | SD log | E | Admissions |  | As above: long tail |
| responder_half_life_median_h | 40.0 | hours | E | Admissions |  | Calibrated to TRE item 12, MRI only (n 244; p10-p90 21, 26.5, 34.8, 49, 69.8 h); simulated item 12: 19.7, 25.6, 34.1, 44.4, 63.0. Literature ~24 h (Meisner 2002) |
| responder_half_life_sigma | 0.45 | SD log | E | Admissions |  | As above |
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
| usual_duration_median_days | 5.0 | days | L | ED |  | PRONTO Table 4: any antibiotic median 5 days (IQR 1-9). No course-length data in the TRE; sensitivity range 3-7 days |
| usual_duration_sigma | 0.5 | SD log | A | - |  |  |
| usual_duration_mult_low | 0.8 | multiplier | A | - |  | Links usual course to curve type |
| usual_duration_mult_responder | 1.0 | multiplier | A | - |  |  |
| usual_duration_mult_nonresponder | 1.5 | multiplier | A | - |  |  |
| max_duration_days | 14.0 | days | A | - |  |  |

## Testing

| Parameter | Default | Unit | Source | Setting | Scenario lever | Notes / where to refine |
|---|---|---|---|---|---|---|
| pct_available | True | on/off | - | - | yes | Off = no-PCT reference |
| p_pct0_taken | 0.95 | proportion | E | Admissions | yes | Default: PRONTO trial 94.8%. Per site, TRE item 03 (first PCT within 24 h): MRI 15.3%, NMG 1.8%, WYT 5.3%. Any PCT before ICU: 28.4%, 6.3%, 11.6% |
| p_first_pct_before_arrival | 0.0 | proportion | A | - |  | TRE item 2 (percent_before_arrival) |
| first_pct_median_h | 2.0 | hours | A | - |  | TRE item 2 |
| first_pct_sigma | 0.8 | SD log | A | - |  | TRE item 2 |
| first_pct_cdf | None | points | E | Admissions |  | Per site: TRE item 2 percentiles, limited to first PCT within 24 h. Median ~1.9 h MRI, ~0.7 h WYT, ~7.6 h NMG |
| p_repeat_2 | 0.5 | proportion | E | Admissions | yes | Per site, TRE item 4 (whole stay): MRI 34%, NMG 18%, WYT 27% |
| p_repeat_3 | 0.4 | proportion | E | Admissions | yes | Per site, TRE item 4 (whole stay): MRI 45%, NMG 34%, WYT 38% |
| p_repeat_later | 0.3 | proportion | E | Admissions | yes | Per site, TRE item 4 (whole stay): MRI 52%, NMG 45%, WYT 51% |
| p_repeat_by_band | None | dict | A | - |  | TRE item 5; None = same for all bands |
| max_pct_tests | 7 | count | A | - | yes |  |
| repeat_timing | blood_round | - | A | - |  | blood_round or gap; TRE items 6-7 decide |
| min_hours_between_tests | 12.0 | hours | A | - | yes | Used with blood_round timing |
| test_gap_median_h | 24.0 | hours | A | - |  | Used with gap timing. TRE item 6 |
| test_gap_sigma | 0.5 | SD log | A | - |  | TRE item 6 |
| blood_round_hour | 7 | hour of day | A | - |  | TRE item 7 |
| lab_tat_median_min | 90.0 | minutes | A | - | yes | TRE item 8 (daytime) |
| lab_tat_sigma | 0.5 | SD log | A | - |  | TRE item 8 (daytime) |
| lab_tat_median_min_night | 90.0 | minutes | A | - |  | TRE item 8 (22:00-06:00) |
| lab_tat_sigma_night | 0.5 | SD log | A | - |  | TRE item 8 (22:00-06:00) |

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
| p_result_seen | 1.0 | proportion | A | - | yes | 1.0: already inside stop_adherence (trial adherence counts missed advice). PRONTO's 63.5% seen was early, in ED, not at ward reviews, so not applied; kept as a lever for visibility scenarios |
| stop_adherence | 0.5 | proportion | L | Ward | yes | Base case 50%; ward trials 35-77% (Airtable). Share of stop advice acted on, including advice not seen |
| stop_adherence_early | 0.5 | proportion | L | ICU | yes | ADAPT-Sepsis: lower adherence to early stop advice |
| early_period_h | 48.0 | hours | A | - | yes |  |

## Simulation

| Parameter | Default | Unit | Source | Setting | Scenario lever | Notes / where to refine |
|---|---|---|---|---|---|---|
| master_seed | 42 | - | - | - |  |  |
| number_of_runs | 10 | - | - | - |  |  |
| arrival_window_days | 28 | days | - | - |  |  |
| sim_duration_days | 60 | days | - | - |  |  |
