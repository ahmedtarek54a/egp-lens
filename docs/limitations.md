# Limitations and Privacy

## Privacy
All data is public market data (prices, volumes, exchange rates). No personal or confidential information is used.

## Data limitations and their effect on conclusions
| Limitation | Possible effect on conclusions |
|---|---|
| Single source (Yahoo Finance); some `.CA` tickers may have gaps or errors | Missing days can distort returns; check `quality_report.csv` and `max_gap_days` |
| Survivorship bias: only companies that still trade were selected | Results may look better than the real market average |
| Small sample (8 + 8 stocks) | Findings do not represent the whole EGX or US market |
| Different trading calendars (EGX Sun-Thu, US Mon-Fri) | Daily correlation is understated; weekly or monthly returns are safer for comparison |
| EGP float (Nov 2016) and devaluations (2022, Mar 2024) | USD returns of Egyptian stocks are dominated by FX moves; analyse local and USD returns separately |
| Extreme daily moves flagged as outliers but kept | They are real events, but they affect averages and volatility |
| Adjusted prices depend on Yahoo's dividend/split data | Small errors possible in total return |
| Past performance does not predict future performance | Recommendations must be framed as insights, not guarantees |

## Add after running the pipeline
- EGX30 history comes from Investing.com (manual download on 2026-12-13, ends 2026-12-13) because Yahoo Finance returned only one row. Egyptian stock rows after 2026-12-13 have no index return. Beta and excess return use this file.
- Outliers: 8 stock-days with |daily return| > 20% are flagged and kept. Four are exactly +20.0% (consistent with a price limit). Removing all 8 changes CAGR by less than 1 percentage point.
- EAST.CA corrections: the 2018-08-16 row (a Yahoo price glitch) is dropped, and prices before 2024-06-02 are adjusted for the June 2024 bonus shares (ratio 0.3452914798). Both are logged in `cleaning_log.csv`.
- Float days: USD/EGP rose 71.7% on 2016-11-04 and 60.4% on 2024-03-07 (32 stock-day rows flagged Float_Day). Results are shown with and without these days. The "without" version is an upper bound for Egypt in USD, because Egyptian share prices in EGP adjusted over the following days, not on the same day.
- Risk-free rate is 0, so EGP return/risk is overstated; USD is the fair lens for comparing markets.
- Pre-float period has only 10 months: its CAGR is unstable and it has no correlation estimate.
- Findings from `quality_report.csv` (which tickers had gaps, duplicates or invalid values).