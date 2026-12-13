# Democratic Caucus Consultants

Which political consultants Louisiana's legislative Democrats pay, laid out on the House and Senate seating charts. Live at [consultants.charliestephens.xyz](https://consultants.charliestephens.xyz).

The page is static: `index.html` + `app.js` read `data.js` and `receipts.js`. Everything in `data.js` is built by the scripts below.

## Rebuilding `data.js`

```sh
pip install -r scripts/requirements.txt
python scripts/export_release.py          # writes data/la_dem_consultant_agg.csv
python scripts/build_data.py data/la_dem_consultant_agg.csv
python build_receipts.py
```

1. **Export.** `scripts/export_release.py` downloads the yearly expenditure files the dashboard serves (from the `data-cache` release of la-campaign-finance, cached in `.exp_cache/`) and writes `data/la_dem_consultant_agg.csv` (ignored by git; about 15 MB). It keeps only the Board of Ethics reports listed in `scripts/snapshot.py`, so a rebuild matches the published page; raise `MAX_REPORT` there to move the page to newer filings. The original browser route still works: paste `scripts/export_dashboard.js` into the console on [finance.charliestephens.xyz](https://finance.charliestephens.xyz/) (it uses every report, not the snapshot).
2. **Build.** `scripts/build_data.py` writes `data.js` and checks that every member's seat matches their district on the chamber chart.
3. **Receipts.** `build_receipts.py` rebuilds `receipts.js`, which links each consultant payment to its Board of Ethics filing. It uses the same snapshot and firm rules, and fails if any total in `data.js` doesn't add up.

## What each file does

| File | Role |
|---|---|
| `scripts/export_release.py` | Command-line export: the same CSV as `export_dashboard.js`, built from the yearly expenditure files and limited to the report snapshot |
| `scripts/snapshot.py` | Which reports the page is built from, and caucus members' no-party committees that are always kept |
| `scripts/export_dashboard.js` | Pulls Board of Ethics expenditures (2016 on) from the dashboard's data files; keeps DEM-party committees plus no-party PACs that don't lean Republican; aggregates to payee × client |
| `scripts/firms.py` | Name patterns that merge each firm's spelling variants (e.g. "Ourso Boychok", "Teddlie Staurt") |
| `scripts/classify.py` | Decides which payees count as consultants: known firms, or names that read like a political firm, minus stations, platforms, printers and other vendors. Payments to individuals are left out |
| `scripts/rosters.py` | Caucus members, the committee names matched to each, and both chambers' seat layouts, districts and aisles |
| `scripts/build_data.py` | Totals each member's consultant spending, computes overlap between members, lists each firm's PAC clients, writes `data.js` |
| `build_receipts.py` | Matches each member's consultant totals to the individual filings behind them and writes `receipts.js` |

## Method notes

- **Overlap** between two members: for each firm, take the smaller of the two members' shares of consultant spending, then add them up. 100% means identical mixes. Compared across both chambers.
- **Seating:** House layout from the Clerk's seating chart PDF (revised July 17, 2026), updated for later changes. The Senate chart doesn't draw aisles; the center aisle is placed between the two separately numbered blocks.
- **Updating rosters:** when a member changes, edit `scripts/rosters.py` (member tuple, seat name and district) and rebuild. Add someone to `PENDING` to show them on the chart before their spending is added. A new member's committee can be built from newer filings than the rest of the page by listing it in `FULL_COMMITTEES` in `scripts/snapshot.py`. If their committee is filed without a party code, add it to `KEEP_NO_PARTY` there and to `KEEP` in `export_dashboard.js`.
- Federal committees are not included.
