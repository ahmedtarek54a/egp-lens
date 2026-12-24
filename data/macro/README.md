# Macro inputs

| File | Content | Status |
|---|---|---|
| `cpi_egypt_annual.csv` | Egypt consumer price inflation, annual average, %, 2016-2025 | Filled. World Bank WDI indicator FP.CPI.TOTL.ZG, read from FRED series FPCPITOTLZGEGY on 2026-12-21. No 2026 value yet (partial year). |
| `tbill_91d_egypt_annual.csv` | Egypt 91-day T-bill average yield, %, per calendar year, time-weighted between auctions | **Generated** by `src/02b_load_tbills.py` from CBE downloads in `data/raw/cbe_tbills/` (https://www.cbe.org.eg/en/auctions/egp-t-bills/historical-data). Currently only 2016 is loaded (March to December; the 91-day bill has no January or February 2016 auctions in the download, 80.6% coverage). Download the other years from the same page, drop the .xlsx files into the folder and re-run. A year is written only with at least 75% coverage; nothing is estimated. |

Known limitation: the CPI series is an annual AVERAGE of inflation, while the stock returns are December-to-December. Average and point-to-point inflation differ when inflation is moving fast (2016-2017, 2022-2024). Treat real returns as approximate until a monthly CPI index (CAPMAS / CBE) replaces it.

T-bill note: the 2016 figure carries the pre-float yield (about 14.6%) through the gap between the 25 October and 15 November 2016 auctions, so it slightly understates the post-float jump. Using a quoted annual yield as the yearly return ignores intra-year compounding.
