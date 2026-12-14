| Area | What | Value | How it was derived | Source |
|---|---|---|---|---|
| Admissions | Admissions on antibiotics per day | MRI 26.0 · WYT 29.6 · NMGH 19.7 | Routine data: adults admitted through ED with antibiotics started in ED, ~1,100 days per site | Routine data |
| Admissions | Busier and quieter hours and days | Weekly pattern, busiest around midday | Hourly ED arrivals by weekday at Wythenshawe (from an earlier emergency care model), used as a shape only and scaled to each hospital's admissions. Same shape for all three hospitals | Routine data (proxy) |
| Testing | Admissions with a PCT within 24 h | MRI 15.3% · WYT 5.3% · NMGH 1.8% | Routine data, ward care before any ICU stay. First tests after 24 h are left out: they are more likely to be reactive tests than tests to guide the course | Routine data |
| Testing | Time from arrival to first PCT | MRI median 18 h (all tests) · WYT median 39 h (all tests) · NMGH median 68 h (all tests) | Routine data percentiles, limited to first tests within 24 h; 15% sampled before the recorded arrival at MRI and Wythenshawe | Routine data |
| Testing | Chance of another test (after 1st / 2nd / 3rd+) | MRI 34/45/52% · WYT 27/38/51% · NMGH 18/34/45% | Routine data, whole stay before ICU. In the model testing stops when antibiotics stop | Routine data |
| Testing | When repeat tests are taken | Morning blood round, 07:00, at least 12 h apart | Assumption | Assumption |
| Testing | Lab turnaround | median 90 min | Assumption (rarely matters: results are back before the next ward round) | Assumption |
| PCT values | First PCT, by band (<0.25 / 0.25-0.5 / 0.5-2 / 2+ ug/L) | 50 / 16 / 17 / 16% (pooled) | Model calibrated so its first tests match routine data: 70% of patients have a low PCT from the start; the rest have a raised peak with a long tail (median ~1.9 ug/L among those >= 0.5). Shared by all hospitals | Routine data (calibrated) |
| PCT values | How fast PCT falls in patients who respond | half-life median 40 h | Calibrated to MRI routine data (n = 244; observed median 34.8 h in patients falling >20% at 12-48 h; that filter hides slow fallers). Literature: ~24 h | Routine data (calibrated) |
| PCT values | Patients whose PCT does not fall / still rising at arrival | 20% / 30% of those with a raised PCT | Assumption | Assumption |
| Decisions | Stop rule | PCT < 0.25 ug/L (or 0.5), or a fall of 80% from peak | Algorithms used in ward trials of PCT-guided stopping | Literature |
| Decisions | When decisions are made | Daily ward round 09:00-12:00 | Assumption: a result only counts at a ward round after it is reported | Assumption |
| Decisions | Stop advice acted on | 50% (range 35-77%) | Ward trials in a systematic review. Includes advice that was not seen | Literature |
| Decisions | Continue advice followed | 100% | Clinicians rarely stop early against PCT advice | Literature / assumption |
| Antibiotics | Usual course if PCT does not stop it | median 5 days (longer if PCT stays high, shorter if low) | PRONTO trial (ED, any antibiotic, median 5 days). No course-length data in the routine data; the largest source of uncertainty | Literature |
| Antibiotics | Arrival to first dose | median 60 min | PRONTO trial | Literature |
