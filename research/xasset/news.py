"""xa-1 §2.4: hourly news arrays per coin and for the market.

    CRYPTO_DATA=/home/user/crypto_data [CRYPTO_READ_LOCK=...] python -I research/xasset/news.py

Headlines: the crypto-news kept stream at latency L = 30 min (stream.py), less near-duplicates (dup_sim >= 0.94), up to
the guard's allowed end. Informative: hq-1's frozen flag (headline_quality/apply.py scores(); input_defect if a
headline has no flag). Coins: the union of the archives' typed coin fields over a title's rows (news_load `coins`), as
in headline_quality/coins.py, restricted to the xa-1 symbols.

A headline counts at decision time t = its availability rounded up to the hour (an availability exactly on the hour
counts at that hour). Writes <ROOT>/xasset/news_<end>.npz:
  hours    decision times (int64 ns, UTC), hourly from 2020-01-01 01:00 to the allowed end
  coins    the symbol codes
  n_inf    [hours, coins] informative headlines tagged with the coin, counted at the hour
  n_all    [hours, coins] all kept headlines tagged with the coin
  m_inf    [hours] informative headlines (any coin or none)
  m_emb    [hours, 16] sum of the PCA-16 projections of the informative headlines counted at the hour
  pca_mean, pca_comp  the PCA (fitted on informative headlines available 2020-01-01 .. 2021-12-31, frozen)
The PCA is fitted on development headlines only; if a frozen PCA file exists it is reused, never refitted.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "crypto_news"))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "headline_quality"))
import guard  # noqa: E402
import news_load as NL  # noqa: E402
import stream as ST  # noqa: E402

ROOT = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
XDIR = os.path.join(ROOT, "xasset")
PCA_FILE = os.path.join(XDIR, "news_pca16.npz")
START = pd.Timestamp("2020-01-01", tz="UTC")
PCA_END = pd.Timestamp("2021-12-31 23:59:59", tz="UTC")
L_MIN, THETA, K = 30, 0.94, 16


def symbols_codes():
    sys.path.insert(0, HERE)
    import hourly as HR
    return [s[:-4] for s in HR.symbols()]


def headlines(until):
    import apply as HQA                                           # headline_quality/apply.py
    if NL.HQ:
        raise SystemExit("run from the original root (all kept headlines; the informative flag comes from hq-1)")
    s, X = ST.stream(L_MIN, until=until)
    s = s[(s["avail"] >= START) & ~(s["dup_sim"] >= THETA)].reset_index(drop=True)
    sc = HQA.scores().set_index("key")["informative"]
    s["informative"] = s["key"].map(sc)
    if s["informative"].isna().any():
        raise SystemExit(f"input_defect: {int(s['informative'].isna().sum())} kept headlines without an hq-1 flag")
    s["informative"] = s["informative"].astype(bool)
    raw = NL.load_all()[["key", "coins"]]
    tags = raw[raw["key"].isin(set(s["key"]))].groupby("key")["coins"].agg(lambda c: frozenset().union(*c))
    s["coins"] = s["key"].map(tags).map(lambda c: c if isinstance(c, frozenset) else frozenset())
    return s, X


def pca(s, X):
    if os.path.exists(PCA_FILE):
        z = np.load(PCA_FILE)
        return z["mean"], z["comp"]
    dev = s[s["informative"] & (s["avail"] <= PCA_END)]
    V = X[dev["row"].values].astype(np.float64)
    mean = V.mean(0)
    _, _, vt = np.linalg.svd(V - mean, full_matrices=False)
    comp = vt[:K]
    os.makedirs(XDIR, exist_ok=True)
    np.savez(PCA_FILE, mean=mean, comp=comp, n=len(V), end=str(PCA_END))
    return mean, comp


def frozen_overlap(out, hours, codes, n_inf, n_all, m_inf, m_emb):
    """Arrays written by an earlier run are frozen at first use (CLAUDE.md rule 4): on their hours the new arrays must
    be the same (counts exactly; embedding sums to 1e-4, for summation order). Otherwise an input_defect, no file."""
    for f in sorted(os.listdir(XDIR)):
        if not (f.startswith("news_") and f.endswith(".npz")) or "pca" in f or os.path.join(XDIR, f) == out:
            continue
        z = np.load(os.path.join(XDIR, f))
        i = hours.get_indexer(pd.to_datetime(z["hours"], utc=True))
        if (i < 0).any() or list(z["coins"]) != list(codes):
            raise SystemExit(f"input_defect: {f} has hours or coins outside the new arrays")
        diff = {a: int((z[a] != v[i]).sum()) for a, v in (("n_inf", n_inf), ("n_all", n_all), ("m_inf", m_inf))}
        emb = float(np.max(np.abs(z["m_emb"].astype(np.float64) - m_emb[i]))) if len(i) else 0.0
        if any(diff.values()) or emb > 1e-4:
            raise SystemExit(f"input_defect: arrays frozen in {f} would change: {diff}, embedding max diff {emb:.2g}")
        print(f"frozen overlap with {f}: {len(i)} hours unchanged (embedding max diff {emb:.2g})")


def main():
    end = guard.allowed_end()
    s, X = headlines(end)
    mean, comp = pca(s, X)
    codes = symbols_codes()
    hours = pd.date_range(START + pd.Timedelta("1h"), end.floor("h"), freq="h")
    dec = s["avail"].dt.ceil("h")
    idx = hours.get_indexer(dec)
    ok = idx >= 0
    if (~ok).sum() > (dec > hours[-1]).sum():
        raise SystemExit("input_defect: headlines outside the hourly grid")
    s, idx = s[ok].reset_index(drop=True), idx[ok]
    col = {c: j for j, c in enumerate(codes)}
    n_inf = np.zeros((len(hours), len(codes)), np.float32)
    n_all = np.zeros_like(n_inf)
    for i, (cs, inf) in enumerate(zip(s["coins"], s["informative"])):
        for c in cs:
            j = col.get(c)
            if j is not None:
                n_all[idx[i], j] += 1
                if inf:
                    n_inf[idx[i], j] += 1
    m_inf = np.bincount(idx[s["informative"].values], minlength=len(hours)).astype(np.float32)
    P = (X[s.loc[s["informative"], "row"].values].astype(np.float64) - mean) @ comp.T
    m_emb = np.zeros((len(hours), K))
    np.add.at(m_emb, idx[s["informative"].values], P)
    out = os.path.join(XDIR, f"news_{end.strftime('%Y%m%d')}.npz")
    frozen_overlap(out, hours, codes, n_inf, n_all, m_inf, m_emb)
    np.savez(out, hours=hours.values.astype("datetime64[ns]").astype(np.int64), coins=np.array(codes), n_inf=n_inf,
             n_all=n_all, m_inf=m_inf, m_emb=m_emb.astype(np.float32), pca_mean=mean, pca_comp=comp)
    summ = {"file": out, "headlines": int(len(s)), "informative": int(s["informative"].sum()),
            "tagged_universe": int(n_all.sum()), "informative_tagged_universe": int(n_inf.sum()),
            "hours": int(len(hours)), "by_year_informative": {int(y): int(v) for y, v in
                                                              s[s["informative"]].groupby(s["avail"].dt.year).size().items()}}
    json.dump(summ, open(out.replace(".npz", ".json"), "w"), indent=1)
    print(json.dumps(summ))


if __name__ == "__main__":
    main()
