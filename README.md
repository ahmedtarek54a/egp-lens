# EGP Lens

**Does an Egyptian investor do better in Egyptian or US stocks once the fall of the pound is counted?**
A reproducible analysis of 16 sector-matched stocks (2016-2026), plus a company-level study of how EGP depreciation reaches the profits of an Egyptian real-estate developer.

*Historical analysis. Not investment advice.*

## What I found

**Market level (8 EGX vs 8 US stocks, daily data 2016-01 to 2026-12, three currency views)**

| In US dollars | Egypt | USA |
|---|---|---|
| CAGR | 11.5% | 16.2% |
| Annual volatility | 29.6% | 18.0% |
| Return per unit of risk (risk-free = 0) | 0.54 | 0.93 |

- Egyptian stocks gained 2,229% in pounds but 229% in dollars, because the dollar rose about 608% against the pound.
- Two days decide the dollar ranking (the 2016-11-04 and 2024-03-07 floats). Without them Egypt's CAGR is 21.7%, which is an upper bound, so results are shown with and without them.
- Cross-market correlation is about 0.09. A 50/50 mix cut volatility to 18.2% from 30.3% for Egypt alone.
- After Egyptian inflation (World Bank annual CPI, calendar years 2016-2025), the annualized EGP return of the Egyptian portfolio was 33.9% nominal and 15.1% real; for the US portfolio 39.4% nominal and 19.8% real. Cumulative inflation over the period was about 354%. This uses annual-average CPI, so treat it as approximate.
- A block bootstrap (5,000 draws, seed 42) puts the difference in average returns inside an interval that includes zero: the data does not settle which market is better.

**Company level: Talaat Moustafa Group (TMGH), FY2025 audited statements** (`company/tmgh/`)

- About a quarter (26.5%) of FY2025 pretax profit came from revaluation gains, interest, a present value discount and FX differences, net of finance cost. Core pretax profit grew 95% against 43% for reported pretax profit.
- Operating cash flow was 0.48x of parent net profit in FY2025 (3.45x in FY2024).
- The company discloses that a 10% rise in the dollar moves pretax profit by about EGP 761m. In an illustrative +25% USD/EGP scenario with only the dollar moving, pretax profit is roughly 12% higher in pounds and 10% lower in dollars.
- A one-year back-test of three model components against FY2025 actuals: FX line error 1.7% of pretax profit, interest income 8.6%, gross profit with flat margins 2.9%. Revenue was not tested.

## What is in the repo

```
run_all.py                      runs the whole pipeline
src/01_download_data.py         prices, USD/EGP, S&P 500 from Yahoo Finance
src/02_prepare_data.py          cleaning, joins, returns in three currencies
src/03_analysis.py              all result tables -> results/*.csv, docs/results_auto.md
src/03b_real_returns.py         real returns after CPI (and excess over T-bills when loaded)
data/macro/                     CPI series (filled) and T-bill series (to fill), with sources
src/04_report.py                periodic or ad hoc report (Excel + PDF) -> reports/
dashboard/app.py                Streamlit dashboard
company/tmgh/                   Excel model: statements with page references, earnings-quality
                                bridge, ratios, FX scenarios, back-test, external data log
docs/                           problem definition, methodology, limitations, results
reports/                        sample generated reports
```

## How to run

```
pip install -r requirements.txt
python run_all.py                      # download, prepare, analyse, report
python src/04_report.py --months 6     # ad hoc: last 6 months
python src/04_report.py --from 2024-03-01 --to 2025-03-01
streamlit run dashboard/app.py
```

The EGX30 index is the one manual step: Yahoo Finance returns a single day for it, so download the history from Investing.com and save it as `data/raw/egx30_investing.csv`. The file used here ends 2026-12-13 and is used only for beta and excess return.

## Data and limits

- Prices: Yahoo Finance via yfinance, pulled 2026-12-19. EGX30: Investing.com, manual download.
- TMGH figures: audited consolidated statements FY2025 and company earnings releases; every typed figure carries its source and page in the workbook, with a reliability tag for anything not audited.
- Survivorship bias (only stocks that still trade) and one stock per sector.
- The main ratios use a risk-free rate of zero and nominal returns. Real returns use annual-average CPI, which differs from December-to-December inflation when prices move fast. The T-bill series is not loaded yet, so no excess-return or Sharpe-type figures are reported.
- EAST.CA shows suspicious moves in August 2018 that may be a data error.
- No trading costs, taxes or currency-transfer limits, which matter to an Egyptian buying US stocks.
- TMGH scenario inputs are illustrative assumptions; only the FX sensitivity comes from the company.

## Roadmap

1. Load the 91-day T-bill series (CBE / Ministry of Finance) into `data/macro/` for excess returns, and replace annual CPI with a monthly CPI index.
2. Automate the EGX30 download and verify EAST.CA against a second source.
3. Make the dashboard read `results/` instead of recomputing.
4. Official quarterly statements for TMGH and a quarterly back-test.

## Origin

This repo started from a team data-analytics course project (data pipeline and exploratory analysis). The company study, FX scenario model, reporting step and fixes in this repo are separate work; see `docs/changelog.md`.
