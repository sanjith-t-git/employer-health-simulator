"""Cleaned modelling table: one row per eligible person, base-year features, next-year spending.
Dollars are constant 2024 dollars (BEA PCE health care price index, via FRED DHLCRG3A086NBEA)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, pandas as pd
import meps as M

CLEAN = M.ROOT / "data" / "clean" / "meps_pairs.parquet"
EXTRA = {"rx_spend": "RXEXPY1", "inpatient_spend": "IPTEXPY1", "er_spend": "ERTEXPY1", "office_spend": "OBVEXPY1",
         "outpatient_spend": "OPTEXPY1", "office_visits": "OBTOTVY1", "outpatient_visits": "OPTOTVY1", "er_visits": "ERTOTY1",
         "hospital_stays": "IPDISY1", "rx_fills": "RXTOTY1", "self_rated_health": "RTHLTH2", "mental_health": "MNHLTH2"}
DOLLARS = ["spend_base", "rx_spend", "inpatient_spend", "er_spend", "office_spend", "outpatient_spend"]


def price_index():
    p = pd.read_csv(M.ROOT / "data/reference/pce_health_price_index.csv")
    s = pd.Series(p.iloc[:, 1].values, index=p.iloc[:, 0].str[:4].astype(int))
    return s[2024] / s


def main():
    adj, parts = price_index(), []
    for pair, (puf, panel, k, base, _) in M.PAIRS.items():
        if k != 1:
            continue                    # extended panels repeat people already in P23/P24
        d, _ = M.read_raw(puf)
        o = M.tidy(d, pair)
        for name, v in EXTRA.items():
            o[name] = M.clean(d[v])
        o["family"] = f"{pair}_" + d["DUID"].astype(str)
        o = o[M.eligible(o)].copy()
        o[DOLLARS] *= adj[base]
        o[["spend_next", "private_next"]] *= adj[base + 1]
        o["high_cut"] = M.weighted_quantile(o.spend_next, o.weight, .95)
        o["high"] = (o.spend_next > o.high_cut).astype(int)
        o["w"] = o.weight * len(o) / o.weight.sum()   # each panel counts by its size, not by population twice over
        parts.append(o)
    out = pd.concat(parts, ignore_index=True)
    out["female"] = (out.sex == 2).astype(int)
    out["policyholder"] = out.policyholder.astype(int)
    for i, r in enumerate(["northeast", "midwest", "south"], 1):
        out[r] = (out.region == i).astype(int)
    CLEAN.parent.mkdir(parents=True, exist_ok=True)
    out.to_parquet(CLEAN, index=False)
    print(out.groupby("pair").agg(n=("id", "size"), mean=("spend_next", "mean"), high=("high", "sum"), cut=("high_cut", "first")).round(0))


if __name__ == "__main__":
    main()
