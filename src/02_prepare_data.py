"""
02_prepare_data.py  -  فحص الجودة + التنضيف + الـ Join + المتغيرات المشتقة
بياخد data/raw/all_prices_raw.csv ويطلّع:
    data/clean/analysis_ready.csv    (الداتا الجاهزة للتحليل: سهم/يوم)
    data/clean/fx_usd_egp.csv        (سعر الدولار مقابل الجنيه)
    data/clean/index_levels.csv      (EGX30 و S&P 500)
    docs/quality_report.csv          (فحص الجودة قبل التنضيف)
    docs/cleaning_log.csv            (كل خطوة وعدد الصفوف قبلها وبعدها وسببها)
    docs/data_dictionary.md          (قاموس البيانات للـ README)
التشغيل:  python src/02_prepare_data.py
"""
import os
from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parents[1]   # فولدر المشروع الرئيسي (بيشتغل من أي مكان)
RAW = str(BASE / "data" / "raw" / "all_prices_raw.csv")
CLEAN_DIR, DOCS = str(BASE / "data" / "clean"), str(BASE / "docs")
os.makedirs(CLEAN_DIR, exist_ok=True)
os.makedirs(DOCS, exist_ok=True)

PRICE_COLS = ["Open", "High", "Low", "Close", "Adj Close"]
FX_TICKER = "EGP=X"
INDEX_COUNTRY = {"^CASE30": "Egypt", "^GSPC": "USA"}
OUTLIER_THRESHOLD = 0.20   # أي حركة يومية أكبر من 20% بنعلّم عليها (مش بنحذفها)

# أحداث اقتصادية بتقسم الفترة (للتحليل المقارن قبل/بعد)
PERIOD_EDGES = [pd.Timestamp.min, pd.Timestamp("2016-11-03"), pd.Timestamp("2020-01-01"),
                pd.Timestamp("2022-01-01"), pd.Timestamp("2024-03-06"), pd.Timestamp.max]
PERIOD_LABELS = ["1. Pre-float (before Nov 2016)", "2. Post-float 2016-2019", "3. COVID 2020-2021",
                 "4. 2022 to Mar 2024 (devaluations)", "5. After Mar 2024 float"]

log = []


def step(name, before, after, why):
    log.append({"step": name, "rows_before": before, "rows_after": after,
                "rows_changed": after - before, "why": why})
    print(f"{name:42s} {before:>7} -> {after:>7}")


# ------------------------------------------------------------------ 1) تحميل
raw = pd.read_csv(RAW, parse_dates=["Date"])
# EGX30 من Investing.com (Yahoo مفيهوش تاريخ المؤشر ده)
egx = pd.read_csv(BASE / "data" / "raw" / "egx30_investing.csv", thousands=",")
egx["Date"] = pd.to_datetime(egx["Date"], format="%m/%d/%Y")
egx = egx.rename(columns={"Price": "Close"})[["Date", "Open", "High", "Low", "Close"]]
egx["Adj Close"] = egx["Close"]   # المؤشر مفيهوش تعديل توزيعات
egx = egx.assign(Ticker="^CASE30", Company="EGX30 Index", Country="Egypt", Sector="Index",
                 Currency="EGP", Volume=np.nan, Dividends=0.0, **{"Stock Splits": 0.0})
raw = pd.concat([raw[raw["Ticker"] != "^CASE30"], egx[raw.columns]], ignore_index=True)
step("load raw", len(raw), len(raw), "قراءة الملف الخام زي ما هو")

# ------------------------------------------------------------------ 2) فحص الجودة (قبل أي تعديل)
def quality_report(df):
    rows = []
    for t, g in df.groupby("Ticker"):
        g = g.sort_values("Date")
        ret = pd.to_numeric(g["Adj Close"], errors="coerce").pct_change()
        px = g[PRICE_COLS].apply(pd.to_numeric, errors="coerce")
        rows.append({
            "ticker": t, "company": g["Company"].iloc[0], "rows": len(g),
            "first_date": g["Date"].min().date(), "last_date": g["Date"].max().date(),
            "missing_price_cells": int(px.isna().sum().sum()),
            "duplicate_dates": int(g.duplicated("Date").sum()),
            "nonpositive_prices": int((px <= 0).any(axis=1).sum()),
            "high_below_low": int((px["High"] < px["Low"]).sum()),
            "close_outside_high_low": int(((px["Close"] > px["High"] * 1.0001) |
                                           (px["Close"] < px["Low"] * 0.9999)).sum()),
            "zero_volume_days": int((pd.to_numeric(g["Volume"], errors="coerce") == 0).sum()),
            f"abs_return_gt_{int(OUTLIER_THRESHOLD*100)}pct": int((ret.abs() > OUTLIER_THRESHOLD).sum()),
            "max_gap_days": int(g["Date"].diff().dt.days.max()) if len(g) > 1 else 0,
        })
    return pd.DataFrame(rows)


quality_report(raw).to_csv(f"{DOCS}/quality_report.csv", index=False)
print("تم حفظ docs/quality_report.csv\n")

# ------------------------------------------------------------------ 3) التنضيف
df = raw.copy()

n = len(df)
df["Ticker"] = df["Ticker"].astype(str).str.strip().str.upper()
df["Date"] = pd.to_datetime(df["Date"]).dt.normalize()
for c in PRICE_COLS + ["Volume", "Dividends", "Stock Splits"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
step("fix data types", n, len(df), "توحيد أنواع البيانات (تاريخ + أرقام) وتنضيف أسماء الرموز")

n = len(df)
df = df.drop_duplicates(subset=["Ticker", "Date"], keep="last")
step("drop duplicate (Ticker, Date)", n, len(df), "نفس السهم في نفس اليوم مرتين بيكرر الـ Returns")

n = len(df)
df = df.dropna(subset=["Close", "Adj Close"])
step("drop rows missing Close/Adj Close", n, len(df), "مفيش سعر = مفيش تحليل، وحذفها أأمن من التخمين")

n = len(df)
df = df[(df[PRICE_COLS] > 0).all(axis=1)]
step("drop non-positive prices", n, len(df), "سعر سهم صفر أو سالب قيمة غير منطقية")

n = len(df)
df = df[df["High"] >= df["Low"]]
step("drop rows with High < Low", n, len(df), "تناقض منطقي في بيانات اليوم")
# Known Yahoo glitch: the EAST.CA row of 2018-08-16 is scaled by the 1.5 split factor
# (open = previous close x 1.5) and the price is back to normal on the next trading day.
n = len(df)
glitch = (df["Ticker"] == "EAST.CA") & (df["Date"] == pd.Timestamp("2018-08-16"))
df = df[~glitch]
step("drop EAST.CA 2018-08-16 (price glitch)", n, len(df),
     "Yahoo row scaled by the 1.5 split factor; the next day returns to the normal level")

# EAST.CA bonus shares of June 2024: 0.3452914798 new shares per share (published ratio, ex-date 2024-06-06),
# factor 1.3452914798. Rows from 2024-06-02 onward are already on the post-bonus scale,
# but every row before 2024-06-02 is not, which creates a fake -30% on 2024-06-02.
EAST_BONUS_FACTOR = 1.3452914798
m = (df["Ticker"] == "EAST.CA") & (df["Date"] < pd.Timestamp("2024-06-02"))
for c in ["Open", "High", "Low", "Close", "Adj Close"]:
    df.loc[m, c] = df.loc[m, c] / EAST_BONUS_FACTOR
step("adjust EAST.CA before 2024-06-02 for bonus shares", m.sum(), m.sum(),
     "Bonus issue 0.3452914798; rows before 2024-06-02 were not on the post-bonus price scale")

df["Dividends"] = df["Dividends"].fillna(0.0)
df["Stock Splits"] = df["Stock Splits"].fillna(0.0)
df["Volume"] = df["Volume"].fillna(0)
df = df.sort_values(["Ticker", "Date"]).reset_index(drop=True)

# ------------------------------------------------------------------ 4) فصل الجداول (أسهم / مؤشرات / دولار)
fx = df[df["Ticker"] == FX_TICKER][["Date", "Close"]].rename(columns={"Close": "USD_EGP"})
fx = fx.sort_values("Date")
fx.to_csv(f"{CLEAN_DIR}/fx_usd_egp.csv", index=False)

idx = df[df["Ticker"].isin(INDEX_COUNTRY)].copy()
idx["Index_Return"] = idx.groupby("Ticker")["Close"].pct_change()
idx["Country"] = idx["Ticker"].map(INDEX_COUNTRY)
idx[["Date", "Ticker", "Company", "Country", "Close", "Index_Return"]] \
    .to_csv(f"{CLEAN_DIR}/index_levels.csv", index=False)

stocks = df[~df["Ticker"].isin(list(INDEX_COUNTRY) + [FX_TICKER])].copy()

# ------------------------------------------------------------------ 5) الـ Joins (مع التحقق من عدد الصفوف)
# 5a) سعر الدولار: البورصة المصرية بتشتغل أحد-خميس وسوق العملة جمعة-سبت مختلف، فبنستخدم آخر سعر متاح (حد أقصى 5 أيام)
n = len(stocks)
stocks = pd.merge_asof(stocks.sort_values("Date"), fx, on="Date",
                       direction="backward", tolerance=pd.Timedelta(days=5))
assert len(stocks) == n, "الـ Join مع الدولار غيّر عدد الصفوف!"
step("join USD/EGP (asof, 5-day tolerance)", n, len(stocks), "إضافة سعر الدولار لكل يوم بدون ما نخسر أو نكرر صفوف")
missing_fx = int(stocks["USD_EGP"].isna().sum())
print(f"   صفوف من غير سعر دولار: {missing_fx}")

# 5b) عائد المؤشر (EGX30 للأسهم المصرية، S&P للأمريكية) للمقارنة بالسوق
n = len(stocks)
idx_ret = idx[["Date", "Country", "Index_Return"]]
stocks = stocks.merge(idx_ret, on=["Date", "Country"], how="left", validate="many_to_one")
assert len(stocks) == n, "الـ Join مع المؤشر غيّر عدد الصفوف!"
step("join market index return", n, len(stocks), "عشان نحسب العائد الزائد عن السوق")

# ------------------------------------------------------------------ 6) المتغيرات المشتقة
stocks = stocks.sort_values(["Ticker", "Date"]).reset_index(drop=True)
is_egp = stocks["Currency"] == "EGP"

# سعر بالدولار (الأسهم المصرية بنقسم على سعر الدولار)
stocks["Close_USD"] = np.where(is_egp, stocks["Close"] / stocks["USD_EGP"], stocks["Close"])
stocks["Adj_Close_USD"] = np.where(is_egp, stocks["Adj Close"] / stocks["USD_EGP"], stocks["Adj Close"])

g = stocks.groupby("Ticker")
stocks["Daily_Return"] = g["Adj Close"].pct_change()               # بالعملة المحلية
stocks["Daily_Return_USD"] = g["Adj_Close_USD"].pct_change()       # بالدولار (مقارنة عادلة)
stocks["Excess_Return"] = stocks["Daily_Return"] - stocks["Index_Return"]
stocks["Volatility_30d"] = g["Daily_Return_USD"].transform(lambda s: s.rolling(30).std() * np.sqrt(252))
stocks["Cumulative_Return_USD"] = g["Adj_Close_USD"].transform(lambda s: s / s.dropna().iloc[0] * 100)
stocks["Drawdown_USD"] = g["Adj_Close_USD"].transform(lambda s: s / s.cummax() - 1)
stocks["Return_Outlier"] = stocks["Daily_Return"].abs() > OUTLIER_THRESHOLD
stocks["Zero_Volume"] = stocks["Volume"] == 0

stocks["Year"] = stocks["Date"].dt.year
stocks["Quarter"] = stocks["Date"].dt.quarter
stocks["Month"] = stocks["Date"].dt.month
stocks["Weekday"] = stocks["Date"].dt.day_name()
stocks["Period"] = pd.cut(stocks["Date"], bins=PERIOD_EDGES, labels=PERIOD_LABELS, right=False)

final_cols = ["Date", "Ticker", "Company", "Country", "Sector", "Currency",
              "Open", "High", "Low", "Close", "Adj Close", "Volume", "Dividends", "Stock Splits",
              "USD_EGP", "Close_USD", "Adj_Close_USD",
              "Daily_Return", "Daily_Return_USD", "Index_Return", "Excess_Return",
              "Volatility_30d", "Cumulative_Return_USD", "Drawdown_USD",
              "Return_Outlier", "Zero_Volume", "Year", "Quarter", "Month", "Weekday", "Period"]
stocks = stocks[final_cols]
stocks.to_csv(f"{CLEAN_DIR}/analysis_ready.csv", index=False)
step("analysis_ready (final)", len(stocks), len(stocks), "الداتا النهائية: سهم/يوم")

pd.DataFrame(log).to_csv(f"{DOCS}/cleaning_log.csv", index=False)

# ------------------------------------------------------------------ 7) قاموس البيانات (للـ README)
DICT = {
    "Date": "تاريخ يوم التداول",
    "Ticker": "رمز السهم (.CA = البورصة المصرية)",
    "Company": "اسم الشركة",
    "Country": "Egypt أو USA",
    "Sector": "القطاع (بيستخدم لمقارنة السهم المصري بنظيره الأمريكي)",
    "Currency": "عملة السعر الأصلي: EGP أو USD",
    "Open": "سعر الافتتاح بالعملة المحلية",
    "High": "أعلى سعر في اليوم",
    "Low": "أقل سعر في اليوم",
    "Close": "سعر الإغلاق (غير معدّل)",
    "Adj Close": "سعر الإغلاق المعدّل بالتوزيعات والتجزئة، ده المستخدم في العوائد",
    "Volume": "حجم التداول (عدد الأسهم)",
    "Dividends": "توزيعات الأرباح في اليوم لو وُجدت",
    "Stock Splits": "نسبة تجزئة السهم لو حصلت",
    "USD_EGP": "سعر الدولار بالجنيه (آخر سعر متاح خلال 5 أيام)",
    "Close_USD": "سعر الإغلاق بالدولار",
    "Adj_Close_USD": "سعر الإغلاق المعدّل بالدولار",
    "Daily_Return": "العائد اليومي بالعملة المحلية = تغيّر Adj Close عن اليوم السابق",
    "Daily_Return_USD": "العائد اليومي بالدولار (المقارنة العادلة بين مصر وأمريكا)",
    "Index_Return": "عائد المؤشر في نفس اليوم: EGX30 للمصري وS&P 500 للأمريكي",
    "Excess_Return": "عائد السهم المحلي ناقص عائد مؤشر سوقه",
    "Volatility_30d": "التذبذب على 30 يوم بالدولار (annualized)",
    "Cumulative_Return_USD": "قيمة 100 دولار استثمرتها في أول يوم بالسهم",
    "Drawdown_USD": "النزول عن أعلى قمة وصلها السهم بالدولار (سالب)",
    "Return_Outlier": "True لو العائد اليومي أكبر من 20% (معلّم ومش محذوف)",
    "Zero_Volume": "True لو مفيش تداول في اليوم",
    "Year": "السنة", "Quarter": "الربع", "Month": "الشهر", "Weekday": "اسم اليوم",
    "Period": "الفترة الاقتصادية: قبل/بعد التعويم، كورونا، التخفيضات",
}
with open(f"{DOCS}/data_dictionary.md", "w", encoding="utf-8") as f:
    f.write("# Data Dictionary - analysis_ready.csv\n\n")
    f.write(f"Unit of analysis: سهم / يوم تداول | Rows: {len(stocks):,} | "
            f"Period: {stocks['Date'].min().date()} to {stocks['Date'].max().date()}\n\n")
    f.write("| Column | Type | Description |\n|---|---|---|\n")
    for c in final_cols:
        f.write(f"| {c} | {stocks[c].dtype} | {DICT.get(c, '')} |\n")

print("\nخلصنا. الملفات في data/clean و docs.")
print(f"صفوف الداتا النهائية: {len(stocks):,} | أسهم: {stocks['Ticker'].nunique()}")
