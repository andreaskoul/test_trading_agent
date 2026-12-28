# Forward S&P 500 paper books (PREREG_quant_transformers.md Amendment 4; never traded)

Records: 7 (first 2026-10-29, last 2026-12-24); prices to 2026-12-28. Book + the dynamic SPY sleeve, broker costs. Returns annualised (% per year) only from 26 weeks; the verdict is on weekly IC at each book's horizon (NW t), reviewed at 52 weeks; a book with IC < 0 and t < -1 at 26 weeks is retired.

| book          |   weeks |   cum_pct | pct_per_yr   | vs_spy_pct_yr   | vs_risk_matched_pct_yr   |   ic_weeks |      ic |    ic_t | status                                                |
|:--------------|--------:|----------:|:-------------|:----------------|:-------------------------|-----------:|--------:|--------:|:------------------------------------------------------|
| fw_master_h5  |       6 |   -7.4937 |              |                 |                          |          6 |  0.0062 |  0.1192 | running (6 of 26 IC weeks before the stop-rule check) |
| fw_master_h20 |       6 |   -4.9747 |              |                 |                          |          4 | -0.0024 | -0.174  | running (4 of 26 IC weeks before the stop-rule check) |
| fw_c2ft_h20   |       6 |   -7.5359 |              |                 |                          |          4 |  0.0427 |  1.1658 | running (4 of 26 IC weeks before the stop-rule check) |
| fw_ensemble   |       6 |   -7.3759 |              |                 |                          |          6 | -0.0847 | -1.6114 | running (6 of 26 IC weeks before the stop-rule check) |
| fw_ridge_h20  |       6 |   -5.9004 |              |                 |                          |          4 |  0.158  |  6.8292 | running (4 of 26 IC weeks before the stop-rule check) |
