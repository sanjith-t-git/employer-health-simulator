import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
import models as K, train as T


def fake(n=600, seed=0):
    r = np.random.default_rng(seed)
    d = pd.DataFrame({c: r.integers(0, 2, n).astype(float) for c in K.FEATURES})
    d["age"] = r.integers(18, 65, n); d["spend_base"] = r.gamma(.5, 8000, n)
    return d


def test_no_audit_or_outcome_columns_in_features():
    banned = {"race", "income", "spend_next", "private_next", "high", "high_cut", "weight", "w", "bmi", "died"}
    assert not banned & set(K.FEATURES)


def test_train_panels_all_end_before_test_outcomes():
    n = lambda p: int(p[1:])
    assert max(map(n, T.TRAIN)) < min(map(n, T.TEST))


def test_age_sex_mean_is_the_group_mean():
    X = fake(); y = X.spend_base.values; w = np.ones(len(X))
    p = K.AgeSexMean().fit(X, y, w).predict(X); g = (X.age < 25) & (X.female == 1)
    assert np.allclose(p[g], y[g].mean())


def test_cost_models_predict_positive_and_finite():
    X = fake(); y = np.where(np.arange(len(X)) % 7 == 0, 0, X.spend_base.values * .5 + 500); w = np.ones(len(X))
    for m in (K.TweedieGLM(), K.TwoPart(), K.LGBCost(n_estimators=20)):
        p = m.fit(X, y, w).predict(X); assert np.isfinite(p).all() and (p > 0).all()


def test_bootstrap_keeps_psus_whole():
    d = pd.DataFrame(dict(pair="P27", stratum=[1] * 4 + [2] * 4, psu=[1, 1, 2, 2] * 2))
    for ix in T.boot(d, n=20):
        c = np.bincount(ix, minlength=8); assert len(ix) == 8 and all(c[i] == c[i + 1] for i in range(0, 8, 2))
