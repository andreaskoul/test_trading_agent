"""xa-2 news runs: content inspection (CLAUDE.md rule 11), outputs opened next to their sources.

    CRYPTO_DATA=/home/user/crypto_data_hq CRYPTO_READ_LOCK=reports/research/xasset2/OPEN_WINDOW.json \\
        XA2_DATA=/home/user/crypto_data python3 -I -W ignore research/xasset2/inspect_news2.py <run>

<run> is a folder of <XA2_DATA>/xasset2/news/, e.g. 20200101_20241231 or 20200101_20241231_nocc.
1. Manifest: every file equals its sha256; the placement counts; coins without a vocabulary code or a headline.
2. Per-coin blocks against their headlines. Sampled coin-hours (seeded) at which the coin has a kept headline in the
   24 h before t. The coin's kept headlines of those 24 h are listed (availability, archive, title). The block's means
   and variances of the UMAP-10 coordinates (half-lives 1 h, 6 h, 24 h) and its echo shares (1 h, 6 h) are recomputed
   from the coin's headlines of the 30 days before t by a separate implementation: direct weights
   2^-((t - a) / half-life) over headlines available at or before t, no code from features.py. The coordinates come
   from the frozen map in the run's calendar-month batches (dev_reduce.place, as news2.py places them).
3. The market block (market_A2_umap10) at sampled hours, recomputed in the same way from every kept headline.
4. Failure control: each sampled row is recomputed again with the first kept headline after t added (the coin's own
   for coin rows); that value must differ from the stored one, so the comparison in 2 and 3 can fail.
Writes reports/research/xasset2/INSPECT_NEWS_<run>.md. Exits 1 if any stored value differs from its recomputation
(rtol 1e-4, atol 1e-5; the blocks are float32) or a failure control matches.
"""
import hashlib
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import news2 as NW  # noqa: E402  (puts research/crypto_news on the path)
import dev_reduce as DR  # noqa: E402
import stream as STR  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research", "xasset2")
HALF_H = {"1h": 1.0, "6h": 6.0, "24h": 24.0}
DIM = 10
N_COIN, N_MARKET = 8, 3
RTOL, ATOL = 1e-4, 1e-5


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def recompute(t, avail, Z, dup=None):
    """Means and variances of Z at t from rows available at or before t (weights 2^-((t - a)/h)); echo shares of dup."""
    a_ns = pd.DatetimeIndex(avail).as_unit("ns").asi8
    age_h = (pd.Timestamp(t).as_unit("ns").value - a_ns) / 3.6e12
    use = age_h >= 0
    out = {}
    for h, hh in HALF_H.items():
        w = 2.0 ** (-age_h[use] / hh)
        if Z is not None:
            m = (w[:, None] * Z[use]).sum(0) / w.sum()
            v = (w[:, None] * Z[use] ** 2).sum(0) / w.sum() - m ** 2
            for j in range(DIM):
                out[f"m{h}_{j}"], out[f"v{h}_{j}"] = m[j], v[j]
        if dup is not None and h in ("1h", "6h"):
            out[f"echo_{h}"] = float((w * dup[use]).sum() / w.sum())
    return out


def compare(stored, rec):
    bad = [c for c, v in rec.items() if not np.isclose(stored[c], v, rtol=RTOL, atol=ATOL)]
    return bad


def main():
    run = sys.argv[1]
    folder = os.path.join(NW.XA2, "news", run)
    man = json.load(open(os.path.join(folder, "manifest.json")))
    out = [f"# xa-2 news run {run}: content inspection", "",
           f"Written by `research/xasset2/inspect_news2.py`. Each section opens the run's outputs next to their "
           f"sources. Run window {man['start']} .. {man['end']}; archives {man['archives'] or 'all (union)'}.", ""]
    fails = []
    # 1. manifest
    diff = [f for f, h in man["files"].items() if sha256(os.path.join(folder, f)) != h]
    fails += [f"file {f} differs from the manifest" for f in diff]
    rec = man["coins"]
    out += ["## 1. Manifest", "",
            f"* Files equal to their sha256: {len(man['files']) - len(diff)} of {len(man['files'])}.",
            f"* Placement counts (must be 0): {man['unplaced']}; A3: {man['a3_state']}.",
            f"* Headlines in the stream: {man['headlines']:,}; kept (near duplicates removed): {man['kept']:,}.",
            f"* Coins: {len(rec['coins'])}; without a code in the typed vocabulary: {len(rec['unmatched'])} "
            f"({', '.join(rec['unmatched'][:20])}{' …' if len(rec['unmatched']) > 20 else ''}); without a kept "
            f"headline: {len(rec['no_headlines'])}.", ""]
    top = sorted(rec["coins"].items(), key=lambda kv: -kv[1]["kept"])[:10]
    out += ["Most covered coins (kept headlines, universe hours): " +
            ", ".join(f"{v['code']} {v['kept']:,} / {v['hours']:,} h" for _, v in top), ""]
    # the stream and tags exactly as news2.py builds them
    end = pd.Timestamp(man["end"])
    end = end.tz_localize("UTC") if end.tzinfo is None else end
    arch = man["archives"]
    st, X = STR.stream(NW.L_MIN, until=end, archives=arch)
    st = st.reset_index(drop=True)
    raw = NW.raw_rows(arch)
    st["coins"], _ = NW.tags_from(raw[["key", "archive", "coins"]], st)
    keep = st[st["dup_sim"] < NW.THETA].reset_index(drop=True)
    if len(st) != man["headlines"] or len(keep) != man["kept"]:
        fails.append(f"rebuilt stream {len(st)} / kept {len(keep)} differs from the manifest")
    umap = DR.load("umap10")
    coin = pd.read_parquet(os.path.join(folder, "coin_umap10.parquet"))
    market = pd.read_parquet(os.path.join(folder, "market_A2_umap10.parquet"))
    rng = np.random.default_rng(20261210)
    placed = {}

    def coords(rows_keep):
        """Coordinates of keep rows (positions = labels), placed in the run's month batches: all kept headlines of a
        month in one batch, in stream order, as dev_reduce.place does for news2.py."""
        months = sorted(set(keep["avail"].iloc[rows_keep].dt.strftime("%Y-%m")))
        need = [m for m in months if m not in placed]
        if need:
            sel = keep[keep["avail"].dt.strftime("%Y-%m").isin(need)]
            Z = DR.place(umap, sel, X)
            mon = sel["avail"].dt.strftime("%Y-%m").values
            for m in need:
                ix = np.where(mon == m)[0]
                placed[m] = pd.DataFrame(Z[ix], index=sel.index[ix])
        return pd.concat([placed[m] for m in months]).loc[rows_keep].values

    # 2. coin rows
    out += ["## 2. Per-coin blocks against the coin's headlines", "",
            "Each row: the coin, t, the coin's kept headlines of the 24 h before t, and the stored block against the "
            "recomputation (columns m·, v· of the three half-lives and echo·; 62 values).", ""]
    kc = keep["coins"].values
    sc = st["coins"].values
    found, tries = 0, 0
    while found < N_COIN and tries < 20000:
        tries += 1
        r = coin.iloc[int(rng.integers(len(coin)))]
        t, sym = pd.Timestamp(r["t"]), r["symbol"]
        code = rec["coins"][sym]["code"]
        ink = np.array([code in c for c in kc])
        a = keep["avail"][ink]
        if not ((a > t - pd.Timedelta("24h")) & (a <= t)).any():
            continue
        found += 1
        w30 = ink & (keep["avail"] > t - pd.Timedelta("30D")).values & (keep["avail"] <= t).values
        rows = np.where(w30)[0]
        Z = coords(rows)
        ins = np.array([code in c for c in sc]) & (st["avail"] > t - pd.Timedelta("30D")).values & \
            (st["avail"] <= t).values
        dup = (st["dup_sim"].values[ins] >= NW.THETA).astype(float)
        mine = recompute(t, keep["avail"].iloc[rows].reset_index(drop=True), Z)
        mine.update({k: v for k, v in recompute(t, st["avail"][ins].reset_index(drop=True), None, dup).items()})
        bad = compare(r, mine)
        fails += [f"{sym} {t}: {c} stored {r[c]:.6g} recomputed {mine[c]:.6g}" for c in bad]
        # failure control: the coin's next kept headline after t added
        nxt = np.where(ink & (keep["avail"] > t).values)[0]
        ctl = "no later headline"
        if len(nxt):
            rows2 = np.append(rows, nxt[0])
            Z2 = coords(rows2)
            later = keep["avail"].iloc[rows2].reset_index(drop=True)
            later.iloc[-1] = t                                        # read as if it were available at t
            m2 = recompute(t, later, Z2)
            same = not compare(r, m2)
            ctl = f"next headline added ({keep['avail'].iloc[nxt[0]]:%Y-%m-%d %H:%M}): " + \
                  ("MATCHES (control failed)" if same else "differs (control ok)")
            if same:
                fails.append(f"{sym} {t}: failure control matched")
        h24 = np.where(ink & (keep["avail"] > t - pd.Timedelta("24h")).values & (keep["avail"] <= t).values)[0]
        out.append(f"* **{sym} at {t:%Y-%m-%d %H:%M}** — {len(h24)} kept headline(s) in the 24 h before t; "
                   f"{len(rows)} in 30 days. Stored vs recomputed: {62 - len(bad)} of 62 equal "
                   f"(m24h_0 {r['m24h_0']:.5g} / {mine['m24h_0']:.5g}; echo_6h {r['echo_6h']:.4g} / "
                   f"{mine['echo_6h']:.4g}). Control: {ctl}.")
        for i in h24[-5:]:
            out.append(f"  * {keep['avail'].iloc[i]:%Y-%m-%d %H:%M} · {keep['archive'].iloc[i]} · "
                       f"{keep['title'].iloc[i][:110]}")
    out.append("")
    if found < N_COIN:
        fails.append(f"only {found} coin rows with news found in {tries} draws")
    # 3. market rows
    out += ["## 3. Market block (market_A2_umap10) against every kept headline", ""]
    # The EW means hold their last value when no headline arrives, so market values are finite in every hour; an hour
    # whose 30 days hold no kept headline must be uncovered (flag 0: the model zeroes its news blocks, A2 item 2).
    # Rows are drawn among hours with a kept headline in the 24 h before t, as for the coins. (Development coverage was
    # complete; the first test-window inspection, 2026-12-12, drew an hour with none and stopped.)
    av = np.sort(keep["avail"].values.astype("datetime64[ns]"))
    tt = market.index.values.astype("datetime64[ns]")
    n30 = np.searchsorted(av, tt, side="right") - np.searchsorted(av, tt - np.timedelta64(30, "D"), side="right")
    n24 = np.searchsorted(av, tt, side="right") - np.searchsorted(av, tt - np.timedelta64(24, "h"), side="right")
    cov_f = pd.read_parquet(os.path.join(folder, "covered.parquet"))["covered"].reindex(market.index).fillna(0).values
    stale = int(((n30 == 0) & (cov_f > 0)).sum())
    out += [f"Covered hours without a kept headline in the 30 days before t: {stale} (must be 0). Hours without one: "
            f"{int((n30 == 0).sum()):,} of {len(tt):,}, all uncovered.", ""]
    if stale:
        fails.append(f"{stale} covered hours have no kept headline in their 30 days")
    mk = market[(n24 > 0) & np.isfinite(market["m24h_0"].values)]
    for _ in range(N_MARKET):
        t = pd.Timestamp(mk.index[int(rng.integers(len(mk)))])
        r = mk.loc[t]
        rows = np.where((keep["avail"] > t - pd.Timedelta("30D")).values & (keep["avail"] <= t).values)[0]
        Z = coords(rows)
        ins = (st["avail"] > t - pd.Timedelta("30D")).values & (st["avail"] <= t).values
        mine = recompute(t, keep["avail"].iloc[rows].reset_index(drop=True), Z)
        mine.update(recompute(t, st["avail"][ins].reset_index(drop=True), None,
                              (st["dup_sim"].values[ins] >= NW.THETA).astype(float)))
        cols = [c for c in mine if c in r.index]
        bad = compare(r[cols], {c: mine[c] for c in cols})
        fails += [f"market {t}: {c} stored {r[c]:.6g} recomputed {mine[c]:.6g}" for c in bad]
        nxt = np.where((keep["avail"] > t).values)[0][0]
        rows2 = np.append(rows, nxt)
        later = keep["avail"].iloc[rows2].reset_index(drop=True)
        later.iloc[-1] = t
        m2 = recompute(t, later, coords(rows2))
        cc = [c for c in cols if c in m2]                               # the control recomputes means/variances
        same = not compare(r[cc], {c: m2[c] for c in cc})
        if same:
            fails.append(f"market {t}: failure control matched")
        n24 = int(((keep["avail"] > t - pd.Timedelta("24h")) & (keep["avail"] <= t)).sum())
        out.append(f"* {t:%Y-%m-%d %H:%M}: {n24} kept headlines in 24 h; stored vs recomputed {len(cols) - len(bad)} "
                   f"of {len(cols)} equal; control (next headline added): "
                   f"{'MATCHES (control failed)' if same else 'differs (control ok)'}.")
    out += ["", f"RESULT {'PASS' if not fails else 'FAIL'}" + ("" if not fails else ": " + "; ".join(fails[:20]))]
    path = os.path.join(REP, f"INSPECT_NEWS_{run}.md")
    with open(path, "w") as f:
        f.write("\n".join(out) + "\n")
    print("\n".join(out[-3:]))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
