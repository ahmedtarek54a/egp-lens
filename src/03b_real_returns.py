"""
03b_real_returns.py - real returns (after Egyptian inflation) and, when available, excess return over T-bills.

Reads  : results/returns_by_year.csv (from 03_analysis.py), data/macro/cpi_egypt_annual.csv, data/macro/tbill_91d_egypt_annual.csv
Writes : results/real_returns_by_year.csv, results/real_returns_summary.csv
Lens   : EGP only (the Egyptian investor's view). Years without CPI (e.g. the partial current year) are left out.
The T-bill file may be empty: then the excess-return columns are skipped and the script says so.
"""
from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RES, MAC = BASE / "results", BASE / "data" / "macro"
yr = pd.read_csv(RES / "returns_by_year.csv")
yr = yr[yr["Lens"] == "EGP"].pivot(index="Year", columns="Country", values="Return")
cpi = pd.read_csv(MAC / "cpi_egypt_annual.csv").set_index("Year")["CPI_Inflation_Pct"] / 100
tb = pd.read_csv(MAC / "tbill_91d_egypt_annual.csv")
tb = tb.set_index("Year")["TBill_91d_Avg_Yield_Pct"] / 100 if len(tb) else pd.Series(dtype=float)

years = [y for y in yr.index if y in cpi.index]
skipped = [int(y) for y in yr.index if y not in cpi.index]
rows = []
for y in years:
    for c in ["Egypt", "USA"]:
        nom = yr.loc[y, c]; real = (1 + nom) / (1 + cpi[y]) - 1
        r = {"Year": int(y), "Portfolio": c, "Nominal_EGP": nom, "CPI": cpi[y], "Real_EGP": real}
        if y in tb.index:
            r["TBill_91d"] = tb[y]; r["Excess_over_TBill"] = nom - tb[y]
        rows.append(r)
by_year = pd.DataFrame(rows); by_year.to_csv(RES / "real_returns_by_year.csv", index=False)

n = len(years); have_tb = all(y in tb.index for y in years)
summ = []
for c in ["Egypt", "USA"]:
    g = by_year[by_year.Portfolio == c]
    nom_cum, real_cum = (1 + g.Nominal_EGP).prod() - 1, (1 + g.Real_EGP).prod() - 1
    row = {"Portfolio": c, "Years": n, "First_Year": min(years), "Last_Year": max(years),
           "Nominal_Cumulative": nom_cum, "Nominal_Annualized": (1 + nom_cum) ** (1 / n) - 1,
           "Real_Cumulative": real_cum, "Real_Annualized": (1 + real_cum) ** (1 / n) - 1,
           "Cumulative_Inflation": (1 + cpi[years]).prod() - 1}
    if have_tb:
        tb_cum = (1 + tb[years]).prod() - 1
        row.update({"TBill_Cumulative": tb_cum, "TBill_Annualized": (1 + tb_cum) ** (1 / n) - 1,
                    "Annualized_Excess_over_TBill": ((1 + nom_cum) ** (1 / n) - 1) - ((1 + tb_cum) ** (1 / n) - 1)})
    summ.append(row)
pd.DataFrame(summ).to_csv(RES / "real_returns_summary.csv", index=False)
print(f"Real returns written for {min(years)}-{max(years)} ({n} years). Years without CPI left out: {skipped}")
miss = [y for y in years if y not in tb.index]
print("T-bill excess return: " + ("included" if have_tb else f"SKIPPED - T-bill years missing: {miss} (download them from CBE into data/raw/cbe_tbills/ and run src/02b_load_tbills.py)"))
print(pd.DataFrame(summ)[["Portfolio", "Nominal_Annualized", "Real_Annualized", "Cumulative_Inflation"]].round(4).to_string(index=False))
