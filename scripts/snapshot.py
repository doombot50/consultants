"""Which Board of Ethics reports data.js is built from, shared by export_release.py and build_receipts.py.

data.js was first built from a browser export taken in late 2026. To rebuild it the same
way from the yearly expenditure files, keep only the reports that export had: report
numbers up to MAX_REPORT plus EXTRA_REPORTS (some reports are numbered after later ones
are filed). Committees in FULL_COMMITTEES were added later and use every report.

To move the whole page to newer data, raise MAX_REPORT (or set it to None to use
everything) and rebuild data.js and receipts.js.
"""
import re

MAX_REPORT = 138184
EXTRA_REPORTS = {"LA-138969", "LA-138221", "LA-138222"}
FULL_COMMITTEES = {"Cleo Fields"}   # seated Dec 2026; built from filings through mid-December

# Caucus members' committees filed without a party code that the Republican-lean filter
# would drop (a legislator's rent and dues go to vendors mostly paid by Republicans).
# Keep in step with KEEP in export_dashboard.js.
KEEP_NO_PARTY = {"Patricia Moore"}


def in_snapshot(committee, report_number):
    if MAX_REPORT is None or committee in FULL_COMMITTEES:
        return True
    m = re.fullmatch(r"LA-(\d+)", report_number or "")
    return bool(m) and (int(m.group(1)) <= MAX_REPORT or report_number in EXTRA_REPORTS)
