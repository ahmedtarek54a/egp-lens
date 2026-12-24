"""
02b_load_tbills.py - builds data/macro/tbill_91d_egypt_annual.csv from CBE auction files.

Input : every .xlsx in data/raw/cbe_tbills/ downloaded from
        https://www.cbe.org.eg/en/auctions/egp-t-bills/historical-data  (sheet "91 days", header on the 2nd row)
Output: data/macro/tbill_91d_egypt_annual.csv   (one row per calendar year with enough coverage)

Method: each auction's weighted-average accepted yield is carried forward until the next auction, giving a
daily series; the annual figure is the average of that series over the days it covers. A year is written only if
the series covers at least MIN_COVERAGE of the year. The yield is a quoted annual rate on the 91-day bill; using
it as the yearly risk-free return ignores intra-year compounding. Nothing is estimated for missing days.
Drop new CBE downloads into data/raw/cbe_tbills/ and re-run; files may overlap (duplicates are removed).
"""
from datetime import datetime
from pathlib import Path
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
IN, OUT = BASE / "data/raw/cbe_tbills", BASE / "data/macro/tbill_91d_egypt_annual.csv"
MIN_COVERAGE = 0.75
files = sorted(IN.glob("*.xlsx")) if IN.exists() else []
if not files:
    print("No CBE files in data/raw/cbe_tbills/ - T-bill file left unchanged."); raise SystemExit
parts = []
for f in files:
    d = pd.read_excel(f, sheet_name="91 days", header=1)
    d = d[["Issue Date", "Accepted Amount", "Weighted Avg. Yield (%)"]].copy()
    d.columns = ["Issue", "Accepted", "Yield"]
    d["Issue"] = pd.to_datetime(d["Issue"], errors="coerce"); d = d.dropna(subset=["Issue", "Yield"])
    d["File"] = f.name; parts.append(d)
a = pd.concat(parts).drop_duplicates(subset=["Issue", "Yield"]).sort_values("Issue")
# one yield per issue date (accepted-amount weighted if two auctions share a date)
a["w"] = a["Accepted"].fillna(0)
day = a.groupby("Issue").apply(lambda g: (g["Yield"] * g["w"]).sum() / g["w"].sum() if g["w"].sum() > 0 else g["Yield"].mean(), include_groups=False)
daily = day.reindex(pd.date_range(day.index.min(), day.index.max())).ffill()
rows = []
for y, g in daily.groupby(daily.index.year):
    ndays = 366 if pd.Timestamp(y, 12, 31).dayofyear == 366 else 365
    cov = len(g) / ndays
    if cov < MIN_COVERAGE:
        print(f"{y}: coverage {cov:.0%} - below {MIN_COVERAGE:.0%}, not written (download more data)"); continue
    n = int(((a["Issue"].dt.year == y)).sum())
    rows.append({"Year": int(y), "TBill_91d_Avg_Yield_Pct": round(g.mean(), 4),
                 "Source": "CBE EGP T-Bills Historical Data, 91-day weighted average accepted yield, time-weighted between auctions",
                 "Pulled_At": datetime.now().strftime("%Y-%m-%d"), "Days_Covered": len(g), "Coverage_Pct": round(cov * 100, 1),
                 "Auctions": n, "Simple_Mean_Of_Auctions_Pct": round(a.loc[a["Issue"].dt.year == y, "Yield"].mean(), 4),
                 "First_Auction": g.index.min().date(), "Last_Auction": g.index.max().date()})
out = pd.DataFrame(rows)
if out.empty:
    print("No year has enough coverage - T-bill file left unchanged."); raise SystemExit
out.to_csv(OUT, index=False)
print(f"Wrote {len(out)} year(s) to {OUT.relative_to(BASE)} from {len(files)} file(s):")
print(out[["Year", "TBill_91d_Avg_Yield_Pct", "Simple_Mean_Of_Auctions_Pct", "Coverage_Pct", "Auctions", "First_Auction", "Last_Auction"]].to_string(index=False))
