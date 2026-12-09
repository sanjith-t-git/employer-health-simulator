"""Step 3: TreeSHAP for the two LightGBM models, plus figures. SHAP explains predictions, not causes."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import joblib, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np, pandas as pd, shap
import models as K, train as T

FIG = T.ROOT / "reports" / "figures"
NAMES = dict(spend_base="Last year total spending", rx_spend="Last year drug spending", office_spend="Last year office spending", inpatient_spend="Last year hospital spending", outpatient_spend="Last year outpatient spending",
             er_spend="Last year ER spending", rx_fills="Prescription fills", office_visits="Office visits", outpatient_visits="Outpatient visits", er_visits="ER visits", hospital_stays="Hospital stays",
             n_conditions="Number of conditions", self_rated_health="Self-rated health (5 = poor)", mental_health="Self-rated mental health (5 = poor)", policyholder="Holds own job's plan")
nm = lambda c: NAMES.get(c, c.replace("_", " ").capitalize())
BLUE, GRAY = "#257de0", "#8a8f94"


def style(ax, t):
    ax.set_title(t, loc="left", fontsize=11, fontweight="bold"); ax.spines[["top", "right"]].set_visible(False)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    B = joblib.load(T.MOD / "main_models.joblib"); F = B["features"]; te = pd.read_parquet(T.ROOT / "data/clean/test_predictions.parquet")
    X, w = te[F].astype(float), te.w.values; imp = []; sv = {}
    for k, m in [("cost", B["cost"]["lightgbm"].m_), ("high", B["high"]["lightgbm"].model.m_)]:
        e = shap.TreeExplainer(m)(X); v = e.values if e.values.ndim == 2 else e.values[..., -1]; base = np.ravel(e.base_values)[-1]
        raw = m.predict(X, raw_score=True); assert np.abs(v.sum(1) + base - raw).max() < 1e-3     # additivity
        sv[k] = (v, base); g = np.average(np.abs(v), axis=0, weights=w)
        imp += [dict(model=k, feature=c, name=nm(c), mean_abs_shap=a, share=a / g.sum()) for c, a in zip(F, g)]
    imp = pd.DataFrame(imp).sort_values(["model", "mean_abs_shap"], ascending=[True, False]); imp.round(4).to_csv(T.TAB / "shap_importance.csv", index=False)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.8))
    for a, k, t in zip(ax, ["cost", "high"], ["Next-year cost model", "High-cost (top 5%) model"]):
        d = imp[imp.model == k].head(12)[::-1]; a.barh(d.name if False else d["name"], d["mean_abs_shap"], color=BLUE); style(a, t); a.set_xlabel("Mean |SHAP| (log scale of prediction)" if k == "cost" else "Mean |SHAP| (log-odds)")
    fig.tight_layout(); fig.savefig(FIG / "shap_importance.png", dpi=160); plt.close(fig)
    # example people: low, middle and high predictions. Rounded, so no survey record can be matched.
    v, base = sv["cost"]; p = te.pred_cost_lightgbm.values; ex = []
    for lab, q in [("Low", .10), ("Middle", .50), ("High", .97)]:
        i = int(np.argmin(np.abs(p - T.wq(p, w, q))))
        for j in np.argsort(-np.abs(v[i]))[:5]:
            x = X.iloc[i, j]; ex.append(dict(example=lab, predicted=round(p[i], -2), feature=nm(F[j]), value=round(x, -2) if F[j] in K.MONEY else x, multiplies_prediction_by=round(float(np.exp(v[i, j])), 2)))
    pd.DataFrame(ex).to_csv(T.TAB / "shap_examples.csv", index=False)
    c = pd.read_csv(T.TAB / "model_calibration.csv"); fig, ax = plt.subplots(1, 2, figsize=(11, 4.3))
    for a, k, m2, t, s in [(ax[0], "cost", "tweedie_glm", "Cost by predicted tenth", 1 / 1000), (ax[1], "high", "logistic", "Chance of being high-cost by predicted tenth", 100)]:
        for m, col, l in [("lightgbm", BLUE, "LightGBM"), (m2, GRAY, "Tweedie GLM" if k == "cost" else "Logistic regression")]:
            d = c[(c.task == k) & (c.model == m)]; a.plot(d.predicted * s, d.actual * s, "o-", color=col, label=l, ms=5)
        hi = max(a.get_xlim()[1], a.get_ylim()[1]); a.plot([0, hi], [0, hi], "--", color="#bbb", lw=1, label="Perfect"); style(a, t)
        u = "thousand 2024 dollars" if k == "cost" else "percent"; a.set_xlabel(f"Predicted ({u})"); a.set_ylabel(f"Actual ({u})"); a.legend(frameon=False, fontsize=9)
    fig.tight_layout(); fig.savefig(FIG / "calibration.png", dpi=160); plt.close(fig)
    from sklearn.metrics import precision_recall_curve
    fig, a = plt.subplots(figsize=(6, 4.3))
    for m, col, l in [("lightgbm", BLUE, "LightGBM"), ("logistic", "#f47230", "Logistic regression"), ("last_year", GRAY, "Last year's spending")]:
        pr, rc, _ = precision_recall_curve(te.high, te[f"pred_high_{m}"], sample_weight=w); a.plot(rc, pr, color=col, label=l)
    a.axhline(np.average(te.high, weights=w), ls="--", color="#bbb", lw=1, label="Random"); a.set_xlabel("Recall"); a.set_ylabel("Precision"); a.legend(frameon=False, fontsize=9); style(a, "Finding next year's top 5%")
    fig.tight_layout(); fig.savefig(FIG / "precision_recall.png", dpi=160); plt.close(fig)
    # paired comparison with the simple models
    r = []
    P = {n: te[f"pred_cost_{n}"].values for n in ["tweedie_glm", "lightgbm"]}; r += T.evaluate(te, te.spend_next.values, P, T.cost_metrics, "P27+P28", "tweedie_glm")
    P = {n: te[f"pred_high_{n}"].values for n in ["logistic", "lightgbm"]}; r += [dict(x, metric="high_" + x["metric"]) for x in T.evaluate(te, te.high.values, P, T.high_metrics, "P27+P28", "logistic")]
    pd.DataFrame(r).query("model=='lightgbm'").round(4).to_csv(T.TAB / "model_lgb_vs_simple.csv", index=False)


if __name__ == "__main__":
    main()
