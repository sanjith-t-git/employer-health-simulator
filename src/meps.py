"""Load MEPS longitudinal files into one tidy "predictor year -> next year" layout.

Pair naming: base year = year features come from; next year = outcome year.
MEPS rounds: for panel year k, the fall self-administered questionnaire (BMI) is round 2k
and the exercise/smoking questions are round 2k+1.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import pyreadstat

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "tables"

# label: (file, panel, k = which panel year is the base year, base calendar year, rounds flag)
PAIRS = {
    "P18": ("h172", 18, 1, 2013, "ALL5RDS"), "P19": ("h183", 19, 1, 2014, "ALL5RDS"),
    "P20": ("h193", 20, 1, 2015, "ALL5RDS"), "P21": ("h202", 21, 1, 2016, "ALL5RDS"),
    "P22": ("h210", 22, 1, 2017, "ALL5RDS"), "P23": ("h217", 23, 1, 2018, "ALL5RDS"),
    "P24": ("h225", 24, 1, 2019, "ALL5RDS"), "P25": ("h234", 25, 1, 2020, "ALL5RDS"),
    "P26": ("h244", 26, 1, 2021, "ALL5RDS"), "P27": ("h252", 27, 1, 2022, "ALL5RDS"),
    "P28": ("h257", 28, 1, 2023, "ALL5RDS"),
    # extended panels, 2020 -> 2021
    "P23x": ("h236", 23, 3, 2020, "ALL9RDS"), "P24x": ("h235", 24, 2, 2020, "ALL7RDS"),
}
CONDITIONS = {  # nine groups; the four heart diagnoses count once
    "hypertension": ["HIBPDX"], "heart": ["CHDDX", "ANGIDX", "MIDX", "OHRTDX"],
    "stroke": ["STRKDX"], "emphysema": ["EMPHDX"], "high_cholesterol": ["CHOLDX"],
    "cancer": ["CANCER"], "diabetes": ["DIABDX"], "arthritis": ["ARTHDX"], "asthma": ["ASTHDX"],
}
MONTHS = "JA FE MA AP MY JU JL AU SE OC NO DE".split()


def read_raw(puf, cols=None):
    f = RAW / puf / f"{puf}.dta"
    if f.exists():
        df, meta = pyreadstat.read_dta(str(f))
    else:
        df, meta = pyreadstat.read_xport(str(RAW / puf / f"{puf}.ssp"))
    labels = {k.upper(): v for k, v in meta.column_names_to_labels.items()}
    df.columns = [c.upper() for c in df.columns]
    return df, labels


def clean(s):
    """MEPS reserve codes are negative (-1 inapplicable, -7 refused, -8 don't know, -15 ...).
    They are missing, never numbers."""
    s = pd.to_numeric(s, errors="coerce")
    return s.where(s >= 0)


def yes_no(s):
    return clean(s).map({1: 1.0, 2: 0.0})


def first(df, *names):
    return next((n for n in names if n in df.columns), None)


def source_names(df, k):
    """Actual variable names used for base year k (None = not in this file)."""
    y, saq, ah = f"Y{k}", 2 * k, 2 * k + 1
    return {
        "spend_next": first(df, f"TOTEXPY{k+1}"), "spend_base": first(df, f"TOTEXP{y}"),
        "private_next": first(df, f"TOTPRVY{k+1}"), "age": first(df, f"AGE{y}X"),
        "sex": first(df, "SEX"), "race": first(df, "RACETHX"), "income": first(df, f"POVCAT{y}"),
        "region": first(df, f"REGION{y}"), "esi_dec31": first(df, f"PRIEU{y}"),
        "esi_dec_month": first(df, f"PEGDE{y}"), "policyholder": first(df, f"HELD{saq}X"),
        "bmi": first(df, f"BMINDX{ah}", f"ADBMI{saq}"), "active": first(df, f"PHYEXE{ah}"),
        "smoker": first(df, f"OFTSMK{ah}", f"ADSMOK{saq}"),
        "diabetes": first(df, f"DIABDX{y}", f"DIABDX{y}_M18"),
        "hypertension": first(df, f"HIBPDX{y}"), "weight": first(df, "LONGWT"),
        "saq_weight": first(df, "LSAQWT"), "stratum": first(df, "VARSTR"), "psu": first(df, "VARPSU"),
    }


def tidy(df, pair):
    """One row per person in the longitudinal population; no age or insurance filter yet."""
    puf, panel, k, base, flag = PAIRS[pair]
    n = source_names(df, k)
    o = pd.DataFrame({"id": df["DUPERSID"].astype(str), "panel": panel, "pair": pair, "base_year": base})
    # AHRQ rule: complete data, plus people who died in the outcome window (dropping them loses
    # some of the highest end-of-life costs).
    o["in_frame"] = (df[flag] == 1) | ((df["DIED"] == 1) & (df["YEARIND"] == 1))
    o["died"] = df["DIED"] == 1
    for c in ["spend_next", "spend_base", "private_next", "age", "race", "income", "region", "bmi"]:
        o[c] = clean(df[n[c]]) if n[c] else np.nan
    o["sex"] = clean(df["SEX"])
    o["esi"] = yes_no(df[n["esi_dec31"]])
    peg = [f"PEG{m}Y{k}" for m in MONTHS]
    o["esi_12mo"] = df[peg].eq(1).all(axis=1)
    o["policyholder"] = df[n["policyholder"]].eq(1)
    o["active"] = yes_no(df[n["active"]])
    if n["smoker"].startswith("OFTSMK"):     # 1 every day, 2 some days, 3 not at all
        o["smoker"] = clean(df[n["smoker"]]).map({1: 1.0, 2: 1.0, 3: 0.0})
    else:                                     # currently smoke yes/no
        o["smoker"] = yes_no(df[n["smoker"]])
    for name, stems in CONDITIONS.items():
        cols = [first(df, f"{s}Y{k}", f"{s}Y{k}_M18") for s in stems]
        if None in cols:
            raise KeyError(f"{pair}: {stems} -> {cols}")
        o[name] = pd.concat([yes_no(df[c]) for c in cols], axis=1).max(axis=1)
    o["n_conditions"] = o[list(CONDITIONS)].sum(axis=1, min_count=len(CONDITIONS))
    o["weight"], o["stratum"], o["psu"] = df["LONGWT"], df["VARSTR"], df["VARPSU"]
    o["saq_weight"] = df[n["saq_weight"]] if n["saq_weight"] else np.nan
    return o


def eligible(o):
    """Adults 18-64 with employer/union coverage on Dec 31 of the BASE year. Nothing from the
    outcome year is used except being observed."""
    return o["in_frame"] & (o["weight"] > 0) & o["age"].between(18, 64) & o["esi"].eq(1)


def weighted_quantile(x, w, q):
    i = np.argsort(x.values)
    cw = np.cumsum(w.values[i])
    return x.values[i][np.searchsorted(cw, q * cw[-1])]


def design_mean(full, mask, col, w="weight"):
    """Weighted mean and Taylor-linearised SE for a subgroup. The full file supplies the design, so
    clusters with no subgroup members still count."""
    m = mask & full[col].notna()
    ww = full[w].where(m, 0.0)
    mean = (ww * full[col].fillna(0)).sum() / ww.sum()
    z = ww * (full[col].fillna(mean) - mean) / ww.sum()
    t = z.groupby([full["stratum"], full["psu"]]).sum()
    g = t.groupby(level=0)
    nh, dev = g.size(), (t - g.transform("mean")) ** 2
    var = (nh / (nh - 1).where(nh > 1) * dev.groupby(level=0).sum()).sum()
    return mean, float(np.sqrt(var))


def bands(o):
    o = o.copy()
    o["age_band"] = pd.cut(o.age, [17, 34, 44, 54, 64], labels=["18-34", "35-44", "45-54", "55-64"]).astype(object)
    o["sex_"] = o.sex.map({1: "Male", 2: "Female"})
    o["race_"] = o.race.map({1: "Hispanic", 2: "White NH", 3: "Black NH", 4: "Asian NH", 5: "Other/multiple NH"})
    o["income_"] = o.income.map({1: "1 Poor (<100% FPL)", 2: "2 Near poor (100-124%)", 3: "3 Low (125-199%)",
                                 4: "4 Middle (200-399%)", 5: "5 High (400%+)"})
    o["region_"] = o.region.map({1: "Northeast", 2: "Midwest", 3: "South", 4: "West"})
    o["bmi_"] = pd.cut(o.bmi, [0, 18.5, 25, 30, 35, 100], right=False,
                       labels=["1 Under 18.5", "2 18.5-24.9", "3 25-29.9", "4 30-34.9", "5 35+"]).astype(object)
    o["active_"] = o.active.map({1: "Active 5x/wk", 0: "Not"})
    o["smoker_"] = o.smoker.map({1: "Current smoker", 0: "Not"})
    o["cond_"] = pd.cut(o.n_conditions, [-1, 0, 1, 2, 9], labels=["0", "1", "2", "3+"]).astype(object)
    o["diab_"] = o.diabetes.map({1: "Diabetes", 0: "No diabetes"})
    return o


GROUPS = {"age_band": "Age", "sex_": "Sex", "race_": "Race/ethnicity", "income_": "Income", "region_": "Region",
          "bmi_": "BMI", "active_": "Activity", "smoker_": "Smoking", "cond_": "Chronic conditions", "diab_": "Diabetes"}
