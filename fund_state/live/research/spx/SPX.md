# Forward S&P 500 paper books (PREREG_quant_transformers.md Amendment 4; never traded)

Records: 6 (first 2026-10-29, last 2026-12-17); prices to 2026-12-18. Book + the dynamic SPY sleeve, broker costs. Returns annualised (% per year) only from 26 weeks; the verdict is on weekly IC at each book's horizon (NW t), reviewed at 52 weeks; a book with IC < 0 and t < -1 at 26 weeks is retired.

| book          |   weeks |   cum_pct | pct_per_yr   | vs_spy_pct_yr   | vs_risk_matched_pct_yr   |   ic_weeks |      ic |     ic_t | status                                                |
|:--------------|--------:|----------:|:-------------|:----------------|:-------------------------|-----------:|--------:|---------:|:------------------------------------------------------|
| fw_master_h5  |       5 |   -9.1697 |              |                 |                          |          5 | -0.0089 |  -0.128  | running (5 of 26 IC weeks before the stop-rule check) |
| fw_master_h20 |       5 |   -5.0302 |              |                 |                          |          3 | -0.0502 | nan      | running (3 of 26 IC weeks before the stop-rule check) |
| fw_c2ft_h20   |       5 |   -7.925  |              |                 |                          |          3 | -0.0095 | nan      | running (3 of 26 IC weeks before the stop-rule check) |
| fw_ensemble   |       5 |   -7.7456 |              |                 |                          |          5 | -0.0964 |  -1.4245 | running (5 of 26 IC weeks before the stop-rule check) |
| fw_ridge_h20  |       5 |   -6.089  |              |                 |                          |          3 |  0.1062 | nan      | running (3 of 26 IC weeks before the stop-rule check) |
