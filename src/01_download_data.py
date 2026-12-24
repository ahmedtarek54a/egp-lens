"""
01_download_data.py  -  تحميل آخر بيانات أسهم مصر vs أمريكا من 2016-01-01 لحد النهاردة
التشغيل:
    pip install yfinance pandas
    python src/01_download_data.py
الناتج في data/raw/ (جوه فولدر المشروع):
    all_prices_raw.csv   (كل الأسهم + المؤشرات + سعر الدولار في ملف واحد)
    download_log.csv     (عدد الصفوف وأول/آخر تاريخ لكل رمز + وقت السحب)
ملاحظة: كل مرة تشغله البيانات بتتحدث لآخر يوم، فسجّل تاريخ السحب في الـ README.
"""
import os
import time
from pathlib import Path
import datetime as dt
import pandas as pd
import yfinance as yf

START = "2016-01-01"   # بيشمل تعويم نوفمبر 2016، يعني عندنا أكتر من 10 سنين كاملة
END = (dt.date.today() + dt.timedelta(days=1)).isoformat()  # yfinance بيستثني يوم النهاية
BASE = Path(__file__).resolve().parents[1]   # فولدر المشروع الرئيسي (بيشتغل من أي مكان)
OUT = str(BASE / "data" / "raw")
os.makedirs(OUT, exist_ok=True)

# ticker: (الشركة, الدولة, القطاع, العملة)
STOCKS = {
    # --- مصر (EGX) ---
    "COMI.CA": ("CIB",                   "Egypt", "Banking",     "EGP"),
    "HRHO.CA": ("EFG Holding",           "Egypt", "Financials",  "EGP"),
    "TMGH.CA": ("Talaat Moustafa Group", "Egypt", "Real Estate", "EGP"),
    "SWDY.CA": ("Elsewedy Electric",     "Egypt", "Industrials", "EGP"),
    "ETEL.CA": ("Telecom Egypt",         "Egypt", "Telecom",     "EGP"),
    "ABUK.CA": ("Abu Qir Fertilizers",   "Egypt", "Fertilizers", "EGP"),
    "EAST.CA": ("Eastern Company",       "Egypt", "Tobacco",     "EGP"),
    "JUFO.CA": ("Juhayna Food",          "Egypt", "Food",        "EGP"),
    # --- أمريكا (نفس القطاعات) ---
    "JPM": ("JPMorgan Chase", "USA", "Banking",     "USD"),
    "GS":  ("Goldman Sachs",  "USA", "Financials",  "USD"),
    "PLD": ("Prologis",       "USA", "Real Estate", "USD"),
    "ETN": ("Eaton",          "USA", "Industrials", "USD"),
    "VZ":  ("Verizon",        "USA", "Telecom",     "USD"),
    "CF":  ("CF Industries",  "USA", "Fertilizers", "USD"),
    "PM":  ("Philip Morris",  "USA", "Tobacco",     "USD"),
    "PEP": ("PepsiCo",        "USA", "Food",        "USD"),
}
MARKET = {
    "^GSPC":   ("S&P 500",     "USA",   "Index", "USD"),
    "EGP=X":   ("USD/EGP",     "FX",    "FX",    "EGP per USD"),
}

COLS = ["Open", "High", "Low", "Close", "Adj Close", "Volume", "Dividends", "Stock Splits"]


def fetch(ticker, retries=3):
    """بيحاول 3 مرات لأن Yahoo أحياناً بيرجّع رد فاضي من أول مرة."""
    for attempt in range(1, retries + 1):
        df = yf.Ticker(ticker).history(start=START, end=END, auto_adjust=False, actions=True)
        if not df.empty:
            return df
        time.sleep(2 * attempt)
    raise ValueError("no data returned after retries")


pulled_at = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
frames, log = [], []
for ticker, (name, country, sector, ccy) in {**STOCKS, **MARKET}.items():
    try:
        df = fetch(ticker).reset_index()
        df["Date"] = pd.to_datetime(df["Date"]).dt.tz_localize(None).dt.normalize()
        for c in COLS:                      # لو عمود ناقص (مثلاً مفيش Dividends) نكمله بصفر/NaN
            if c not in df.columns:
                df[c] = 0.0 if c in ("Dividends", "Stock Splits") else pd.NA
        df = df[["Date"] + COLS]
        df.insert(1, "Ticker", ticker)
        df.insert(2, "Company", name)
        df.insert(3, "Country", country)
        df.insert(4, "Sector", sector)
        df.insert(5, "Currency", ccy)
        frames.append(df)
        log.append((ticker, name, len(df), df["Date"].min().date(), df["Date"].max().date(), "OK", pulled_at))
        print(f"OK   {ticker:8s} {len(df):5d} rows  {df['Date'].min().date()} -> {df['Date'].max().date()}")
    except Exception as e:
        log.append((ticker, name, 0, None, None, f"FAILED: {e}", pulled_at))
        print(f"FAIL {ticker:8s} {e}")

if frames:
    pd.concat(frames, ignore_index=True).to_csv(f"{OUT}/all_prices_raw.csv", index=False)
pd.DataFrame(log, columns=["ticker", "company", "rows", "first_date", "last_date", "status", "pulled_at"]) \
    .to_csv(f"{OUT}/download_log.csv", index=False)
print(f"\nتم السحب بتاريخ {pulled_at}. راجع download_log.csv وأي رمز FAILED أو صفوفه قليلة.")
