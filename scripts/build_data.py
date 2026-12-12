"""Build data.js for the seating chart page from the dashboard export.

Usage:
    python scripts/build_data.py data/la_dem_consultant_agg.csv            # writes ./data.js
    python scripts/build_data.py data/la_dem_consultant_agg.csv -o out.js

The CSV comes from scripts/export_dashboard.js (run in the browser on
finance.charliestephens.xyz). One row per payee-client pair: payments from
DEM-party committees plus PACs that don't lean Republican, 2016 onward.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from classify import load
from rosters import HOUSE, HOUSE_MEMBERS, PENDING, SENATE, SENATE_MEMBERS

# Committee-name words that mark a PAC or issue group rather than a candidate filed without a party.
ORG = re.compile(r"PAC|COMMITTEE|FUND|ACTION|ALLIANCE|COALITION|PROJECT|FORWARD|INSTITUTE|ASSOC|PARTY|WINS|NOW|JUSTICE|FEDERATION|BALLOT|VOICE|COUNCIL|CAUCUS|EBR|LEADERSHIP|LOUISIANA|ORLEANS|INC|LLC", re.I)


def build(csv_path):
    d = load(csv_path)
    people = [("house", *m) for m in HOUSE_MEMBERS] + [("senate", *m) for m in SENATE_MEMBERS]
    who = {c: f"{ch[0]}{dist}" for ch, dist, _, _, _, cs in people for c in cs}
    rows = d[d.client.isin(who)].copy()
    rows["key"] = rows.client.map(who)

    # Each consultant's PAC and issue clients statewide, shown under the firm on a member's card.
    pacs = d[(d.kind == "PAC") & d.firm.notna() & d.client.str.contains(ORG, na=False)]
    firm_pacs = {f: [[c, round(a)] for c, a in g.groupby("client").amount.sum().sort_values(ascending=False).head(3).items()] for f, g in pacs.groupby("firm")}
    firm_npac = {f: int(g.client.nunique()) for f, g in pacs.groupby("firm")}

    members, shares = [], {}
    for ch, dist, name, city, seat, committees in people:
        key = f"{ch[0]}{dist}"
        r = rows[rows.key == key]
        c = r[r.firm.notna()]
        by_firm = c.groupby("firm").agg(a=("amount", "sum"), y0=("first_year", "min"), y1=("last_year", "max")).sort_values("a", ascending=False)
        total = c.amount.sum()
        shares[key] = {f: v / total for f, v in by_firm.a.items()} if total > 0 else {}
        other = r[r.firm.isna()].groupby("payee_raw").amount.sum().sort_values(ascending=False).head(5)
        members.append(dict(
            k=key, ch=ch, d=dist, n=name, c=city, s=seat,
            total=round(r.amount.sum()), cons=round(total), committees=committees,
            firms=[[f, round(x.a), int(x.y0), int(x.y1)] for f, x in by_firm.iterrows()],
            other=[[n.title() if n.isupper() else n, round(a)] for n, a in other.items()],
        ))

    # Overlap: for each firm take the smaller of two members' spending shares, then add them up.
    for m in members:
        a, sims = shares[m["k"]], []
        for o in members:
            b = shares[o["k"]]
            if o["k"] == m["k"] or not a or not b:
                continue
            overlap = sum(min(a.get(f, 0), b.get(f, 0)) for f in set(a) | set(b))
            if overlap > 0:
                sims.append([o["k"], round(overlap, 3), sorted(set(a) & set(b), key=lambda f: -(a[f] + b[f]))])
        m["sim"] = sorted(sims, key=lambda x: -x[1])[:6]

    for ch, dist, name, city, seat in PENDING:
        first = next((i for i, m in enumerate(members) if m["ch"] == ch), len(members))
        members.insert(first, dict(k=f"{ch[0]}{dist}", ch=ch, d=dist, n=name, c=city, s=seat, total=0, cons=0,
                            committees=[], firms=[], other=[], sim=[], pending=True))

    def shared(ch):
        fs = {}
        for m in members:
            if m["ch"] == ch:
                for f, a, *_ in m["firms"]:
                    fs.setdefault(f, [0, 0])
                    fs[f][0] += a
                    fs[f][1] += 1
        return sorted([[f, a, n] for f, (a, n) in fs.items() if n >= 2], key=lambda x: (-x[2], -x[1]))[:14]

    def chamber(layout, top):
        order = ["name", "seats", "dist", "rows", "cols", "top", "dais", "asOf", "aisles"]
        full = dict(layout, top=top)
        return {k: full[k] for k in order}

    used = {f for m in members for f, *_ in m["firms"]}
    return dict(
        members=members,
        firms={f: dict(pacs=firm_pacs.get(f, []), npac=firm_npac.get(f, 0)) for f in sorted(used)},
        ch=dict(house=chamber(HOUSE, shared("house")), senate=chamber(SENATE, shared("senate"))),
    )


def check(data):
    """Every member's seat must belong to their district on the chamber chart."""
    for m in data["members"]:
        C = data["ch"][m["ch"]]
        assert C["dist"][str(m["s"])] == m["d"], f"{m['n']}: seat {m['s']} is district {C['dist'][str(m['s'])]}"
        assert any(m["s"] in r for r in C["rows"]), f"{m['n']}: seat {m['s']} not in layout"


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("csv")
    p.add_argument("-o", "--out", default=str(Path(__file__).resolve().parent.parent / "data.js"))
    args = p.parse_args()
    data = build(args.csv)
    check(data)
    Path(args.out).write_text("window.D=" + json.dumps(data, separators=(",", ":"), ensure_ascii=False) + ";\n")
    print(f"wrote {args.out}: {len(data['members'])} members, {len(data['firms'])} firms")
