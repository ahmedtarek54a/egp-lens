# Methodology (Person 2)

All calculations are in `src/03_analysis.py` and write to `results/`. Numbers appear in `docs/results_auto.md`.

## 0. Common definitions
- **Lens:** Local, USD, EGP (defined in `problem_definition.md`). USD is the fair comparison between markets;
  EGP is the Egyptian investor's real experience.
- **Portfolio:** equal-weight average of the stocks of one country, per day.
- **Period:** the economic periods built by Person 1 (`Period` column).
- **Annualisation:** 252 trading days for daily data, 12 for monthly data.

## 1. Methods, why, assumptions and checks
| # | Method | Why this method | Assumptions and limits | How we check it |
|---|---|---|---|---|
| M1 | **Performance and risk metrics** (total return, CAGR, volatility, return/risk, max drawdown) per stock, per country, per Period | Answers Q1 and Q4 with measures investors already know | Past data only; volatility treats up and down moves the same; risk-free = 0; CAGR is unstable on periods shorter than a year, so read short periods with care | Recompute one stock by hand from `Adj_Close_USD`; compare with Person 1's `Cumulative_Return_USD` (last value / 100 - 1 must equal Total_Return) |
| M2 | **Segmentation** by country, sector pair and Period | Pairing by sector compares like with like (bank vs bank) | 1 stock per sector per country, so a sector result is one company, not the sector | Read sector results as examples, not as sector-wide facts; the country result is the main one |
| M3 | **Trend analysis**: calendar-year and Period returns | Shows when results were earned (for example, in which year the EGP loss happened) | Few years; one big year can dominate | Compare the yearly table with the Period table; both should tell the same story |
| M4 | **FX decomposition** for Egyptian stocks: local return vs USD return, implied EGP depreciation | Answers Q2 directly | Uses the USD/EGP rate of the same day or the latest one within 5 days; official rate only (no parallel-market rate) | Implied depreciation must be close to the real USD/EGP change over the same dates |
| M5 | **Correlation and diversification**: monthly-USD correlation matrix, within vs across markets, 50/50 mix vs each market alone, 12-month rolling correlation | Answers Q5; monthly data avoids the Sun-Thu vs Mon-Fri calendar mismatch | Correlation only measures linear co-movement and rises in crises; 130 months or fewer, and fewer inside each Period (skipped under 12 months) | Same-sector pair correlations as a sanity check; matrix must be symmetric and between -1 and 1 |
| M6 | **Beta and correlation vs own index** (weekly) | Shows how much each stock moves with its own market | Index is a proxy for the market; weekly returns reduce noise | Beta of the index against itself would be 1; values far above 3 or below -1 are investigated |
| M7 | **Moving-block bootstrap** (5,000 resamples, 6-month blocks, fixed seed 42) of the monthly return gap Egypt minus USA | Tells us if the gap could be luck. Does not assume normal returns, and blocks keep month-to-month dependence | Still assumes the past sample represents the future; short sample | If the 95% interval includes 0, we do **not** claim one market is better |
| M8 | **Outlier sensitivity**: rerun country KPIs without days where |return| > 20% | Outliers are kept in the data (Person 1's decision), so we test if they drive results | Removing days is a test, not a fix | If rank order or sign changes, say so in the results |
| M9 | **Float-day sensitivity**: rerun country KPIs and diversification without the two days USD/EGP rose more than 30% (2016-11-04, 2024-03-07) | These two shocks dominate USD results and EGP volatility of US stocks | Removing them is a what-if, not reality; Egyptian prices in EGP adjusted over later days, so the result is an upper bound for Egypt in USD | Compare `base` and `excl_float_days` in `sensitivity_outliers.csv` and `diversification_excl_float.csv` |

## 2. Methods deliberately not used
- **Forecasting (ARIMA, regression on time):** stock prices are close to random, and the EGP has structural breaks
  (2016, 2022, 2024), so a fitted trend would give false confidence. The bootstrap interval is used to express
  uncertainty instead.
- **Causal claims or regressions "explaining" returns:** the data has no experiment or controls; see the next section.

## 3. Correlation is not causation
- A high correlation between two stocks does not mean one moves the other; common drivers (global risk appetite,
  oil, rates) can move both.
- "EGP weakened and Egyptian stocks rose in EGP" is a description of two things that happened together. We do not claim
  the weakening caused the rise, although one plausible reason is that companies price in the devaluation. This is
  an interpretation to be labelled as such in the report.
- Recommendations must say "historically" and never promise future returns.

## 4. Validation checklist (tick before handing results to Person 3)
- [ ] `python run_all.py` runs from a clean clone without errors. (Ran without errors on 2026-12-19; clean-clone test still to do at the end.)
- [x] Pull date recorded at the top of `results_auto.md` and in the report. (2026-12-19 18:39)
- [x] Total return of one Egyptian and one US stock recomputed by hand and matches `kpi_by_stock.csv`. (COMI.CA 0.3933 = 0.3933; JPM 5.3454 = 5.3454)
- [x] `fx_decomposition_egypt.csv`: implied EGP depreciation matches the USD/EGP change (check first and last rate in `fx_usd_egp.csv`). (Table: 608%; first/last rate 7.72 to 54.09 = 601%; small gap because the table uses the first and last trading days of the Egyptian stocks.)
- [x] `sensitivity_outliers.csv`: sign and rank of Egypt vs USA unchanged (or change explained). (Outlier days: unchanged. Float days: rank flips in USD, explained in `limitations.md` and M9.)
- [x] Every stock has data from 2016 (`First_Date` in `kpi_by_stock.csv`); stocks starting later are noted in the report. (All 16 start on 2016-01-03 or 2016-01-04.)
- [x] No Period used for conclusions has fewer than 12 months of correlation data. (Period 1 has 10 months: correlation skipped, not used for conclusions.)

## 5. Question to output map (for Person 3's dashboard)
| Question | File in `results/` |
|---|---|
| Q1 | `kpi_by_country_period.csv` (Period = ALL), `kpi_by_stock.csv` |
| Q2 | `fx_decomposition_egypt.csv` |
| Q3 | `sector_pairs.csv`, `sector_pair_correlation.csv` |
| Q4 | `kpi_by_country_period.csv`, `returns_by_year.csv` |
| Q5 | `correlation_summary.csv`, `corr_matrix_monthly_usd.csv`, `rolling_corr_12m_usd.csv`, `diversification.csv`, `bootstrap_return_difference.csv` |
| Extra | `beta_vs_index.csv`, `sensitivity_outliers.csv` |