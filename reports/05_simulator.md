# Steps 6 and 7: workforce builder and strategy simulator

**Main result:** in all three presets, no strategy reliably saves money within 5 years. Diabetes prevention comes closest, at about **$0**. A wellness program costs about **$3.60 per employee per month**, with a 37% chance of saving. GLP-1 coverage for higher-risk employees costs about **$8**, and for everyone eligible about **$18** (Texas preset).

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
| Diabetes prevention program | -$0.15 | -$0.25 | -$0.08 (52% chance of saving) |
| Wellness program | $3.57 | $3.57 | $3.58 (37%) |
| Mix: diabetes prevention + GLP-1 higher-risk | $5.94 | $9.32 | $7.71 |
| GLP-1: higher-risk only | $6.04 | $9.55 | $7.79 |
| Gym subsidy | $6.87 | $6.70 | $6.75 |
| GLP-1: lifestyle program first | $12.31 | $18.33 | $14.95 |
| GLP-1: time-limited (2 years) | $13.30 | $19.57 | $16.47 |
| GLP-1: all eligible | $15.00 | $22.25 | $18.30 |
| Coaching or trainer | $15.99 | $15.80 | $15.86 |

**How to read it:**
- **Wellness:** the medical effect pools both randomized trials, weighting each by its precision: BJ's -$458 and Illinois +$212 per participant per year, pooled to -$261 (95% CI -$1,268 to +$746). Neither trial was significant. The 5-year range is huge (Texas: -$0.83M to +$1.26M). The honest answer is "costs the program fee; medical effect unknown, probably near zero". The dollar effect isn't scaled to each workforce, because the trials give no basis for that, so the result is the same in every preset.
- **Diabetes prevention:** roughly pays for itself, but it is small. Few people enroll (3.8-39%), and savings arrive slowly and leave with people who change jobs.
- **GLP-1:**
  - Drug cost dominates. For the Texas preset, all-eligible coverage costs $1.14M in drug spending against $40K in medical savings over 5 years.
  - Savings are small partly because most starters stop within a year, and partly because heart attack and stroke savings in SELECT took years to appear.
  - Restricting to higher-risk employees cuts cost by about 58%.
- **Gym and coaching:** these are mostly program cost.
  - Only inactive participants can become newly active.
  - Participants are assumed to be less often inactive than the workforce as a whole, which Illinois found.
  - The Step 5 ceiling ($730 a year per newly active person) is scaled to each workforce's cost level.
  - Workforces that are less active and costlier save a little more, but not enough to change the picture.

### What moves the answer most
![Tornado](figures/sim_tornado_glp1.png)

For GLP-1 coverage, the share of eligible people who start each year is **assumed** (3-15%), and it swings the 5-year cost from $0.42M to $1.90M. That is the first number an employer should get from their pharmacy benefit manager. Net price and persistence come next, and both are sourced. The full lists are in `data/tables/sim_tornado.csv` and on the dashboard.

## Checks
- **Hand calculation:** first-year GLP-1 cost matches a hand calculation exactly.
- **Consistency:** time-limited coverage never costs more than unlimited coverage, and higher-risk-only never costs more than all-eligible.
- **Turnover:** more turnover always reduces savings.
- **Zero effect:** a program with zero effect costs exactly its program cost.
- **Gym savings:** larger for less active, costlier workforces.
- **Break-even:** uses the average path. It is the first year from which the average cumulative result stays below zero. It is not counted per run, because runs drawn with a large saving "break even" in year 1 by chance.
- **Random draws:** with inputs pinned, the average of 4,000 random runs is within 2% of the no-randomness answer.
- **Inputs:** every sourced input was checked against `data/evidence/effect_sizes.csv`. Two ranges that did not match their source were corrected before the results above.

**Changes after the first review:**
1. Wellness first used only the BJ's estimate, which made it look like the cheapest option. It now pools both trials.
2. Gym and coaching first gave identical results for every workforce. They now depend on the workforce's activity and cost level.
3. Break-even was first counted per run. It now uses the average path.

## Limits
- **Assumed inputs:** uptake, gym and coaching effects, and the share of a year paid by people who stop are assumptions. The dashboard lets users pin their own values.
- **Persistence:** the data came from commercially insured people with continuous enrollment, so job leavers are excluded. Persistence is rising fast.
- **Net prices:** confidential; the ICER and direct-to-employer prices are used as the range.
- **Long-term savings:** heart and diabetes savings that occur after 5 years, or after someone leaves, are not counted. That is correct from one employer's view, but not from society's.
- **Cost model:** costs come from national survey data, not a specific plan's claims.
