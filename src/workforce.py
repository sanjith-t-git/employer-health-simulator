"""Step 6: workforce builder.

build()   : from raw data, writes small aggregated tables in data/workforce/ (safe to share, no person records):
            acs_mix.csv (age x sex mix by state and industry), brfss_profile.csv (BMI and diabetes by state, age, sex),
            meps_cells.csv (cost and health traits by age x sex x BMI x diabetes), turnover.csv (BLS), constants.json
employer(): combines them into one synthetic employer: cell counts plus everything the simulator needs.
"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[1]
WF = ROOT / "data" / "workforce"
AGES = ["18-34", "35-44", "45-54", "55-64"]
SEXES = ["Male", "Female"]
BMIS = ["Under 25", "25-29.9", "30-34.9", "35+"]
INDUSTRY = {"MFG": "Manufacturing", "RET": "Retail and wholesale", "WHL": "Retail and wholesale", "PRF": "Professional services", "MED": "Health care",
            "INF": "Information", "FIN": "Finance and insurance", "EDU": "Education", "TRN": "Transportation", "CON": "Construction",
            "ENT": "Leisure and hospitality"}
TECH = {6490, 6695, 6781, 7380}
# BLS JOLTS series (total separations rate, % per month): industry -> series
JOLTS = {"All industries": "JTU000000000000000TSR", "Manufacturing": "JTU300000000000000TSR", "Information": "JTU510000000000000TSR",
         "Tech": "JTU510000000000000TSR", "Professional services": "JTU540099000000000TSR", "Retail and wholesale": "JTU440000000000000TSR",
         "Health care": "JTU620000000000000TSR", "Finance and insurance": "JTU520000000000000TSR", "Construction": "JTU230000000000000TSR",
         "Education": "JTU610000000000000TSR", "Transportation": "JTU480099000000000TSR", "Leisure and hospitality": "JTU700000000000000TSR",
         "Other": "JTU000000000000000TSR"}
STATES = {1: "AL", 2: "AK", 4: "AZ", 5: "AR", 6: "CA", 8: "CO", 9: "CT", 10: "DE", 11: "DC", 12: "FL", 13: "GA", 15: "HI", 16: "ID", 17: "IL", 18: "IN", 19: "IA",
          20: "KS", 21: "KY", 22: "LA", 23: "ME", 24: "MD", 25: "MA", 26: "MI", 27: "MN", 28: "MS", 29: "MO", 30: "MT", 31: "NE", 32: "NV", 33: "NH", 34: "NJ",
          35: "NM", 36: "NY", 37: "NC", 38: "ND", 39: "OH", 40: "OK", 41: "OR", 42: "PA", 44: "RI", 45: "SC", 46: "SD", 47: "TN", 48: "TX", 49: "UT", 50: "VT",
          51: "VA", 53: "WA", 54: "WV", 55: "WI", 56: "WY"}
PRESETS = {
    "Young tech company": dict(state="CA", industry="Tech", size=400, age_mix=[.50, .32, .13, .05],
                               note="California tech workers' sex mix and health, with a younger age mix chosen for the preset (assumed). Census tech workers average 40, like everyone else."),
    "Older manufacturer": dict(state="OH", industry="Manufacturing", size=800, age_mix=[.15, .20, .30, .35],
                               note="Ohio manufacturing sex mix and health, with an older age mix chosen for the preset (assumed)."),
    "Texas mixed workforce": dict(state="TX", industry="All industries", size=1000, age_mix=None,
                                  note="Texas employer-insured wage workers across all industries, as measured by the Census."),
}


def _band(age):
    return pd.cut(age, [17, 34, 44, 54, 64], labels=AGES).astype(str)


def build_acs():
    import csv
    dic = [r for r in csv.reader(open(ROOT / "data/raw/acs2024/PUMS_Data_Dictionary_2024.csv", encoding="latin-1")) if len(r) > 6 and r[0] == "VAL" and r[1] == "INDP" and r[4].isdigit()]
    broad = {int(r[4]): INDUSTRY.get(r[6][:3], "Other") for r in dic}
    parts = []
    for f in sorted((ROOT / "data/raw/acs2024").glob("psam_pus*.csv")):
        for c in pd.read_csv(f, usecols=["STATE", "AGEP", "SEX", "INDP", "HINS1", "ESR", "COW", "PWGTP"], chunksize=500_000):
            parts.append(c[c.ESR.isin([1, 2]) & c.COW.between(1, 5) & c.AGEP.between(18, 64) & (c.HINS1 == 1)])   # employer-insured wage workers
    d = pd.concat(parts); d["age"] = _band(d.AGEP); d["sex"] = d.SEX.map({1: "Male", 2: "Female"}); d["state"] = d.STATE.map(STATES)
    d["industry"] = d.INDP.map(broad).fillna("Other")
    rows = []
    for ind, k in [("All industries", d.INDP > 0), ("Tech", d.INDP.isin(TECH)), *[(i, d.industry == i) for i in sorted(d.industry.unique())]]:
        for st, m in [("US", d.STATE > 0), *[(s, d.state == s) for s in STATES.values()]]:
            x = d[k & m]
            g = x.groupby(["age", "sex"]).agg(n=("PWGTP", "size"), w=("PWGTP", "sum")).reindex(pd.MultiIndex.from_product([AGES, SEXES], names=["age", "sex"]), fill_value=0).reset_index()
            rows.append(g.assign(state=st, industry=ind, total_n=len(x)))
    pd.concat(rows).to_csv(WF / "acs_mix.csv", index=False)


def build_brfss():
    import pyreadstat
    d, _ = pyreadstat.read_xport(str(next((ROOT / "data/raw/brfss2024").glob("*.XPT"))), usecols=["_STATE", "_SEX", "_AGE_G", "_BMI5", "DIABETE4", "PRIMINS2", "_LLCPWT"], encoding="cp1252")
    d = d[d._AGE_G.between(1, 5) & (d.PRIMINS2 == 1) & d._BMI5.notna() & d.DIABETE4.isin([1, 2, 3, 4])]   # employer-plan adults with BMI and a diabetes answer
    d["age"] = d._AGE_G.map({1: AGES[0], 2: AGES[0], 3: AGES[1], 4: AGES[2], 5: AGES[3]}); d["sex"] = d._SEX.map({1: "Male", 2: "Female"})
    d["state"] = d._STATE.astype(int).map(STATES); d["bmi"] = pd.cut(d._BMI5 / 100, [0, 25, 30, 35, 200], right=False, labels=BMIS).astype(str)
    d["diabetes"] = (d.DIABETE4 == 1).astype(int)
    rows = []
    for st, m in [("US", d.state.notna()), *[(s, d.state == s) for s in STATES.values()]]:
        for (a, s), x in d[m].groupby(["age", "sex"]):
            r = dict(state=st, age=a, sex=s, n=len(x))
            for b in BMIS:
                for dm in (0, 1):
                    k = (x.bmi == b) & (x.diabetes == dm); r[f"{b}|{dm}"] = x._LLCPWT[k].sum() / x._LLCPWT.sum()
            rows.append(r)
    pd.DataFrame(rows).to_csv(WF / "brfss_profile.csv", index=False)


def build_meps():
    """Donors: MEPS panels 23, 25, 27 (recent, BMI measured in the base year), reweighted for BMI nonresponse.
    Costs are the main model's predictions, rescaled so the latest test year's total is right, in 2025 dollars."""
    sys.path.insert(0, str(ROOT / "src")); import joblib, train_bmi, models as K, train as T
    D = pd.read_parquet(ROOT / "data/clean/meps_pairs.parquet"); D = D[D.pair.isin(["P23", "P25", "P27"])].reset_index(drop=True)
    D["w"] = train_bmi.response_weights(D, save=False); D = D[D.bmi.notna()].reset_index(drop=True)
    B = joblib.load(ROOT / "models/main_models.joblib"); D["pred"] = B["cost"]["lightgbm"].predict(D[B["features"]])
    test = pd.read_csv(ROOT / "data/tables/model_test.csv").query("sample=='P28' and model=='lightgbm' and metric=='pred_to_actual'").value.iloc[0]
    p = pd.read_csv(ROOT / "data/reference/pce_health_price_index.csv"); idx = dict(zip(p.iloc[:, 0].str[:4].astype(int), p.iloc[:, 1]))
    level = (1 / test) * idx[2025] / idx[2024]
    D["cost"] = D.pred * level; D["plan_paid"] = D.private_next / D.spend_next.where(D.spend_next > 0)
    D["age_b"] = _band(D.age); D["sex_b"] = D.sex.map({1: "Male", 2: "Female"}); D["bmi_b"] = pd.cut(D.bmi, [0, 25, 30, 35, 200], right=False, labels=BMIS).astype(str)
    D["diab"] = D.diabetes.fillna(0).astype(int)
    D["weight_cond"] = D[["hypertension", "high_cholesterol", "heart", "stroke", "diabetes"]].fillna(0).max(axis=1)   # weight-related, for the BMI 27-29.9 rule
    D["cvd"] = D[["heart", "stroke"]].fillna(0).max(axis=1)
    D["bmi27"] = (D.bmi >= 27).astype(int); D["bmi30"] = (D.bmi >= 30).astype(int); D["bmi35"] = (D.bmi >= 35).astype(int)
    D["glp1_elig"] = ((D.bmi >= 30) | ((D.bmi >= 27) & (D.weight_cond == 1))).astype(int)
    D["glp1_highrisk"] = ((D.bmi >= 35) | ((D.bmi >= 30) & ((D.diab == 1) | (D.cvd == 1)))).astype(int)
    D["dpp_elig"] = ((D.bmi >= 25) & (D.diab == 0)).astype(int)
    stats = ["cost", "active", "smoker", "glp1_elig", "glp1_highrisk", "dpp_elig", "cvd", "weight_cond", "n_conditions"]
    rows = []
    for (a, s, b, dm), x in D.groupby(["age_b", "sex_b", "bmi_b", "diab"]):
        r = dict(age=a, sex=s, bmi=b, diabetes=dm, n=len(x))
        for c in stats:
            ok = x[c].notna(); r[c] = np.average(x[c][ok], weights=x.w[ok]) if ok.any() else np.nan
        # cost of the eligible subgroups, for the simulator
        for c in ["glp1_elig", "glp1_highrisk", "dpp_elig"]:
            k = x[c] == 1; r[f"cost_{c}"] = np.average(x.cost[k], weights=x.w[k]) if k.any() else np.nan
        rows.append(r)
    cells = pd.DataFrame(rows)
    cells.loc[cells.n < 10, [c for c in cells.columns if c.startswith("cost")]] = np.nan   # filled from neighbours at build time
    cells.to_csv(WF / "meps_cells.csv", index=False)
    # Excess yearly cost of diabetes: Tweedie GLM on age, sex, BMI band, diabetes (all panels 18-28, 2024 $ -> 2025 $)
    from sklearn.linear_model import TweedieRegressor
    A = pd.read_parquet(ROOT / "data/clean/meps_pairs.parquet"); A = A[A.diabetes.notna()].reset_index(drop=True)
    X = pd.get_dummies(pd.DataFrame(dict(a=_band(A.age), s=A.sex.astype(str), b=pd.cut(A.bmi, [0, 25, 30, 35, 200], right=False).astype(str))), drop_first=True, dtype=float).assign(diabetes=A.diabetes)
    def coef(ix):
        m = TweedieRegressor(power=1.5, alpha=0, link="log", max_iter=3000).fit(X.iloc[ix], A.spend_next.iloc[ix] / 1000, sample_weight=A.w.iloc[ix]); return float(m.coef_[-1])
    b = coef(np.arange(len(A))); bs = [coef(ix) for ix in T.boot(A, n=200, seed=4)]
    base = np.average(A.spend_next[A.diabetes == 0], weights=A.w[A.diabetes == 0]) * idx[2025] / idx[2024]
    ex = lambda c: base * (np.exp(c) - 1)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    const = dict(cost_level_factor=level, cost_level_note=f"Model predictions x (1/{test:.3f}, latest test year actual/predicted) x price index 2025/2024",
                 diabetes_excess=dict(low=ex(lo), mid=ex(b), high=ex(hi), multiplier=float(np.exp(b)), note="Tweedie GLM on MEPS panels 18-28 adjusting for age, sex, BMI band; 95% bootstrap CI"),
                 plan_paid_share=float((D.w * D.private_next).sum() / (D.w * D.spend_next).sum()),   # dollar-weighted
                 donors=int(len(D)), donor_panels=["P23", "P25", "P27"],
                 donors_mean_cost=float(np.average(D.cost, weights=D.w)), donors_active=float(np.average(D.active.dropna(), weights=D.w[D.active.notna()])))
    json.dump(const, open(WF / "constants.json", "w"), indent=1, default=float)


def build_turnover():
    import requests
    r = requests.post("https://api.bls.gov/publicAPI/v2/timeseries/data/", json=dict(seriesid=sorted(set(JOLTS.values())), startyear="2023", endyear="2025", annualaverage=True), timeout=60).json()
    v = {s["seriesID"]: {x["year"]: float(x["value"]) for x in s["data"] if x["period"] == "M13"} for s in r["Results"]["series"]}
    rows = [dict(industry=i, series=s, monthly_2025=v[s].get("2025"), annual_upper=12 * v[s].get("2025", np.nan) / 100) for i, s in JOLTS.items()]
    pd.DataFrame(rows).to_csv(WF / "turnover.csv", index=False)


def build():
    WF.mkdir(parents=True, exist_ok=True); build_turnover(); build_meps(); build_brfss(); build_acs()


# ---------------- runtime: no raw data needed ----------------
def load():
    return dict(acs=pd.read_csv(WF / "acs_mix.csv"), brfss=pd.read_csv(WF / "brfss_profile.csv"), cells=pd.read_csv(WF / "meps_cells.csv"),
                turnover=pd.read_csv(WF / "turnover.csv"), const=json.load(open(WF / "constants.json")))


def _shrink(local, local_n, national, k=150):
    """Blend a state's estimate toward the national one when the state sample is small (k = pseudo-count, assumed)."""
    return (local_n * local + k * national) / (local_n + k)


def employer(state="TX", industry="All industries", size=1000, age_mix=None, T=None):
    """Return cell-level synthetic employer and the summary the simulator needs."""
    T = T or load(); acs, br, cells = T["acs"], T["brfss"], T["cells"].copy()
    a = acs[(acs.industry == industry) & (acs.state == state)]
    src = f"Census ACS 2024, {industry}, {state}"
    if a.n.sum() < 300:                               # too few workers in this state and industry
        a = acs[(acs.industry == industry) & (acs.state == "US")]; src = f"Census ACS 2024, {industry}, national (fewer than 300 {state} workers in sample)"
    mix = a.set_index(["age", "sex"]).w; mix = mix / mix.sum()
    if age_mix is not None:                           # keep the sex split within each age band, replace the age split
        within = mix.groupby(level=0).transform(lambda s: s / s.sum()); mix = within * pd.Series(age_mix, index=AGES).reindex(mix.index.get_level_values(0)).values
        src += "; age mix set by the user (assumed)"
    # health profile: BRFSS state, shrunk toward national
    us = br[br.state == "US"].set_index(["age", "sex"]); stt = br[br.state == state].set_index(["age", "sex"]) if (br.state == state).any() else us
    keys = [f"{b}|{d}" for b in BMIS for d in (0, 1)]
    prof = pd.DataFrame({k: _shrink(stt[k], stt.n, us[k]) for k in keys}); prof = prof.div(prof.sum(axis=1), axis=0)
    # fill thin MEPS cells: same age, sex and diabetes status, nearest BMI band
    for c in [c for c in cells.columns if c.startswith("cost")]:
        cells[c] = cells.groupby(["age", "sex", "diabetes"])[c].transform(lambda s: s.interpolate(limit_direction="both"))
    cells["share"] = [mix.get((r.age, r.sex), 0) * prof.loc[(r.age, r.sex), f"{r.bmi}|{r.diabetes}"] for r in cells.itertuples()]
    cells["share"] /= cells.share.sum(); cells["people"] = cells.share * size
    S = lambda c, m=None: float(np.sum(cells.share * cells[c] * (1 if m is None else cells[m])))
    elig = {k: S(k) for k in ["glp1_elig", "glp1_highrisk", "dpp_elig"]}
    summary = dict(state=state, industry=industry, size=size, source=src,
                   health_source=f"CDC BRFSS 2024, employer-plan adults, {state if (br.state == state).any() else 'US'} blended toward national",
                   mean_age=float(np.sum(cells.share * cells.age.map({AGES[0]: 27, AGES[1]: 39.5, AGES[2]: 49.5, AGES[3]: 59.5}))),
                   female=float(cells.share[cells.sex == "Female"].sum()), obese=float(cells.share[cells.bmi.isin(BMIS[2:])].sum()),
                   diabetes=float(cells.share[cells.diabetes == 1].sum()), active=S("active"), cost_per_person=S("cost"), **{f"share_{k}": v for k, v in elig.items()},
                   **{f"cost_{k}": float(np.nansum(cells.share * cells[k] * cells[f"cost_{k}"]) / v) for k, v in elig.items()})
    summary["cost_ratio"] = summary["cost_per_person"] / T["const"]["donors_mean_cost"]
    t = T["turnover"].set_index("industry"); summary["turnover_upper"] = float(t.annual_upper.get(industry, t.annual_upper["All industries"]))
    return cells, summary


def preset(name, T=None):
    p = PRESETS[name]; return employer(p["state"], p["industry"], p["size"], p["age_mix"], T)


if __name__ == "__main__":
    build()
    for n in PRESETS:
        print(n, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in preset(n)[1].items()})
