"""Step 7: strategy simulator. Monte Carlo over uncertain inputs, cohort bookkeeping with turnover.

Sign convention: positive = extra cost to the employer compared with doing nothing. Money is 2025 dollars, no medical trend
(both arms would grow alike), optional discounting. Every input carries a status: measured, modeled or assumed."""
from dataclasses import dataclass, field
import numpy as np, pandas as pd


@dataclass
class P:
    key: str
    label: str
    low: float
    mid: float
    high: float
    unit: str
    status: str          # measured | modeled | assumed | sourced range (low/high sourced, mid assumed)
    source: str
    group: str


def pooled_wellness():
    """Inverse-variance pool of the two randomized estimates of the effect of participating, $ per participant per year.
    BJ's (Health Aff 2021, Exhibit 3): -457.54 (-1,656 to 741). Illinois (QJE 2019, Table IV col 1): +17.7 (SE 79.0) $ per month."""
    b1, se1 = -457.54, (741 + 1656) / 3.92
    b2, se2 = 17.7 * 12, 79.0 * 12
    w1, w2 = 1 / se1 ** 2, 1 / se2 ** 2
    b = (w1 * b1 + w2 * b2) / (w1 + w2); se = (w1 + w2) ** -0.5
    return b - 1.96 * se, b, b + 1.96 * se


def params(const, wf):
    wl, wm, wh = pooled_wellness()
    d = const["diabetes_excess"]; ceiling = 730 * 120.92 / 117.8      # Step 5 doubly robust ceiling, 2024 -> 2025 $
    return [
        # shared
        P("turnover", "Employees leaving per year", .5 * wf["turnover_upper"], .75 * wf["turnover_upper"], wf["turnover_upper"], "share",
          "measured upper bound; low and middle assumed", "BLS JOLTS 2025 separations x 12 (counts repeat leavers, so an upper bound)", "Shared"),
        P("plan_share", "Share of medical spending the plan pays", const["plan_paid_share"] * .9, const["plan_paid_share"], min(.95, const["plan_paid_share"] * 1.1),
          "share", "measured middle; range assumed", "MEPS panels 23, 25, 27 (private insurer / total spending)", "Shared"),
        P("drug_share", "Share of GLP-1 price the plan pays (after copays)", .80, .90, .95, "share", "assumed", "No source; typical cost-sharing", "GLP-1"),
        # wellness program (trial evidence)
        P("well_part", "Wellness program participation", .30, .40, .56, "share", "sourced high; low and middle assumed", "Illinois 56% of study joiners completed screening (QJE 2019); real uptake likely lower", "Wellness program"),
        P("well_cost", "Wellness program cost per participant per year", 200, 271, 400, "$", "sourced middle; range assumed", "Illinois study: $271 per participant (QJE 2019)", "Wellness program"),
        P("well_effect", "Medical spending change per participant", wl, wm, wh, "$ per year", "modeled from sourced",
          "Pool of both randomized trials' effect of participating: BJ's -$458 (Health Aff 2021) and Illinois +$212 (QJE 2019); neither significant; 95% CI", "Wellness program"),
        # gym subsidy and coaching
        P("gym_part", "Gym subsidy participation", .10, .20, .35, "share", "assumed", "No source", "Gym subsidy"),
        P("gym_cost", "Gym subsidy per participant per year", 240, 360, 600, "$", "assumed", "No source ($20-50 a month)", "Gym subsidy"),
        P("part_inactive", "Inactive share among program participants, relative to the workforce", .4, .6, .8, "x", "assumed",
          "No source for the size; Illinois found participants were healthier and more active than non-participants", "Gym subsidy / coaching"),
        P("gym_new", "Inactive gym participants who become active", .20, .35, .50, "share", "assumed", "No source", "Gym subsidy"),
        P("coach_part", "Coaching participation", .05, .12, .25, "share", "assumed", "No source", "Coaching"),
        P("coach_cost", "Coaching cost per participant per year", 600, 1200, 2400, "$", "assumed", "No source", "Coaching"),
        P("coach_new", "Inactive coaching participants who become active", .40, .60, .80, "share", "assumed", "No source", "Coaching"),
        P("active_effect", "Medical spending change from becoming active", -ceiling, -ceiling / 2, 0, "$ per year", "modeled ceiling; range assumed",
          "Step 5: doubly robust -$730 (2024 $), treated as the largest plausible effect; scaled by this workforce's cost level", "Gym subsidy / coaching"),
        # diabetes prevention
        P("dpp_prediab", "Share of eligible (BMI 25+, no diabetes) with prediabetes", .30, .38, .45, "share", "assumed", "No source gathered", "Diabetes prevention"),
        P("dpp_enroll", "Enrollment among people with prediabetes", .038, .10, .391, "share", "sourced range",
          "YMCA DPP: 9.7% identified x 39.1% enrolled = 3.8%; 39.1% if all identified (Diabetes Care 2019)", "Diabetes prevention"),
        P("dpp_cost", "Program cost per enrollee (once)", 212, 365, 518, "$", "sourced range", "YMCA $212 (2019); National DPP $518 (2025)", "Diabetes prevention"),
        P("dpp_incidence", "New diabetes per year without the program", .03, .06, .11, "share", "sourced high; low and middle assumed", "DPP placebo arm: 11.0 per 100 person-years (NEJM 2002)", "Diabetes prevention"),
        P("dpp_rr", "Reduction in new diabetes", .17, .27, .58, "share", "sourced", "DPPOS 27% (17-35%) over 15 years; DPP 58% in trial", "Diabetes prevention"),
        P("diab_cost", "Extra yearly cost of diabetes", d["low"], d["mid"], d["high"], "$ per year", "modeled", "Step 6: Tweedie GLM on MEPS, adjusted for age, sex and BMI", "Diabetes prevention"),
        P("diab_new_factor", "New cases cost this share of the average case", .4, .6, 1.0, "share", "assumed", "No source; new cases are usually milder", "Diabetes prevention"),
        # GLP-1
        P("glp_start", "Eligible people starting a GLP-1 each year", .03, .08, .15, "share", "assumed", "No source; depends on plan design", "GLP-1"),
        P("glp_persist1", "Still on drug after year 1", .332, .47, .609, "share", "sourced range; middle assumed", "2021 starters 33.2%; first-half-2024 starters 60.9% (JMCP 2026)", "GLP-1"),
        P("glp_persist2", "Of those, still on drug each later year", .45, .60, .75, "share", "assumed", "No direct source; Prime poster 15.1% still on at 2 years suggests about half of 1-year continuers stop in year 2", "GLP-1"),
        P("glp_price", "Net price per year", 5388, 6829, 7973, "$", "sourced", "Lilly direct $449/month; ICER net prices (2025)", "GLP-1"),
        P("glp_stop_frac", "Share of a year paid for people who stop", .3, .5, .7, "share", "assumed", "No source", "GLP-1"),
        P("glp_offset", "Medical spending change per person-year on drug", -2766, -400, 930, "$ per year", "sourced range; middle assumed",
          "Novo-funded study -$1,323 to -$2,766 (JMCP 2022); Prime year 3 +$930 (AMCP 2026)", "GLP-1"),
        P("glp_hr_mult", "Higher-risk users' savings vs average users", 1.0, 1.5, 2.0, "x", "assumed", "No direct source; SELECT benefit was in people with heart disease", "GLP-1"),
        P("lifestyle_uptake", "Lifestyle-first: starters compared with direct access", .5, .7, .9, "x", "assumed", "No source", "GLP-1"),
        P("lifestyle_persist", "Lifestyle-first: added first-year persistence", 0, .05, .10, "share", "assumed", "No source", "GLP-1"),
        # optional non-medical
        P("sick_days_glp", "Sick days avoided per GLP-1 user-year", 0, .5, 2, "days", "assumed", "No source", "Non-medical (optional)"),
        P("sick_days_well", "Sick days avoided per wellness participant", 0, 0, 1, "days", "assumed", "Both wellness trials found no effect on absenteeism", "Non-medical (optional)"),
        P("day_value", "Value of one sick day", 200, 300, 400, "$", "assumed", "No source", "Non-medical (optional)"),
    ]


STRATEGIES = {
    "Wellness program": "Screening, coaching modules and incentives, as in the two randomized trials",
    "Gym subsidy": "Pays part of a gym membership",
    "Coaching or trainer": "Personal coaching or trainer sessions",
    "Diabetes prevention program": "Year-long lifestyle program for people with prediabetes",
    "GLP-1: all eligible": "Covers GLP-1s for BMI 30+, or 27+ with a weight-related condition",
    "GLP-1: higher-risk only": "Covers GLP-1s for BMI 35+, or 30+ with diabetes or heart disease",
    "GLP-1: lifestyle program first": "All eligible, but people must finish a lifestyle program first",
    "GLP-1: time-limited (2 years)": "All eligible, coverage ends after 2 years on the drug",
    "Mix: diabetes prevention + GLP-1 higher-risk": "Both together",
}


def draw(ps, runs, rng, fixed=None):
    """Triangular draws between low and high with the middle as the mode. `fixed` = {key: value} pins inputs."""
    out = {}
    for p in ps:
        lo, md, hi = sorted([p.low, p.high])[0], p.mid, sorted([p.low, p.high])[1]
        if fixed and p.key in fixed:
            out[p.key] = np.full(runs, float(fixed[p.key]))
        elif lo == hi:
            out[p.key] = np.full(runs, lo)
        else:
            out[p.key] = rng.triangular(lo, min(max(md, lo), hi), hi, runs)
    return out


def _binom(rng, n, p, stochastic):
    n = np.maximum(n, 0)
    return rng.binomial(np.round(n).astype(np.int64), np.clip(p, 0, 1)).astype(float) if stochastic else n * p


def run(strategy, wf, v, years=5, discount=0.0, nonmedical=False, rng=None, stochastic=True, delay=1):
    """Return dict of arrays [runs, years]: program, drug, medical, nonmedical, net (all $, positive = cost)."""
    rng = rng or np.random.default_rng(0); R = len(next(iter(v.values()))); N = wf["size"]; Y = years
    z = lambda: np.zeros((R, Y)); prog, drug, med, nonmed = z(), z(), z(), z()
    tau = v["turnover"]
    # ---------- wellness-type: steady participation among current staff each year ----------
    well = {"Wellness program": ("well_part", "well_cost", None), "Gym subsidy": ("gym_part", "gym_cost", "gym_new"), "Coaching or trainer": ("coach_part", "coach_cost", "coach_new")}
    if strategy in well:
        pk, ck, nk = well[strategy]
        for t in range(Y):
            part = _binom(rng, np.full(R, N), v[pk], stochastic)
            prog[:, t] = part * v[ck]
            # gym/coaching: only inactive participants can become newly active; the dollar effect scales with the workforce's cost level
            eff = v["well_effect"] if nk is None else (1 - wf.get("active", .5)) * v["part_inactive"] * v[nk] * v["active_effect"] * wf.get("cost_ratio", 1)
            # first year: half a year of effect on average (people join during the year) - assumed
            med[:, t] = part * eff * v["plan_share"] * (.5 if t == 0 else 1)
            if nonmedical: nonmed[:, t] = -part * v["sick_days_well"] * v["day_value"]
    # ---------- diabetes prevention ----------
    if strategy in ("Diabetes prevention program", "Mix: diabetes prevention + GLP-1 higher-risk"):
        elig = N * wf["share_dpp_elig"] * v["dpp_prediab"]; done = np.zeros(R); prevented = np.zeros(R)
        for t in range(Y):
            done = done * (1 - tau); prevented = prevented * (1 - tau)          # leavers take their benefit with them
            new = _binom(rng, np.maximum(elig - done, 0), v["dpp_enroll"] / (1 if t == 0 else 2), stochastic)   # later years: new hires and stragglers, half the rate (assumed)
            prog[:, t] += new * v["dpp_cost"]; done += new
            prevented += done * v["dpp_incidence"] * v["dpp_rr"]
            med[:, t] -= prevented * v["diab_cost"] * v["diab_new_factor"] * v["plan_share"]
    # ---------- GLP-1 ----------
    if strategy.startswith("GLP-1") or strategy.startswith("Mix"):
        hr = "higher-risk" in strategy or strategy.startswith("Mix")
        share = wf["share_glp1_highrisk"] if hr else wf["share_glp1_elig"]
        elig = N * share; start = v["glp_start"].copy(); p1 = v["glp_persist1"].copy(); extra = 0
        if "lifestyle" in strategy:
            start *= v["lifestyle_uptake"]; p1 = np.minimum(p1 + v["lifestyle_persist"], .95); extra = 518     # National DPP cost per enrollee (sourced)
        limit = 2 if "time-limited" in strategy else 99
        offset = v["glp_offset"] * np.where(v["glp_offset"] < 0, v["glp_hr_mult"] if hr else 1, 1)
        on = np.zeros((R, Y + 1))          # on[:, k] = people currently in their (k+1)th year on drug
        ever = np.zeros(R)
        for t in range(Y):
            on = on * (1 - tau)[:, None]; ever *= (1 - tau)
            # people who have ever started are not counted as new starters (most who stop do not restart within the plan; assumed)
            s = _binom(rng, np.maximum(elig - ever, 0), start, stochastic); ever += s
            # first-year starters: those who will stop pay part of the year
            stay1 = _binom(rng, s, p1, stochastic)
            yr = s * 0  # cost this year
            yr += stay1 * v["glp_price"] + (s - stay1) * v["glp_price"] * v["glp_stop_frac"]
            cont = np.zeros((R, Y + 1))
            for k in range(1, Y + 1):                  # people continuing into year k+1
                if k >= limit: break
                prev = on[:, k - 1]; c = _binom(rng, prev, v["glp_persist2"], stochastic) if k > 1 else prev
                cont[:, k] = c
                yr += c * v["glp_price"]
            # offsets: people on drug for more than `delay` years (default: savings start in year 2 on the drug; assumed)
            users = (stay1 if delay == 0 else 0) + cont[:, max(delay, 1):].sum(axis=1)
            med[:, t] += users * offset * v["plan_share"]
            drug[:, t] += yr * v["drug_share"]; prog[:, t] += s * extra
            if nonmedical: nonmed[:, t] -= (stay1 + cont.sum(axis=1)) * v["sick_days_glp"] * v["day_value"]
            # shift: next year's index k counts people entering year k+1
            on = np.zeros((R, Y + 1)); on[:, 0] = stay1; on[:, 1:] = cont[:, 1:]
    disc = (1 + discount) ** -np.arange(Y)
    out = dict(program=prog * disc, drug=drug * disc, medical=med * disc, nonmedical=nonmed * disc)
    out["net"] = out["program"] + out["drug"] + out["medical"] + (out["nonmedical"] if nonmedical else 0)
    return out


def summarize(res, wf, years=(1, 3, 5)):
    cum = np.cumsum(res["net"], axis=1); N = wf["size"]; rows = []
    for y in years:
        if y > cum.shape[1]: continue
        c = cum[:, y - 1]
        rows.append(dict(year=y, mean=c.mean(), p5=np.percentile(c, 5), p50=np.median(c), p95=np.percentile(c, 95),
                         prob_saves=(c < 0).mean(), pepm=c.mean() / N / (12 * y),
                         program=np.cumsum(res["program"], 1)[:, y - 1].mean(), drug=np.cumsum(res["drug"], 1)[:, y - 1].mean(),
                         medical=np.cumsum(res["medical"], 1)[:, y - 1].mean(), nonmedical=np.cumsum(res["nonmedical"], 1)[:, y - 1].mean()))
    # break-even of the average path: first year from which the average cumulative result stays below zero
    m = cum.mean(0); below = m < 0; stays = np.flip(np.cumprod(np.flip(below)))
    year = int(np.argmax(stays) + 1) if stays.any() else None
    return pd.DataFrame(rows), dict(break_even_year=year, prob_saves_final=float((cum[:, -1] < 0).mean()))


def tornado(strategy, wf, ps, years=5, discount=0.0, nonmedical=False, delay=1, fixed=None):
    """One input at a time at its low and high, others at their middle; expected 5-year net cost."""
    mid = {p.key: np.array([float((fixed or {}).get(p.key, p.mid))]) for p in ps}
    f = lambda vv: np.cumsum(run(strategy, wf, vv, years, discount, nonmedical, stochastic=False, delay=delay)["net"], 1)[0, -1]
    base = f(mid); rows = []
    for p in ps:
        if fixed and p.key in fixed: continue
        lo = f({**mid, p.key: np.array([p.low])}); hi = f({**mid, p.key: np.array([p.high])})
        if abs(hi - lo) > 1e-6:
            rows.append(dict(key=p.key, label=p.label, status=p.status, at_low=lo, at_high=hi, swing=abs(hi - lo)))
    return base, pd.DataFrame(rows).sort_values("swing", ascending=False)


def compare(wf, const, runs=2000, years=5, discount=0.0, nonmedical=False, seed=0, fixed=None, delay=1, strategies=None):
    ps = params(const, wf); rng = np.random.default_rng(seed); v = draw(ps, runs, rng, fixed)
    out = {}
    for s in strategies or STRATEGIES:
        res = run(s, wf, v, years, discount, nonmedical, rng=np.random.default_rng(seed + 1), delay=delay)
        out[s] = (res, *summarize(res, wf))
    return out, ps, v


def preset_results(runs=5000, seed=0):
    """Saved results for the three presets (default inputs), used by the report and README."""
    import workforce as W
    T = W.load(); rows, tor = [], []
    for name in W.PRESETS:
        _, wf = W.preset(name, T); out, ps, _ = compare(wf, T["const"], runs=runs, seed=seed)
        for s, (res, sm, be) in out.items():
            for r in sm.to_dict("records"):
                rows.append(dict(preset=name, strategy=s, **r, **be, eligible_glp1=wf["share_glp1_elig"] * wf["size"], eligible_glp1_hr=wf["share_glp1_highrisk"] * wf["size"]))
            base, t = tornado(s, wf, ps)
            tor += [dict(preset=name, strategy=s, expected_5yr=base, **r) for r in t.head(5).to_dict("records")]
    return pd.DataFrame(rows), pd.DataFrame(tor)
