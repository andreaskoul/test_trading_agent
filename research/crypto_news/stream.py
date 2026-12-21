"""The point-in-time headline stream (PREREG_crypto_news.md §2–§3).

stream(L_min=30) -> DataFrame sorted by availability, one row per unique title (exact duplicates kept once, at
their earliest availability), with columns: avail (UTC), archive, source, title, key, btc_t, eth_t (title-rule
tags), row (index into the embedding matrix), sim_prev24 (largest cosine similarity with any headline available in
the previous 24 hours, strictly earlier; -1 if none), and dup_sim (the same, over earlier headlines whose title carries
the same set of numbers: amendment A1 of 2026-12-05, DEDUP_CHECK.md). A near duplicate is dup_sim >= theta.

Availability: katelabs rows use their own ingested_at; every other row is published_utc + L minutes.
archives (PREREG A6 §4, lock 2): only rows of these archives (the typed `archive` field) enter, before exact and near
duplicates are found, so both are recomputed within the subset.
"""
import glob
import hashlib
import os
import re
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guard  # noqa: E402
import news_load as NL  # noqa: E402

EMB = os.path.join(NL.ROOT, "emb", "finlang")
BTC_RE = re.compile(r"\b(bitcoin|btc)\b", re.I)
ETH_RE = re.compile(r"\b(ethereum|ether|eth)\b", re.I)
WINDOW_DUP = pd.Timedelta(hours=24)
NUM_RE = re.compile(r"\d+(?:[.,]\d+)*")


def _canon(x):
    """'1,000' -> '1000', '2.0' -> '2'; a token that is not one number ('3.1.2', a version or a date) stays as written."""
    y = x.replace(",", "")
    try:
        return f"{float(y):.10g}"
    except ValueError:
        return y


def numkey(title):
    """The set of numbers in a title, as one int64: '18 Oct 2021' -> {18, 2021}; '$1,000' -> {1000}; '2.0' == '2'; '3.1.2' kept as is."""
    vals = sorted({_canon(x) for x in NUM_RE.findall(title)})
    h = hashlib.sha1("|".join(vals).encode()).digest()
    return int.from_bytes(h[:8], "little", signed=True)


def embeddings():
    """(keys -> row) map and the float32 matrix of the complete shards, in shard order. stream() refuses to run if
    any headline it needs has no vector, so a partial set is usable only for an earlier window."""
    vs = sorted(glob.glob(os.path.join(EMB, "vec_*.npy")))
    ks = [v.replace("vec_", "keys_").replace(".npy", ".parquet") for v in vs]
    keys = pd.concat([pd.read_parquet(k) for k in ks], ignore_index=True)["key"]
    X = np.concatenate([np.load(v).astype(np.float32) for v in vs])
    if len(keys) != len(X) or keys.duplicated().any():
        raise RuntimeError("embedding keys and vectors disagree")
    return pd.Series(np.arange(len(keys)), index=keys.values), X


def availability(d, L_min):
    pub = d["published_utc"]
    return d["available_utc"].where(d["available_utc"].notna(), pub + pd.Timedelta(minutes=L_min))


ARCHIVES = ("cryptocompare", "cryptovision", "cryptopanic", "katelabs")


def stream(L_min=30, X=None, rowmap=None, until=None, archives=None):
    """Headlines available up to `until` (default: the guard's allowed end); with `archives`, only those archives."""
    until = guard.check(until) if until is not None else guard.allowed_end()
    d = NL.load_all()
    if archives is not None:
        bad = sorted(set(archives) - set(ARCHIVES))
        if bad or not archives:
            raise ValueError(f"unknown archives {bad}")
        d = d[d["archive"].isin(archives)]
    d = d[d["published_utc"].notna() & (d["title"].str.len() >= 15)].copy()
    d["avail"] = availability(d, L_min)
    d = d.sort_values(["avail", "archive", "key"]).drop_duplicates("key", keep="first")
    d = d[d["avail"] <= until].reset_index(drop=True)
    d["btc_t"] = d["title"].str.contains(BTC_RE)
    d["eth_t"] = d["title"].str.contains(ETH_RE)
    if rowmap is None:
        rowmap, X = embeddings()
    d["row"] = rowmap.reindex(d["key"]).values
    if d["row"].isna().any():
        raise RuntimeError(f"{int(d['row'].isna().sum())} titles without an embedding")
    d["row"] = d["row"].astype(np.int64)
    V = X[d["row"].values]
    d["sim_prev24"], d["prev_idx"] = sim_prev(d["avail"].values, V, with_arg=True)
    d["numkey"] = d["title"].map(numkey).astype(np.int64)
    d["dup_sim"], d["dup_idx"] = sim_prev(d["avail"].values, V, with_arg=True, group=d["numkey"].values)
    return d[["avail", "archive", "source", "title", "key", "btc_t", "eth_t", "row", "sim_prev24", "prev_idx",
              "numkey", "dup_sim", "dup_idx"]], X


def sim_prev(avail, V, block=2048, with_arg=False, group=None):
    """For each i (sorted by availability), max cosine with any j available in [a_i - 24 h, a_i) (strictly earlier);
    with `group`, only over j with group[j] == group[i].

    V rows are L2-normalised. Ties in availability are not 'earlier' (neither sees the other)."""
    a = avail.astype("datetime64[ns]").astype(np.int64)
    w = np.int64(WINDOW_DUP.value)
    out = np.full(len(a), -1.0, np.float32)
    arg = np.full(len(a), -1, np.int64)
    lo_all = np.searchsorted(a, a - w, side="left")
    first_same = np.searchsorted(a, a, side="left")                     # first index with the same availability
    for s in range(0, len(a), block):
        e = min(s + block, len(a))
        lo, hi = int(lo_all[s]), int(first_same[e - 1])
        if hi <= lo:
            continue
        S = V[s:e] @ V[lo:hi].T                                          # (b, m)
        j = np.arange(lo, hi)[None, :]
        ok = (j >= lo_all[s:e, None]) & (j < first_same[s:e, None])
        if group is not None:
            ok &= group[s:e, None] == group[None, lo:hi]
        S = np.where(ok, S, -1.0)
        out[s:e] = S.max(axis=1)
        j_best = S.argmax(axis=1) + lo
        arg[s:e] = np.where(out[s:e] > -1.0, j_best, -1)
    return (out, arg) if with_arg else out
