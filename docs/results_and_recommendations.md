# Results and Interpretation

**Data pulled at:** 2026-12-19 18:39 (Yahoo Finance; EGX30 from Investing.com, downloaded 2026-12-13)
**Period analysed:** 2016-01-03 to 2026-12-18 | 16 stocks (8 EGX, 8 US) | all numbers are historical, equal-weight portfolios, from `docs/results_auto.md`.

## 1. Executive summary (3 bullets, for a non-technical reader)
1. In USD, US stocks gave a better return for each unit of risk: 0.93 against 0.55 for Egyptian stocks. They grew faster (16.2% against 11.6% a year) with much less volatility (18.0% against 29.5%). The gap in average monthly returns is not statistically clear, so this is a difference in risk-adjusted outcome, not proof that one market always wins.
2. Egyptian stocks looked excellent in EGP (+2,259% over the period) but only +233% in USD, because the dollar rose about 608% against the pound. Two devaluation days (Nov 2016 and Mar 2024) explain most of the gap: without them, Egypt's USD growth would have been 21.8% a year. That is a "what if the shocks had not happened" figure, not what an investor actually earned.
3. Mixing both markets reduced risk compared with Egypt alone: monthly volatility in USD fell from 30.3% to 18.2%, helped by a very low correlation between an Egyptian and a US stock (0.09). Compared with US-only (15.4%) the mix is slightly riskier.

## 2. Findings by question
| Q | Key numbers (from `results_auto.md`) | What it means for the investor | Confidence and why |
|---|---|---|---|
| Q1 Return and risk | Egypt CAGR USD 11.6% vs USA 16.2%; vol 29.5% vs 18.0%; return/risk 0.55 vs 0.93 | Historically, a dollar-based investor was paid more per unit of risk in US stocks. Egyptian stocks were roughly 1.6 times as volatile. | Medium: 10.9 years of data and the result is unchanged when 8 outlier days are removed, but the bootstrap interval for the monthly return gap includes zero (USD: -0.2% a year, 95% interval -15.2% to 16.9%), and the ranking flips if the two float days are removed (Egypt 21.8% and 0.95 vs USA 16.1% and 0.92). |
| Q2 FX effect | Egypt portfolio 2,259% in EGP vs 233% in USD; USD/EGP up 608% (601% between first and last rate in the FX file) | Most of the headline EGP gain was the pound losing value. By period: 2016-2019 EGP 137.6% vs USD 30.5%; 2022 to Mar 2024 294.0% vs 100.0%; after Mar 2024 88.1% vs 7.2%. During COVID the pound was stable (-2.2%) and the two views matched. | High for the arithmetic (reconciled by hand against the FX file). Medium for the explanation: this describes what happened together; it does not prove the devaluation caused the stock rise. |
| Q3 Sector pairs | Egypt won 2 of 8 on USD CAGR (Telecom: ETEL 16.6% vs VZ 6.4%; Tobacco: EAST 12.5% vs PM 12.1%, though PM had the better return/risk); worst gaps: Financials -16.9 points (HRHO vs GS), Banking -15.3 (COMI vs JPM), Food -14.3 (JUFO vs PEP) | Egyptian banks, financials and food lost the most in USD; telecom was the clear exception and tobacco a narrow one. | Low to medium: each sector is one company per country, so these are examples, not sector-wide facts. |
| Q4 Stress periods | Max drawdown in USD, Egypt vs USA: COVID 2020-2021 -42.2% vs -35.8%; 2022 to Mar 2024 -33.7% vs -17.7%; after Mar 2024 -50.8% vs -14.8% | Egyptian stocks fell further than US stocks in every stress period, and by far the most around the Mar 2024 float. | Medium: the Nov 2016 and Mar 2024 float days fall inside Periods 2 and 5, so those periods mix the shock with later behaviour (see `kpi_by_country_period_excl_float.csv`). Period 1 has 10 months only and is not used. |
| Q5 Diversification | Cross-market correlation 0.09 (within Egypt 0.43, within USA 0.30); USD vol US-only 15.4% / 50-50 mix 18.2% / Egypt-only 30.3%; gap interval USD [-15.2%, 16.9%], EGP [-29.9%, 13.1%] | Egyptian and US stocks moved almost independently, so mixing them cut Egypt's risk by about 40%. Without the two float days the mix had the best return/risk of the three (1.18 vs 1.05 US-only and 0.91 Egypt-only, in USD). | Medium: 132 months only; correlation rises in crises (0.30 during COVID); the benefit shown depends on how the two float days are treated. |

## 3. Surprises and things that do not fit
- **Two days decide the USD story.** USD/EGP rose 71.7% on 2016-11-04 and 60.4% on 2024-03-07. Removing them changes Egypt's USD CAGR from 11.6% to 21.8% and flips the ranking against the USA. Egyptian share prices in EGP adjusted over the following days, so the "without" version overstates Egypt (an upper bound).
- **US stocks look very volatile in EGP** (36.2% a year vs 21.9% for Egypt), but only because of the same two jumps; without them it is 22.3%. In EGP, US stocks' extra growth (38.8% vs 26.5% without float days) was largely a gain from the pound falling.
- **In the base case the 50/50 mix is riskier than US-only in USD** (18.2% vs 15.4%) and, in EGP, riskier than Egypt-only (29.3% vs 25.4%). Both reverse when the float days are removed (EGP mix 20.5% vs 25.1% Egypt-only).
- **Egypt won only two pairs:** telecom clearly (ETEL vs VZ) and tobacco narrowly (EAST vs PM). Egypt had its best USD years in 2017 (+80.5%) and 2023 (+59.7%).
- **Outliers:** 8 stock-days above 20%. Four are exactly +20.0% (consistent with a price limit). Removing all 8 changes CAGR by less than 1 point and changes no ranking.

## 4. Recommendations (ordered by priority)
These are educational insights from historical data, not investment advice.

| Priority | Recommendation | Evidence (file and number) | Main risk | Uncertainty |
|---|---|---|---|---|
| 1 | Judge Egyptian stock returns in USD or in real terms, not in EGP alone. Historically a 2,259% EGP gain was 233% in USD. | `fx_decomposition_egypt.csv`: 2,259.4% vs 233.1%; USD/EGP +608% | EGP-based goals (spending in pounds) may still be met by EGP gains; the USD view fits only investors who care about hard-currency value | Future exchange-rate moves are unknown |
| 2 | Consider holding both markets rather than one. Historically the mix was far less risky than Egypt alone and was almost uncorrelated with it. | `correlation_summary.csv` cross 0.09; `diversification.csv` USD vol 18.2% mix vs 30.3% Egypt-only; `diversification_excl_float.csv` mix return/risk 1.18 | Correlation rises in crises (0.30 in 2020-2021); capital controls or transfer limits may make US assets hard to buy or sell | Gap intervals include zero; benefit depends on float-day treatment |
| 3 | Size Egyptian stock positions for large falls. Historically their worst peak-to-trough drop in USD was -50.8% against -35.8% for US stocks. | `kpi_by_country_period.csv`: Egypt -50.8%, USA -35.8% (all periods); after Mar 2024: -50.8% vs -14.8% | Devaluation shocks can arrive within a day | Only two float events in the sample |
| 4 | Do not pick a market from a single stock pair. Egypt won 2 of 8 sector pairs, but each pair is one company. | `sector_pairs.csv`; `sector_pair_correlation.csv` (0.02 to 0.17) | Selection of these 16 stocks may favour survivors | Low: one stock per sector |

Not covered: taxes, brokerage fees, capital controls, other assets (gold, bonds, certificates). Inflation and T-bill comparisons are reported separately in `results/real_returns_summary.csv`.

## 5. Limits of this analysis
- Descriptive only: correlation is not causation, and past performance does not predict future performance.
- 8 + 8 stocks that still trade (survivorship bias), 1 stock per sector.
- Official USD/EGP rate only. Prices come from Yahoo Finance; EGX30 comes from Investing.com (manual download on 2026-12-13, ends 2026-12-13), so Egyptian rows after that date have no index return.
- Risk-free rate = 0, so return/risk in EGP is overstated; USD is the fair lens for comparing markets.
- The bootstrap tests the average monthly return gap, not the compounded (CAGR) gap. Egypt's higher volatility lowers its compounded growth (CAGR gap about -4.6 points in USD) even though the average gap is close to zero (-0.2%).
- Float days (2016-11-04 and 2024-03-07) fall inside Periods 2 and 5. Results are shown with and without them; the "without" version is a what-if and an upper bound for Egypt in USD.
- 8 outlier stock-days are flagged and kept. EAST.CA was corrected (one glitch row in 2018 and the June 2024 bonus shares); see `cleaning_log.csv`.
- The pre-float period has only 10 months, so its CAGR is unstable and it has no correlation estimate.
- Validation checklist ticked in `docs/methodology.md` (hand-recomputed COMI.CA and JPM; FX change 601% from the file vs 608% in the table because of slightly different first and last dates).

## 6. Next steps
- Recompute EGP return/risk with the T-bill yield as the risk-free rate (the series is now loaded).
- Replace annual CPI with a monthly index for more accurate real returns.
- Add more stocks per sector and check whether the sector results hold.
- Test other period boundaries so the float day is shown as its own event.