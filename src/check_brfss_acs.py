"""Step 1 checks for BRFSS (health profiles) and ACS PUMS (workforce mix)."""
import csv, sys
from pathlib import Path
import numpy as np, pandas as pd, pyreadstat

ROOT = Path(__file__).resolve().parents[1]
RAW, OUT = ROOT / "data" / "raw", ROOT / "data" / "tables"
AGE = ["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]
FIPS50 = {i for i in range(1, 57)} - {3, 7, 14, 43, 52}          # 50 states + DC


def brfss():
    var, samp, tx = [], [], []
    for y in (2023, 2024, 2025):
        f = next((RAW / f"brfss{y}").glob("LLCP*.XPT"))
        _, meta = pyreadstat.read_xport(str(f), metadataonly=True, encoding="cp1252")
        cols = set(meta.column_names)
        paind = next((c for c in sorted(cols) if c.startswith("_PAINDX")), None)
        prim = next((c for c in sorted(cols) if c.startswith("PRIMINS")), None)
        use = ["_STATE", "_SEX", "_AGE_G", "_BMI5CAT", "_TOTINDA", "DIABETE4", "_SMOKER3", "EMPLOY1",
               "_LLCPWT", "_STSTR", "_PSU"] + [c for c in (paind, prim) if c]
        for c in use:
            var.append(dict(year=y, variable=c, present=c in cols, label=meta.column_names_to_labels.get(c)))
        d, _ = pyreadstat.read_xport(str(f), usecols=[c for c in use if c in cols], encoding="cp1252")
        d["bmi"] = d._BMI5CAT.where(d._BMI5CAT.between(1, 4))
        d["any_ex"] = d._TOTINDA.map({1: 1, 2: 0})
        d["met150"] = d[paind].map({1: 1, 2: 0}) if paind else np.nan
        d["diab"] = d.DIABETE4.map({1: 1, 2: 0, 3: 0, 4: 0})      # 2 = only in pregnancy, 4 = prediabetes
        d["smoke"] = d._SMOKER3.map({1: 1, 2: 1, 3: 0, 4: 0})
        d["esi"] = d[prim].eq(1)                                   # plan through employer or union
        d["working"] = d.EMPLOY1.isin([1, 2])                      # wages, self-employed
        missing_states = sorted(FIPS50 - set(d._STATE.astype(int)))
        for name, m in [("US", d._STATE.notna()), ("Texas", d._STATE.eq(48))]:
            a = d[m & d._AGE_G.between(1, 5)]
            for pop, s in [("18-64", a), ("18-64, employer plan", a[a.esi])]:
                r = dict(year=y, area=name, population=pop, rows_in_file=len(d), missing_state_fips=missing_states, n=len(s))
                for c in ["bmi", "any_ex", "met150", "diab", "smoke"]:
                    r[f"{c}_missing_pct"] = 100 * s[c].isna().mean()
                    ok = s[c].notna()
                    v = s[c].eq(4) if c == "bmi" else s[c]
                    r["obese_pct" if c == "bmi" else f"{c}_pct"] = 100 * np.average(v[ok], weights=s._LLCPWT[ok]) if ok.any() else np.nan
                samp.append(r)
        t = d[d._STATE.eq(48) & d._AGE_G.between(1, 5)]
        for (g, sx), x in t.groupby(["_AGE_G", "_SEX"]):
            tx.append(dict(year=y, age=AGE[int(g) - 1], sex={1: "Male", 2: "Female"}[sx], n=len(x), n_employer_plan=int(x.esi.sum())))
    for n, r in dict(brfss_variables=var, brfss_samples=samp, brfss_texas=tx).items():
        pd.DataFrame(r).round(1).to_csv(OUT / f"{n}.csv", index=False)


TECH = {6490, 6695, 6781, 7380}   # software; computing infrastructure/hosting; web search; computer systems design


def acs():
    dic = [r for r in csv.reader(open(RAW / "acs2024" / "PUMS_Data_Dictionary_2024.csv", encoding="latin-1")) if len(r) > 6 and r[0] == "VAL" and r[1] == "INDP"]
    mfg = {int(r[4]) for r in dic if r[6].startswith("MFG")}
    names = {int(r[4]): r[6] for r in dic if r[4].isdigit()}
    use = ["STATE", "AGEP", "SEX", "INDP", "HINS1", "ESR", "COW", "PWGTP"]
    parts, rows = [], 0
    for f in sorted((RAW / "acs2024").glob("psam_pus*.csv")):
        for c in pd.read_csv(f, usecols=use, chunksize=500_000):
            rows += len(c)
            # civilian employed, wage/salary worker (self-employed have no employer plan sponsor)
            parts.append(c[c.ESR.isin([1, 2]) & c.COW.between(1, 5) & c.AGEP.between(18, 64)])
    d = pd.concat(parts)
    d["age"] = pd.cut(d.AGEP, [17, 24, 34, 44, 54, 64], labels=AGE[:5])
    out, mix = [], []
    for area, m in [("US", d.STATE > 0), ("Texas", d.STATE == 48)]:
        for ind, k in [("All industries", d.INDP > 0), ("Tech", d.INDP.isin(TECH)), ("Manufacturing", d.INDP.isin(mfg))]:
            s = d[m & k]; w = s.PWGTP
            cell = s.groupby(["age", "SEX"], observed=True).size()
            out.append(dict(area=area, industry=ind, n=len(s), workers_millions=w.sum() / 1e6, mean_age=np.average(s.AGEP, weights=w),
                            pct_female=100 * np.average(s.SEX == 2, weights=w), pct_employer_insured=100 * np.average(s.HINS1 == 1, weights=w),
                            pct_55_64=100 * np.average(s.AGEP >= 55, weights=w), smallest_age_sex_cell=int(cell.min())))
    by = d.groupby(["STATE", "INDP"]).size()
    print("ACS person rows:", rows, "| workers kept:", len(d), "| states:", d.STATE.nunique(), "| industries:", d.INDP.nunique(),
          "| manufacturing codes:", len(mfg), "| state x detailed-industry cells under 60:", f"{(by < 60).mean():.0%}")
    print("tech codes:", {c: names[c] for c in TECH})
    pd.DataFrame(out).round(2).to_csv(OUT / "acs_samples.csv", index=False)


if __name__ == "__main__":
    brfss(); acs()
