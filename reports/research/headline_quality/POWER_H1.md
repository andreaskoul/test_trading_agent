# H1 power table and N (PLAN_H1_reruns.md §5, C2)

Power at N\* = 147 (z = Φ⁻¹(1 − 0.10/147)). A cell with P ≥ 0.5 is spent. N = 95 + 0 (cn-1h) + 0 (nb-1h) = **95**; α = 0.10/N = 0.001053.

Inputs (sha256): `READ_dry.json` 5bbfc8c4a340, `DEV_POOLED.json` 93c49ad00cb9.

Input checks: passed

## cn-1h primary (A4, 28 cells; from the dry run, development window, 2021 scored)

| cell | P | spent |
|---|---:|---|
| 15m|A1|ridge | 0.000 | no |
| 15m|A2:umap10|trees | 0.000 | no |
| 15m|A3:loose|trees | 0.000 | no |
| 15m|A3:tight|trees | 0.000 | no |
| 15m|A2:umap10|ridge | 0.000 | no |
| 15m|A3:loose|ridge | 0.000 | no |
| 15m|A3:tight|ridge | 0.000 | no |
| 1h|A1|ridge | 0.000 | no |
| 1h|A2:umap10|trees | 0.062 | no |
| 1h|A3:loose|trees | 0.000 | no |
| 1h|A3:tight|trees | 0.000 | no |
| 1h|A2:umap10|ridge | 0.000 | no |
| 1h|A3:loose|ridge | 0.000 | no |
| 1h|A3:tight|ridge | 0.000 | no |
| 4h|A1|ridge | 0.000 | no |
| 4h|A2:umap10|trees | 0.000 | no |
| 4h|A3:loose|trees | 0.000 | no |
| 4h|A3:tight|trees | 0.021 | no |
| 4h|A2:umap10|ridge | 0.000 | no |
| 4h|A3:loose|ridge | 0.000 | no |
| 4h|A3:tight|ridge | 0.000 | no |
| 1d|A1|ridge | 0.000 | no |
| 1d|A2:umap10|trees | 0.119 | no |
| 1d|A3:loose|trees | 0.000 | no |
| 1d|A3:tight|trees | 0.000 | no |
| 1d|A2:umap10|ridge | 0.046 | no |
| 1d|A3:loose|ridge | 0.000 | no |
| 1d|A3:tight|ridge | 0.000 | no |

## nb-1h primary (C arm, 24 cells; from DEV_POOLED.json, BTC record months)

Status: stopped at its development gate (C3): not locked, not read. Its P values are a record; none is spent.

| cell (algorithm, window, R return / V volatility) | P | spent |
|---|---:|---|
| GMM-J|1h|R | 0.000 | no |
| GMM-J|1h|V | 0.000 | no |
| SupCon|1h|R | 0.000 | no |
| SupCon|1h|V | 0.903 | no |
| sUMAP|1h|R | 0.000 | no |
| sUMAP|1h|V | 0.000 | no |
| PLS|1h|R | 0.000 | no |
| PLS|1h|V | 0.160 | no |
| GMM-J|4h|R | 0.000 | no |
| GMM-J|4h|V | 0.000 | no |
| SupCon|4h|R | 0.000 | no |
| SupCon|4h|V | 0.005 | no |
| sUMAP|4h|R | 0.000 | no |
| sUMAP|4h|V | 0.000 | no |
| PLS|4h|R | 0.000 | no |
| PLS|4h|V | 0.009 | no |
| GMM-J|1d|R | 0.001 | no |
| GMM-J|1d|V | 0.000 | no |
| SupCon|1d|R | 0.000 | no |
| SupCon|1d|V | 0.268 | no |
| sUMAP|1d|R | 0.000 | no |
| sUMAP|1d|V | 0.000 | no |
| PLS|1d|R | 0.000 | no |
| PLS|1d|V | 0.086 | no |

Cells with P < 0.5 are precision estimates or measurement only (DESIGN_RULES rule 6) and leave N unchanged.
