"""Monthly coverage of M+'s metrics columns, 2020-09 .. the allowed end (PREREG A10; CLAUDE.md rule 3).

    CRYPTO_READ_LOCK=reports/research/crypto_news/LOCK.json python3 -I research/crypto_news/checks/mplus_coverage.py

For each month: the share of the 5-minute stamps present in Binance's daily metrics files, and the share of stamps
with a valid (non-blank, positive) value of each metrics column, after mplus.clean_metrics, which the read uses. Also
the share of 15-minute candle closes at which all ten M+ columns (mplus.extras) are defined. Writes
MPLUS_COVERAGE.json and .md. Reads Binance futures metrics and funding only: no return, forecast or score.
FUTURES_CHECK (2020-09 .. 2021-12) checked the same files before the lock; this extends the count to 2022-24, which
the first lock-2 validation read showed was needed.
"""
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import futures_check as FC  # noqa: E402
import guard  # noqa: E402
import mplus as MP  # noqa: E402
import read as RD  # noqa: E402

SHORT = {"sum_open_interest": "OI", "sum_open_interest_value": "OI value", "count_toptrader_long_short_ratio":
         "top-trader accounts", "sum_toptrader_long_short_ratio": "top-trader positions", "count_long_short_ratio":
         "all accounts", "sum_taker_long_short_vol_ratio": "taker volume"}


def main():
    end = guard.allowed_end()
    raw = FC.metrics("BTCUSDT")
    raw = raw.loc[raw["t"] <= end]
    m = MP.clean_metrics(raw)
    G = pd.date_range(pd.Timestamp("2020-09-01", tz=end.tz), end.floor("5min"), freq="5min")
    u = m.reindex(G)
    mo = G.tz_convert(None).to_period("M")
    tab = u[MP.METRIC_COLS].notna().groupby(mo).mean()
    tab.insert(0, "stamps_present", pd.Series(G.isin(m.index), index=G).groupby(mo).mean().values)
    T = pd.date_range(pd.Timestamp("2020-09-01 00:15", tz=end.tz), end.floor("15min"), freq="15min")
    X = MP.extras(T, end)
    allc = pd.Series(X.notna().all(axis=1).values, index=T).groupby(T.tz_convert(None).to_period("M")).mean()
    tab["candles_all_ten"] = allc.reindex(tab.index).values
    yearly = pd.Series(X.notna().all(axis=1).values, index=T).groupby(T.year).mean()
    out = {"end": str(end), "code_sha256": RD.code_hash(),
           "monthly": {str(k): {c: round(float(v), 4) for c, v in r.items()} for k, r in tab.iterrows()},
           "candles_all_ten_by_year": {str(k): round(float(v), 4) for k, v in yearly.items()}}
    json.dump(out, open(os.path.join(RD.REP, "MPLUS_COVERAGE.json"), "w"), indent=1)
    md = ["# M+ metrics coverage by month (PREREG A10)", "",
          f"Written by `checks/mplus_coverage.py` (code sha256 {out['code_sha256'][:12]}), allowed end {end}. Share of "
          "5-minute stamps present in Binance's daily metrics files, share with a valid value of each column (blank "
          "or non-positive is missing, as in `mplus.clean_metrics`), and share of 15-minute candles at which all ten "
          "M+ columns are defined (`mplus.extras`, one-hour carry-forward).", "",
          "| month | stamps | " + " | ".join(SHORT[c] for c in MP.METRIC_COLS) + " | candles, all ten |",
          "|---|" + "---:|" * (len(MP.METRIC_COLS) + 2)]
    for k, r in tab.iterrows():
        md.append(f"| {k} | " + " | ".join(f"{100 * r[c]:.1f}%" for c in ["stamps_present"] + MP.METRIC_COLS +
                                            ["candles_all_ten"]) + " |")
    md += ["", "Candles with all ten M+ columns, by year: " +
           ", ".join(f"{k} {100 * v:.1f}%" for k, v in out["candles_all_ten_by_year"].items()) + "."]
    open(os.path.join(RD.REP, "MPLUS_COVERAGE.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md[-3:]))


if __name__ == "__main__":
    main()
