"""Download raw public files. Each file gets its own folder under data/raw.

Usage: python -I src/download.py [meps|brfss|acs ...]
Writes data/raw_manifest.csv (URL, date, size, SHA-256) so a rebuild can be checked.
"""
import csv, datetime as dt, hashlib, sys, zipfile
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
MANIFEST = ROOT / "data" / "raw_manifest.csv"

# panel -> PUF id (two-year longitudinal files)
PANELS = {18: "h172", 19: "h183", 20: "h193", 21: "h202", 22: "h210", 23: "h217",
          24: "h225", 25: "h234", 26: "h244", 27: "h252", 28: "h257"}
# calendar year -> PUF id (full-year consolidated files)
FULL_YEAR = {2018: "h209", 2019: "h216", 2020: "h224", 2021: "h233",
             2022: "h243", 2023: "h251", 2024: "h256"}
# extended COVID-era panels: give extra "year with BMI -> next year" pairs
EXTENDED = {"23_4yr": "h236", "24_3yr": "h235"}
# AHRQ publishes these three only as SAS transport, at a different path
SSP_ONLY = {"h172", "h183", "h193"}
MEPS = "https://meps.ahrq.gov/mepsweb/data_files/pufs"
MEPS_DOC = "https://meps.ahrq.gov/mepsweb/data_stats/download_data/pufs"
BRFSS_YEARS = (2023, 2024, 2025)  # 2025 = newest; 2023 has the 150-min activity measure
ACS_YEAR = 2024


def targets(group):
    if group == "meps":
        for p in [*PANELS.values(), *FULL_YEAR.values(), *EXTENDED.values()]:
            yield p, [f"{MEPS}/{p}ssp.zip" if p in SSP_ONLY else f"{MEPS}/{p}/{p}dta.zip"]
            yield p, [f"{MEPS_DOC}/{p}/{p}su.txt"]
            yield p, [f"{MEPS_DOC}/{p}/{p}doc.shtml"]
    elif group == "brfss":
        for y in BRFSS_YEARS:
            yield f"brfss{y}", [f"https://www.cdc.gov/brfss/annual_data/{y}/files/LLCP{y}XPT.zip"]
    elif group == "acs":
        b = f"https://www2.census.gov/programs-surveys/acs/data/pums/{ACS_YEAR}/1-Year"
        yield f"acs{ACS_YEAR}", [f"{b}/csv_pus.zip"]
        yield f"acs{ACS_YEAR}", ["https://www2.census.gov/programs-surveys/acs/tech_docs/pums/data_dict/"
                                 f"PUMS_Data_Dictionary_{ACS_YEAR}.csv"]
    else:
        raise SystemExit(f"unknown group {group}")


def fetch(url, folder):
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / url.rsplit("/", 1)[1]
    if not out.exists():
        tmp = out.with_suffix(out.suffix + ".part")
        with requests.get(url, stream=True, timeout=120) as r:
            r.raise_for_status()
            with open(tmp, "wb") as f:
                for chunk in r.iter_content(1 << 20):
                    f.write(chunk)
        tmp.rename(out)
    if out.suffix == ".zip":
        if not zipfile.is_zipfile(out):
            raise ValueError(f"{url} did not return a zip")
        with zipfile.ZipFile(out) as z:
            for m in z.infolist():
                # strip(): BRFSS ships a member name with a trailing space
                dest = folder / Path(m.filename).name.strip()
                if m.is_dir() or (dest.exists() and dest.stat().st_size == m.file_size):
                    continue
                with z.open(m) as s, open(dest, "wb") as d:
                    while b := s.read(1 << 20):
                        d.write(b)
    return out


def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while b := f.read(1 << 20):
            h.update(b)
    return h.hexdigest()


def main(groups):
    rows = {}
    if MANIFEST.exists():
        rows = {r["url"]: r for r in csv.DictReader(open(MANIFEST))}
    failed = []
    for g in groups:
        for folder, urls in targets(g):
            for url in urls:
                try:
                    p = fetch(url, RAW / folder)
                except Exception as e:
                    failed.append((url, repr(e)[:160])); continue
                digest = sha(p)
                old = rows.get(url)
                if old and old["sha256"] != digest:
                    print("CHANGED since last download:", url)
                if not old or old["sha256"] != digest:
                    rows[url] = dict(url=url, file=str(p.relative_to(ROOT)), bytes=p.stat().st_size,
                                     sha256=digest, downloaded=dt.date.today().isoformat())
    with open(MANIFEST, "w", newline="") as f:
        w = csv.DictWriter(f, ["url", "file", "bytes", "sha256", "downloaded"])
        w.writeheader(); w.writerows(rows[k] for k in sorted(rows))
    print(len(rows), "files in manifest;", len(failed), "failed")
    for x in failed: print("FAILED", *x)


if __name__ == "__main__":
    main(sys.argv[1:] or ["meps", "brfss", "acs"])
