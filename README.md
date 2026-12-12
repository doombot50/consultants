# Democratic Caucus Consultants

Which political consultants Louisiana's legislative Democrats pay, laid out on the House and Senate seating charts. Live at [consultants.charliestephens.xyz](https://consultants.charliestephens.xyz).

The page is static: `index.html` + `app.js` read `data.js` and `receipts.js`. Everything in `data.js` is built by the scripts below.

## Rebuilding `data.js`

1. **Export.** Open [finance.charliestephens.xyz](https://finance.charliestephens.xyz/), paste `scripts/export_dashboard.js` into the browser console, and save the downloaded `la_dem_consultant_agg.csv` to `data/` (ignored by git; about 15 MB).
2. **Build.**
   ```sh
   pip install -r scripts/requirements.txt
   python scripts/build_data.py data/la_dem_consultant_agg.csv
   ```
   This writes `data.js` and checks that every member's seat matches their district on the chamber chart.
3. **Receipts.** `python3 build_receipts.py` rebuilds `receipts.js`, which links each consultant payment to its Board of Ethics filing. It checks that every total in `data.js` adds up, so move its snapshot bounds up when `data.js` is rebuilt from newer data (see the notes at the top of the script).

## What each file does

| File | Role |
|---|---|
| `scripts/export_dashboard.js` | Pulls Board of Ethics expenditures (2016 on) from the dashboard's data files; keeps DEM-party committees plus no-party PACs that don't lean Republican; aggregates to payee × client |
| `scripts/firms.py` | Name patterns that merge each firm's spelling variants (e.g. "Ourso Boychok", "Teddlie Staurt") |
| `scripts/classify.py` | Decides which payees count as consultants: known firms, or names that read like a political firm, minus stations, platforms, printers and other vendors. Payments to individuals are left out |
| `scripts/rosters.py` | Caucus members, the committee names matched to each, and both chambers' seat layouts, districts and aisles |
| `scripts/build_data.py` | Totals each member's consultant spending, computes overlap between members, lists each firm's PAC clients, writes `data.js` |
| `build_receipts.py` | Matches each member's consultant totals to the individual filings behind them and writes `receipts.js` |

## Method notes

- **Overlap** between two members: for each firm, take the smaller of the two members' shares of consultant spending, then add them up. 100% means identical mixes. Compared across both chambers.
- **Seating:** House layout from the Clerk's seating chart PDF (revised July 17, 2026), updated for later changes. The Senate chart doesn't draw aisles; the center aisle is placed between the two separately numbered blocks.
- **Updating rosters:** when a member changes, edit `scripts/rosters.py` (member tuple, seat name and district) and rebuild. Add someone to `PENDING` to show them on the chart before their spending is added.
- Federal committees are not included.
