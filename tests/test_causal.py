import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import numpy as np, pandas as pd
import selection_bias as S


def sim(n=20000, effect=-500, seed=0):
    """Sicker people exercise less and cost more; the true effect of exercise is `effect`."""
    r = np.random.default_rng(seed); sick = r.binomial(1, .4, n)
    a = r.binomial(1, np.where(sick == 1, .3, .7)); y = 3000 + 6000 * sick + effect * a + r.normal(0, 500, n)
    return np.c_[sick], a, y, np.ones(n)


def test_naive_is_biased_and_ipw_and_aipw_recover_truth():
    X, a, y, w = sim()
    naive = y[a == 1].mean() - y[a == 0].mean(); e = S.pscore(X, a, w)
    assert naive < -2000
    assert abs(S.ipw(y, a, w, e) + 500) < 150
    mu = lambda t: np.where(X[:, 0] == 1, 9000, 3000) + (-500 if t else 0)
    assert abs(S.aipw(y, a, w, e, mu) + 500) < 150


def test_matching_recovers_truth():
    X, a, y, w = sim(seed=1); e = S.pscore(X, a, w); att, share = S.psm_att(y, a, w, e)
    assert abs(att + 500) < 200 and share > .9


def test_adjustment_sets_grow():
    sizes = [len(S.cols(k)) for k in S.SETS]
    assert sizes == sorted(sizes) and sizes[0] == 0
