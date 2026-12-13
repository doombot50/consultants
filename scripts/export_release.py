"""Command-line twin of export_dashboard.js: writes the same la_dem_consultant_agg.csv
from the yearly expenditure files, without a browser.

The files (expenditures_yr<YEAR>.json.gz) are the ones finance.charliestephens.xyz
serves, published on the `data-cache` release of doombot50/la-campaign-finance. They are
downloaded into .exp_cache/ when missing. Only reports in the snapshot are kept
(see snapshot.py), so a rebuild matches the published data.js.

Usage:
    python scripts/export_release.py data/la_dem_consultant_agg.csv
"""
import argparse
import csv
import gzip
import json
import os
import re
import sys
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from snapshot import KEEP_NO_PARTY, in_snapshot

ROOT = Path(__file__).resolve().parent.parent
RELEASE = "https://github.com/doombot50/la-campaign-finance/releases/download/data-cache/"
FIRST_YEAR = 2016


def year_files(cache):
    """Paths of the yearly files, downloading any that are missing."""
    os.makedirs(cache, exist_ok=True)
    paths = []
    for y in range(FIRST_YEAR, date.today().year + 1):
        p = Path(cache) / f"expenditures_yr{y}.json.gz"
        if not p.exists():
            try:
                print(f"downloading {p.name}", file=sys.stderr)
                urllib.request.urlretrieve(RELEASE + p.name, str(p) + ".part")
                os.replace(str(p) + ".part", p)
            except Exception as e:   # a year with no file yet, as in the browser export
                print(f"  skipped: {e}", file=sys.stderr)
                continue
        paths.append(p)
    return paths


def load(cache):
    rows = []
    for p in year_files(cache):
        with gzip.open(p, "rt", encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                if in_snapshot(r["candidate"], r.get("reportNumber")):
                    rows.append(r)
    return rows


# Name normalizers, the same as in export_dashboard.js.
def N(s):
    s = re.sub(r"[^A-Z ]", " ", (s or "").upper())
    s = re.sub(r"\b(JR|SR|II|III|IV)\b", "", s)
    return re.sub(r"\s+", " ", s).strip()


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"\b(LLC|INC|L L C|CORP|CO|LTD|THE|GROUP)\b", "", N(s))).strip()


def key(s):
    w = [x for x in N(s).split(" ") if len(x) > 1]
    return w[0] + " " + w[-1] if w else ""


def amount(r):
    try:
        return float(r["amount"])
    except (TypeError, ValueError, KeyError):
        return 0.0


def export(rows):
    """Payee x client aggregate, with the same committee filter as export_dashboard.js."""
    cp = {}   # party of each candidate name
    for r in rows:
        if r["party"] in ("DEM", "REP"):
            k = key(r["candidate"])
            if k:
                cp[k] = r["party"] if cp.get(k, r["party"]) == r["party"] else "MIX"
    V = {}    # how much each vendor is paid by DEM vs REP candidates
    for r in rows:
        o = V.setdefault(N(r["contributor"]), [0.0, 0.0])
        if r["party"] == "DEM":
            o[0] += amount(r)
        if r["party"] == "REP":
            o[1] += amount(r)
    C = {}    # lean of each no-party committee
    for r in rows:
        if r["party"] in ("DEM", "REP"):
            continue
        c = C.setdefault(r["candidate"], dict(n=r["candidate"], gd=0.0, gr=0.0, vd=0.0, vr=0.0))
        a, p = amount(r), cp.get(key(r["contributor"]))
        if p == "DEM":
            c["gd"] += a
        elif p == "REP":
            c["gr"] += a
        else:
            v = V.get(N(r["contributor"]))
            if v and v[0] + v[1] > 50000:
                if v[1] / (v[0] + v[1]) > 0.8:
                    c["vr"] += a
                elif v[0] / (v[0] + v[1]) > 0.8:
                    c["vd"] += a
    gop = re.compile(r"REPUBLICAN|\bGOP\b|CONSERVATIVE|TRUMP|MAGA|\bLABI\b|LANDRY|CASSIDY|SCALISE|PATRIOT", re.I)
    for c in C.values():
        sr, sd = c["gr"] + c["vr"], c["gd"] + c["vd"]
        c["lean"] = "R-name" if gop.search(c["n"]) else (
            "?" if sr + sd < 5000 else ("R" if sr / (sr + sd) > 0.65 else ("D" if sd / (sr + sd) > 0.65 else "mix")))

    A = {}
    for r in rows:
        if r["party"] == "DEM":
            kind = "DEM"
        elif r["party"] == "REP":
            continue
        else:
            c = C.get(r["candidate"])
            if r["candidate"] not in KEEP_NO_PARTY and (not c or c["lean"].startswith("R")):
                continue
            kind = "PAC"
        pk = norm(r["contributor"])
        o = A.get((pk, r["candidate"], kind))
        if o is None:
            o = A[(pk, r["candidate"], kind)] = dict(pk=pk, raw=r["contributor"], city=r.get("city") or "", cl=r["candidate"],
                                                    kind=kind, amt=0.0, rec=0.0, y0=9999, y1=0, n=0)
        a, y = amount(r), int(r["date"][:4])
        o["amt"] += a
        if r["date"] >= "2023":
            o["rec"] += a
        o["y0"], o["y1"], o["n"] = min(o["y0"], y), max(o["y1"], y), o["n"] + 1
    return A.values()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("out", nargs="?", default=str(ROOT / "data" / "la_dem_consultant_agg.csv"))
    ap.add_argument("--cache", default=str(ROOT / ".exp_cache"))
    args = ap.parse_args()
    agg = list(export(load(args.cache)))
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    with open(args.out, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow("payee_norm,payee_raw,city,client,kind,amount,amount_2023plus,first_year,last_year,payments".split(","))
        for o in agg:
            w.writerow([o["pk"], o["raw"], o["city"], o["cl"], o["kind"], f"{o['amt']:.2f}", f"{o['rec']:.2f}", o["y0"], o["y1"], o["n"]])
    print(f"wrote {args.out}: {len(agg)} payee-client rows")
