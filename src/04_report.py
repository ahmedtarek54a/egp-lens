"""
04_report.py - periodic report (Excel + PDF) generated from the pipeline outputs.

Reads  : data/clean/analysis_ready.csv, results/*.csv, data/raw/download_log.csv, data/raw/egx30_investing.csv
Writes : reports/EGP_Lens_Report_<as-of date>.xlsx and .pdf

Routine:   python src/04_report.py                 (last 12 months, ending at the latest data date)
Ad hoc:    python src/04_report.py --months 6
           python src/04_report.py --from 2024-03-01 --to 2025-03-01

Nothing is hard-coded: every number comes from the data files above. Historical figures, not investment advice.
"""
import argparse
from datetime import datetime
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

BASE = Path(__file__).resolve().parents[1]
CLEAN, RES, RAW = BASE / "data/clean/analysis_ready.csv", BASE / "results", BASE / "data/raw"
OUT = BASE / "reports"; OUT.mkdir(exist_ok=True)
TD = 252
STALE_DAYS = 5          # a price series older than this (vs the newest date) is flagged

ap = argparse.ArgumentParser()
ap.add_argument("--months", type=int, default=12)
ap.add_argument("--from", dest="start", default=None)
ap.add_argument("--to", dest="end", default=None)
args = ap.parse_args()

df = pd.read_csv(CLEAN, parse_dates=["Date"]).sort_values(["Ticker", "Date"])
asof_all = df["Date"].max()
end = pd.Timestamp(args.end) if args.end else asof_all
start = pd.Timestamp(args.start) if args.start else end - pd.DateOffset(months=args.months)
length = end - start
pstart, pend = start - length, start           # previous window of the same length

# EGP daily return: Egyptian stocks are already in EGP; US stocks = local return x change in USD/EGP
fx_prev = df.groupby("Ticker")["USD_EGP"].shift(1)
df["Daily_Return_EGP"] = np.where(df["Country"] == "Egypt", df["Daily_Return"],
                                  (1 + df["Daily_Return"]) * (df["USD_EGP"] / fx_prev) - 1)
LENS = {"Local": "Daily_Return", "USD": "Daily_Return_USD", "EGP": "Daily_Return_EGP"}

def win(d, a, b): return d[(d["Date"] > a) & (d["Date"] <= b)]
def comp(s): s = s.dropna(); return float(np.prod(1 + s) - 1) if len(s) else np.nan

def stock_table(a, b):
    w = win(df, a, b); rows = []
    for t, g in w.groupby("Ticker"):
        rows.append({"Ticker": t, "Company": g["Company"].iloc[0], "Country": g["Country"].iloc[0],
                     "Sector": g["Sector"].iloc[0], "Return_Local": comp(g["Daily_Return"]),
                     "Return_USD": comp(g["Daily_Return_USD"]), "Return_EGP": comp(g["Daily_Return_EGP"]),
                     "Outlier_Days": int(g["Return_Outlier"].sum()), "Last_Date": g["Date"].max().date()})
    return pd.DataFrame(rows).sort_values(["Country", "Ticker"])

def port_daily(a, b):
    w = win(df, a, b)
    return {k: w.groupby(["Country", "Date"])[c].mean().unstack(0) for k, c in LENS.items()}

def port_stats(a, b):
    pdd, rows = port_daily(a, b), []
    for lens in ["USD", "EGP"]:
        for c in ["Egypt", "USA"]:
            r = pdd[lens][c].dropna()
            idx = (1 + r).cumprod()
            rows.append({"Lens": lens, "Portfolio": c + " (equal-weight)", "Return": comp(r),
                         "Ann_Vol": r.std() * np.sqrt(TD) if len(r) > 2 else np.nan,
                         "Max_Drawdown": float((idx / idx.cummax() - 1).min()) if len(idx) else np.nan, "Days": len(r)})
    return pd.DataFrame(rows), pdd

stocks, prev_stocks = stock_table(start, end), stock_table(pstart, pend)
ps, pdd = port_stats(start, end); pps, _ = port_stats(pstart, pend)
ps["Previous_Period_Return"] = pps["Return"].values
ps["Change_vs_Previous"] = ps["Return"] - ps["Previous_Period_Return"]
fx = df.drop_duplicates("Date").set_index("Date").sort_index()["USD_EGP"]
fx_move = float(fx.loc[:end].iloc[-1] / fx.loc[:start].iloc[-1] - 1)

# ---- headline results from the full-history pipeline (read, not recomputed)
kpi = pd.read_csv(RES / "kpi_by_country_period.csv"); kall = kpi[kpi["Period"] == "ALL"]
div = pd.read_csv(RES / "diversification.csv"); boot = pd.read_csv(RES / "bootstrap_return_difference.csv")
sens = pd.read_csv(RES / "sensitivity_outliers.csv")
periods = kpi[(kpi["Lens"] == "USD")][["Country", "Period", "CAGR", "Ann_Vol", "Return_Risk", "Max_Drawdown"]]

# ---- data checks
checks = []
last = df.groupby("Ticker")["Date"].max()
stale = last[(df["Date"].max() - last).dt.days > STALE_DAYS]
checks.append(("Price series up to date", "OK" if stale.empty else "WARN",
               f"newest date {df['Date'].max().date()}" + ("" if stale.empty else "; stale: " + ", ".join(f"{t} ({d.date()})" for t, d in stale.items()))))
try:
    ex = pd.read_csv(RAW / "egx30_investing.csv"); dc = [c for c in ex.columns if "date" in c.lower()][0]
    exd = pd.to_datetime(ex[dc], errors="coerce").max(); lag = (df["Date"].max() - exd).days
    checks.append(("EGX30 index file (manual download)", "OK" if lag <= STALE_DAYS else "WARN", f"ends {exd.date()} ({lag} days behind prices)"))
except Exception as e:
    checks.append(("EGX30 index file (manual download)", "WARN", f"could not read: {type(e).__name__}"))
try:
    lg = pd.read_csv(RAW / "download_log.csv"); checks.append(("Download log", "OK", f"{len(lg)} rows; see data/raw/download_log.csv"))
except Exception:
    checks.append(("Download log", "WARN", "missing"))
n_out = int(win(df, start, end)["Return_Outlier"].sum())
checks.append(("Daily moves above 20% in the window", "OK" if n_out == 0 else "REVIEW", f"{n_out} stock-days flagged (Return_Outlier)"))
chk = pd.DataFrame(checks, columns=["Check", "Status", "Detail"])

# ---- automatic commentary (numbers only, historical wording)
g = lambda lens, c: ps[(ps.Lens == lens) & (ps.Portfolio.str.startswith(c))]["Return"].iloc[0]
pct = lambda x: f"{x*100:+.1f}%"
lines = [
    f"Window: {start.date()} to {end.date()} (previous window: {pstart.date()} to {pend.date()}). Equal-weight portfolios, daily rebalancing.",
    f"In EGP, the Egyptian portfolio returned {pct(g('EGP','Egypt'))} and the US portfolio {pct(g('EGP','USA'))}. In USD, {pct(g('USD','Egypt'))} and {pct(g('USD','USA'))}.",
    f"USD/EGP moved {pct(fx_move)} over the window, which is the gap between the EGP and USD views of the same stocks.",
]
best = stocks.sort_values("Return_USD").iloc[-1]; worst = stocks.sort_values("Return_USD").iloc[0]
lines.append(f"Best stock in USD: {best.Ticker} ({pct(best.Return_USD)}); weakest: {worst.Ticker} ({pct(worst.Return_USD)}).")
e = kall[(kall.Lens == "USD") & (kall.Country == "Egypt")].iloc[0]; u = kall[(kall.Lens == "USD") & (kall.Country == "USA")].iloc[0]
lines.append(f"Full history (USD): CAGR Egypt {e.CAGR*100:.1f}% vs USA {u.CAGR*100:.1f}%; return per unit of risk {e.Return_Risk:.2f} vs {u.Return_Risk:.2f}. Bootstrap interval for the gap includes zero: {bool(boot[boot.Lens=='USD'].CI_Includes_Zero.iloc[0])}.")
lines.append("Historical figures only; not investment advice. Known limits: survivorship bias, one stock per sector, risk-free rate = 0, nominal returns.")

tag = f"{end.date()}_{args.months}m" if not args.start else f"{start.date()}_to_{end.date()}"
xl = OUT / f"EGP_Lens_Report_{tag}.xlsx"; pdf = OUT / f"EGP_Lens_Report_{tag}.pdf"

# ---- Excel
with pd.ExcelWriter(xl, engine="openpyxl") as w:
    pd.DataFrame({"EGP Lens periodic report": lines + [f"Generated {datetime.now():%Y-%m-%d %H:%M} from data up to {asof_all.date()}"]}).to_excel(w, sheet_name="Summary", index=False)
    ps.to_excel(w, sheet_name="Portfolios", index=False); stocks.to_excel(w, sheet_name="Stocks", index=False)
    kall.to_excel(w, sheet_name="FullHistory_KPI", index=False); periods.to_excel(w, sheet_name="Periods_USD", index=False)
    div.to_excel(w, sheet_name="Diversification", index=False); boot.to_excel(w, sheet_name="Bootstrap", index=False)
    for nm, f in [("Real_Returns", "real_returns_summary.csv"), ("Real_Returns_by_Year", "real_returns_by_year.csv")]:
        if (RES / f).exists(): pd.read_csv(RES / f).to_excel(w, sheet_name=nm, index=False)
    sens.to_excel(w, sheet_name="Sensitivity", index=False); chk.to_excel(w, sheet_name="Data_Checks", index=False)
    for ws in w.book.worksheets:
        ws.freeze_panes = "A2"
        for col in ws.columns:
            L = max(len(str(c.value)) if c.value is not None else 0 for c in col)
            ws.column_dimensions[col[0].column_letter].width = min(max(12, L + 2), 110 if ws.title == "Summary" else 40)
        for row in ws.iter_rows(min_row=2):
            for c in row:
                if isinstance(c.value, float):
                    hdr = str(ws.cell(1, c.column).value)
                    c.number_format = "0.0%" if any(k in hdr for k in ["Return", "Vol", "Draw", "CAGR", "Change", "Diff", "CI", "Share"]) and hdr not in ("Return_Risk",) else "0.00"

# ---- PDF
NAVY, TEAL, AMB = "#0F1B2D", "#2A9D8F", "#E9B44C"
with PdfPages(pdf) as pp:
    fig = plt.figure(figsize=(11.69, 8.27)); fig.patch.set_facecolor("white")
    fig.text(0.05, 0.94, "EGP Lens - periodic report", fontsize=22, weight="bold", color=NAVY)
    fig.text(0.05, 0.905, f"Egyptian vs US stocks for an Egyptian investor | data to {asof_all.date()} | window {start.date()} to {end.date()}", fontsize=10, color="#5B6678")
    cards = [("Egypt, EGP", g("EGP", "Egypt")), ("Egypt, USD", g("USD", "Egypt")), ("USA, EGP", g("EGP", "USA")), ("USA, USD", g("USD", "USA")), ("USD/EGP move", fx_move)]
    for i, (lab, v) in enumerate(cards):
        x = 0.05 + i * 0.185
        fig.patches.append(plt.Rectangle((x, 0.76), 0.17, 0.11, transform=fig.transFigure, color="#F4F1EA"))
        fig.text(x + 0.085, 0.825, pct(v), ha="center", fontsize=19, weight="bold", color=TEAL if v >= 0 else "#B5483A")
        fig.text(x + 0.085, 0.783, lab, ha="center", fontsize=10, color=NAVY)
    ax = fig.add_axes([0.06, 0.37, 0.42, 0.33]); ax2 = fig.add_axes([0.55, 0.37, 0.40, 0.33])
    for lens, a in [("EGP", ax), ("USD", ax2)]:
        for c, col in [("Egypt", AMB), ("USA", TEAL)]:
            r = pdd[lens][c].dropna(); a.plot(100 * (1 + r).cumprod(), color=col, label=c, lw=2)
        a.set_title(f"Growth of 100 in {lens}", fontsize=11, color=NAVY, loc="left"); a.legend(frameon=False, fontsize=9); a.grid(alpha=.25)
        a.spines[["top", "right"]].set_visible(False); a.tick_params(labelsize=8)
    txt = "\n".join(__import__("textwrap").fill(l, 150) for l in lines)
    fig.text(0.05, 0.31, txt, fontsize=9, va="top", color=NAVY)
    fig.text(0.05, 0.03, "Historical figures; not investment advice. Source: Yahoo Finance via yfinance; EGX30 from Investing.com (manual).", fontsize=8, color="#5B6678")
    pp.savefig(fig); plt.close(fig)

    fig = plt.figure(figsize=(11.69, 8.27))
    fig.text(0.05, 0.94, "Stocks and data checks", fontsize=18, weight="bold", color=NAVY)
    s = stocks.copy()
    for c in ["Return_Local", "Return_USD", "Return_EGP"]: s[c] = s[c].map(lambda x: f"{x*100:+.1f}%")
    ax = fig.add_axes([0.05, 0.38, 0.9, 0.52]); ax.axis("off")
    tb = ax.table(cellText=s[["Ticker", "Company", "Country", "Sector", "Return_Local", "Return_USD", "Return_EGP", "Outlier_Days"]].values,
                  colLabels=["Ticker", "Company", "Country", "Sector", "Local", "USD", "EGP", "Outlier days"], loc="upper center", cellLoc="left", colWidths=[0.09, 0.22, 0.08, 0.12, 0.1, 0.1, 0.1, 0.1])
    tb.auto_set_font_size(False); tb.set_fontsize(8.5); tb.scale(1, 1.35)
    for (r_, c_), cell in tb.get_celld().items():
        cell.set_edgecolor("#D8D2C4")
        if r_ == 0: cell.set_facecolor(NAVY); cell.get_text().set_color("white")
    fig.text(0.05, 0.31, "Data checks", fontsize=13, weight="bold", color=NAVY)
    y = 0.27
    for _, r_ in chk.iterrows():
        col = {"OK": TEAL, "WARN": "#B5483A", "REVIEW": "#C98A1B"}[r_.Status]
        fig.text(0.05, y, f"[{r_.Status}]", fontsize=9, color=col, weight="bold"); fig.text(0.12, y, f"{r_.Check}: {r_.Detail}", fontsize=9, color=NAVY); y -= 0.04
    pp.savefig(fig); plt.close(fig)
print(f"Report written:\n  {xl}\n  {pdf}")
print(chk.to_string(index=False))
