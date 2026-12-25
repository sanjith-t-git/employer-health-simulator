"""Data for the website in web/: every workforce the simulator can build, its inputs, and test cases. Run: python src/web_export.py

web/public/data/workforces.json  summary of the synthetic workforce for each state and industry
web/public/data/inputs.json      every input with its range, status and source, and the strategies
web/test/cases.json              results computed here that the site's tests must reproduce
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, pandas as pd
import simulator as S, workforce as W

OUT = W.ROOT / "web/public/data"
KEEP = ["share_glp1_elig", "share_glp1_highrisk", "share_dpp_elig", "active", "cost_ratio", "turnover_upper", "mean_age", "obese", "diabetes", "cost_per_person"]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    T = W.load(); const = T["const"]
    industries = list(W.JOLTS)[:-1]; states = ["US"] + sorted(W.STATES.values())
    work = {}
    for st in states:
        work[st] = {}
        for ind in industries:
            _, wf = W.employer(st, ind, 1000, None, T)
            work[st][ind] = [round(wf[k], 5) for k in KEEP] + [int("national" in wf["source"])]   # last: 1 = state sample too small, national mix used
    (OUT / "workforces.json").write_text(json.dumps(dict(fields=KEEP + ["national"], industries=industries, rows=work), separators=(",", ":"), allow_nan=False))

    # turnover is the only input whose range depends on the workforce, so it is stored as shares of the upper bound
    ps = S.params(const, dict(turnover_upper=1.0))
    inputs = [dict(key=p.key, label=p.label, low=float(p.low), mid=float(p.mid), high=float(p.high), unit=p.unit, status=p.status, source=p.source, group=p.group) for p in ps]
    (OUT / "inputs.json").write_text(json.dumps(dict(inputs=inputs, strategies=S.STRATEGIES, plan_paid_share=const["plan_paid_share"]), separators=(",", ":"), allow_nan=False))

    rng = np.random.default_rng(3); cases = []
    for i in range(12):
        st, ind = states[rng.integers(len(states))], industries[rng.integers(len(industries))]
        _, wf = W.employer(st, ind, int(rng.integers(100, 5000)), None, T)
        wf = {**wf, **{k: round(wf[k], 5) for k in KEEP}}
        v = {k: a for k, a in S.draw(S.params(const, wf), 1, rng).items()}
        for s in S.STRATEGIES:
            r = S.run(s, wf, v, stochastic=False)
            cases.append(dict(state=st, industry=ind, size=wf["size"], strategy=s, values={k: float(a[0]) for k, a in v.items()},
                              **{k: r[k][0].tolist() for k in ["program", "drug", "medical", "net"]}))
    pre = pd.read_csv(W.ROOT / "data/tables/sim_presets.csv")
    pre = pre[(pre.preset == "Texas mixed workforce") & (pre.year == 5)][["strategy", "pepm", "p5", "p95", "prob_saves"]]
    (W.ROOT / "web/test/cases.json").write_text(json.dumps(dict(cases=cases, texas=pre.to_dict("records")), separators=(",", ":"), allow_nan=False))
    print({p.name: p.stat().st_size for p in OUT.glob("*.json")}, len(cases), "cases")


if __name__ == "__main__":
    main()
