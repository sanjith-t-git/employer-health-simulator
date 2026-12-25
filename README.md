# Employer Health Strategy Simulator

Which health strategy gives an employer the best value over 1, 3 and 5 years, and for which groups: do nothing, wellness programs, diabetes prevention, GLP-1 coverage, or a mix?

The project uses public US survey data and published trials. It supports group-level cost planning only. It does not judge individual employees and is not medical advice.

**[Open the live dashboard](https://sanjith-t-git.github.io/employer-health-simulator/)**

[![The live site: a dollar of health spending drawn as 100 pen lines. For a wellness program, 64 cents come back in lower medical bills and 36 do not](docs/website.png)](https://sanjith-t-git.github.io/employer-health-simulator/)

**Status:** complete. Steps 1-8: data check, cost models, explanations, fairness, selection bias, workforce builder, Monte Carlo simulator, Streamlit dashboard and website.

## Key findings
0. **No strategy reliably saves money within 5 years.** For a 1,000-person Texas workforce, diabetes prevention costs about $0 and a wellness program about $3.60 per employee per month. GLP-1 coverage for higher-risk employees costs about $8 per employee per month, and for everyone eligible about $18. The biggest unknown is how many eligible people start the drug. [Report](reports/05_simulator.md)
1. **Most of the "exercisers cost less" gap is selection.** Active employees cost $2,231 a year less; comparing similar people in a sample of 19,045 adults cuts this to $730 (95% CI $228-$1,144), and part of that may still be selection. [Report](reports/04_selection_bias.md)
2. **Wellness programs have not shown medical savings in randomized trials.** Two large trials found no significant effect on spending: -$298 a year at BJ's (95% CI -$1,201 to +$605), and -$40 a month at Illinois after two years. Illinois's randomized estimate for people who joined was +$18 a month in the first year, also not significant.
3. **Cost is a biased stand-in for health need.** At the same predicted risk, Black employees have more chronic conditions. Black, Hispanic and lower-income employees spend less than others with the same need. Cost-based targeting would under-select them. [Report](reports/03_fairness.md)
4. **Next-year cost is only partly predictable.** LightGBM explains 22% of the variation in later test years, and a Tweedie GLM explains 19%. BMI adds nothing once past spending and conditions are known. [Report](reports/02_cost_models.md)
5. **GLP-1 evidence conflicts.** Trials show 12-21% weight loss and 20% fewer heart attacks, strokes and cardiovascular deaths in people with heart disease. In a large insurer study, year-3 total cost was $4,490 higher for people who started a GLP-1 than for similar non-users, before drug rebates. [Evidence table](data/evidence/effect_sizes.csv)

## Data
| Source | Used for | Years |
|---|---|---|
| [MEPS](https://meps.ahrq.gov/) (AHRQ) | Spending, conditions and behaviors; two-year panels | 2013-2024 |
| [BRFSS](https://www.cdc.gov/brfss/) (CDC) | Health profiles by state, age and sex | 2023-2025 |
| [ACS PUMS](https://www.census.gov/programs-surveys/acs/microdata.html) (Census) | Age and sex mix by industry and state | 2024 |
| [BLS JOLTS](https://www.bls.gov/jlt/) | Employee turnover by industry | 2025 |
| Published trials and studies | Program and drug effects; every number cited | — |

Raw data (about 8 GB) is not in this repository. The scripts download it from the official sources and record checksums.

## Methods, in brief
- **Prediction setup:** features come from year 1 and the outcome from year 2. Models are trained on earlier panels and tested on later ones. Settings were chosen by cross-validation before testing.
- **Models:** baselines, Tweedie GLM, two-part model and LightGBM, plus a calibrated high-cost flag. Uncertainty uses a bootstrap that respects the survey design.
- **Explanations:** TreeSHAP. SHAP explains predictions, not causes.
- **Fairness:** race and income are used only for auditing. Checks cover calibration, errors and flag rates by group, and an equal-need comparison.
- **Simulator:** synthetic workforces from Census, CDC and MEPS group tables. Monte Carlo over every uncertain input, with turnover and drug persistence tracked year by year. Sensitivity ranking of inputs.
- **Selection bias:** stratification, regression adjustment, propensity matching, inverse probability weighting and a doubly robust estimator, with overlap and balance checks.

## How to run
Requires Python 3.11, about 10 GB of disk and about 15 minutes.

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
sh src/fix_lightgbm_mac.sh                 # macOS only, or: brew install libomp
.venv/bin/python -I src/download.py        # public data, about 8 GB
.venv/bin/python -I src/check_meps.py      # Step 1 checks
.venv/bin/python -I src/check_brfss_acs.py
.venv/bin/python -I src/build_evidence.py
.venv/bin/python -I src/build_clean.py     # Step 2
.venv/bin/python -I src/train.py
.venv/bin/python -I src/train_bmi.py
.venv/bin/python -I src/explain.py         # Step 3
.venv/bin/python -I src/fairness.py        # Step 4
.venv/bin/python -I src/selection_bias.py  # Step 5
.venv/bin/python -I src/workforce.py       # Step 6 (writes data/workforce/)
.venv/bin/python -I src/run_simulations.py # Step 7
.venv/bin/python -I -m pytest tests
```

## Website

**See it live: https://sanjith-t-git.github.io/employer-health-simulator/**

`web/` is an interactive version. It draws a dollar of health spending as 100 pen lines and shows how many come back in lower medical bills. Pick a program, state and industry, compare all nine programs, and change the numbers you don't believe. The simulator runs in the browser, and tests check it against the Python version.
```sh
.venv/bin/python src/web_export.py           # rebuild the site's data from data/workforce/
cd web && npm install
npm run dev                                 # or: npm run build, npm test
```

## Dashboard
The dashboard needs only the files in this repository, not the raw data:
```sh
.venv/bin/streamlit run app/app.py
```
Pick a preset or build a custom workforce, compare strategies over 1-5 years, see which assumptions matter, and pin your own values.

**Compare strategies:** every option for one workforce, with the range of simulated outcomes
![Compare strategies](docs/screenshots/1_compare.png)

**One strategy:** where the money goes each year, and the cumulative result
![One strategy](docs/screenshots/2_strategy.png)

| Workforce | Assumptions and sources |
|---|---|
| ![Workforce](docs/screenshots/3_workforce.png) | ![Assumptions](docs/screenshots/4_assumptions.png) |

## Layout
```
app/        Streamlit dashboard
web/        website, with tests against the Python simulator
src/        download, checks, models, fairness, selection bias, workforce, simulator
tests/      data rules, models, causal estimators, simulator
data/       tables/ (results), evidence/ (sourced effect sizes), workforce/ (grouped tables for the simulator), reference/ (price index)
models/     trained models (load with joblib; only load files you trust)
reports/    one report per step, with figures
NOTES.md    decisions and why
```

## Limits
These are survey data, not claims. The cost models use 2024 dollars; the simulator and the website use 2025 dollars. Costs were under-predicted by 7-9% in 2023-2024. Public MEPS has no state, so Texas health profiles come from BRFSS. Causal estimates adjust only for measured factors.

## License
MIT. See [LICENSE](LICENSE). The data comes from US government public-use files. Published study results are cited with their sources in `data/evidence/effect_sizes.csv`.
