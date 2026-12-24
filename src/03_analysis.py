"""
03_analysis.py  -  التحليل الكامل (الشخص التاني: Analyst / Methodology)
بياخد data/clean/analysis_ready.csv ويطلّع:
    results/*.csv              (كل جداول النتائج، والشخص التالت بيستخدمها في الداشبورد)
    docs/results_auto.md       (ملخص أرقام جاهز بيتحدّث تلقائي عند كل تشغيل)
التشغيل:  python src/03_analysis.py
المنهجية وتبريرها: docs/methodology.md

ثلاث "عدسات" للعائد (Lens) عشان المقارنة تبقى عادلة وتخدم المستثمر المصري:
    Local = بعملة السهم الأصلية (جنيه للمصري، دولار للأمريكي)  -> للمقارنة مع المؤشر فقط
    USD   = بالدولار للاتنين                                    -> المقارنة العادلة بين السوقين
    EGP   = بالجنيه للاتنين (السهم الأمريكي + حركة الدولار)      -> وجهة نظر المستثمر المصري
المحفظة = Equal-weight (كل سهم وزنه متساوي، بتتوازن يومياً) لكل دولة.
"""
import sys
from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
CLEAN = BASE / "data" / "clean" / "analysis_ready.csv"
RAW_LOG = BASE / "data" / "raw" / "download_log.csv"
RES, DOCS = BASE / "results", BASE / "docs"
RES.mkdir(exist_ok=True)
DOCS.mkdir(exist_ok=True)

TD = 252            # أيام التداول في السنة (للتحويل لسنوي)
SEED = 42           # عشان نتايج الـ Bootstrap تتكرر نفسها
MIN_MONTHS = 12     # أقل عدد شهور نقبله لحساب Correlation في فترة
COUNTRIES = ["Egypt", "USA"]
LENSES = {"USD": "Daily_Return_USD", "EGP": "Daily_Return_EGP"}

# ------------------------------------------------------------------ تحميل + فحص
if not CLEAN.exists():
    sys.exit("data/clean/analysis_ready.csv مش موجود. شغّل الأول: python run_all.py (أو 01 و02)")
df = pd.read_csv(CLEAN, parse_dates=["Date"])
need = {"Date", "Ticker", "Country", "Sector", "Currency", "Daily_Return", "Daily_Return_USD",
        "Index_Return", "USD_EGP", "Return_Outlier", "Period", "Company"}
missing = need - set(df.columns)
if missing:
    sys.exit(f"أعمدة ناقصة في analysis_ready.csv: {sorted(missing)}")
df = df.sort_values(["Ticker", "Date"]).reset_index(drop=True)
assert not df.duplicated(["Ticker", "Date"]).any(), "في تكرار (Ticker, Date) في الداتا النضيفة"

# عائد السهم بالجنيه: المصري زي ما هو، الأمريكي = (1+عائد الدولار) × تغيّر سعر الدولار - 1
fx_chg = df["USD_EGP"] / df.groupby("Ticker")["USD_EGP"].shift()
df["Daily_Return_EGP"] = np.where(df["Currency"] == "EGP", df["Daily_Return"],
                                  (1 + df["Daily_Return"]) * fx_chg - 1)
# يوم التعويم = سعر الدولار اتحرك أكتر من 30% في يوم (حصل مرتين: نوفمبر 2016 ومارس 2024)
df["Float_Day"] = (fx_chg - 1).abs() > 0.30
print("float-day rows:", int(df["Float_Day"].sum()))

PERIODS = sorted(df["Period"].dropna().unique())
TICKERS = df.drop_duplicates("Ticker").set_index("Ticker")[["Company", "Country", "Sector"]]
BY_COUNTRY = {c: TICKERS.index[TICKERS["Country"] == c].tolist() for c in COUNTRIES}
PMAP = df.drop_duplicates("Date").set_index("Date")["Period"]


# ------------------------------------------------------------------ دوال مساعدة
def comp(x):
    """العائد المركّب لسلسلة عوائد."""
    x = x.dropna()
    return (1 + x).prod() - 1 if len(x) else np.nan


def perf(r, ppy=TD):
    """مقاييس الأداء والمخاطرة لسلسلة عوائد (يومية ppy=252، شهرية ppy=12)."""
    keys = ["Total_Return", "CAGR", "Ann_Vol", "Return_Risk", "Max_Drawdown", "Observations"]
    r = pd.Series(r).dropna()
    if len(r) < 10:
        return {**dict.fromkeys(keys, np.nan), "Observations": len(r)}
    years = (r.index[-1] - r.index[0]).days / 365.25 if isinstance(r.index, pd.DatetimeIndex) else len(r) / ppy
    growth = (1 + r).cumprod().values
    total = growth[-1] - 1
    cagr = (1 + total) ** (1 / years) - 1 if years > 0.25 and total > -1 else np.nan
    vol = r.std() * np.sqrt(ppy)
    curve = np.r_[1.0, growth]
    return {"Total_Return": total, "CAGR": cagr, "Ann_Vol": vol,
            "Return_Risk": (r.mean() * ppy / vol) if vol > 0 else np.nan,   # = Sharpe بافتراض فايدة صفر
            "Max_Drawdown": (curve / np.maximum.accumulate(curve) - 1).min(),
            "Observations": len(r)}


def country_ports(frame, col):
    """محفظة Equal-weight لكل دولة (سلسلة يومية على تقويم الدولة نفسها)."""
    piv = frame.pivot(index="Date", columns="Ticker", values=col)
    return {c: piv[BY_COUNTRY[c]].mean(axis=1, skipna=True).dropna() for c in COUNTRIES}


def to_monthly(x):
    """تحويل عوائد يومية (Series أو DataFrame) لعوائد شهرية مركّبة. الشهر الفاضي = NaN مش صفر."""
    per = x.index.to_period("M")
    res = (1 + x).groupby(per).prod() - 1
    return res.where(x.groupby(per).count() > 0)


def split_period(r, label):
    if label == "ALL":
        return r
    return r[PMAP.reindex(r.index).values == label]


def md_table(d, pct=(), dec=2):
    d = d.copy()
    for c in d.columns:
        if c in pct:
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else f"{v * 100:.1f}%")
        elif pd.api.types.is_float_dtype(d[c]):
            d[c] = d[c].map(lambda v, dec=dec: "" if pd.isna(v) else f"{v:.{dec}f}")
    head = "| " + " | ".join(map(str, d.columns)) + " |\n|" + "---|" * len(d.columns) + "\n"
    return head + "\n".join("| " + " | ".join(map(str, row)) + " |" for row in d.values) + "\n"


def save(d, name):
    d.to_csv(RES / name, index=False)
    print(f"saved results/{name}  ({len(d)} rows)")


# ------------------------------------------------------------------ 1) أداء كل سهم (Q1, Q3)
rows = []
for t, g in df.groupby("Ticker"):
    g = g.set_index("Date")
    row = {"Ticker": t, **TICKERS.loc[t].to_dict(), "First_Date": g.index.min().date(),
           "Last_Date": g.index.max().date(),
           "Outlier_Days": int(g["Return_Outlier"].sum())}
    for lens, col in {"Local": "Daily_Return", **LENSES}.items():
        p = perf(g[col])
        row[f"CAGR_{lens}"] = p["CAGR"]
        if lens in ("Local", "USD"):
            row[f"Vol_{lens}"] = p["Ann_Vol"]
        if lens == "USD":
            row.update({"Total_Return_USD": p["Total_Return"], "RR_USD": p["Return_Risk"],
                        "MaxDD_USD": p["Max_Drawdown"]})
    rows.append(row)
stock_kpi = pd.DataFrame(rows)
save(stock_kpi, "kpi_by_stock.csv")

# ------------------------------------------------------------------ 2) الدولة × الفترة (Q1, Q4)
rows = []
ports = {lens: country_ports(df, col) for lens, col in LENSES.items()}
for lens in LENSES:
    for c, r in ports[lens].items():
        for label in ["ALL"] + PERIODS:
            rows.append({"Lens": lens, "Country": c, "Period": label, **perf(split_period(r, label))})
country_period = pd.DataFrame(rows)
save(country_period, "kpi_by_country_period.csv")

# ------------------------------------------------------------------ 3) عوائد سنوية (Trend)
rows = []
for lens in LENSES:
    for c, r in ports[lens].items():
        for y, g in r.groupby(r.index.year):
            rows.append({"Lens": lens, "Country": c, "Year": y, "Return": comp(g), "Trading_Days": len(g)})
yearly = pd.DataFrame(rows)
save(yearly, "returns_by_year.csv")

# ------------------------------------------------------------------ 4) أثر الدولار على السهم المصري (Q2)
def fx_row(name, local, usd, label):
    both = local.index.intersection(usd.index)
    local, usd = split_period(local.loc[both], label), split_period(usd.loc[both], label)
    ok = local.notna() & usd.notna()
    lr, ur = comp(local[ok]), comp(usd[ok])
    return {"Item": name, "Period": label, "Local_Return_EGP": lr, "USD_Return": ur,
            "EGP_Depreciation": (1 + lr) / (1 + ur) - 1 if pd.notna(lr) and pd.notna(ur) else np.nan}


eg_local = df[df["Country"] == "Egypt"].pivot(index="Date", columns="Ticker", values="Daily_Return")
eg_usd = df[df["Country"] == "Egypt"].pivot(index="Date", columns="Ticker", values="Daily_Return_USD")
rows = []
for label in ["ALL"] + PERIODS:
    rows.append(fx_row("EG portfolio (equal-weight)", eg_local.mean(axis=1).dropna(),
                       eg_usd.mean(axis=1).dropna(), label))
    for t in BY_COUNTRY["Egypt"]:
        rows.append(fx_row(t, eg_local[t].dropna(), eg_usd[t].dropna(), label))
fx_decomp = pd.DataFrame(rows)
save(fx_decomp, "fx_decomposition_egypt.csv")

# ------------------------------------------------------------------ 5) أزواج القطاعات (Q3)
pairs = []
for s, g in stock_kpi.groupby("Sector"):
    eg, us = g[g["Country"] == "Egypt"], g[g["Country"] == "USA"]
    if eg.empty or us.empty:
        continue
    eg, us = eg.iloc[0], us.iloc[0]
    pairs.append({"Sector": s, "EG_Ticker": eg["Ticker"], "US_Ticker": us["Ticker"],
                  "EG_CAGR_USD": eg["CAGR_USD"], "US_CAGR_USD": us["CAGR_USD"],
                  "CAGR_USD_Diff": eg["CAGR_USD"] - us["CAGR_USD"],
                  "EG_Vol_USD": eg["Vol_USD"], "US_Vol_USD": us["Vol_USD"],
                  "EG_RR": eg["RR_USD"], "US_RR": us["RR_USD"],
                  "EG_MaxDD_USD": eg["MaxDD_USD"], "US_MaxDD_USD": us["MaxDD_USD"],
                  "EG_CAGR_EGP": eg["CAGR_EGP"], "US_CAGR_EGP": us["CAGR_EGP"],
                  "Winner_USD_Return": "Egypt" if eg["CAGR_USD"] > us["CAGR_USD"] else "USA",
                  "Winner_Return_Risk": "Egypt" if eg["RR_USD"] > us["RR_USD"] else "USA"})
sector_pairs = pd.DataFrame(pairs)
save(sector_pairs, "sector_pairs.csv")

# ------------------------------------------------------------------ 6) Beta مقابل مؤشر السوق (أسبوعي)
rows = []
for t, g in df.groupby("Ticker"):
    g = g.dropna(subset=["Daily_Return", "Index_Return"])
    wk = g["Date"].dt.to_period("W")
    s, m = (1 + g["Daily_Return"]).groupby(wk).prod() - 1, (1 + g["Index_Return"]).groupby(wk).prod() - 1
    ok = len(s) >= 30 and m.var() > 0
    rows.append({"Ticker": t, "Index": "EGX30" if TICKERS.loc[t, "Country"] == "Egypt" else "S&P 500",
                 "Weekly_Obs": len(s), "Beta": s.cov(m) / m.var() if ok else np.nan,
                 "Correlation_with_Index": s.corr(m) if ok else np.nan})
beta = pd.DataFrame(rows)
save(beta, "beta_vs_index.csv")

# ------------------------------------------------------------------ 7) Correlation شهرية بالدولار (Q5)
piv_usd = df.pivot(index="Date", columns="Ticker", values="Daily_Return_USD")
mon = to_monthly(piv_usd)
mmap = df.groupby(df["Date"].dt.to_period("M"))["Period"].agg(lambda s: s.mode().iloc[0]).reindex(mon.index)
corr = mon.corr(min_periods=MIN_MONTHS)
corr.round(4).reset_index().rename(columns={"Ticker": "Ticker"}).to_csv(RES / "corr_matrix_monthly_usd.csv", index=False)
print("saved results/corr_matrix_monthly_usd.csv")


def block_avg(c, A, B):
    return pd.Series([c.loc[a, b] for a in A for b in B if a != b]).mean()


rows = []
for label in ["ALL"] + PERIODS:
    sub = mon if label == "ALL" else mon[mmap.values == label]
    if len(sub) < MIN_MONTHS:
        rows.append({"Period": label, "Months": len(sub), "Within_Egypt": np.nan,
                     "Within_USA": np.nan, "Cross_Egypt_USA": np.nan})
        continue
    c = sub.corr()
    rows.append({"Period": label, "Months": len(sub),
                 "Within_Egypt": block_avg(c, BY_COUNTRY["Egypt"], BY_COUNTRY["Egypt"]),
                 "Within_USA": block_avg(c, BY_COUNTRY["USA"], BY_COUNTRY["USA"]),
                 "Cross_Egypt_USA": block_avg(c, BY_COUNTRY["Egypt"], BY_COUNTRY["USA"])})
corr_summary = pd.DataFrame(rows)
save(corr_summary, "correlation_summary.csv")

sp = [{"Sector": r.Sector, "EG_Ticker": r.EG_Ticker, "US_Ticker": r.US_Ticker,
       "Monthly_Corr_USD": corr.loc[r.EG_Ticker, r.US_Ticker]} for r in sector_pairs.itertuples()]
sector_corr = pd.DataFrame(sp)
save(sector_corr, "sector_pair_correlation.csv")

# ------------------------------------------------------------------ 8) التنويع + Bootstrap (Q5, عدم اليقين)
rng = np.random.default_rng(SEED)
rows_div, rows_boot, roll = [], [], None
for lens in LENSES:
    m = pd.concat({c: to_monthly(ports[lens][c]) for c in COUNTRIES}, axis=1).dropna()
    mix = 0.5 * m["Egypt"] + 0.5 * m["USA"]
    for name, s in {"Egypt 100%": m["Egypt"], "USA 100%": m["USA"], "50/50 mix": mix}.items():
        rows_div.append({"Lens": lens, "Portfolio": name, **perf(s, ppy=12)})
    d = (m["Egypt"] - m["USA"]).values          # الفرق الشهري مصر - أمريكا
    n, block, B = len(d), 6, 5000                # Moving-block bootstrap (كتلة 6 شهور تحافظ على الارتباط الزمني)
    if n >= 2 * block:
        k = int(np.ceil(n / block))
        idx = (rng.integers(0, n - block + 1, size=(B, k))[:, :, None] + np.arange(block)).reshape(B, -1)[:, :n]
        means = d[idx].mean(axis=1) * 12
        lo, hi = np.percentile(means, [2.5, 97.5])
        rows_boot.append({"Lens": lens, "Months": n, "Mean_Diff_Annualized": d.mean() * 12,
                          "CI95_Low": lo, "CI95_High": hi, "Share_Positive": (means > 0).mean(),
                          "CI_Includes_Zero": bool(lo <= 0 <= hi)})
    if lens == "USD":
        roll = pd.DataFrame({"Month": m.index.astype(str),
                             "Rolling_12m_Corr_EG_vs_US": m["Egypt"].rolling(12).corr(m["USA"]).values})
diversification = pd.DataFrame(rows_div)
bootstrap = pd.DataFrame(rows_boot)
save(diversification, "diversification.csv")
save(bootstrap, "bootstrap_return_difference.csv")
save(roll, "rolling_corr_12m_usd.csv")

# ------------------------------------------------------------------ 9) حساسية للـ Outliers (Validation)
d2 = df.copy()
d2.loc[d2["Return_Outlier"].astype(bool), list(LENSES.values())] = np.nan   # نشيل أيام الحركات > 20%
rows = []
d3 = df.copy()
d3.loc[d3["Float_Day"], list(LENSES.values())] = np.nan   # نشيل يومين التعويم (قفزة الدولار)
for variant, frame in {"base": df, "excl_outlier_days": d2, "excl_float_days": d3}.items():
    for lens, col in LENSES.items():
        for c, r in country_ports(frame, col).items():
            p = perf(r)
            rows.append({"Variant": variant, "Lens": lens, "Country": c, "CAGR": p["CAGR"],
                         "Ann_Vol": p["Ann_Vol"], "Return_Risk": p["Return_Risk"]})
sens = pd.DataFrame(rows)
save(sens, "sensitivity_outliers.csv")

# نفس KPIs والتنويع من غير يومين التعويم (عشان نفصل أداء السوق عن صدمة سعر الصرف)
pp = {lens: country_ports(d3, col) for lens, col in LENSES.items()}
rows = [{"Lens": lens, "Country": c, "Period": lb, **perf(split_period(r, lb))}
        for lens in LENSES for c, r in pp[lens].items() for lb in ["ALL"] + PERIODS]
save(pd.DataFrame(rows), "kpi_by_country_period_excl_float.csv")
rows = []
for lens in LENSES:
    m = pd.concat({c: to_monthly(pp[lens][c]) for c in COUNTRIES}, axis=1).dropna()
    for name, s in {"Egypt 100%": m["Egypt"], "USA 100%": m["USA"], "50/50 mix": 0.5 * m["Egypt"] + 0.5 * m["USA"]}.items():
        rows.append({"Lens": lens, "Portfolio": name, **perf(s, ppy=12)})
div_x = pd.DataFrame(rows)
save(div_x, "diversification_excl_float.csv")

# ------------------------------------------------------------------ 10) ملخص الأرقام (docs/results_auto.md)
pulled = "unknown"
if RAW_LOG.exists():
    pulled = str(pd.read_csv(RAW_LOG)["pulled_at"].iloc[0])


def cp(lens, country, period="ALL"):
    x = country_period[(country_period.Lens == lens) & (country_period.Country == country)
                       & (country_period.Period == period)]
    return x.iloc[0] if len(x) else None


L = [f"# Auto-generated results summary\n",
     f"Data pulled at: **{pulled}** | Rows analysed: {len(df):,} | Period: {df['Date'].min().date()} to "
     f"{df['Date'].max().date()}  \nRegenerated on every run of `python src/03_analysis.py`. "
     f"Do not edit by hand: interpretation goes in `docs/results_and_recommendations.md`.\n",
     "## Headline numbers (equal-weight portfolios, full period)\n"]
for lens, label in [("USD", "in USD (fair comparison)"), ("EGP", "in EGP (Egyptian investor view)")]:
    e, u = cp(lens, "Egypt"), cp(lens, "USA")
    if e is not None and u is not None:
        L.append(f"- **{label}:** Egypt CAGR {e.CAGR*100:.1f}% (vol {e.Ann_Vol*100:.1f}%, max drawdown "
                 f"{e.Max_Drawdown*100:.1f}%) vs USA CAGR {u.CAGR*100:.1f}% (vol {u.Ann_Vol*100:.1f}%, "
                 f"max drawdown {u.Max_Drawdown*100:.1f}%).")
fa = fx_decomp[(fx_decomp.Item == "EG portfolio (equal-weight)") & (fx_decomp.Period == "ALL")]
if len(fa):
    f = fa.iloc[0]
    L.append(f"- **FX effect:** Egyptian portfolio returned {f.Local_Return_EGP*100:.0f}% in EGP but "
             f"{f.USD_Return*100:.0f}% in USD; USD/EGP rose {f.EGP_Depreciation*100:.0f}% over the same days.")
if len(sector_pairs):
    w = (sector_pairs["Winner_USD_Return"] == "Egypt").sum()
    L.append(f"- **Sector pairs:** Egypt beat its US counterpart on USD CAGR in {w} of {len(sector_pairs)} "
             f"sectors; on return/risk in {(sector_pairs['Winner_Return_Risk'] == 'Egypt').sum()}.")
ca = corr_summary[corr_summary.Period == "ALL"]
if len(ca) and pd.notna(ca.iloc[0].Cross_Egypt_USA):
    c0 = ca.iloc[0]
    L.append(f"- **Correlation (monthly USD returns):** average between an Egyptian and a US stock "
             f"{c0.Cross_Egypt_USA:.2f}, inside Egypt {c0.Within_Egypt:.2f}, inside USA {c0.Within_USA:.2f}.")
dv = diversification[diversification.Lens == "USD"].set_index("Portfolio")
if {"Egypt 100%", "USA 100%", "50/50 mix"} <= set(dv.index):
    L.append(f"- **Diversification (USD, monthly basis):** volatility US-only {dv.loc['USA 100%','Ann_Vol']*100:.1f}%, "
             f"50/50 mix {dv.loc['50/50 mix','Ann_Vol']*100:.1f}%, Egypt-only {dv.loc['Egypt 100%','Ann_Vol']*100:.1f}%.")
for r in bootstrap.itertuples():
    L.append(f"- **Is the Egypt-minus-USA return gap real? ({r.Lens}):** mean gap {r.Mean_Diff_Annualized*100:.1f}% per "
             f"year, 95% bootstrap interval [{r.CI95_Low*100:.1f}%, {r.CI95_High*100:.1f}%] -> "
             f"{'includes zero: gap is NOT statistically distinguishable from zero' if r.CI_Includes_Zero else 'excludes zero'}.")
L.append("\n> All numbers are historical and descriptive. Correlation is not causation, and past performance "
         "does not predict future performance.\n")

L += ["## 1. Country performance by period\n", "### USD lens\n",
      md_table(country_period[country_period.Lens == "USD"].drop(columns="Lens"),
               pct=("Total_Return", "CAGR", "Ann_Vol", "Max_Drawdown")),
      "### EGP lens\n",
      md_table(country_period[country_period.Lens == "EGP"].drop(columns="Lens"),
               pct=("Total_Return", "CAGR", "Ann_Vol", "Max_Drawdown")),
      "## 2. Calendar-year returns (equal-weight)\n",
      md_table(yearly.pivot_table(index="Year", columns=["Lens", "Country"], values="Return").reset_index()
               .pipe(lambda x: x.set_axis([" ".join(map(str, c)).strip() for c in x.columns], axis=1)),
               pct=tuple(f"{l} {c}" for l in LENSES for c in COUNTRIES)),
      "## 3. USD/EGP effect on Egyptian stocks (full period and per period)\n",
      md_table(fx_decomp[fx_decomp.Item == "EG portfolio (equal-weight)"].drop(columns="Item"),
               pct=("Local_Return_EGP", "USD_Return", "EGP_Depreciation")),
      "## 4. Sector pairs (Egypt vs USA)\n",
      md_table(sector_pairs[["Sector", "EG_Ticker", "US_Ticker", "EG_CAGR_USD", "US_CAGR_USD", "CAGR_USD_Diff",
                             "EG_RR", "US_RR", "EG_MaxDD_USD", "US_MaxDD_USD", "Winner_USD_Return",
                             "Winner_Return_Risk"]],
               pct=("EG_CAGR_USD", "US_CAGR_USD", "CAGR_USD_Diff", "EG_MaxDD_USD", "US_MaxDD_USD")),
      "## 5. Per-stock KPIs\n",
      md_table(stock_kpi[["Ticker", "Company", "Country", "Sector", "CAGR_Local", "CAGR_USD", "CAGR_EGP",
                          "Vol_USD", "RR_USD", "MaxDD_USD", "Outlier_Days"]],
               pct=("CAGR_Local", "CAGR_USD", "CAGR_EGP", "Vol_USD", "MaxDD_USD")),
      "## 6. Correlation summary (monthly USD returns)\n", md_table(corr_summary),
      "### Sector pairs\n", md_table(sector_corr),
      "## 7. Diversification (monthly basis)\n",
      md_table(diversification, pct=("Total_Return", "CAGR", "Ann_Vol", "Max_Drawdown")),
      "## 8. Bootstrap: Egypt minus USA monthly return gap\n",
      md_table(bootstrap, pct=("Mean_Diff_Annualized", "CI95_Low", "CI95_High", "Share_Positive")),
      "## 9. Sensitivity to outlier days (|daily return| > 20% removed)\n",
      md_table(sens, pct=("CAGR", "Ann_Vol")),
            "## 9b. Diversification without the two float days\n",
      md_table(div_x, pct=("Total_Return", "CAGR", "Ann_Vol", "Max_Drawdown")),
      "## 10. Beta vs own market index (weekly)\n", md_table(beta)]
(DOCS / "results_auto.md").write_text("\n".join(L), encoding="utf-8")
print("saved docs/results_auto.md\nخلصنا. راجع results/ و docs/results_auto.md")
