"""Step 4: audit the main models across age, sex, race/ethnicity and income.
Race and income are used here only. Main sample = test panels (P27+P28); out-of-panel predictions for P22-26 are a larger check."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import joblib, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd
from sklearn.base import clone
from sklearn.linear_model import LogisticRegression
import json, models as K, train as T

GROUPS = {"Age": "age_band", "Sex": "sex_", "Race/ethnicity": "race_", "Income": "income_"}
NEED = ["n_conditions", "self_rated_health"]


def wmean(x, w):
    x, w = np.asarray(x, float), np.asarray(w, float); m = ~np.isnan(x)
    return np.average(x[m], weights=w[m])


def label(d):
    d = d.copy()
    d["age_band"] = pd.cut(d.age, [17, 34, 44, 54, 64], labels=["18-34", "35-44", "45-54", "55-64"]).astype(str)
    d["sex_"] = d.sex.map({1: "Male", 2: "Female"})
    d["race_"] = d.race.map({1: "Hispanic", 2: "White", 3: "Black", 4: "Asian", 5: "Other/multiple"})   # non-Hispanic except Hispanic
    d["income_"] = d.income.map({1: "Under 200% poverty", 2: "Under 200% poverty", 3: "Under 200% poverty", 4: "200-399%", 5: "400%+"})
    return d


def stats(d, pc, ph, flag):
    w = d.w.values; y = d.spend_next.values; hi = d.high.values == 1; f = flag
    # cost the model "should" expect given health need: same conditions, health rating, age and sex (fitted on everyone)
    return dict(n=len(d), n_high=int(hi.sum()), actual=np.average(y, weights=w), predicted=np.average(pc, weights=w),
                ratio=np.average(pc, weights=w) / np.average(y, weights=w), mae=np.average(abs(y - pc), weights=w),
                high_rate=np.average(hi, weights=w), flag_rate=np.average(f, weights=w), recall=(w * (hi & f)).sum() / max((w * hi).sum(), 1e-9),
                conditions=wmean(d.n_conditions, w), poor_fair_health=np.average(d.self_rated_health >= 4, weights=w),
                need_flag_rate=np.average(d.need_flag, weights=w))


def audit(d, pc, ph, sample, B=300):
    d = d.reset_index(drop=True); w = d.w.values
    flag = ph >= T.wq(ph, w, .95)                       # one threshold for everyone: flag top 5% predicted
    rows = []
    for title, col in GROUPS.items():
        for v in sorted(d[col].dropna().unique()):
            m = (d[col] == v).values; s = stats(d[m], pc[m], ph[m], flag[m]); s.update(sample=sample, group=title, level=v)
            draws = []
            for ix in T.boot(d, n=B, seed=1):
                k = ix[m[ix]]
                if len(k) > 5: draws.append(stats(d.iloc[k], pc[k], ph[k], flag[k]))
            dr = pd.DataFrame(draws)
            for c in ["ratio", "recall", "flag_rate", "need_flag_rate"]:
                s[c + "_lo"], s[c + "_hi"] = np.nanpercentile(dr[c], [2.5, 97.5])
            rows.append(s)
    return pd.DataFrame(rows)


def need_gap(d, sample):
    """Same health need, different spending? Compare actual and predicted spending with what people of the same
    age, sex, conditions and health rating spend on average (a need benchmark, not a model of what they should spend)."""
    d = d.reset_index(drop=True)
    X = pd.get_dummies(d[["n_conditions", "self_rated_health", "mental_health"]].clip(upper=5).astype("Int64").astype(str), dtype=float)
    X = X.join(pd.get_dummies(d.age_band, dtype=float)).assign(female=d.female, **{c: d[c] for c in K.CONDITIONS}).fillna(0)
    from sklearn.linear_model import PoissonRegressor
    exp_ = PoissonRegressor(alpha=1e-4, max_iter=3000).fit(X, d.spend_next / 1000, sample_weight=d.w).predict(X) * 1000
    out = []
    for title, col in GROUPS.items():
        for v, g in d.groupby(col):
            w = g.w; e = exp_[g.index]
            out.append(dict(sample=sample, group=title, level=v, n=len(g), actual_vs_need=np.average(g.spend_next, weights=w) / np.average(e, weights=w),
                            predicted_vs_need=np.average(g.pred, weights=w) / np.average(e, weights=w)))
    return pd.DataFrame(out)


def same_risk_more_sick(d, sample):
    """Obermeyer-style check: at the same predicted risk, do some groups have more chronic conditions?"""
    d = d.reset_index(drop=True); w = d.w.values
    d["risk_tenth"] = np.digitize(d.pred_h, [T.wq(d.pred_h.values, w, q / 10) for q in range(1, 10)]) + 1
    return d.groupby(["race_", "risk_tenth"]).apply(lambda g: pd.Series(dict(n=len(g), conditions=wmean(g.n_conditions, g.w))), include_groups=False).reset_index().assign(sample=sample)


def main():
    B = joblib.load(T.MOD / "main_models.joblib"); F = B["features"]
    te = label(pd.read_parquet(T.ROOT / "data/clean/test_predictions.parquet")).reset_index(drop=True)
    te["pred"], te["pred_h"] = te.pred_cost_lightgbm, te.pred_high_lightgbm
    # need-based flag: same 5% budget, chosen by health need (conditions, then health rating) instead of predicted cost
    def need_flag(d):
        sc = d.n_conditions.fillna(0) * 10 + d.self_rated_health.fillna(3)
        return (sc >= T.wq(sc.values.astype(float), d.w.values, .95)).astype(int)
    te["need_flag"] = need_flag(te)
    a = audit(te, te.pred.values, te.pred_h.values, "Test panels 27-28")
    # larger check: out-of-panel predictions for the training panels, same chosen settings
    D = pd.read_parquet(T.ROOT / "data/clean/meps_pairs.parquet"); tr = label(D[D.pair.isin(T.TRAIN)]).reset_index(drop=True)
    q = json.load(open(T.MOD / "choice.json"))["params"]
    tr["pred"] = T.oof(clone(T.COST["lightgbm"][0]).set_params(**q["cost"]["lightgbm"]), tr, tr.spend_next.values, F)
    s = T.oof(clone(T.HIGH["lightgbm"][0]).set_params(**q["high"]["lightgbm"]), tr, tr.high.values, F, score=True)
    tr["pred_h"] = LogisticRegression(C=1e6).fit(s.reshape(-1, 1), tr.high, tr.w).predict_proba(s.reshape(-1, 1))[:, 1]
    tr["need_flag"] = need_flag(tr)
    b = audit(tr, tr.pred.values, tr.pred_h.values, "Training panels 22-26, out-of-panel")
    pd.concat([a, b]).round(4).to_csv(T.TAB / "fairness_groups.csv", index=False)
    pd.concat([need_gap(te, "Test"), need_gap(tr, "Train OOF")]).round(3).to_csv(T.TAB / "fairness_need_gap.csv", index=False)
    sr = pd.concat([same_risk_more_sick(te, "Test"), same_risk_more_sick(tr, "Train OOF")]); sr.round(3).to_csv(T.TAB / "fairness_same_risk.csv", index=False)
    al = pd.concat([te, tr]).reset_index(drop=True)
    al["band"] = pd.cut(al.pred_h.rank(pct=True), [0, .5, .8, .95, 1], labels=["Lowest 50%", "50-80%", "80-95%", "Top 5%"])
    fig, ax = plt.subplots(figsize=(7, 4.2)); cols = {"White": "#2a6f97", "Black": "#c7772e", "Hispanic": "#5a9e6f", "Asian": "#8a6bb5"}
    g = al[al.race_.isin(cols)].groupby(["race_", "band"], observed=True).apply(lambda x: wmean(x.n_conditions, x.w), include_groups=False).unstack(0)
    for r, c in cols.items():
        ax.plot(range(4), g[r], "o-", color=c, label=r)
    ax.set_xticks(range(4), g.index.astype(str)); ax.set_xlabel("Predicted high-cost risk (all test and training people)"); ax.set_ylabel("Average chronic conditions")
    ax.set_title("At the same predicted risk, are some groups sicker?", loc="left", fontweight="bold", fontsize=11); ax.spines[["top", "right"]].set_visible(False); ax.legend(frameon=False)
    fig.tight_layout(); fig.savefig(T.ROOT / "reports/figures/fairness_same_risk.png", dpi=160); plt.close(fig)
    g.round(3).to_csv(T.TAB / "fairness_same_risk_pooled.csv")
    # gap in conditions vs White, same risk band, with cluster bootstrap
    rows = []; al = al.reset_index(drop=True)
    def gaps(x):
        out = {}
        for r in ["Black", "Hispanic", "Asian"]:
            for b in ["Lowest 50%", "50-80%", "80-95%", "Top 5%"]:
                a, c = x[(x.race_ == r) & (x.band == b)], x[(x.race_ == "White") & (x.band == b)]
                out[(r, b)] = wmean(a.n_conditions, a.w) - wmean(c.n_conditions, c.w)
            # all bands together, each band weighted by the group's own mix
            out[(r, "Same band, overall")] = np.mean([out[(r, b)] for b in ["50-80%", "80-95%", "Top 5%"]])
        return out
    est = gaps(al); dr = pd.DataFrame([gaps(al.iloc[ix]) for ix in T.boot(al, n=300, seed=2)])
    for k, v in est.items():
        lo, hi = np.nanpercentile(dr[k], [2.5, 97.5]); rows.append(dict(group=k[0], risk_band=k[1], extra_conditions_vs_white=v, lo=lo, hi=hi))
    pd.DataFrame(rows).round(3).to_csv(T.TAB / "fairness_same_risk_gap.csv", index=False)


if __name__ == "__main__":
    main()
