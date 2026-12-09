# Decisions and findings

## Step 1: data check (2026-12-08)
- **Sample:** age 18-64, employer/union coverage on Dec 31 of the base year. Nothing from the outcome year is used to select people, except that they were still observed. People who died in the window are kept.
- **Base-year BMI only.** Panels 22, 24, 26 and 28 have BMI only in the outcome year, so using it would leak the future.
- **BMI missing in Panel 27 is 38.6%,** over the 25% limit set in advance. Proposed: main model without BMI, second model with it. *Approved.*
- **All negative MEPS codes are missing**, including -1 for adults who skipped the BMI questionnaire.
- **Policyholder status uses round 2**, in the fall of the base year. Round 3 can fall in the outcome year.
- **Conditions:** nine groups. Four heart diagnoses count once, so one illness is not counted four times.
- **Standard errors** use strata and PSU, with the full file kept for subgroup estimates.
- **BRFSS:** propose 2024 as the main year and 2023 for activity.
- **Evidence:** a number is "sourced" only if it was read in the cited source. The four blocked papers were later read in a browser. Watch for minus signs lost when copying from PubMed Central.
- **Step 5 benchmark:** in the Illinois study, the naive estimate was -$137 a month and the randomized one +$18.
- **Go/no-go cutoffs** were our judgment, not published standards.

## Steps 2 and 3: cost models and SHAP (2026-12-08)
- **Two-model design approved.** Main model has no BMI. BMI added no predictive value in the second.
- **Model choice was fixed by cross-validation** before scoring the test panels. LightGBM won both tasks. The test results were not used to change anything.
- **Income left out of the predictors**, like race. An employer would not normally have it, and it could build unequal access into the predictions.
- **BMI weights:** `LSAQWT` covers only 1,152 of the 1,549 test people with BMI, so response weights were estimated instead. Reweighted panel 27 spending ($7,826) matches the full panel ($7,839).
- **Extended COVID panels not used**, because they repeat people already in panels 23 and 24.
- **Known issue:** totals 7-9% low in test years. Rescale in the simulator.
- **LightGBM on Mac:** run `sh src/fix_lightgbm_mac.sh` after installing.

## Steps 4 and 5: fairness and selection bias (2026-12-08)
- **Fairness:** calibration is similar across groups, but cost under-states need. At equal predicted risk, Black employees have +0.22 chronic conditions (0.12-0.34). Recommend need-based targeting for programs and cost-based prediction for budgets.
- **Need benchmark:** spending expected from age, sex, conditions and self-rated health. Self-reported diagnoses are themselves access-dependent.
- **Selection bias:** naive -$2,231/yr → doubly robust -$730/yr (67% smaller). Treat the remainder as a ceiling.
- **Matching** disagrees and is noisy; reported, not used as the headline.
- **Implied scale for the simulator:** about $61 per eligible employee per year from activity, before program costs.

## Steps 6-8: workforce, simulator, dashboard (2026-12-08)
- **Workforce:** Census mix × CDC BMI/diabetes × MEPS cell costs. Only grouped tables are saved, so the app runs without raw data and shares no person records.
- **Costs:** rescaled by 1/0.899, the latest test year's actual/predicted ratio, which was decided as a visible step after Step 2. Moved to 2025 dollars.
- **Plan share:** dollar-weighted private-insurer share = 80%.
- **Turnover:** upper bound = monthly separations x 12, which counts repeat leavers; the middle is 75% of that (assumed).
- **GLP-1 savings:** start in drug year 2 (assumed; adjustable). People who stop do not restart (assumed).
- **No medical trend**, since it affects every option. Discounting is optional.
- **Corrections before results:** wellness participation and GLP-1 persistence ranges did not match their sources. Added the DPP placebo rate (11.0 per 100 person-years) after reading the abstract.
- **Headline:** nothing reliably saves within 5 years. GLP-1 uptake (assumed) is the biggest driver.
- **Review fixes:**
  - Wellness effect = inverse-variance pool of BJ's and Illinois (-$261, CI -$1,268 to +$746), not BJ's alone, which had made wellness look best.
  - Gym and coaching benefits depend on the workforce's inactive share (participants less often inactive, assumed) and cost level.
  - Break-even is measured on the average path, not per run.

## Rebuild
    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    .venv/bin/python -I src/download.py          # about 8 GB on disk
    .venv/bin/python -I src/check_meps.py
    .venv/bin/python -I src/check_brfss_acs.py
    .venv/bin/python -I src/build_evidence.py
    sh src/fix_lightgbm_mac.sh                   # Mac only
    .venv/bin/python -I src/build_clean.py
    .venv/bin/python -I src/train.py
    .venv/bin/python -I src/train_bmi.py
    .venv/bin/python -I src/explain.py
    .venv/bin/python -I src/fairness.py
    .venv/bin/python -I src/selection_bias.py     # about 3 minutes
    .venv/bin/python -I src/workforce.py
    .venv/bin/python -I src/run_simulations.py
    .venv/bin/streamlit run app/app.py
    .venv/bin/python -I -m pytest tests
