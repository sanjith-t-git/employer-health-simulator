# Decisions and findings

## Step 1: data check (2026-12-08)
- **Sample:** age 18-64, employer/union coverage on Dec 31 of the base year. Nothing from the outcome year is used to select people, except that they were still observed. People who died in the window are kept.
- **Base-year BMI only.** Panels 22, 24, 26 and 28 have BMI only in the outcome year, so using it would leak the future.
- **BMI missing in Panel 27 is 38.6%,** over the 25% limit set in advance. Proposed: main model without BMI, second model with it. *Awaiting decision.*
- **All negative MEPS codes are missing**, including -1 for adults who skipped the BMI questionnaire.
- **Policyholder status uses round 2**, in the fall of the base year. Round 3 can fall in the outcome year.
- **Conditions:** nine groups. Four heart diagnoses count once, so one illness is not counted four times.
- **Standard errors** use strata and PSU, with the full file kept for subgroup estimates.
- **BRFSS:** propose 2024 as the main year and 2023 for activity.
- **Evidence:** a number is "sourced" only if it was read in the cited source. The four blocked papers were later read in a browser. Watch for minus signs lost when copying from PubMed Central.
- **Step 5 benchmark:** in the Illinois study, the naive estimate was -$137 a month and the randomized one +$18.
- **Go/no-go cutoffs** were our judgment, not published standards.

## Rebuild
    python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
    .venv/bin/python -I src/download.py          # about 8 GB on disk
    .venv/bin/python -I src/check_meps.py
    .venv/bin/python -I src/check_brfss_acs.py
    .venv/bin/python -I src/build_evidence.py
    .venv/bin/python -I -m pytest tests
