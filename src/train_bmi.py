"""Second model: what does BMI add? Same people, same settings, with and without BMI.
BMI responders are reweighted to look like everyone eligible in their panel. Settings come from the main model (no retuning)."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import joblib, numpy as np, pandas as pd
from sklearn.base import clone
from sklearn.linear_model import LogisticRegression
import models as K, train as T

TRAIN, TEST = ["P18", "P19", "P20", "P21", "P23", "P25"], ["P27"]


def response_weights(D, save=True):
    """w / P(BMI observed | base-year features, race, income), by panel. Race and income are used here to fix
    nonresponse, not to predict cost."""
    out = pd.Series(np.nan, index=D.index); ess = []
    for p, d in D.groupby("pair"):
        Z = K.design(d[K.FEATURES]).join(pd.get_dummies(d[["race", "income"]].astype("Int64").astype(str), dtype=float))
        pr = K.prep().fit(Z); r = d.bmi.notna().values
        ph = LogisticRegression(C=.1, max_iter=2000).fit(pr.transform(Z), r, d.w).predict_proba(pr.transform(Z))[:, 1]
        w = d.w[r] / np.maximum(ph[r], .05); w = w.clip(upper=w.quantile(.99)); out.loc[w.index] = w * r.sum() / w.sum()
        a = lambda c, ww, m: np.average(d[c][m], weights=ww)
        ess.append(dict(pair=p, responders=int(r.sum()), effective_n=w.sum() ** 2 / (w ** 2).sum(), spend_all=a("spend_next", d.w, slice(None)),
                        spend_responders=a("spend_next", d.w[r], r), spend_reweighted=a("spend_next", w, r)))
    if save:
        pd.DataFrame(ess).round(1).to_csv(T.TAB / "bmi_response_weights.csv", index=False)
    return out


def main():
    D = pd.read_parquet(T.ROOT / "data/clean/meps_pairs.parquet"); D = D[D.pair.isin(TRAIN + TEST)].reset_index(drop=True)
    D["w"] = response_weights(D); D = D[D.bmi.notna()]
    tr, te = D[D.pair.isin(TRAIN)].reset_index(drop=True), D[D.pair.isin(TEST)].reset_index(drop=True)
    q = json.load(open(T.MOD / "choice.json"))["params"]; F0, F1 = K.FEATURES, K.FEATURES + ["bmi"]
    rows, keep = [], {}
    for name in ["tweedie_glm", "two_part", "lightgbm"]:
        preds = {}
        for lab, F in [("without BMI", F0), ("with BMI", F1)]:
            m = clone(T.COST[name][0]).set_params(**q["cost"][name]).fit(tr[F], tr.spend_next.values, tr.w.values); keep[("cost", name, lab)] = m; preds[lab] = m.predict(te[F])
        rows += [dict(r, family=name) for r in T.evaluate(te, te.spend_next.values, preds, T.cost_metrics, "P27 with BMI", "without BMI")]
    for name in ["logistic", "lightgbm"]:
        preds = {}
        for lab, F in [("without BMI", F0), ("with BMI", F1)]:
            m = clone(T.HIGH[name][0]).set_params(**q["high"][name]); s = T.oof(m, tr, tr.high.values, F, score=True)
            c = K.Calibrated(clone(m).fit(tr[F], tr.high.values, tr.w.values), LogisticRegression(C=1e6).fit(s.reshape(-1, 1), tr.high.values, tr.w.values))
            keep[("high", name, lab)] = c; preds[lab] = c.predict_proba1(te[F])
        rows += [dict(r, family=name, metric="high_" + r["metric"]) for r in T.evaluate(te, te.high.values, preds, T.high_metrics, "P27 with BMI", "without BMI")]
    pd.DataFrame(rows).round(4).to_csv(T.TAB / "bmi_test.csv", index=False)
    joblib.dump(dict(models=keep, features=F1, train=TRAIN), T.MOD / "bmi_models.joblib")


if __name__ == "__main__":
    main()
