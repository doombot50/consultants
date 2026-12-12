#!/usr/bin/env python3
"""
build_receipts.py: tie every consultant payment on the page back to its filing.

For each member's consultant firms in data.js, this finds the individual
expenditure records behind the total and writes receipts.js:

    window.R = {member_key: {firm: [[date, amount, report_number, payee_as_filed], ...]}}

The page links each report number to its certified PDF on the Louisiana Board
of Ethics site: https://eap.ethics.la.gov/CFSearch/<report_number>.pdf

Source: the per-year expenditure files (expenditures_yr<YEAR>.json.gz) on the
rolling `data-cache` release of doombot50/la-campaign-finance, which are parsed
from the Board of Ethics bulk export. They are downloaded into .exp_cache/ if
missing; pass --cache DIR to use another folder.

data.js was built from a snapshot of that data, so only reports in the snapshot
are used (SNAPSHOT_MAX_REPORT plus SNAPSHOT_EXTRA_REPORTS). The script checks
that every member's total spending and every firm's receipts add up to the
figures in data.js, and exits non-zero if any do not, other than the known
gaps in UNMATCHED. Run it again after data.js is rebuilt from newer data, and
move the snapshot bounds up to match.

Stdlib only:  python3 build_receipts.py
"""
import argparse, collections, glob, gzip, json, os, re, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
RELEASE = 'https://github.com/doombot50/la-campaign-finance/releases/download/data-cache/'
YEARS = range(2016, 2027)

# data.js covers reports up to this number, plus a few later-numbered ones
# (amended reports are numbered when they are filed).
SNAPSHOT_MAX_REPORT = 138184
SNAPSHOT_EXTRA_REPORTS = {'LA-138969'}

# Payee names as filed that belong to a differently named firm on the page.
# Keys and values are compared after norm().
ALIASES = {
    'the falwell group': 'the farwell group',              # misspelled on the filing
    'bpdc': 'bdpc',                                        # letters transposed on the filing
    'bradon guichard advertising': 'brandon guichard advertising digital',
    'brandon guichard advertising': 'brandon guichard advertising digital',
    'brandon guichard digital group': 'brandon guichard advertising digital',
    'brandon guichard': 'brandon guichard advertising digital',
    'victoria short': 'victoria coulon consulting',
    'victoria short coulon': 'victoria coulon consulting',
    'grassroots solutions of new orleans': 'grassroots solutions nola',
    'm consulting group': 'm consulting',                  # M5 Consulting Group
    'travis strategy group': 'travis strategy',
    'core consulting group': 'core',
    'core group': 'core',
    'amplified vision media group': 'amplified vision media',
    'radius strategy group': 'radius strategy',
    'buisson creative': 'buisson creative strategies',
    'emma trunkle': 'emma trunkle consulting',
    'brown public relations alliance for good gov': 'brown public relations',
    'gulf coast resources int': 'gulf coast resources',
    'gulf coast resources international': 'gulf coast resources',
    'zervigon consulting group': 'zervigon consulting',
    'k k consulting': 'kk consulting',
    'dr silas lee associates': 'silas lee associates',
    'spears consulting group': 'spears consulting',
    'kellie group communication and consulting': 'kellie communication and consulting',
    'vieux carre property owners residents associates': 'vieux carr property owners residents associates',
    'captivate minds': 'captivate minds marketing',
    'kuntry boyz music marketing group': 'kuntry boyz music marketing',
}

# (member key, firm) pairs whose payments are not in the current Ethics data.
UNMATCHED = {('h98', 'CN4 Partners')}

STOP = {'llc', 'inc', 'the', 'corp', 'lc', 'incorporated', 'ltd'}


def norm(s):
    s = s.lower().replace('é', 'e')
    s = re.sub(r'\bl\.?\s*l\.?\s*c\b\.?', ' ', s)   # L.L.C. / L L C
    return ' '.join(w for w in re.sub(r'[^a-z ]', ' ', s).split() if w not in STOP)


ALIASES = {norm(k): norm(v) for k, v in ALIASES.items()}


def in_snapshot(rn):
    m = re.fullmatch(r'LA-(\d+)', rn or '')
    return bool(m) and (int(m.group(1)) <= SNAPSHOT_MAX_REPORT or rn in SNAPSHOT_EXTRA_REPORTS)


def load_data_js():
    src = open(os.path.join(HERE, 'data.js'), encoding='utf-8').read()
    return json.loads(src[src.index('{'):src.rindex('}') + 1])


def fetch(cache):
    os.makedirs(cache, exist_ok=True)
    for y in YEARS:
        p = os.path.join(cache, f'expenditures_yr{y}.json.gz')
        if not os.path.exists(p):
            print(f'downloading expenditures_yr{y}.json.gz', file=sys.stderr)
            urllib.request.urlretrieve(RELEASE + os.path.basename(p), p + '.part')
            os.replace(p + '.part', p)
    return sorted(glob.glob(os.path.join(cache, 'expenditures_yr*.json.gz')))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cache', default=os.path.join(HERE, '.exp_cache'))
    args = ap.parse_args()

    D = load_data_js()
    committees = {c for m in D['members'] for c in m['committees']}
    rows = collections.defaultdict(list)
    for f in fetch(args.cache):
        with gzip.open(f, 'rt', encoding='utf-8') as fh:
            for line in fh:
                r = json.loads(line)
                if r['candidate'] in committees and r['date'] >= '2016' and in_snapshot(r['reportNumber']):
                    rows[r['candidate']].append(r)

    out, problems, n = {}, [], 0
    for m in D['members']:
        rr = [r for c in m['committees'] for r in rows[c]]
        total = sum(r['amount'] for r in rr)
        if abs(total - m['total']) > 1:
            problems.append(f"{m['n']}: total spending {total:,.2f} in the filings, {m['total']:,} on the page")
        firm_of = {norm(f): f for f, *_ in m['firms']}
        got = collections.defaultdict(list)
        for r in sorted(rr, key=lambda r: (r['date'], r['reportNumber'])):
            k = norm(r['contributor'])
            f = firm_of.get(k) or firm_of.get(ALIASES.get(k, ''))
            if f:
                got[f].append([r['date'], round(r['amount'], 2), r['reportNumber'], r['contributor']])
        for f, a, *_ in m['firms']:
            s = sum(x[1] for x in got.get(f, []))
            if (m['k'], f) in UNMATCHED:
                if got.get(f):
                    problems.append(f"{m['n']} / {f}: listed as unmatched but receipts were found")
                continue
            if abs(s - a) > 1:
                problems.append(f"{m['n']} / {f}: receipts add up to {s:,.2f}, page shows {a:,}")
        if got:
            out[m['k']] = dict(got)
            n += sum(len(v) for v in got.values())

    with open(os.path.join(HERE, 'receipts.js'), 'w', encoding='utf-8') as fh:
        fh.write('window.R=' + json.dumps(out, separators=(',', ':'), ensure_ascii=False) + ';\n')
    print(f'receipts.js: {n} payments for {len(out)} members')
    if problems:
        print('\n'.join(['MISMATCHES:'] + problems), file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
