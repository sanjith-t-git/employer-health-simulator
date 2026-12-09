# Step 5: selection bias in "exercisers cost less"

**Physically active employees cost $2,231 a year less, but after comparing similar people the gap falls to about $730, a two-thirds drop.** Even that $730 may still be partly selection, so it is a ceiling, not a program effect.

## Setup
- **Data:** panels 18-21 and 23 (outcome years 2014-2019), 19,045 adults with employer coverage and complete base-year data; 9,901 were active.
- **"Active":** at least 30 minutes of moderate or vigorous activity, 5+ times a week, in the base year.
- **Outcome:** next-year medical spending in 2024 dollars.
- **Ranges:** 95% bootstrap intervals (300 resamples by survey cluster), with propensity and outcome models refit each time.
- Race and income are used here only to remove bias from the comparison. They are not used for prediction.

## Results
| Method | Active minus inactive (per year) | 95% CI | Share of naive gap removed |
|---|---|---|---|
| Naive difference | -$2,231 | -$2,682 to -$1,765 | — |
| Within BMI x condition groups | -$1,645 | -$2,087 to -$1,114 | 26% |
| Regression adjustment | -$739 | -$1,147 to -$259 | 67% |
| Propensity matching (effect on the active) | +$176 | -$1,046 to +$356 | — |
| Inverse probability weighting | -$790 | -$1,198 to -$302 | 65% |
| **Doubly robust (AIPW)** | **-$730** | **-$1,144 to -$228** | **67%** |

The inactive group averaged $7,509.

**Each step of adjustment removes more of the gap** (inverse probability weighting):

![Adjustment steps](figures/selection_bias.png)

| Adjusted for | Difference |
|---|---|
| Nothing | -$2,231 |
| + Age, sex, race, income, region, year | -$1,978 |
| + BMI, smoking, chronic conditions | -$1,449 |
| + Self-rated health, last year's spending and use | -$790 |

The biggest drop comes from self-rated health and past spending. Active people were healthier before they reported being active.

## By group (doubly robust)
| Group | Naive | Adjusted | Adjusted as % of that group's inactive spending |
|---|---|---|---|
| Higher risk (BMI 30+, diabetes, hypertension, heart disease or high cholesterol) | -$2,146 | -$759 (-$1,325 to -$38) | 8% |
| Already healthy | -$1,355 | -$694 (-$1,283 to +$19) | 14% |

The two adjusted gaps are similar in dollars, and the intervals overlap.

## Checks
- **Overlap:** propensity scores range from 0.13 to 0.84, so every active person has comparable inactive people. No weights needed trimming.
- **Balance:** after weighting, all standardized mean differences are under 0.01 (largest before was 0.23).
- **Matching** is the odd one out and the least precise. Matching on one nearest neighbour uses few people, and the bootstrap is known to misjudge its uncertainty (Abadie and Imbens, 2008). The weighting and doubly robust methods agree with each other and with regression adjustment.

## Benchmark from a randomized trial
In the Illinois Workplace Wellness Study, participants vs non-participants suggested **-$137 a month**. The randomized estimate was **+$18 a month**, not significant. Our analysis shrinks the naive gap by two-thirds but does not reach zero. Like the trial, it suggests most of the naive "saving" is selection.

## Limits
1. **Only measured factors are adjusted.** Motivation, free time, income stability and health literacy are not. The remaining $730 should be read as a ceiling.
2. **Reverse timing is possible.** Activity is asked around the turn of the year, so an illness early in the outcome year could lower activity and raise spending.
3. **This is "being active", not "being offered a program".** In the BJ's trial, the program raised self-reported regular exercise by only 8 percentage points. Even if the full $730 were causal, that is about **$61 per eligible employee per year** (8.3% x $730), before program costs. That is the right scale for the simulator.
