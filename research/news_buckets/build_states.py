"""Build and cache the 15-minute state frames for BTC and ETH up to `end` (guarded; PREREG_news_buckets.md §3, §5).

    CRYPTO_DATA=~/crypto_data python -I research/news_buckets/build_states.py 2021-12-31T23:59:59
Writes $CRYPTO_DATA/news_buckets/states_<coin>_<end>.parquet and heads_<coin>_<end>.parquet (kept tagged headlines:
availability, title, first map coordinate), and prints coverage.
"""
import os
import sys
import time

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bk  # noqa: E402


def paths(coin, end):
    tag = pd.Timestamp(end).strftime("%Y%m%d")
    return (os.path.join(bk.CACHE, f"states_{coin}_{tag}.parquet"), os.path.join(bk.CACHE, f"heads_{coin}_{tag}.parquet"))


def load(coin, end):
    ps, ph = paths(coin, end)
    return pd.read_parquet(ps), pd.read_parquet(ph)


def build(end):
    end = bk.guard.check(pd.Timestamp(end, tz="UTC") if pd.Timestamp(end).tzinfo is None else pd.Timestamp(end))
    os.makedirs(bk.CACHE, exist_ok=True)
    t0 = time.time()
    st, X = bk.STR.stream(bk.L_MIN, until=end)
    print(f"stream: {len(st):,} titles, kept {int((st['dup_sim'] < bk.THETA).sum()):,} ({time.time() - t0:.0f}s)",
          flush=True)
    for coin in ("btc", "eth"):
        news = bk.news_block(coin, end, st=st, X=X)
        S, heads = bk.states(coin, end, news=news)
        ps, ph = paths(coin, end)
        S.to_parquet(ps)
        heads.to_parquet(ph)
        print(f"{coin}: {len(heads):,} kept tagged headlines; state rows {len(S):,}; ({time.time() - t0:.0f}s)",
              flush=True)


if __name__ == "__main__":
    build(sys.argv[1])
