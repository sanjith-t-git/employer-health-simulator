# Steps 6 and 7: workforce builder and strategy simulator

**Main result:** in all three presets, no strategy reliably saves money within 5 years. The two cheapest are not clearly better than doing nothing: diabetes prevention costs about $0 and wellness has a 50/50 chance of saving. GLP-1 coverage restricted to higher-risk employees costs about **$8 per employee per month** (Texas preset). Covering everyone eligible costs about **$18**.

This is a model, not a forecast. Every input carries a status label (sourced, measured, modeled or assumed), and the result that changes most with the inputs is GLP-1 uptake, which is assumed.

## Step 6: building a workforce
Three public sources are combined. Only grouped tables are saved (`data/workforce/`, under 400 KB), so the dashboard runs without the raw data.

| Piece | Source | Detail |
|---|---|---|
| Age and sex mix | Census ACS 2024 | Wage workers 18-64 with employer coverage, by state and industry. Falls back to national if a state has fewer than 300 sampled workers |
| BMI and diabetes | CDC BRFSS 2024 | Adults with employer coverage, by state, age and sex. Small states are blended toward national (pseudo-count 150, assumed) |
| Cost, activity and eligibility | MEPS panels 23, 25, 27 | 6,176 employer-insured adults with measured BMI, grouped by age x sex x BMI x diabetes, weighted for BMI nonresponse |
| Turnover | BLS JOLTS 2025 | Monthly separations rate x 12, by industry |
| Diabetes extra cost | MEPS, Tweedie GLM | **$7,496/yr** (95% CI $6,469-$8,654), adjusted for age, sex and BMI |

**Costs** are the Step 2 model's predictions, rescaled by 1/0.899. That factor is actual over predicted spending in the newest test year. The result is then moved to 2025 dollars. The plan pays **80%** of spending (MEPS, private insurer share).

**The presets:**

| Preset | Employees | Eligible for GLP-1 (all / higher-risk) | Turnover upper bound |
|---|---|---|---|
| Young tech company (CA) | 400 | 140 / 57 | 34% |
| Older manufacturer (OH) | 800 | 408 / 179 | 29% |
| Texas mixed workforce | 1,000 | 434 / 189 | 40% |

The tech and manufacturing age mixes are **assumed**: Census tech workers are not younger on average. The Texas preset is entirely as measured.

## Step 7: the simulator
Each run:
1. **Draws every input** from a triangular range (low, middle, high).
2. **Follows people year by year:**
   - Employees leave at the turnover rate and take their future savings with them.
   - GLP-1 starters either stay on the drug or stop, at published persistence rates. People who stop pay part of the year.
   - Savings begin in a person's second year on the drug (assumed; adjustable).
3. **Adds up** program cost, drug cost and medical savings, and optionally sick days.

The presets use 5,000 runs each. Leaving out medical inflation is deliberate: it would raise both "do nothing" and every strategy.

### Results: extra cost per employee per month, 5 years
![Texas comparison](figures/sim_compare_texas.png)

| Strategy | Young tech | Older manufacturer | Texas mixed |
|---|---|---|---|
| Wellness program | -$1.40 | -$1.40 | -$1.39 (54% chance of saving) |
| Diabetes prevention program | -$0.15 | -$0.26 | -$0.08 (52%) |
| Gym subsidy | $6.01 | $6.00 | $6.01 |
| Mix: diabetes prevention + GLP-1 higher-risk | $5.94 | $9.33 | $7.73 |
| GLP-1: higher-risk only | $6.05 | $9.56 | $7.81 |
| GLP-1: lifestyle program first | $12.30 | $18.23 | $14.96 |
| GLP-1: time-limited (2 years) | $13.32 | $19.57 | $16.56 |
| Coaching or trainer | $14.98 | $14.97 | $14.96 |
| GLP-1: all eligible | $15.02 | $22.26 | $18.40 |

**How to read it:**
- **Wellness:** the range is huge (Texas: -$1.34M to +$1.16M over 5 years). It comes straight from the BJ's trial's confidence interval, which includes zero. The honest answer is "unknown, probably near zero".
- **Diabetes prevention:** roughly pays for itself, but it is small. Few people enroll (3.8-39%), and savings arrive slowly and leave with people who change jobs.
- **GLP-1:**
  - Drug cost dominates. For the Texas preset, all-eligible coverage costs $1.14M in drug spending against $40K in medical savings over 5 years.
  - Savings are small partly because most starters stop within a year, and partly because heart attack and stroke savings in SELECT took years to appear.
  - Restricting to higher-risk employees cuts cost by about 58%.
- **Gym and coaching:** these are mostly program cost. Even the Step 5 ceiling ($730 a year per newly active person) is small next to the price.

### What moves the answer most
![Tornado](figures/sim_tornado_glp1.png)

For GLP-1 coverage, the share of eligible people who start each year is **assumed** (3-15%), and it swings the 5-year cost from $0.42M to $1.90M. That is the first number an employer should get from their pharmacy benefit manager. Net price and persistence come next, and both are sourced. The full lists are in `data/tables/sim_tornado.csv` and on the dashboard.

## Checks
- **Hand calculation:** first-year GLP-1 cost matches a hand calculation exactly.
- **Consistency:** time-limited coverage never costs more than unlimited coverage, and higher-risk-only never costs more than all-eligible.
- **Turnover:** more turnover always reduces savings.
- **Zero effect:** a program with zero effect costs exactly its program cost.
- **Random draws:** with inputs pinned, the average of 4,000 random runs is within 2% of the no-randomness answer.
- **Inputs:** every sourced input was checked against `data/evidence/effect_sizes.csv`. Two ranges that did not match their source were corrected before the results above.

## Limits
- **Assumed inputs:** uptake, gym and coaching effects, and the share of a year paid by people who stop are assumptions. The dashboard lets users pin their own values.
- **Persistence:** the data came from commercially insured people with continuous enrollment, so job leavers are excluded. Persistence is rising fast.
- **Net prices:** confidential; the ICER and direct-to-employer prices are used as the range.
- **Long-term savings:** heart and diabetes savings that occur after 5 years, or after someone leaves, are not counted. That is correct from one employer's view, but not from society's.
- **Cost model:** costs come from national survey data, not a specific plan's claims.
