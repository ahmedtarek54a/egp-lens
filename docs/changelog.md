# Change log
| Date | Change | By |
|---|---|---|
| 2026-12-09 | Initial pipeline: download, quality report, cleaning, features, data dictionary | Abram |
| 2026-12-20 | EGP Lens copy created; README rewritten for portfolio use | EGP Lens |
| 2026-12-20 | Added company/tmgh Excel model (statements, earnings quality, ratios, FX scenarios, back-test, external data) | EGP Lens |
| 2026-12-21 | Added src/04_report.py (periodic and ad hoc Excel + PDF report), wired into run_all.py | EGP Lens |
| 2026-12-21 | Moved ticker_test and check notebooks to notebooks/scratch/ | EGP Lens |
| 2026-12-21 | Added src/03b_real_returns.py and data/macro (annual CPI 2016-2025 from World Bank WDI; T-bill file left empty until an official series is loaded) | EGP Lens |
| 2026-12-21 | Added src/02b_load_tbills.py (CBE T-bill downloads to annual 91-day yield); 2016 loaded, other years pending download | EGP Lens |
| 2026-12-21 | T-bill series 2016-2025 loaded from CBE downloads; excess returns over T-bills now reported | EGP Lens |
| 2026-12-21 | TMGH back-test: interest test rebuilt by component and checked against T-bill yields (v6) | EGP Lens |
| 2026-12-21 | EAST.CA: dropped 2018-08-16 glitch row; adjusted prices before 2024-06-02 for the June 2024 bonus shares | EGP Lens |
| 2026-12-21 | Dashboard reads metrics and tables from results/; added real-returns tab; single period selector replaces the multi-select filters | EGP Lens |
| 2026-12-21 | TMGH v7: quarterly actuals, retrospective FY2026 budget, 9M variance with volume/margin bridge, 4Q26 rolling forecast | EGP Lens |
| 2026-12-24 | TMGH v8: interest lever anchored on Note 42 (+1pp = 274.5m); added June 2026 Note 42 sensitivities and capitalised finance cost block | EGP Lens |