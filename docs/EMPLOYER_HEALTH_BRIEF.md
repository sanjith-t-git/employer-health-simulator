# Employer Health Strategy Simulator

## Who and why
I am a CS master's student building a data science resume project aimed at benefits consulting and insurance roles (for example Lockton). I must be able to defend every modeling choice in an interview, so explain your reasoning briefly as you go. Time budget: **about 3 weeks**.

## Question
For a given workforce, which health strategy gives the best value over 1, 3 and 5 years, and for which groups: do nothing, wellness programs, GLP-1 coverage, or a mix?

The tool supports group-level cost planning. It does not judge or single out individual employees and is not medical advice. "Wellness programs save little" is a valid result.

## Step 1: data check (do this first, then stop and report)
1. **MEPS** (AHRQ Medical Expenditure Panel Survey): Full-Year Consolidated files and the two-year longitudinal panel files, several recent years.
   - Confirm: total expenditure, insurance type, age, sex, race/ethnicity, income, region, chronic conditions, BMI or height/weight, physical activity, smoking, survey weights, variance strata/PSU.
   - Find the actual variable names in the codebooks. Report which ones exist in which years.
   - Filter to working-age adults (for example 18 to 64) with employer-sponsored insurance. Report sample size per year and per subgroup.
2. **BRFSS** (CDC): health profiles (BMI category, activity, diabetes, smoking) by state, age and sex, including Texas.
3. **Census (ACS)**: age and sex mix by industry and state for the workforce builder.
4. **Published effect sizes**: gather sources for wellness programs (including the Illinois Workplace Wellness Study and the BJ's Wholesale randomized trial), diabetes prevention programs, and GLP-1 drugs (weight loss, persistence, cardiovascular and diabetes outcomes, net price). Record each as low, middle and high values with a citation. Never invent a number. If a value has no source, mark it as an assumption.

If a download needs a manual step, tell me exactly what to do. No synthetic substitute data for the core analysis.

## Step 2: cost prediction
- Target: next-year total medical spending, using the longitudinal panel so features come from year 1 and the outcome from year 2.
- Baselines: last year's spending; mean by age and sex group.
- Models: Tweedie or gamma GLM, two-part model (any spending, then amount), LightGBM.
- High-cost flag (for example top 5%): logistic regression vs LightGBM, calibrated. Evaluate with precision-recall and calibration curves.
- Validation: train on earlier panels, test on a later panel. Use survey weights where appropriate and explain the choice.
- Save trained models and cleaned data to files so the dashboard and simulator never retrain.

## Step 3: model explanations (SHAP)
- TreeSHAP on the LightGBM models: global importance and a few example explanations.
- State clearly that SHAP explains the model's predictions, not causes.

## Step 4: fairness checks
- Compare error, calibration and high-cost flag rates across age, sex, race/ethnicity and income groups.
- Test whether targeting by predicted cost under-identifies groups that spend less because of reduced access to care, not better health. Compare against a measure of health need such as number of chronic conditions.
- Do not use race as a model feature unless justified. Use it only for auditing. Report findings plainly, including problems.

## Step 5: selection bias study
- Naive comparison: spending of physically active vs inactive people.
- Adjusted: within BMI category and condition groups; propensity score matching; inverse probability weighting; optionally a doubly robust estimator.
- Show how much the estimated "savings" shrink after adjustment, overall and by group (for example higher-risk vs already healthy).
- State the limit: only measured factors are adjusted for; motivation and free time remain.

## Step 6: workforce builder
- Build a synthetic employer from industry, state, size and age/sex mix (Census), with health profiles from BRFSS and costs from the MEPS models.
- Include presets: young tech company, older manufacturer, Texas mixed workforce.

## Step 7: strategy simulator
- Strategies: do nothing; gym subsidy; coaching or trainer; diabetes prevention program; GLP-1 coverage (none, all eligible, higher-risk only, lifestyle program first, time-limited).
- Inputs: program cost, participation, persistence and dropout, effect size range, effect timing, drug net price, annual employee turnover, horizon.
- Monte Carlo with thousands of runs. Outputs: net cost vs do nothing at 1, 3 and 5 years with ranges, break-even year if any, and which assumptions change the answer most.
- Show medical savings separately from non-medical benefits (sick days, retention), and keep the latter optional and clearly labeled as assumptions.
- Model turnover explicitly: savings after an employee leaves do not accrue to the employer.

## Step 8: dashboard and write-up
- Streamlit: choose a workforce and strategies, see costs, ranges, break-even, SHAP views and fairness results.
- An "Assumptions and sources" page. Label every number as measured, modeled or assumed.
- README: question, data, methods, key findings, limits, how to run. Ask me before publishing or deploying anything.

## Plan
| Week | Goal |
|---|---|
| 1 | Data check, cleaning, cost models, high-cost flag, SHAP |
| 2 | Fairness checks, selection bias study, workforce builder |
| 3 | Simulator, dashboard, tests, README, interview walkthrough |

If time runs short, cut dashboard polish and extra strategies before cutting validation, fairness or the bias study.

## Engineering
Python (pandas, scikit-learn, statsmodels, LightGBM, shap), clear repo layout, scripts that rebuild everything from raw downloads, tests for data joins and simulator math, small commits, and a NOTES.md recording decisions and findings.
