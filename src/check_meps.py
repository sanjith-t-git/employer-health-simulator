"""Step 1 MEPS check: variables, sample sizes, missingness, AHRQ totals, cross-file match."""
import re, sys, html
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np, pandas as pd
import meps as M

FULL_YEAR = {2018: "h209", 2019: "h216", 2020: "h224", 2021: "h233", 2022: "h243", 2023: "h251", 2024: "h256"}


def published(puf):
    t = (M.RAW / puf / f"{puf}doc.shtml").read_text(errors="ignore")
    t = " ".join(html.unescape(re.sub("<[^>]+>", " ", t)).split())
    m = re.search(r"applied to the ([\d,]+) cases where ALL\dRDS ?= ?1 produces a weighted population estimate of ([\d.]+) million", t)
    return (int(m[1].replace(",", "")), float(m[2])) if m else (None, None)


def main():
    M.OUT.mkdir(parents=True, exist_ok=True)
    variables, samples, groups, checks, missing, bias = [], [], [], [], [], []
    fyc = {}
    for y, puf in FULL_YEAR.items():
        d, _ = M.read_raw(puf); yy = str(y)[2:]
        w = d[f"PERWT{yy}F"]; e = (w > 0) & d[f"AGE{yy}X"].between(18, 64) & d[f"PRIEU{yy}"].eq(1)
        bmi = M.clean(d["ADBMI42"]) if "ADBMI42" in d else None
        fyc[y] = d.assign(id=d.DUPERSID.astype(str)).set_index("id")[f"TOTEXP{yy}"]
        samples.append(dict(kind="full-year", pair=str(y), base_year=y, file=puf, rows=len(d), eligible=int(e.sum()),
                            weighted_millions=w[e].sum() / 1e6, pct_missing_bmi=None if bmi is None else 100 * bmi[e].isna().mean(),
                            pct_missing_active=100 * M.yes_no(d["PHYEXE53"])[e].isna().mean(),
                            mean_spend=np.average(d[f"TOTEXP{yy}"][e], weights=w[e])))
    for pair, (puf, panel, k, base, flag) in M.PAIRS.items():
        d, lab = M.read_raw(puf)
        names = M.source_names(d, k)
        o = M.bands(M.tidy(d, pair)); e = M.eligible(o); s = o[e]
        n_pub, w_pub = published(puf); full = d[flag] == 1
        checks.append(dict(pair=pair, file=puf, rows=len(d), unique_ids=o.id.is_unique, n_allrds=int(full.sum()), n_published=n_pub,
                           wt_millions=round(d.LONGWT[full].sum() / 1e6, 1), wt_published=w_pub))
        for role, y, col in [("base", base, "spend_base"), ("next", base + 1, "spend_next")]:
            if y in fyc:
                j = o.set_index("id")[col].to_frame("a").join(fyc[y].rename("b"), how="left")[e.values]
                checks[-1][f"{role}_linked_pct"] = round(100 * j.b.notna().mean(), 2)
                both = j.dropna(); checks[-1][f"{role}_spend_equal_pct"] = round(100 * (both.a == both.b).mean(), 2) if len(both) else None
        for role, v in names.items():
            variables.append(dict(pair=pair, base_year=base, role=role, variable=v, label=lab.get(v) if v else None))
        for c in ["bmi", "active", "smoker", "n_conditions", "race", "income", "region", "spend_base", "spend_next"]:
            missing.append(dict(pair=pair, variable=c, pct_missing=round(100 * s[c].isna().mean(), 1),
                                pct_missing_weighted=round(100 * np.average(s[c].isna(), weights=s.weight), 1)))
        cut = M.weighted_quantile(s.spend_next, s.weight, .95); o["high"] = (o.spend_next > cut).astype(float)
        s = o[e]; mean, se = M.design_mean(o, e, "spend_next"); has = s.bmi.notna()
        samples.append(dict(kind="pair", pair=pair, base_year=base, file=puf, rows=len(d), eligible=len(s), weighted_millions=s.weight.sum() / 1e6,
                            esi_all_12mo=int(s.esi_12mo.sum()), policyholders=int(s.policyholder.sum()), died=int(s.died.sum()),
                            pct_zero_next=100 * np.average(s.spend_next == 0, weights=s.weight), mean_spend=mean, se_spend=se,
                            mean_private=np.average(s.private_next, weights=s.weight),
                            top5_cutoff=cut, n_top5=int(s.high.sum()), pct_missing_bmi=100 * s.bmi.isna().mean(),
                            pct_missing_active=100 * s.active.isna().mean(), n_with_bmi=int(has.sum()), n_top5_with_bmi=int(s.high[has].sum())))
        for g, title in M.GROUPS.items():
            for v, x in s.groupby(g):
                mm, ss = M.design_mean(o, e & o[g].eq(v), "spend_next")
                groups.append(dict(pair=pair, group=title, level=v, n=len(x), weighted_pct=100 * x.weight.sum() / s.weight.sum(),
                                   n_top5=int(x.high.sum()), n_with_bmi=int(x.bmi.notna().sum()), mean_spend=mm, rse=ss / mm,
                                   flag="n<60" if len(x) < 60 else "RSE>=0.5" if ss / mm >= .5 else "RSE 0.3-0.5" if ss / mm >= .3 else ""))
        if has.any():
            for lbl, x in [("has BMI", s[has]), ("no BMI", s[~has])]:
                a = lambda c: np.average(x[c][x[c].notna()], weights=x.weight[x[c].notna()])
                bias.append(dict(pair=pair, group=lbl, n=len(x), age=a("age"), mean_spend_next=a("spend_next"), conditions=a("n_conditions"),
                                 pct_active=100 * a("active"), pct_smoker=100 * a("smoker"), pct_white=100 * np.average(x.race == 2, weights=x.weight),
                                 pct_high_income=100 * np.average(x.income == 5, weights=x.weight)))
    for name, rows in dict(meps_variables=variables, meps_samples=samples, meps_subgroups=groups, meps_checks=checks,
                           meps_missing=missing, meps_bmi_nonresponse=bias).items():
        pd.DataFrame(rows).round(3).to_csv(M.OUT / f"{name}.csv", index=False)


if __name__ == "__main__":
    main()
