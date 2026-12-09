# Step 1 data check

**Decision: continue, with one design change.** The data can support the project, but BMI is missing for 39% of the planned test group (Panel 27). That fails the 25% limit set before looking. BMI should move out of the main cost model and into a second model.

## Go / no-go rules
| Rule (set in advance) | Result | Pass? |
|---|---|---|
| 2+ training panels and 1 later test panel with BMI measured before the outcome year | Panels 18-21, 23, 25; test on 27 | Yes |
| 1,500+ eligible people in the test panel | 2,523 (1,549 with BMI) | Yes |
| 75+ top-5% spenders in the test panel | 124 (80 with BMI) | Yes |
| Under 25% missing activity | 0.9% | Yes |
| Under 25% missing BMI | **38.6%** | **No** |
| Year 1 and year 2 spending can be linked | Yes | Yes |

## MEPS
Eligible = age 18-64 with employer or union coverage on Dec 31 of the first year. Spending is for the following year, in that year's dollars.

| Panel | Years | Eligible | With BMI | BMI missing | Top-5% spenders | Mean next-year spending (SE) |
|---|---|---|---|---|---|---|
| 18 | 2013-14 | 4,466 | 4,390 | 2% | 216 | $4,451 (247) |
| 19 | 2014-15 | 4,399 | 4,313 | 2% | 193 | $5,387 (366) |
| 20 | 2015-16 | 4,642 | 4,554 | 2% | 223 | $4,803 (249) |
| 21 | 2016-17 | 4,367 | 4,295 | 2% | 206 | $4,797 (214) |
| 22 | 2017-18 | 4,280 | 0 | not asked in time | 222 | $6,366 (376) |
| 23 | 2018-19 | 4,189 | 3,519 | 16% | 215 | $6,358 (266) |
| 24 | 2019-20 | 2,949 | 0 | not asked in time | 154 | $5,746 (471) |
| 25 | 2020-21 | 1,744 | 1,108 | 37% | 81 | $7,794 (617) |
| 26 | 2021-22 | 2,067 | 0 | not asked in time | 122 | $6,280 (376) |
| 27 | 2022-23 | 2,523 | 1,549 | 39% | 124 | $7,630 (508) |
| 28 | 2023-24 | 2,598 | 0 | not asked in time | 134 | $8,566 (498) |

Panels 23 and 24 were extended during COVID and give two more 2020-to-2021 groups with BMI (1,341 and 1,190 people). They contain people already in the table, so they are not extra independent people.

**Checks passed.** IDs are unique. Row counts and weighted totals match AHRQ's published figures for all 13 longitudinal files. Where the matching Full-Year file was downloaded (2018-2024), every eligible person linked and spending was identical. Rebuilding MEPS from an empty folder gave identical tables.

### Problems that affect the design
1. **BMI is not missing at random.** In Panel 27, people without BMI are younger (40 vs 43), less often White (56% vs 70%), and cost less the next year ($6,554 vs $8,384). Dropping them would bias both the costs and the fairness results.
2. **BMI nonresponse is coded "-1 Inapplicable".** Counting only "refused" or "don't know" would miss most of it.
3. **Race-specific high-cost results will be weak.** Top-5% spenders in Panel 27: Hispanic 5, Black 9, Asian 10, White 96. Adding Panel 28 gives 14, 19, 20 and 198.
4. **Few low-income people.** Panel 27 has 67 poor and 39 near-poor. Merge the lowest three income groups.
5. **Panel 25 is unusual.** AHRQ warns about its low response and phone interviews. Only 8% had zero spending, against 12-15% in other panels.
6. **No state in public MEPS.** Texas health profiles come from BRFSS; Texas-specific costs would be an assumption.
7. **Exercise is asked around the turn of the year** (round 3), so some answers may fall early in the outcome year.
8. **Possible double counting.** Recent MEPS spending may already include GLP-1 drugs. Step 7 must not add that cost twice.

### Variables
The full list by panel is in `data/tables/meps_variables.csv`. For panel year 1:

| Need | Variable | Availability |
|---|---|---|
| Total / private-insurer spending | `TOTEXPY1`, `TOTEXPY2` / `TOTPRVY2` | All panels |
| Employer coverage | `PRIEUY1`; monthly `PEGJAY1` to `PEGDEY1` | All |
| Holds own job's coverage | `HELD2X` | All |
| Age, sex, race/ethnicity | `AGEY1X`, `SEX`, `RACETHX` | All |
| Income, region | `POVCATY1`, `REGIONY1` | All |
| Conditions | `HIBPDXY1`, `CHOLDXY1`, others; diabetes `DIABDXY1`, then `DIABDXY1_M18` from Panel 23 | All, name change |
| BMI | `BMINDX3` (18-21), `ADBMI2` (23, 25, 27) | Not 22, 24, 26, 28 |
| Activity | `PHYEXE3` (half hour, moderate to vigorous, 5+ times a week) | All |
| Smoking | `ADSMOK2` (18-21, 10-13% missing), `OFTSMK3` (22 on, under 1%) | All, question changes |
| Weights and design | `LONGWT`; `LSAQWT` for BMI; `VARSTR`, `VARPSU` | All |

Height and weight are not public. Only computed BMI is.

## BRFSS
| | 2023 | 2024 | 2025 |
|---|---|---|---|
| Texas adults 18-64 | 6,787 | 8,715 | 4,227 |
| ...with an employer plan | 3,074 | 3,929 | 1,909 |
| States missing | KY, PA | TN | CA, MS, NV |
| BMI, diabetes, smoking, any exercise | Yes | Yes | Yes |
| 150-minute activity measure | Yes | No | No |

**Use 2024 as the main year**, not the newest. It has twice the Texas sample and includes California. Use 2023 for activity.

**Activity does not match MEPS.** Among people with employer plans, 86% report any exercise (BRFSS 2024), 65% meet the 150-minute guideline (BRFSS 2023), and 52% are active by the MEPS question (Panel 27). Step 6 cannot treat these as the same variable.

## ACS 2024
Wage and salary workers aged 18-64:

| Area | Group | People in sample | Mean age | Female | Employer insured |
|---|---|---|---|---|---|
| US | All | 1,290,253 | 40.0 | 49% | 75% |
| US | Tech | 39,445 | 40.0 | 32% | 90% |
| US | Manufacturing | 139,336 | 42.3 | 30% | 83% |
| Texas | All | 109,092 | 39.4 | 47% | 70% |
| Texas | Tech | 3,654 | 39.7 | 32% | 88% |
| Texas | Manufacturing | 10,538 | 41.9 | 28% | 78% |

- **Tech is not young on average.** It matches the all-worker mean age. The "young tech company" preset must be a chosen age mix, labeled as an assumption.
- 70% of state-by-detailed-industry cells have under 60 people, so the builder should use broad industries.
- "Tech" here means software, computing infrastructure/hosting, web search/information services, and computer systems design.

## Published effect sizes
`data/evidence/effect_sizes.csv` has 35 rows: 26 sourced, 4 needing a manual read, 5 assumptions without values. Some sourced rows have only one value, because the source gave no range.

| Topic | Finding | Source |
|---|---|---|
| Wellness | -$298 per employee per year in medical spending (95% CI -$1,201 to +$605), not significant | [BJ's trial, 3 years](https://doi.org/10.1377/hlthaff.2020.01808) |
| Wellness | No significant effect on medical spending after two years; participants were already cheaper beforehand | [Illinois study](https://doi.org/10.1093/qje/qjz023) |
| Diabetes prevention | 58% fewer new cases (48-66%) in the trial; 27% fewer over 15 years | [DPP](https://doi.org/10.1056/NEJMoa012512), [follow-up](https://doi.org/10.1016/S2213-8587(15)00291-0) |
| Diabetes prevention | -$4,552 over 2 years (95% CI -$13,231 to +$2,014), observational | [Real-world study](https://doi.org/10.2337/dc24-1110) |
| GLP-1 persistence | 33% at 1 year for 2021 starters, 61% for early-2024 starters | [JMCP 2026](https://doi.org/10.18553/jmcp.2026.32.3.281) |
| GLP-1 cost | Year 3 medical spending $930 **higher** than matched controls (95% CI $411 to $1,449) | [Prime poster](https://www.primetherapeutics.com/documents/d/primetherapeutics/EVT_EXT_670100-B_AMCPPstr_RealWld3YrCstImpAsstGLP1_R5-1_Web) |
| GLP-1 net price | $6,829 (semaglutide) and $7,973 (tirzepatide) a year; $449 a month direct to employers | [ICER](https://icer.org/wp-content/uploads/2025/12/ICER_Obesity_Final-Report_For-Publication_121625-1.pdf), [BioPharma Dive](https://www.biopharmadive.com/news/lilly-employer-direct-glp1-obesity-drugs-zepbound/813891/) |

A Novo Nordisk-funded study found the opposite on cost: $1,323 to $2,766 lower in year 2, excluding the drug. Both are in the file. The simulator should show results under each.

### Manual steps
These free articles block automated reading. Open each in a browser and save the PDF to `docs/papers/`:
1. [Illinois study, QJE 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6756192/): effect on total medical spending, with confidence interval.
2. [Illinois study, JAMA Internal Medicine 2020](https://pmc.ncbi.nlm.nih.gov/articles/PMC7251499/): medical use results.
3. [BJ's trial, JAMA 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6484807/): 18-month spending, with confidence interval.
4. [YMCA diabetes program, 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6702599/): whether "$0.2 lower (95% CI $56 lower to $56 higher)" is per quarter or per year.

## Recommended design for Steps 2-5
| Part | Data | Why |
|---|---|---|
| Main cost model, no BMI | Train on Panels 22-26 (15,229 people); test on 27 and 28 | Keeps everyone and gives two later test years, including the newest |
| Second model, with BMI | Train on Panels 18-21, 23, 25 (22,179 with BMI); test on 27 (1,549) | Shows what BMI adds; compare with the main features on the same people, using the BMI weight |
| Selection bias study | Panels 18-21 and 23 (21,071 with BMI) | Needs BMI, and these have the least missing |
| Fairness | Panels 27 and 28 together | Focus on cost error, calibration and health need; show race-specific high-cost results with intervals, plus a top-10% version |

Put spending in constant dollars before pooling years. Check results with and without Panel 25.
