# Placebos for the tree cells, development window (2020-21, scored 2021)

Run 2026-12-05 after the development table (`DEV_MODELS.md`), on development data only. The scripts are kept here as they ran (`noise_check.py`, `shift_check.py`; their output paths point at the session scratchpad, and the JSON files here are those outputs). Same trees, grid, monthly refits and common rows as `dev_models.py`; Clark–West against M with trees, HAC lag H. These are development diagnostics, not evidence.

## 1. M + Gaussian noise columns (29 and 125 columns, the sizes of A3 and A2-umap20)

| horizon | columns | chosen | R² | R² of M | CW t |
|---|---:|---|---:|---:|---:|
| 1h | 29 | (3, 50) | 0.00234 | 0.00221 | 0.93 |
| 1h | 125 | (3, 50) | 0.00240 | 0.00221 | 1.19 |
| 4h | 29 | (3, 50) | -0.00384 | -0.00385 | 0.19 |
| 4h | 125 | (3, 50) | -0.00425 | -0.00385 | -1.55 |
| 1d | 29 | (3, 50) | -0.03392 | -0.03392 | identical forecasts |
| 1d | 125 | (3, 50) | -0.03392 | -0.03392 | identical forecasts |

Trees barely use iid noise at 4 h and never at 1 day (the forecasts are identical to M's). Extra columns as such do not produce the 1-day CW values of the development table.

## 2. The real news features, shifted circularly by 365 days

The shift breaks the alignment of headlines with returns and keeps the features' persistence and distribution.

| horizon | representation | R² aligned | R² shifted | R² of M | CW t aligned | CW t shifted |
|---|---|---:|---:|---:|---:|---:|
| 1h | A3:loose | 0.00180 | 0.00271 | 0.00221 | 1.22 | 1.64 |
| 1h | A2:umap10 | 0.00141 | -0.00007 | 0.00221 | 1.28 | 0.98 |
| 4h | A3:loose | -0.00837 | -0.00075 | -0.00385 | 1.47 | 2.88 |
| 4h | A2:umap10 | -0.00736 | -0.01576 | -0.00385 | 1.29 | 0.90 |
| 1d | A3:loose | -0.01975 | -0.02517 | -0.03392 | 3.03 | 2.66 |
| 1d | A2:umap10 | -0.04607 | -0.07077 | -0.03392 | 1.61 | 1.61 |

**Reading.** With trees, misaligned news features beat M about as strongly as aligned ones: two of the six shifted placebos reach CW t 2.88 (4 h) and 2.66 (1 day), one-sided p ≈ 0.002 and 0.004, and shifted A3-loose has a higher R² than M at all three horizons. A persistent feature lets a tree split the training rows by period, and the tree benchmark M overfits (R² −0.034 at 1 day), so a differently overfit model can score better. Six cells on one window do not measure a false-positive rate, but they show that the registered tree test (Clark–West of M + A_k against M, plus R² above M) can pass without any alignment of headlines with returns. This is a finding about the test, made before the lock; how to answer it is the owner's decision (PREREG §9, A3).
