# Problem Definition

## Stakeholder
An **Egyptian retail investor** who earns and saves in EGP and is deciding how to split money between
**Egyptian stocks (EGX)** and **US stocks**. Secondary audience: a personal-finance advisor who has to explain
this choice to clients.

## Problem
Since the Nov 2016 float, the EGP has lost most of its value against the USD (further drops in 2022 and Mar 2024).
Egyptian stocks often look strong in EGP, but it is unclear whether that is real performance or only inflation and
currency loss. The investor needs to know:
- which market gave better **return per unit of risk** after accounting for currency,
- how much of the Egyptian result came from the **stock market** and how much from the **exchange rate**,
- whether holding both markets **reduces risk** compared with holding one.

## Analytical questions
| # | Question | Main method (see `methodology.md`) |
|---|---|---|
| Q1 | Over 2016 to today, which market delivered better return and return-per-risk, measured in USD and in EGP? | Performance and risk metrics, segmentation by country |
| Q2 | How much of the Egyptian stocks' EGP return was cancelled by the EGP losing value against the USD? | FX decomposition (local vs USD return) |
| Q3 | In each of the 8 paired sectors, did the Egyptian stock beat its US counterpart, and with what risk? | Segmentation by sector pair |
| Q4 | How did each market behave in stress periods (COVID 2020-21, 2022 devaluations, Mar 2024 float): drawdown and volatility? | Trend analysis by economic Period |
| Q5 | Does adding US stocks to an Egyptian portfolio reduce risk (correlation and combined volatility), and is the return gap between the markets statistically meaningful? | Correlation, diversification test, bootstrap interval |

## Scope and assumptions
**In scope:** 8 EGX + 8 US stocks paired by sector, EGX30 and S&P 500 as benchmarks, USD/EGP rate, daily data
from 2016-01-01 to the pull date (`data/raw/download_log.csv`, column `pulled_at`).

**Out of scope:** other asset classes (gold, bonds, T-bills, real estate), transaction costs, taxes, capital controls
or transfer limits on moving EGP abroad, and any prediction of future prices.

**Assumptions**
1. Returns use `Adj Close` (dividends and splits included).
2. Each country portfolio is **equal-weight** (every stock has the same weight, rebalanced daily). This is a way to
   summarise a group of stocks, not a recommended portfolio.
3. Risk-free rate = 0 when computing return/risk. This flatters Egyptian results less than it should, because Egyptian
   savings rates were high in the period. It is stated again wherever the ratio is used.
4. Three views of the same return: **Local** (stock's own currency), **USD** (fair comparison between markets) and
   **EGP** (the Egyptian investor's own view; US stock return = USD return combined with the USD/EGP move).
5. Monthly returns are used to compare markets, because EGX (Sun-Thu) and US (Mon-Fri) trade on different days.
6. Outlier days (|daily return| > 20%) are kept because they are real events; a sensitivity check shows whether
   conclusions change without them.

## KPIs and success criteria
| KPI | Definition |
|---|---|
| CAGR (USD / EGP) | Compound annual growth rate of the equal-weight portfolio |
| Annualised volatility | Std of daily returns x sqrt(252) |
| Return/Risk ratio | Annualised mean return / annualised volatility (risk-free = 0) |
| Maximum drawdown | Largest peak-to-trough fall |
| EGP depreciation over the period | (1 + local return) / (1 + USD return) - 1 for Egyptian stocks |
| Cross-market correlation | Average monthly-USD correlation between an Egyptian and a US stock |
| Diversification benefit | Volatility of a 50/50 mix compared with each market alone |
| Gap significance | 95% bootstrap interval of the yearly return gap (Egypt minus USA) |

**The project succeeds if:**
- every question Q1-Q5 is answered with numbers from `results/` and a plain-language meaning,
- each conclusion states its uncertainty (interval, sample size or sensitivity result),
- each recommendation is tied to evidence and lists its main risk,
- all numbers can be regenerated with `python run_all.py`.
