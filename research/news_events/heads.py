"""Events of PREREG_news_events.md §2 from the headline stream alone (no prices).

events(coin, iso_min=30, start, end) -> DataFrame: one row per kept, coin-tagged headline with no kept headline
published in the iso_min minutes before it; columns pub, m0 (floor to the minute), archive, title, cls ('price' if
the title matches P, else 'other'), sec (publication time has seconds).
kept() -> every kept headline (publication times), for isolation and control checks.
"""
import os
import re
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "crypto_news"))
import stream as ST  # noqa: E402

THETA = 0.94
START, END = pd.Timestamp("2020-01-01", tz="UTC"), pd.Timestamp("2021-12-31 23:59:59", tz="UTC")
P = re.compile(r"(\$\s?\d|\d+(\.\d+)?\s?%|\bprice\b|\b(surges?|soars?|jumps?|rall(y|ies)|plunges?|drops?|falls?|"
               r"dips?|slides?|tumbles?|crash(es)?|spikes?|climbs?|rebounds?|breaks? (above|below))\b)", re.I)
_KEPT = None


def kept():
    global _KEPT
    if _KEPT is None:
        s, _ = ST.stream(0, until=END)
        s = s[(s["avail"] >= START - pd.Timedelta(days=1)) & ~(s["dup_sim"] >= THETA)].copy()
        s = s.rename(columns={"avail": "pub"}).sort_values("pub").reset_index(drop=True)
        _KEPT = s[["pub", "archive", "source", "title", "btc_t", "eth_t"]]
    return _KEPT


def isolated(t, allt, iso_min):
    """True where no time in allt lies in [t - iso_min, t) (strictly before t)."""
    lo = np.searchsorted(allt, t - np.timedelta64(iso_min, "m"), "left")
    hi = np.searchsorted(allt, t, "left")
    return (hi - lo) == 0


def events(coin, iso_min=30, start=START, end=END):
    k = kept()
    allt = k["pub"].values
    e = k[k[f"{coin}_t"] & (k["pub"] >= start) & (k["pub"] <= end)].copy()
    e = e[isolated(e["pub"].values, allt, iso_min)]
    e["m0"] = e["pub"].dt.floor("min")
    e["cls"] = np.where(e["title"].str.contains(P), "price", "other")
    e["sec"] = e["pub"].dt.second != 0
    return e.reset_index(drop=True)
