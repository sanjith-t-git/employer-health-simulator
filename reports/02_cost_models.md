# Steps 2 and 3: cost models and explanations

**LightGBM predicts next-year cost best, but a simple regression comes close.** Adding BMI does not improve prediction. All models under-predict the newest years by 7-9%.

## Setup
- **Train:** panels 22-26 (15,229 people, outcomes 2018-2022). **Test:** panels 27 and 28 (5,121 people, outcomes 2023 and 2024).
- **Tuning:** each training panel was held out in turn. Settings and the winning model were fixed before the test panels were scored.
- **Dollars:** constant 2024 dollars, using the BEA health care price index.
- **Not used as predictors:** race/ethnicity and income. They are kept for the fairness audit.
- **Ranges:** 95% bootstrap intervals that resample whole survey clusters.

## Predicting cost (test panels)
| Model | R² | Average error (MAE) | Predicted / actual total |
|---|---|---|---|
| Last year's spending | -0.15 | $7,970 | 0.92 |
| Age and sex average | 0.02 | $8,939 | 0.87 |
| Two-part model | 0.17 | $7,390 | 0.92 |
| Tweedie GLM | 0.19 | $7,330 | 0.93 |
| **LightGBM** | **0.22** (0.18-0.27) | **$7,043** | 0.91 |

LightGBM beats the GLM on R² (by 0.01 to 0.05) and average error (by $178 to $361). On Tweedie deviance, the measure used for tuning, the gap could be zero, and in panel 28 alone the GLM is slightly better.

## Finding next year's top 5%
| Model | PR-AUC (random = 0.05) | High-cost people found when flagging 5% | Flags that were right |
|---|---|---|---|
| Last year's spending | 0.27 | 34% | 33% |
| Logistic regression | 0.35 | 39% | 38% |
| **LightGBM** | **0.38** (0.32-0.43) | **40%** | 39% |

LightGBM and logistic regression find about the same number of people. The flag still misses 6 in 10 future high-cost people, so it suits group planning, not decisions about individuals.

![Precision and recall](figures/precision_recall.png)

## Does BMI help?
Same people, same settings, with and without BMI. Trained on 22,179 people and tested on the 1,549 in panel 27 with BMI, reweighted to represent the whole panel.

| LightGBM | Without BMI | With BMI |
|---|---|---|
| R² | 0.270 | 0.267 |
| Average error | $6,333 | $6,337 |
| High-cost PR-AUC | 0.465 | 0.467 |

No model family improved. Past spending and conditions probably already carry what BMI would add. **This does not mean weight has no effect on health or cost**; it means BMI adds no extra predictive value here.

## What drives predictions (SHAP)
Last year's spending is the largest driver (26% of total SHAP importance in the cost model). Drug spending, prescription fills, office visits and number of conditions follow.

![SHAP importance](figures/shap_importance.png)

SHAP explains the model's predictions, **not causes**. Cutting someone's prescriptions would not cut their cost just because prescriptions raise the prediction. Three example explanations are in `data/tables/shap_examples.csv`.

## Calibration and limits
![Calibration](figures/calibration.png)

1. **Totals are too low:** 7% (GLM) to 9% (LightGBM), and about 10% for LightGBM in 2024. Costs grew faster than the price index, and LightGBM also ran 6% low in cross-validation. The simulator should scale predictions to a current total and show that step.
2. **High-cost chances run slightly high:** 5.7% predicted against 4.9% actual for LightGBM.
3. **Most individual variation is unpredictable.** Accidents, pregnancies and new diagnoses are not in last year's data.
4. **Survey weights are used in training and scoring,** because the goal is national averages. Unweighted training gave nearly the same result. So did dropping panel 25, though totals ran 2-3 points lower.

Full results: `data/tables/model_*.csv`, `bmi_*.csv`, `shap_*.csv`.
