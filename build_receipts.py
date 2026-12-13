#!/usr/bin/env python3
"""
build_receipts.py: tie every consultant payment on the page back to its filing.

For each member's consultant firms in data.js, this finds the individual
expenditure records behind the total and writes receipts.js:

    window.R = {member_key: {firm: [[date, amount, report_number, payee_as_filed], ...]}}

The page links each report number to its certified PDF on the Louisiana Board
of Ethics site: https://eap.ethics.la.gov/CFSearch/<report_number>.pdf

It reads the same yearly expenditure files and report snapshot as
scripts/export_release.py, and assigns each payee to a firm with the same rules
as data.js (scripts/classify.py), so the two always agree. It checks that every
member's total spending and every firm's receipts add up to the figures in
data.js, and exits non-zero if any do not.

Usage:  python3 build_receipts.py            (after rebuilding data.js)
"""
import argparse
import collections
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "scripts"))
from classify import firm_name
from export_release import load, norm


def load_data_js():
    src = (ROOT / "data.js").read_text(encoding="utf-8")
    return json.loads(src[src.index("{"):src.rindex("}") + 1])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache", default=str(ROOT / ".exp_cache"))
    args = ap.parse_args()

    D = load_data_js()
    committees = {c for m in D["members"] for c in m["committees"]}
    rows = collections.defaultdict(list)
    for r in load(args.cache):
        if r["candidate"] in committees and r["date"] >= "2016":
            rows[r["candidate"]].append(r)

    firm_of = {}
    out, problems, n = {}, [], 0
    for m in D["members"]:
        rr = sorted((r for c in m["committees"] for r in rows[c]), key=lambda r: (r["date"], r["reportNumber"]))
        total = sum(float(r["amount"]) for r in rr)
        if abs(total - m["total"]) > 1:
            problems.append(f"{m['n']}: total spending {total:,.2f} in the filings, {m['total']:,} on the page")
        got = collections.defaultdict(list)
        for r in rr:
            p = r["contributor"]
            if p not in firm_of:
                firm_of[p] = firm_name(norm(p))
            if firm_of[p]:
                got[firm_of[p]].append([r["date"], round(float(r["amount"]), 2), r["reportNumber"], p])
        for f, a, *_ in m["firms"]:
            s = sum(x[1] for x in got.get(f, []))
            if abs(s - a) > 1:
                problems.append(f"{m['n']} / {f}: receipts add up to {s:,.2f}, page shows {a:,}")
        listed = {f for f, *_ in m["firms"]}
        got = {f: v for f, v in got.items() if f in listed}
        if got:
            out[m["k"]] = got
            n += sum(len(v) for v in got.values())

    (ROOT / "receipts.js").write_text("window.R=" + json.dumps(out, separators=(",", ":"), ensure_ascii=False) + ";\n", encoding="utf-8")
    print(f"receipts.js: {n} payments for {len(out)} members")
    if problems:
        print("\n".join(["MISMATCHES:"] + problems), file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
