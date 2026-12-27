# M-1 results page

Dashboard artifact https://claude.ai/artifact/ADiKubMcgECnfXwrJ5EEJr (slug 4aa8a426-f07f-4ce9-84eb-f75d1c6b6607),
made 2026-12-27. `index.html` and `charts.js` are the page as written to the artifact (documents `files/index.html`,
`files/charts.js`, each `{text}`); its six datasets are the files in `../page/`, uploaded as artifact assets:

| Dataset | File | sha256 as uploaded |
|---|---|---|
| summary | summary.json | 478d52e19488c22d347c49f83c4c5b074485af57f29e5d0924e16867e0a2129b |
| intervals | intervals.json | 534afc5b0e8fd5d7be395b89b07036d1ee5ecd12b0cbf830c0b943f584e8ae1c |
| periods | periods.json | 216198c2a9a8302e43b9a6a9d0fc16e04f2fcee6985b5482c82bbf2bf7122863 |
| variants | variants.json | 9513667de1506a35fa0905e4731982de0424a3087509f1c59f1e0b70b44d915d |
| monthly | monthly.json | f4c9c459996f14eaeaae0761f2fc2d32bcb34b3f3c04fe36be4a9dbd1a6db3d3 |
| s9 | s9.json | f759b1e2f49eed034a4ec3d80a0743b302b310b61f4780ac0d4579b6fb07e09b |

The files come from `research/multiasset/page_m1.py`, which rebuilds the monthly series with the locked code and
writes nothing unless each reproduces its summary in `RESULTS_M1.json` to 1e-12 (a wrong series and a Sharpe off by
1e-9 were both refused when checked). Running sums and the 60-month rolling Sharpe are drawn for the page only.
