"""Export tidy tables for Power BI from the TMGH Excel model and the pipeline results.
Run from the repo root:  python src/05_export_powerbi.py
Output: powerbi/data/*.csv  (load these in Power BI Desktop with Get Data > Folder or Text/CSV)."""
import re, shutil
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook

BASE = Path(__file__).resolve().parents[1]
OUT = BASE / "powerbi" / "data"
OUT.mkdir(parents=True, exist_ok=True)

# newest TMGH workbook (highest version number)
files = list((BASE / "company" / "tmgh").glob("TMGH_FY2025_Financial_Analysis_v*.xlsx"))
if not files:
    raise SystemExit("No TMGH workbook found in company/tmgh/")
xlsx = max(files, key=lambda p: int(re.search(r"_v(\d+)", p.name).group(1)))
wb = load_workbook(xlsx, data_only=True)            # needs the cached values Excel saves
print("Reading", xlsx.name)

def num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)

def save(df, name):
    df.to_csv(OUT / name, index=False)
    print(f"  {name:32s} {len(df):4d} rows")

# 1) quarterly actuals (long format)
ws = wb["Quarterly_Data"]
last = 2
while re.match(r"^\dQ\d\d$", str(ws.cell(3, last).value or "")):
    last += 1
quarters = [ws.cell(3, c).value for c in range(2, last)]
rows = []
for r in range(4, 15):
    line = ws.cell(r, 1).value
    for i, q in enumerate(quarters):
        v = ws.cell(r, 2 + i).value
        if line and num(v):
            rows.append((q, line, v))
save(pd.DataFrame(rows, columns=["Quarter", "Line", "EGP_mn"]), "tmgh_quarterly.csv")

# 2) 9M variance and gross-profit bridge
ws = wb["Variance_2026"]
hdr = [ws.cell(3, c).value for c in range(1, 9)]
data = [[ws.cell(r, c).value for c in range(1, 9)] for r in range(4, 14)]
save(pd.DataFrame(data, columns=hdr), "tmgh_variance_9m.csv")
hdr = [ws.cell(16, c).value for c in range(1, 7)]
data = [[ws.cell(r, c).value for c in range(1, 7)] for r in range(17, 21)]
save(pd.DataFrame(data, columns=["Segment"] + hdr[1:]), "tmgh_gp_bridge.csv")

# 3) audited statements (long format: Section, Line, Year, EGP_mn, Source)
ws = wb["Statements"]
rows, section = [], ""
for r in range(6, ws.max_row + 1):
    a, b, c, d = (ws.cell(r, k).value for k in range(1, 5))
    if a and str(a).startswith("INTEGRITY"):
        break
    if a and b is None and c is None:
        section = str(a); continue
    if a and (num(b) or num(c)):
        for year, v in (("FY2025", b), ("FY2024", c)):
            if num(v):
                rows.append((section, a, year, v, d))
save(pd.DataFrame(rows, columns=["Section", "Line", "Year", "Value", "Source"]), "tmgh_statements.csv")

# 4) ratios (long format)
ws = wb["Ratios"]
rows, section = [], ""
for r in range(5, ws.max_row + 1):
    a, b, c, e = (ws.cell(r, k).value for k in (1, 2, 3, 5))
    if a and b is None and c is None:
        section = str(a); continue
    for year, v in (("FY2025", b), ("FY2024", c)):
        if a and num(v):
            rows.append((section, a, year, v, e))
save(pd.DataFrame(rows, columns=["Section", "Metric", "Year", "Value", "Definition"]), "tmgh_ratios.csv")

# 5) FX / rates scenario model (long format)
ws = wb["FX_Scenarios"]
scen = [ws.cell(37, c).value for c in (2, 3, 4, 5)]
rows = []
for r in list(range(38, 64)) + [66, 67, 68]:
    line = ws.cell(r, 1).value
    unit = ("USD mn" if r >= 66 else "EGP per USD" if r == 38
            else "ratio" if re.search(r"margin|%", str(line)) else "EGP mn")
    for i, s in enumerate(scen):
        v = ws.cell(r, 2 + i).value
        if line and num(v):
            rows.append((line, s, v, unit))
save(pd.DataFrame(rows, columns=["Line", "Scenario", "Value", "Unit"]), "tmgh_scenarios.csv")

# 6) earnings quality bridge (wide) and capitalised finance cost block (v8 and later)
ws = wb["EarningsQuality"]
data = [[ws.cell(r, c).value for c in range(1, 6)] for r in range(5, 25)]
df = pd.DataFrame(data, columns=["Item", "FY2025", "FY2024", "Pct_of_pretax_2025", "Pct_of_pretax_2024"])
save(df[df["Item"].notna()], "tmgh_earnings_quality.csv")
if ws["A26"].value:
    per = [ws.cell(27, 2).value, ws.cell(27, 3).value]
    rows = [(ws.cell(r, 1).value, p, ws.cell(r, 2 + i).value)
            for r in range(28, 33) for i, p in enumerate(per) if num(ws.cell(r, 2 + i).value)]
    save(pd.DataFrame(rows, columns=["Item", "Period", "Value"]), "tmgh_capitalised_interest.csv")

# 7) market-level tables, copied as they are
for name in ["kpi_by_country_period", "returns_by_year", "sector_pairs", "real_returns_by_year",
             "real_returns_summary", "diversification", "bootstrap_return_difference", "kpi_by_stock"]:
    src = BASE / "results" / f"{name}.csv"
    if src.exists():
        shutil.copy(src, OUT / f"market_{name}.csv")
        print(f"  market_{name}.csv (copied)")
print("Done ->", OUT)