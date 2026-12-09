import csv, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import numpy as np, pandas as pd
import meps as M


def test_reserve_codes_are_missing():
    assert M.clean(pd.Series([-15, -8, -1, 0, 27.5])).isna().tolist() == [True, True, True, False, False]
    assert M.yes_no(pd.Series([1, 2, -8])).fillna(9).tolist() == [1, 0, 9]


def person(**k):
    return {**dict(in_frame=True, weight=1.0, age=40, esi=1.0, spend_next=0.0), **k}


def test_eligibility_edges_and_zero_spenders_kept():
    d = pd.DataFrame([person(), person(age=17), person(age=18), person(age=64), person(age=65),
                      person(esi=0.0), person(esi=np.nan), person(weight=0.0), person(in_frame=False)])
    assert M.eligible(d).tolist() == [True, False, True, True, False, False, False, False, False]


def test_base_year_features_never_come_from_outcome_year():
    cols = ["TOTEXPY1", "TOTEXPY2", "PRIEUY1", "PRIEUY2", "ADBMI4", "PHYEXE3", "PHYEXE5", "OFTSMK3", "OFTSMK5"]
    n = M.source_names(pd.DataFrame(columns=cols), 1)
    assert n["bmi"] is None and n["active"] == "PHYEXE3" and n["smoker"] == "OFTSMK3" and n["esi_dec31"] == "PRIEUY1"
    assert n["spend_next"] == "TOTEXPY2"


def test_design_mean_matches_hand_calculation():
    d = pd.DataFrame(dict(stratum=[1, 1, 1, 1], psu=[1, 1, 2, 2], weight=1.0, y=[0.0, 2.0, 4.0, 6.0]))
    m, se = M.design_mean(d, pd.Series(True, index=d.index), "y")
    assert m == 3 and abs(se - 2.0) < 1e-12      # PSU totals of z are -1, +1: var = 2/1 * (1+1) = 4


def test_weighted_quantile():
    assert M.weighted_quantile(pd.Series([1, 2, 3]), pd.Series([1, 1, 98]), .5) == 3


def test_evidence_rows():
    rows = list(csv.DictReader(open(ROOT / "data/evidence/effect_sizes.csv")))
    assert len({r["id"] for r in rows}) == len(rows)
    for r in rows:
        v = [float(r[k]) for k in ("low", "mid", "high") if r[k] != ""]
        assert v == sorted(v), r["id"]
        if r["status"] == "sourced":
            assert v and r["link"].startswith("https://") and r["location"] and r["unit"], r["id"]
        if r["status"] == "assumption":
            assert not v, r["id"]
