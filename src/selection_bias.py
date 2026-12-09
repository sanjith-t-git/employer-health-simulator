"""Step 5: do physically active employees really cost less, or are healthier people simply more active?
Exposure: moderate/vigorous activity 30+ minutes, 5+ times a week (PHYEXE, base year). Outcome: next-year spending (2024 $).
Panels 18-21 and 23 (BMI measured in the base year). Every estimate is an average effect for everyone (ATE) unless named ATT."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd
from sklearn.linear_model import LogisticRegression, TweedieRegressor
import models as K, train as T

PANELS = ["P18", "P19", "P20", "P21", "P23"]
SETS = {  # each adds to the one before
    "1 Nothing (naive)": [],
    "2 + Age, sex, race, income, region, year": ["age", "age_sq", "female", "race_2", "race_3", "race_4", "race_5", "inc_1", "inc_2", "inc_3", "inc_4",
                                               "northeast", "midwest", "south", "policyholder", *[f"yr_{p}" for p in PANELS[1:]]],
    "3 + BMI, smoking, chronic conditions": ["bmi_c2", "bmi_c3", "bmi_c4", "bmi_c5", "smoker", *K.CONDITIONS],
    "4 + Self-rated health, last year's spending and use": ["srh_2", "srh_3", "srh_4", "srh_5", "mh_2", "mh_3", "mh_4", "mh_5",
                                                          *[f"log_{c}" for c in K.MONEY + K.COUNTS]],
}


def build():
    D = pd.read_parquet(T.ROOT / "data/clean/meps_pairs.parquet")
    d = D[D.pair.isin(PANELS) & D.bmi.notna() & D.active.notna()].reset_index(drop=True)
    d = d.dropna(subset=["smoker", "self_rated_health", "mental_health", "race", "income"] + K.CONDITIONS).reset_index(drop=True)
    X = pd.DataFrame(index=d.index)
    X["age"] = (d.age - 40) / 10; X["age_sq"] = X.age ** 2
    for c in ["female", "policyholder", "northeast", "midwest", "south", "smoker", *K.CONDITIONS]:
        X[c] = d[c].astype(float)
    for v in [2, 3, 4, 5]:
        X[f"race_{v}"] = (d.race == v).astype(float); X[f"srh_{v}"] = (d.self_rated_health == v).astype(float); X[f"mh_{v}"] = (d.mental_health == v).astype(float)
    for v in [1, 2, 3, 4]:
        X[f"inc_{v}"] = (d.income == v).astype(float)
    cat = pd.cut(d.bmi, [0, 18.5, 25, 30, 35, 100], right=False, labels=False)
    for v in [2, 3, 4, 5]:
        X[f"bmi_c{v}"] = (cat == v - 1).astype(float)
    for p in PANELS[1:]:
        X[f"yr_{p}"] = (d.pair == p).astype(float)
    for c in K.MONEY + K.COUNTS:
        X[f"log_{c}"] = np.log1p(d[c].fillna(0))
    d["bmi_cat"] = cat; d["cond_grp"] = d.n_conditions.clip(upper=2)
    d["risk"] = np.where((d.bmi >= 30) | (d[["diabetes", "hypertension", "heart", "high_cholesterol"]].sum(axis=1) > 0), "Higher risk", "Already healthy")
    return d, X


def cols(upto):
    out = []
    for k, v in SETS.items():
        out += v
        if k == upto: return out


def pscore(X, a, w):
    if X.shape[1] == 0:
        return np.full(len(a), np.average(a, weights=w))
    return LogisticRegression(C=1.0, max_iter=3000).fit(X, a, sample_weight=w).predict_proba(X)[:, 1]


def ipw(y, a, w, e):
    e = np.clip(e, .02, .98); w1, w0 = w * a / e, w * (1 - a) / (1 - e)
    return np.sum(w1 * y) / w1.sum() - np.sum(w0 * y) / w0.sum()


def outcome_models(X, y, a, w):
    m = {}
    for t in (0, 1):
        k = a == t; m[t] = TweedieRegressor(power=1.5, alpha=.01, link="log", max_iter=3000).fit(X[k], y[k] / 1000, sample_weight=w[k])
    return lambda t: m[t].predict(X) * 1000


def aipw(y, a, w, e, mu):
    e = np.clip(e, .02, .98); m1, m0 = mu(1), mu(0)
    psi = m1 - m0 + a * (y - m1) / e - (1 - a) * (y - m0) / (1 - e)
    return np.average(psi, weights=w)


def psm_att(y, a, w, e):
    """1:1 nearest neighbour on the logit, with replacement, caliper 0.2 SD. Effect on the active (ATT)."""
    lg = np.log(np.clip(e, 1e-4, 1 - 1e-4) / np.clip(1 - e, 1e-4, 1)); cal = .2 * lg.std()
    t, c = np.where(a == 1)[0], np.where(a == 0)[0]; o = c[np.argsort(lg[c])]; s = lg[o]
    j = np.clip(np.searchsorted(s, lg[t]), 1, len(s) - 1); left, right = o[j - 1], o[j]
    m = np.where(abs(lg[left] - lg[t]) <= abs(lg[right] - lg[t]), left, right); ok = abs(lg[m] - lg[t]) <= cal
    return np.average(y[t[ok]] - y[m[ok]], weights=w[t[ok]]), ok.mean()


def stratified(d, y, a, w):
    """Compare within BMI category x condition count cells, then average using everyone's mix."""
    est, tot = 0, 0
    for _, g in d.groupby(["bmi_cat", "cond_grp"]):
        i = g.index.values; k1, k0 = a[i] == 1, a[i] == 0
        if k1.sum() < 10 or k0.sum() < 10: continue
        dif = np.average(y[i][k1], weights=w[i][k1]) - np.average(y[i][k0], weights=w[i][k0]); est += dif * w[i].sum(); tot += w[i].sum()
    return est / tot


def estimates(d, X, idx=None):
    if idx is not None:
        d, X = d.iloc[idx].reset_index(drop=True), X.iloc[idx].reset_index(drop=True)
    y, a, w = d.spend_next.values, d.active.values.astype(int), d.w.values; out = {}
    out["base_inactive"] = np.average(y[a == 0], weights=w[a == 0])
    for k in SETS:
        Z = X[cols(k)].values; e = pscore(Z, a, w); out[("IPW", k)] = ipw(y, a, w, e)
    Z = X[cols(list(SETS)[-1])].values; e = pscore(Z, a, w); mu = outcome_models(Z, y, a, w)
    out["Naive difference"] = np.average(y[a == 1], weights=w[a == 1]) - out["base_inactive"]
    out["Within BMI x condition groups"] = stratified(d, y, a, w)
    out["Regression adjustment"] = np.average(mu(1) - mu(0), weights=w)
    out["Propensity matching (ATT)"], out["matched_share"] = psm_att(y, a, w, e)
    out["Inverse probability weighting"] = ipw(y, a, w, e)
    out["Doubly robust (AIPW)"] = aipw(y, a, w, e, mu)
    for r in ["Higher risk", "Already healthy"]:
        k = (d.risk == r).values
        out[("naive", r)] = np.average(y[k & (a == 1)], weights=w[k & (a == 1)]) - np.average(y[k & (a == 0)], weights=w[k & (a == 0)])
        out[("aipw", r)] = np.average((lambda m1, m0, ee: m1 - m0 + a * (y - m1) / ee - (1 - a) * (y - m0) / (1 - ee))(mu(1), mu(0), np.clip(e, .02, .98))[k], weights=w[k])
        out[("inactive_mean", r)] = np.average(y[k & (a == 0)], weights=w[k & (a == 0)])
    return out


def balance(d, X, e):
    a, w = d.active.values == 1, d.w.values; ew = np.where(a, 1 / np.clip(e, .02, .98), 1 / np.clip(1 - e, .02, .98)) * w; rows = []
    for c in X.columns:
        x = X[c].values; sd = np.sqrt((np.var(x[a]) + np.var(x[~a])) / 2) or 1
        smd = lambda ww: (np.average(x[a], weights=ww[a]) - np.average(x[~a], weights=ww[~a])) / sd
        rows.append(dict(variable=c, smd_before=smd(w), smd_after_ipw=smd(ew)))
    return pd.DataFrame(rows)


def main():
    d, X = build(); est = estimates(d, X)
    B = [estimates(d, X, ix) for ix in T.boot(d, n=300, seed=3)]
    ci = lambda k: np.nanpercentile([b[k] for b in B], [2.5, 97.5])
    base = est["base_inactive"]; rows = []
    for k in ["Naive difference", "Within BMI x condition groups", "Regression adjustment", "Propensity matching (ATT)", "Inverse probability weighting", "Doubly robust (AIPW)"]:
        lo, hi = ci(k); rows.append(dict(table="methods", label=k, effect=est[k], lo=lo, hi=hi, pct_of_inactive=est[k] / base, shrink_vs_naive=1 - est[k] / est["Naive difference"]))
    for k in SETS:
        lo, hi = ci(("IPW", k)); rows.append(dict(table="adjustment steps (IPW)", label=k, effect=est[("IPW", k)], lo=lo, hi=hi, pct_of_inactive=est[("IPW", k)] / base, shrink_vs_naive=1 - est[("IPW", k)] / est["Naive difference"]))
    for r in ["Higher risk", "Already healthy"]:
        for m in ["naive", "aipw"]:
            lo, hi = ci((m, r)); rows.append(dict(table="groups", label=f"{r}: {'naive' if m == 'naive' else 'doubly robust'}", effect=est[(m, r)], lo=lo, hi=hi,
                                                  pct_of_inactive=est[(m, r)] / est[("inactive_mean", r)], shrink_vs_naive=1 - est[(m, r)] / est[("naive", r)]))
    R = pd.DataFrame(rows); R.round(3).to_csv(T.TAB / "selection_bias.csv", index=False)
    Z = X[cols(list(SETS)[-1])]; e = pscore(Z.values, d.active.values.astype(int), d.w.values)
    bal = balance(d, Z, e); bal.round(3).to_csv(T.TAB / "selection_balance.csv", index=False)
    info = dict(n=len(d), active=int(d.active.sum()), matched_share=est["matched_share"], inactive_mean=base,
                ps_min_active=float(e[d.active == 1].min()), ps_max_inactive=float(e[d.active == 0].max()), share_ps_clipped=float(((e < .02) | (e > .98)).mean()),
                max_abs_smd_before=float(bal.smd_before.abs().max()), max_abs_smd_after=float(bal.smd_after_ipw.abs().max()))
    pd.Series(info).to_csv(T.TAB / "selection_info.csv")
    m = R[R.table == "adjustment steps (IPW)"]
    fig, ax = plt.subplots(figsize=(7.5, 4)); yy = np.arange(len(m))[::-1]
    ax.errorbar(m.effect, yy, xerr=[m.effect - m.lo, m.hi - m.effect], fmt="o", color="#257de0", capsize=3)
    ax.axvline(0, color="#999", lw=1); ax.set_yticks(yy, [s[2:] for s in m.label]); ax.set_xlabel("Next-year spending, active minus not active (2024 $)")
    ax.set_title("The exercise 'saving' shrinks as we compare like with like", loc="left", fontweight="bold", fontsize=11); ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(); fig.savefig(T.ROOT / "reports/figures/selection_bias.png", dpi=160); plt.close(fig)
    print(pd.Series(info).round(3).to_string()); print(R.round(3).to_string())


if __name__ == "__main__":
    main()
