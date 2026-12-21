"""xa-2 §2.4: the programme's news representations, market-wide and per coin, read at each hourly decision time.

    CRYPTO_DATA=/home/user/crypto_data_hq CRYPTO_READ_LOCK=<committed window or lock> XA2_DATA=/home/user/crypto_data \
        python -I research/xasset2/news2.py <start> <end>

Nothing here is new research: every quantity is a crypto-news representation, computed by that study's code.
* Clean stream (H1): run on the clean root only (news_load keeps hq-1's informative titles); stream at L = 30 min,
  near duplicates at theta = 0.94 among informative titles, as in cn-1h.
* Market: build.build_news(0.94, start, end, q95 = cn-1h's DEV_STATE, cadences=("loose",), maps=("umap10", "pca10"),
  with_a1=False) -> 'A2:umap10', 'A2:pca10', 'A3:loose'. With cn-1h's start and end (2020-01-01, 2024-12-31) the A3
  state cache of cn-1h is reused, so the values are cn-1h's.
* Per coin: features.a2 on the coin's kept headlines (the frozen map's coordinates), with the coin's own echo
  (features.echo on its headlines, near duplicates included), and the intensities trailing-z as in build_news.
  A headline is the coin's if the coin's code is among its tags: the union of the archives' typed coin fields over the
  title's rows, a code counting only if it appears in a coin-only field (CryptoPanic, KateLabs, CryptoVision), the
  H1 rule of headline_quality/coins.py. Universe symbols are matched to codes by the registry's typed baseAsset.
* Hourly read: the value on the 15-minute grid at each top of the hour t (information: availability <= t).
Writes <XA2_DATA>/xasset2/news/<start>_<end>/: market_<map>.parquet (A2 per map, A3), coin_<map>.parquet (the
universe's coin-hours only) and manifest.json (sha256 of every file and of the frozen models used).
"""
import hashlib
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CN = os.path.join(os.path.dirname(HERE), "crypto_news")
sys.path.insert(0, HERE)
import window as W  # noqa: E402

sys.path.insert(1, CN)
import build as BD  # noqa: E402
import dev_reduce as DR  # noqa: E402
import features as FE  # noqa: E402
import guard  # noqa: E402
import news_load as NL  # noqa: E402
import state as SA  # noqa: E402
import stream as STR  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
THETA, L_MIN, MAPS = 0.94, 30, ("umap10", "pca10")
XA2 = os.path.join(os.environ.get("XA2_DATA", "/home/user/crypto_data"), "xasset2")


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def tags_from(raw, st):
    """The H1 rule on rows `raw` (key, archive, coins): union of typed coin fields over a title's rows; a code counts
    only if it appears in a coin-only field (any archive but CryptoCompare, whose categories mix topics with tickers)."""
    vocab = frozenset().union(*raw.loc[raw["archive"] != "cryptocompare", "coins"])
    tags = raw[raw["key"].isin(set(st["key"]))].groupby("key")["coins"].agg(lambda s: frozenset().union(*s))
    t = st["key"].map(tags).map(lambda c: frozenset(c) & vocab if isinstance(c, frozenset) else frozenset())
    return t, vocab


def raw_rows(archives=None):
    """Every title of the per-archive loaders (before the informative filter), as headline_quality/coins.py reads
    them; with `archives`, only those archives (the no-CryptoCompare arm uses no CryptoCompare field at all)."""
    parts = [NL.cryptocompare(), NL.cryptovision(), NL.cryptopanic(), NL.katelabs()]
    cols = ["title", "archive", "coins", "published_utc", "available_utc"]
    raw = pd.concat([p[cols] for p in parts], ignore_index=True)
    for c in ("published_utc", "available_utc"):
        raw[c] = pd.to_datetime(raw[c], utc=True).astype("datetime64[ns, UTC]")
    if archives is not None:
        raw = raw[raw["archive"].isin(archives)].reset_index(drop=True)
    raw["key"] = raw["title"].map(NL.key)
    return raw


def hourly(F, hours):
    return F.reindex(hours)


def covered(hours, raw, L_min=L_MIN):
    """PREREG §2.4: a decision time t is covered if at least one archive has a headline (any title: archive presence,
    not content) available on each of the 7 UTC days before t's day. Availability as in the stream."""
    days = pd.DatetimeIndex(STR.availability(raw, L_min)).dropna().floor("D").unique()
    D = hours.floor("D")
    ok = np.ones(len(hours), bool)
    for i in range(1, 8):
        ok &= (D - pd.Timedelta(days=i)).isin(days)
    return pd.Series(ok, index=hours, name="covered")


def coin_frame(st, keep, Z, code, T, hrs):
    """The A2 representation of one coin's headlines at the hours hrs: features.a2 on the coin's kept headlines (Z: the
    frozen map's coordinates of every kept headline, aligned with keep), the coin's own echo (its headlines, near
    duplicates included), intensities trailing-z as in build.build_news."""
    in_st = st["coins"].map(lambda c: code in c).values
    in_keep = keep["coins"].map(lambda c: code in c).values
    ech = FE.echo(st[in_st].reset_index(drop=True), THETA, T)
    A2 = FE.a2(keep[in_keep].reset_index(drop=True), Z[in_keep], T, ech)
    A2 = BD.z_cols(A2, [c for c in A2.columns if c.startswith("n_")])
    return hourly(A2, hrs), int(in_st.sum()), int(in_keep.sum())


def placement(keep, Zs, S, Fl, s0, end, W_days=7, min_nodes=SA.MIN_NODES):
    """PREREG §8 gate inputs (A7 item 3), over the kept headlines available in (s0, end]:
    * per map, those without a finite coordinate under the frozen map (must be 0);
    * those without an A3 assignment although the state in force at their arrival was defined (must be 0): a
      headline arriving in (tau, next tau] is assigned to the state at tau, which is defined when at least
      `min_nodes` kept headlines are available in [tau - W, tau). Counted from the headlines, not from S's columns;
    * for the record, those arriving while the state was undefined (thin news: the representation's own NaN)."""
    a = keep["avail"].values.astype("datetime64[ns]").astype(np.int64)
    win = (a > pd.Timestamp(s0).value) & (a <= pd.Timestamp(end).value)
    out = {m: int((win & ~np.isfinite(Z).all(1)).sum()) for m, Z in Zs.items()}
    taus = pd.DatetimeIndex(S.index).values.astype("datetime64[ns]").astype(np.int64)
    pos = np.searchsorted(taus, a, side="left") - 1                     # taus[pos] < a <= taus[pos + 1]
    lo = np.searchsorted(a, taus - np.int64(W_days * 86400 * 10 ** 9), "left")
    hi = np.searchsorted(a, taus, "left")
    defined_tau = (hi - lo) >= min_nodes
    defined = np.zeros(len(a), bool)
    defined[pos >= 0] = defined_tau[pos[pos >= 0]]
    assigned = np.zeros(len(a), bool)
    if len(Fl):
        assigned[Fl["idx"].values] = True
    out["A3_unassigned_with_state"] = int((win & defined & ~assigned).sum())
    info = {"window_kept": int(win.sum()), "A3_without_state": int((win & ~defined).sum()),
            "A3_assigned_without_state": int((win & ~defined & assigned).sum())}
    return out, info


def unplaced_defects(out):
    """The placement counts that must be 0 and are not (A7 item 3): the run is saved, then fails (CLAUDE.md rule 9)."""
    return {k: v for k, v in out.items() if v != 0}


def main():
    if not NL.HQ:
        raise SystemExit("refused: xa-2's news uses the H1 clean root (CRYPTO_DATA with HQ.json)")
    start, end = sys.argv[1], sys.argv[2]
    end = guard.check(W.check(end))
    arch = sys.argv[sys.argv.index("--archives") + 1].split(",") if "--archives" in sys.argv else None
    if arch is not None and sorted(arch) != ["cryptopanic", "cryptovision"]:
        raise SystemExit("refused: the registered archive subset is CryptoPanic and CryptoVision (D-PN-noCC)")
    last = W.last_month()
    uni = json.load(open(os.path.join(XA2, f"universe_{last}.json")))
    reg = {s["symbol"]: s for s in json.load(open(os.path.join(XA2, "registry", "exchangeInfo.json")))["symbols"]}
    q95 = {c: v["q95_far"] for c, v in
           json.load(open(os.path.join(REPO, "reports", "research", "crypto_news_hq", "DEV_STATE.json"))).items()}
    out = os.path.join(XA2, "news", f"{pd.Timestamp(start):%Y%m%d}_{end:%Y%m%d}" + ("_nocc" if arch else ""))
    os.makedirs(out, exist_ok=True)
    s0 = BD.utc(start)
    hours = pd.date_range(s0.floor("h") + pd.Timedelta("1h"), end.floor("h"), freq="h", tz="UTC")   # t > start
    files = {}
    T = BD.grid(start, end)
    st, X = STR.stream(L_MIN, until=end, archives=arch)
    st = st.reset_index(drop=True)
    keep = st[st["dup_sim"] < THETA].reset_index(drop=True)
    key = BD.tag(THETA, L_MIN, T, keep)
    cache = os.path.join(BD.FEAT, f"state_{key}_loose.pkl")
    print("A3 state cache", cache, "exists" if os.path.exists(cache) else "MISSING", flush=True)
    if "--require-cache" in sys.argv[3:] and not os.path.exists(cache):
        raise SystemExit("refused: the A3 state must be cn-1h's cached run for this window")
    # market: the established builder, unchanged
    news = BD.build_news(THETA, start, end, L_min=L_MIN, q95=q95, cadences=("loose",), maps=MAPS, with_a1=False,
                         archives=arch)
    for k, F in news.items():
        name = "market_" + k.replace(":", "_") + ".parquet"
        hourly(F, hours).to_parquet(os.path.join(out, name))
        files[name] = None
    print("market written:", sorted(news), flush=True)
    # per coin: the same A2 computation on each coin's headlines
    raw = raw_rows(arch)
    cov = covered(hours, raw)
    cov.to_frame().to_parquet(os.path.join(out, "covered.parquet"))
    files["covered.parquet"] = None
    print("covered decision hours:", int(cov.sum()), "of", len(cov), flush=True)
    st["coins"], vocab = tags_from(raw[["key", "archive", "coins"]], st)
    keep = st[st["dup_sim"] < THETA].reset_index(drop=True)
    sym_months = {}
    for m, syms in uni["universe"].items():
        for s in syms:
            sym_months.setdefault(s, []).append(m)
    rec = {"unmatched": [], "no_headlines": [], "coins": {}}
    Zs = {m: DR.place(DR.load(m), keep, X) for m in MAPS}
    frames = {m: [] for m in MAPS}
    for s, ms in sorted(sym_months.items()):
        code = reg[s]["baseAsset"]
        hrs = hours[hours.strftime("%Y-%m").isin(ms)]
        if len(hrs) == 0:
            continue
        if code not in vocab:
            rec["unmatched"].append(s)
        for m in MAPS:
            H, n_st, n_keep = coin_frame(st, keep, Zs[m], code, T, hrs)
            H.insert(0, "symbol", s)
            frames[m].append(H.reset_index(names="t"))
        rec["coins"][s] = {"code": code, "headlines": n_st, "kept": n_keep, "hours": len(hrs)}
        if n_keep == 0:
            rec["no_headlines"].append(s)
        print(s, code, rec["coins"][s], flush=True)
    for m in MAPS:
        name = f"coin_{m}.parquet"
        pd.concat(frames[m], ignore_index=True).to_parquet(os.path.join(out, name))
        files[name] = None
    S3, Fl3 = pd.read_pickle(cache)                                      # the A3 state build_news used (same key)
    unplaced, a3_info = placement(keep, Zs, S3, Fl3, s0, end)
    print("unplaced (must be 0):", unplaced, "| A3:", a3_info, flush=True)
    for name in files:
        files[name] = sha256(os.path.join(out, name))
    models = {m: sha256(os.path.join(DR.MODELS, f"{m}.pkl")) for m in MAPS}
    models["g11_axes"] = sha256(os.path.join(DR.MODELS, "g11_axes.npy"))
    man = {"start": str(start), "end": str(end), "theta": THETA, "L_min": L_MIN, "maps": list(MAPS), "archives": arch,
           "hq": NL.HQ["scores_sha256"], "q95": q95, "models": models, "files": files, "coins": rec,
           "universe": f"universe_{last}.json", "headlines": int(len(st)), "kept": int(len(keep)),
           "unplaced": unplaced, "a3_state": a3_info}
    with open(os.path.join(out, "manifest.json"), "w") as f:
        json.dump(man, f, indent=1, sort_keys=True)
    print("written", out, "| coins", len(rec["coins"]), "unmatched", len(rec["unmatched"]), "without headlines",
          len(rec["no_headlines"]), flush=True)
    bad = unplaced_defects(unplaced)
    if bad:
        print("FAILED (A7 item 3): headlines not placed or not assigned", bad, flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
