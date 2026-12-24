# Macro inputs

| File | Content | Status |
|---|---|---|
| `cpi_egypt_annual.csv` | Egypt consumer price inflation, annual average, %, 2016-2025 | Filled. World Bank WDI indicator FP.CPI.TOTL.ZG, read from FRED series FPCPITOTLZGEGY on 2026-12-21. No 2026 value yet (partial year). |
| `tbill_91d_egypt_annual.csv` | Egypt 91-day T-bill average yield, %, per calendar year | **Empty on purpose.** No complete official series could be retrieved. Fill from the Central Bank of Egypt / Ministry of Finance auction history, one row per year, with the source and pull date. Rows must be real figures, never estimates. |

Known limitation: the CPI series is an annual AVERAGE of inflation, while the stock returns are December-to-December. Average and point-to-point inflation differ when inflation is moving fast (2016-2017, 2022-2024). Treat real returns as approximate until a monthly CPI index (CAPMAS / CBE) replaces it.
