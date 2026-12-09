"""Step 2. Tune on leave-one-panel-out CV in the training panels, refit, then score the test panels once."""
import itertools, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import joblib, numpy as np, pandas as pd
from sklearn.base import clone
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, mean_tweedie_deviance, roc_auc_score
import models as K

ROOT = Path(__file__).resolve().parents[1]
TAB, MOD = ROOT / "data" / "tables", ROOT / "models"
TRAIN, TEST = ["P22", "P23", "P24", "P25", "P26"], ["P27", "P28"]
COST = {"last_year": (K.LastYear(), {}), "age_sex_mean": (K.AgeSexMean(), {}),
        "tweedie_glm": (K.TweedieGLM(), dict(alpha=[.01, .1, 1.0], power=[1.3, 1.5, 1.7])),
        "two_part": (K.TwoPart(), dict(alpha=[.01, .1, 1.0], C=[.01, .1])),
        "lightgbm": (K.LGBCost(), dict(n_estimators=[100, 200, 400], num_leaves=[4, 7, 15], min_child_samples=[50, 150], power=[1.5]))}
HIGH = {"last_year": (K.LastYearScore(), {}), "logistic": (K.LogitHigh(), dict(C=[.001, .01, .1, 1])),
        "lightgbm": (K.LGBHigh(), dict(n_estimators=[60, 120, 240], num_leaves=[3, 5, 8], min_child_samples=[50, 150]))}


def grid(g):
    return [dict(zip(g, v)) for v in itertools.product(*g.values())] if g else [{}]


def oof(model, d, y, feats, score=False):
    out = np.zeros(len(d))
    for p in d.pair.unique():
        a, b = (d.pair != p).values, (d.pair == p).values
        m = clone(model).fit(d.loc[a, feats], y[a], d.w.values[a])
        out[b] = m.score_(d.loc[b, feats]) if score else m.predict(d.loc[b, feats])
    return out


def cost_metrics(y, p, w):
    mu = np.average(y, weights=w); top = p >= wq(p, w, .95)
    return dict(tweedie_dev=mean_tweedie_deviance(y / 1000, np.maximum(p, 1) / 1000, sample_weight=w, power=1.5),
                r2=1 - np.average((y - p) ** 2, weights=w) / np.average((y - mu) ** 2, weights=w), mae=np.average(abs(y - p), weights=w),
                pred_to_actual=np.average(p, weights=w) / mu, cost_share_top5=(w * y)[top].sum() / (w * y).sum())


def wq(x, w, q):
    i = np.argsort(x); c = np.cumsum(w[i]); return x[i][np.searchsorted(c, q * c[-1])]


def high_metrics(y, p, w):
    top = p >= wq(p, w, .95)
    base = np.average(y, weights=w)
    return dict(pr_auc=average_precision_score(y, p, sample_weight=w), roc_auc=roc_auc_score(y, p, sample_weight=w),
                brier_skill=1 - brier_score_loss(y, p, sample_weight=w) / (base * (1 - base)), precision_top5=np.average(y[top], weights=w[top]),
                recall_top5=(w * y)[top].sum() / (w * y).sum(), mean_pred=np.average(p, weights=w), base_rate=base)


def boot(d, n=500, seed=0):
    """Resample PSUs within strata (per panel), keeping families and neighbours together."""
    rng = np.random.default_rng(seed)
    g = d.reset_index(drop=True).groupby(["pair", "stratum", "psu"]).indices
    st = {}
    for (p, s, _), ix in g.items():
        st.setdefault((p, s), []).append(ix)
    for _ in range(n):
        yield np.concatenate([c[j] for c in st.values() for j in rng.integers(0, len(c), len(c))])


def evaluate(d, y, preds, fn, label, ref):
    rows, B = [], list(boot(d)); w = d.w.values
    draws = {m: pd.DataFrame([fn(y[i], p[i], w[i]) for i in B]) for m, p in preds.items()}
    for m, p in preds.items():
        for k, v in fn(y, p, w).items():
            lo, hi = np.nanpercentile(draws[m][k], [2.5, 97.5]); dl, dh = np.nanpercentile(draws[m][k] - draws[ref][k], [2.5, 97.5])
            rows.append(dict(sample=label, model=m, metric=k, value=v, lo=lo, hi=hi, diff_vs=ref, diff_lo=dl, diff_hi=dh))
    return rows


def main():
    MOD.mkdir(exist_ok=True)
    D = pd.read_parquet(ROOT / "data/clean/meps_pairs.parquet"); F = K.FEATURES
    tr, te = D[D.pair.isin(TRAIN)].reset_index(drop=True), D[D.pair.isin(TEST)].reset_index(drop=True)
    y, h, w = tr.spend_next.values, tr.high.values, tr.w.values
    cv, best, cost, high, platts = [], {"cost": {}, "high": {}}, {}, {}, {}
    for name, (m, g) in COST.items():
        r = [(cost_metrics(y, oof(clone(m).set_params(**q), tr, y, F), w), q) for q in grid(g)]
        s, q = min(r, key=lambda t: t[0]["tweedie_dev"]); best["cost"][name] = q
        cv.append(dict(task="cost", model=name, params=json.dumps(q), **s)); cost[name] = clone(m).set_params(**q).fit(tr[F], y, w)
    for name, (m, g) in HIGH.items():
        r = []
        for q in grid(g):
            s = oof(clone(m).set_params(**q), tr, h, F, score=True)
            pl = LogisticRegression(C=1e6).fit(s.reshape(-1, 1), h, w); r.append((high_metrics(h, pl.predict_proba(s.reshape(-1, 1))[:, 1], w), q, pl))
        s, q, pl = max(r, key=lambda t: t[0]["pr_auc"]); best["high"][name] = q
        cv.append(dict(task="high", model=name, params=json.dumps(q), **s)); high[name] = K.Calibrated(clone(m).set_params(**q).fit(tr[F], h, w), pl)
    cv = pd.DataFrame(cv); cv.round(4).to_csv(TAB / "model_cv.csv", index=False)
    pick = {"cost": cv[cv.task == "cost"].sort_values("tweedie_dev").model.iloc[0], "high": cv[cv.task == "high"].sort_values("pr_auc").model.iloc[-1]}
    json.dump(dict(chosen_by_cv=pick, params=best, train=TRAIN, test=TEST, features=F), open(MOD / "choice.json", "w"), indent=1)   # written before scoring the test panels
    rows = []
    for label, pairs in [("P27+P28", TEST), ("P27", ["P27"]), ("P28", ["P28"])]:
        t = te[te.pair.isin(pairs)].reset_index(drop=True)
        rows += evaluate(t, t.spend_next.values, {n: m.predict(t[F]) for n, m in cost.items()}, cost_metrics, label, "age_sex_mean" )
        rows += [dict(r, metric="high_" + r["metric"]) for r in evaluate(t, t.high.values, {n: m.predict_proba1(t[F]) for n, m in high.items()}, high_metrics, label, "last_year")]
    pd.DataFrame(rows).round(4).to_csv(TAB / "model_test.csv", index=False)
    # calibration by predicted decile
    cal = []
    for kind, ms, col in [("cost", cost, "spend_next"), ("high", high, "high")]:
        for n, m in ms.items():
            p = m.predict(te[F]) if kind == "cost" else m.predict_proba1(te[F])
            te[f"pred_{kind}_{n}"] = p
            q = pd.Series(p).rank(method="first"); b = (pd.Series(te.w.values[np.argsort(q.values)]).cumsum() / te.w.sum() * 10).clip(upper=9.999).astype(int).values
            dec = np.empty(len(te), int); dec[np.argsort(q.values)] = b
            for k in range(10):
                i = dec == k; cal.append(dict(task=kind, model=n, decile=k + 1, n=i.sum(), predicted=np.average(p[i], weights=te.w[i]), actual=np.average(te[col][i], weights=te.w[i])))
    pd.DataFrame(cal).round(4).to_csv(TAB / "model_calibration.csv", index=False)
    te.to_parquet(ROOT / "data/clean/test_predictions.parquet", index=False)
    joblib.dump(dict(cost=cost, high=high, features=F, choice=pick), MOD / "main_models.joblib")
    # sensitivity on the chosen specs: unweighted training, and dropping the COVID-recruited panel
    sens = []
    for lab, sub, ww in [("as chosen", tr, None), ("unweighted training", tr, 1.0), ("without P25", tr[tr.pair != "P25"].reset_index(drop=True), None)]:
        for n in ["tweedie_glm", "two_part", "lightgbm"]:
            m = clone(COST[n][0]).set_params(**best["cost"][n]).fit(sub[F], sub.spend_next.values, sub.w.values if ww is None else np.ones(len(sub)))
            # CV-style, training panels only would be needed to choose; this is reporting, not selection
            sens.append(dict(variant=lab, model=n, **cost_metrics(te.spend_next.values, m.predict(te[F]), te.w.values)))
    pd.DataFrame(sens).round(4).to_csv(TAB / "model_sensitivity.csv", index=False)
    print(json.dumps(pick))


if __name__ == "__main__":
    main()
