# Step 4: fairness checks

**Overall, the cost model is fairly well calibrated across groups. The problem is the target: cost is a poor stand-in for health need.** At the same predicted risk, Black employees are sicker than White employees. A top-5% flag based on predicted cost would pick fewer Black, Hispanic and low-income employees than a flag based on health need.

## How the check was done
- **Model:** the main LightGBM model, without race or income.
- **Samples:** the test panels (27 and 28, 5,121 people). A second check uses the training panels (22-26, 15,229 people), each predicted by a model that never saw that panel.
- **Ranges:** 95% bootstrap intervals by survey cluster. Groups have only 7 to 198 high-cost people, so recall by race is imprecise.

## 1. Calibration: predicted / actual spending
| Group | Test panels | Training panels |
|---|---|---|
| White | 0.88 (0.83-0.94) | 0.95 (0.91-0.99) |
| Black | 0.93 (0.77-1.19) | 0.93 (0.80-1.09) |
| Hispanic | **1.23 (1.08-1.39)** | 0.92 (0.80-1.07) |
| Asian | 0.94 (0.75-1.15) | 1.09 (0.97-1.23) |
| Income under 200% of poverty | 0.88 (0.75-1.12) | 0.94 (0.84-1.05) |

Most groups are under-predicted by about the same amount as the overall total. Hispanic employees were over-predicted in the test years but not in training, so this may be noise. Recheck it with new data.

## 2. At the same predicted risk, are some groups sicker?
![Same risk, more conditions](figures/fairness_same_risk.png)

**Extra chronic conditions compared with White employees at the same predicted risk** (bands above the median):
- **Black: +0.22 (0.12 to 0.34)**
- Hispanic: +0.01 (-0.11 to 0.15)
- Asian: -0.35 (-0.56 to -0.06)

This is the pattern [Obermeyer et al. (Science, 2019)](https://doi.org/10.1126/science.aax2342) found in a commercial algorithm. If spending is lower at the same level of illness, a model trained on spending will under-rate the illness.

## 3. Same health need, less spending
Each group's spending is compared with the average for people of the same age, sex, conditions and self-rated health. 1.00 means "spends like others with the same need".

| Group | Actual (test) | Actual (training) | Model (test) |
|---|---|---|---|
| White | 1.12 | 1.06 | 0.98 |
| Black | **0.81** | **0.89** | 0.75 |
| Hispanic | **0.57** | **0.84** | 0.70 |
| Income under 200% of poverty | **0.79** | **0.84** | 0.70 |

At the same need, Black, Hispanic and lower-income employees spend less. The model copies that pattern. The data cannot say how much is lower access (cost-sharing, time off work, distance) and how much is other factors.

## 4. Who gets flagged: cost vs need
Share of each group flagged when 5% of everyone is selected:

| Group | By predicted cost: test | By need: test | By predicted cost: training | By need: training |
|---|---|---|---|---|
| Black | 4.4% | 7.5% | 4.0% | 5.5% |
| Hispanic | 1.8% | 3.3% | 2.3% | 3.7% |
| Income under 200% of poverty | **1.3%** | **5.8%** | 4.0% | 6.0% |
| White | 6.0% | 6.6% | 6.1% | 6.1% |

The need score ranks people by number of conditions, then self-rated health. It also has trade-offs: it flags far more people aged 55-64 and almost no one under 35.

## What this means
1. **Use predicted cost for budgeting** (how much a workforce will cost), not to decide who gets programs.
2. **For outreach** such as diabetes prevention or GLP-1 eligibility, target on health need (conditions, BMI, lab values), not predicted cost.
3. **The simulator** will let users choose cost-based or need-based targeting and show the difference.

Limitations: race was audited only, never used in the models. The test samples are small. "Need" is based on self-reported diagnoses, which also depend on seeing a doctor, so need may itself be under-counted for groups with less access.
