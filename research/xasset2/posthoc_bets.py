"""EXPLORATORY, after the xa-1, xa-2 and cn-1 reads (owner, 2027-01-02: "present oos testing results with frequent bets
and how to find most successful coinflips to increase leverage on those"). Not registered, no verdict, N unchanged at 97.
The rules below were committed before any number was computed. Nothing is refitted except the chooser of rule R5.

Question: among frequent bets, can the better ones be told apart BEFORE the outcome, well enough to pay costs and carry
leverage? Everything that is chosen is chosen on the FIND span and scored on the later TEST span.

Coins (30 most traded per month, point in time; Binance spot):
* FIND = 2022-24, forecasts of dev2_preds.npz (annual refits); TEST = 2025-01 - 2026-11, forecasts of the locked xa-2 read
  (quarterly refits). Both are forecasts of rows after the training span. FIND picked the network's size, so its
  FIND figures are slightly flattered. TEST was read by xa-2, so it is out of sample but not unseen by the programme.
* One bet = one coin over one window of H = 1, 4 or 24 h (windows do not overlap), against the equal-weight basket.
  Score F = mean of the three models' (D-P, ridge, gbm) forecasts, each standardised across the coins at that time.
  Side = sign(F). Gross = side x (coin return - basket return). Win = gross > 0.
* Cost of a bet opened and closed: 14 bp (7 bp per side, xa-2's h_L). Funding and borrow are not modelled.
Rules (thresholds from FIND only): R0 every bet; R1 top 10% of |F|; R2 top 1% of |F|; R3 R1 and all three models agree;
R4 the 10 coins with the best FIND win rate (>= 300 bets); R5 a chooser (LightGBM, fixed settings) trained on FIND to
predict a bet's gross, top 10% of its out-of-fold score in FIND (folds = the three years); R6 the same, top 1%.
Statistics: mean per decision time, Newey-West t with lag 5; win rate with a standard error from the same per-time means.
Books: gross exposure 1, basket-neutral, equal weights over a rule's bets, or R5 sized by max(score,0)/forecast variance
("sized by edge"); 7 bp x |change of weights|. Leverage = half of FIND's mean/variance, between 0 and 3, applied to TEST.

BTC (Binance spot): benchmark ridge M of the cn-1 read, 15 min, 1 h and 4 h, windows that do not overlap. Thresholds from
2022, scored on 2023-24. Side = sign(forecast); cost 10 bp per bet (cn-1's 5 bp per side). Rules R0, R1, R2 only.

Checks that must pass or nothing is written: the xa-2 book of D-P at 4 h and 24 h recomputed here equals DEV2.json and
READ2_test.json; BTC rows equal the read's; a planted score (the outcome itself) wins 100%; a shuffled score wins 50%.
Run: python3 -W ignore research/xasset2/posthoc_bets.py extract | btc | run  (extract needs XA2_LOCK=reports/research/xasset2/LOCK.json, the
committed lock under which the TEST span was read; btc needs CRYPTO_READ_LOCK=reports/research/crypto_news/LOCK.json)
"""
import json
import os
import pickle
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research", "xasset2")
DATA = os.path.join(os.environ.get("CRYPTO_DATA", "/home/user/crypto_data"), "xasset2")
CACHE = os.path.join(DATA, "posthoc_bets")
TEST_DIR = os.path.join(DATA, "read2_test_a196a52885f9")
MODELS = ("D-P", "ridge", "gbm")
HZ = (1, 4, 24)
COST = 14.0
COST_BTC = 10.0


def extract():
    sys.path.insert(0, HERE)
    sys.path.insert(1, os.path.join(os.path.dirname(HERE), "xasset"))
    import panel2 as P2
    import study as SX
    import study2 as S2
    uni, _ = P2.load_universe()
    start = pd.Timestamp(min(uni) + "-01", tz="UTC")
    P = P2.build(str(start.date()), "2026-11-30")
    f, dec = P["f"], P["dec"]
    k, j = np.nonzero(P["elig"] & f["feat_ok"] & (dec >= start)[:, None])
    D = {"k": k, "j": j, "dec": dec[k], "sig30": f["sig30"][k, j]}
    S = f["S"]
    for H in HZ:
        D[f"ok{H}"], D[f"R{H}"] = P["tg"][H]["ok"][k, j], P["tg"][H]["R"][k, j]
    syms = np.asarray(P["syms"])
    del P, f
    z = np.load(os.path.join(DATA, "dev2_preds.npz"))
    spans = {"find": (z["idx"], {m: {c: z[f"{m}__{c}"] for c in [f"ret{H}" for H in HZ] + [f"vol{H}" for H in HZ]}
                                 for m in MODELS})}
    parts = []
    for fn in sorted(os.listdir(TEST_DIR)):
        idx, out, _ = pickle.load(open(os.path.join(TEST_DIR, fn), "rb"))
        parts.append((idx, {m: out[m] for m in MODELS}))
    spans["test"] = S2.concat_preds(parts)
    rec = {"find": json.load(open(os.path.join(REP, "DEV2.json"))), "test": json.load(open(os.path.join(REP, "READ2_test.json")))}
    os.makedirs(CACHE, exist_ok=True)
    checks = {}
    for name, (idx, pr) in spans.items():
        for H in (4, 24):
            per = SX.periods(D, idx, pr["D-P"][f"ret{H}"], H, SX.rebalance_k(D, idx, H))
            got = SX.book_stats(per)["hL"]["mean_net"]
            want = rec[name]["primary"][f"P-ret-{H}"]["book"]["hL"]["mean_net"]
            checks[f"{name} P-ret-{H}"] = [got, want]
            if not np.isclose(got, want, rtol=1e-9, atol=1e-12):
                raise SystemExit(f"{name} P-ret-{H}: {got} here, {want} in the record")
        for H in HZ:
            ks = set(SX.rebalance_k(D, idx, H))
            m = D[f"ok{H}"][idx] & np.isin(D["k"][idx], list(ks))
            r = idx[m]
            df = pd.DataFrame({"t": pd.DatetimeIndex(D["dec"][r]), "k": D["k"][r], "coin": syms[D["j"][r]],
                               "r": np.expm1(D[f"R{H}"][r]) * 1e4, "sig30": D["sig30"][r]})
            for a in MODELS:
                df[a] = pr[a][f"ret{H}"][m].astype(float)
            df["vol"] = pr["D-P"][f"vol{H}"][m]
            for c in range(S.shape[1]):
                df[f"S{c}"] = S[D["k"][r], c]
            df.to_parquet(os.path.join(CACHE, f"{name}_{H}.parquet"))
            print(name, H, len(df), str(df.t.min()), str(df.t.max()), flush=True)
    json.dump(checks, open(os.path.join(CACHE, "checks.json"), "w"))
    print("book checks", checks)


def btc():
    lab = os.path.join(os.path.dirname(HERE), "crypto_news")
    sys.path.insert(0, lab)
    import build as BD
    import market as MK
    import read as RD
    cfg = RD.MODES["validation"]
    J = json.load(open(os.path.join(RD.REP, "POSTHOC_direction.json")))["bench_M"]
    M, Y = BD.build_market("BTCUSDT", cfg["start"], cfg["last"])
    fc = RD.Forecasts.__new__(RD.Forecasts)
    fc.dir = os.path.join(RD.NL.ROOT, "feat", "read_validation_c841f29c03e0")
    win = (M.index > RD.ts(cfg["first"])) & (M.index <= RD.ts(cfg["last"]))
    os.makedirs(CACHE, exist_ok=True)
    for H in ("15m", "1h", "4h"):
        o, n = J[f"{H}|M|ridge"], MK.HORIZONS[H]
        f = pd.read_pickle(fc.path(("btc", H, "M", "BENCH", "ridge", RD.hp_of(o["hp"]), 0))).values
        y = Y[H][0].values
        rows = win & np.isfinite(y) & np.isfinite(f)
        nz = y[rows] != 0
        hit = float(((y[rows] > 0) == (f[rows] > 0))[nz].mean())
        if int(rows.sum()) != o["n"] or not np.isclose(hit, o["hit"]):
            raise SystemExit(f"BTC {H}: {rows.sum()} rows, hit {hit}; the record has {o['n']}, {o['hit']}")
        g = np.flatnonzero(rows & (np.arange(len(y)) % n == 0))
        pd.DataFrame({"t": M.index[g], "F": f[g], "r": np.expm1(y[g]) * 1e4}).to_parquet(
            os.path.join(CACHE, f"btc_{H}.parquet"))
        print("btc", H, len(g), hit, flush=True)


def nw(x, lag=5):
    x = np.asarray(x, float)
    e, n = x - x.mean(), len(x)
    v = e @ e / n + sum(2 * (1 - l / (lag + 1)) * (e[l:] @ e[:-l]) / n for l in range(1, min(lag, n - 1) + 1))
    se = float(np.sqrt(max(v, 0) / n))
    return float(x.mean()), se, float(x.mean() / se) if se > 0 else float("nan")


def score(b, cost):
    """Figures of a set of bets (columns t, g in bp)."""
    if b.t.nunique() < 30:
        return {"bets": int(len(b)), "times": int(b.t.nunique())}
    w = (b.g > 0).astype(float)
    per = b.assign(w=w).groupby("t")[["g", "w"]].mean()
    m, se, t = nw(per.g)
    return {"bets": int(len(b)), "times": int(len(per)), "win": float(w.mean()), "win_time": float(per.w.mean()),
            "win_se": nw(per.w)[1], "gross_bet": float(b.g.mean()), "gross": m, "gross_se": se, "gross_t": t,
            "net": m - cost, "net_t": (m - cost) / se, "move": float(b.g.abs().mean()),
            "break_even_win": float(0.5 + cost / (2 * b.g.abs().mean())), "break_even_side": m / 2}


def prepare(df):
    g = df.groupby("t")
    for a in MODELS:
        df[f"z_{a}"] = (df[a] - g[a].transform("mean")) / g[a].transform("std")
    df["F"] = df[[f"z_{a}" for a in MODELS]].mean(axis=1)
    return bets(df)


def bets(df):
    df["side"] = np.sign(df.F)
    df["x"] = df.r - df.groupby("t")["r"].transform("mean")
    df["g"] = df.side * df.x
    df["abs"] = df.F.abs()
    return df


def chooser_x(df, H):
    X = pd.DataFrame({"abs": df["abs"], "side": df.side, "vol": np.log(df.vol), "sig30": np.log(df.sig30),
                      "ratio": np.log(df.vol / (H * df.sig30)), "hour": df.t.dt.hour, "dow": df.t.dt.dayofweek,
                      "major": df.coin.isin(["BTCUSDT", "ETHUSDT"]).astype(int)})
    for a in MODELS:
        X[f"s_{a}"] = df.side * df[f"z_{a}"]
    for c in [c for c in df if c.startswith("S") and c[1:].isdigit()]:
        X[c] = df[c]
    return X


def chooser(fi, te, H):
    import lightgbm as lgb
    par = dict(objective="regression", learning_rate=0.03, num_leaves=8, min_data_in_leaf=max(200, len(fi) // 200),
               feature_fraction=0.7, bagging_fraction=0.7, bagging_freq=1, seed=0, num_threads=4, verbose=-1,
               deterministic=True)
    cap = fi.g.abs().quantile(0.99)
    X, y, yr = chooser_x(fi, H), fi.g.clip(-cap, cap), fi.t.dt.year.values
    oof = np.zeros(len(fi))
    for v in np.unique(yr):
        oof[yr == v] = lgb.train(par, lgb.Dataset(X[yr != v], y[yr != v]), 200).predict(X[yr == v])
    return oof, lgb.train(par, lgb.Dataset(X, y), 200).predict(chooser_x(te, H))


def book(df, take, H, size=None):
    """Per decision time: gross 1, basket-neutral. Returns net and gross series in fractions."""
    d = df.assign(w=np.where(take, df.side * (1.0 if size is None else size), 0.0))
    d["w"] -= d.groupby("t")["w"].transform("mean")
    s = d.w.abs().groupby(d.t).transform("sum")
    d["w"] = np.where(s > 1e-12, d.w / s.where(s > 1e-12, 1), 0.0)
    W = d.pivot(index="t", columns="coin", values="w").fillna(0.0)
    turn = W.diff().abs().sum(axis=1)
    turn.iloc[0] = W.iloc[0].abs().sum()
    gross = (d.w * d.r).groupby(d.t).sum() / 1e4
    return gross - 0.0007 * turn, gross, turn


def book_stats(net, H, lev=1.0):
    x, n = lev * np.asarray(net, float), 24 * 365 / H
    eq = np.cumprod(np.maximum(1 + x, 0))
    return {"lev": float(lev), "ret_year": float(x.mean() * n), "vol_year": float(x.std() * np.sqrt(n)),
            "sharpe": float(x.mean() / x.std() * np.sqrt(n)) if x.std() > 0 else None, "t": nw(x)[2] if x.std() > 0 else None,
            "end_of_1": float(eq[-1]), "max_dd": float((1 - eq / np.maximum.accumulate(np.r_[1.0, eq])[1:]).max())}


def run():
    rng = np.random.default_rng(0)
    out = {"note": "EXPLORATORY, not registered; rules in research/xasset2/posthoc_bets.py", "cost_bp": COST, "cost_btc_bp": COST_BTC,
           "book_checks": json.load(open(os.path.join(CACHE, "checks.json"))), "coins": {}, "btc": {}}
    for H in HZ:
        fi, te = (prepare(pd.read_parquet(os.path.join(CACHE, f"{s}_{H}.parquet"))) for s in ("find", "test"))
        assert fi.t.max() < te.t.min() and not fi.F.isna().any() and not te.F.isna().any()
        planted, shuffled = te.copy(), te.copy()
        planted["F"], shuffled["F"] = planted.r - planted.groupby("t")["r"].transform("mean"), rng.normal(size=len(te))
        pw, sw = score(bets(planted), COST)["win"], score(bets(shuffled), COST)
        if pw < 0.999 or abs(sw["win"] - 0.5) > 0.01:
            raise SystemExit(f"control failed at {H} h: planted {pw}, shuffled {sw['win']}")
        oof, ps = chooser(fi, te, H)
        q = {"R1": fi["abs"].quantile(.9), "R2": fi["abs"].quantile(.99), "R5": np.quantile(oof, .9), "R6": np.quantile(oof, .99)}
        cw = fi.assign(w=fi.g > 0).groupby("coin")["w"].agg(["mean", "size"])
        top = list(cw[cw["size"] >= 300].sort_values("mean", ascending=False).index[:10])
        masks = {}
        for nm, d, s in (("find", fi, oof), ("test", te, ps)):
            z = d[[f"z_{a}" for a in MODELS]].values
            same = (np.sign(z) == d.side.values[:, None]).all(axis=1)
            masks[nm] = {"R0": np.ones(len(d), bool), "R1": (d["abs"] >= q["R1"]).values, "R2": (d["abs"] >= q["R2"]).values,
                         "R3": (d["abs"] >= q["R1"]).values & same, "R4": d.coin.isin(top).values,
                         "R5": s >= q["R5"], "R6": s >= q["R6"]}
        o = {"rules": {}, "deciles": {}, "years": {}, "books": {}, "top_coins": top, "controls": {"planted_win": pw, "shuffled": sw}}
        edges = fi["abs"].quantile(np.arange(.1, 1, .1)).values
        for nm, d in (("find", fi), ("test", te)):
            o["rules"][nm] = {r: score(d[m], COST) for r, m in masks[nm].items()}
            b = np.searchsorted(edges, d["abs"].values, side="right")
            o["deciles"][nm] = [score(d[b == i], COST) for i in range(10)]
            o["years"].update({f"{r} {y}": score(d[masks[nm][r] & (d.t.dt.year == y).values], COST)
                               for r in ("R0", "R1", "R5") for y in sorted(d.t.dt.year.unique())})
        sized = {"find": np.maximum(oof, 0) / fi.vol.values, "test": np.maximum(ps, 0) / te.vol.values}
        for lab, r, sz in [(r, r, False) for r in ("R0", "R1", "R3", "R5")] + [("sized by edge", "R0", True)]:
            a = {nm: book(d, masks[nm][r], H, sized[nm] if sz else None) for nm, d in (("find", fi), ("test", te))}
            n = np.asarray(a["find"][0])
            lev = float(np.clip(0.5 * n.mean() / n.var(), 0, 3)) if n.var() > 0 else 0.0
            o["books"][lab] = {"find": book_stats(a["find"][0], H), "find_gross": book_stats(a["find"][1], H),
                               "test": book_stats(a["test"][0], H), "test_gross": book_stats(a["test"][1], H),
                               "turnover_test": float(a["test"][2].mean()), "half_kelly_from_find": lev,
                               "test_at_half_kelly": book_stats(a["test"][0], H, lev), "test_at_3x": book_stats(a["test"][0], H, 3.0)}
        out["coins"][str(H)] = o
        print("coins", H, "done", flush=True)
    for H in ("15m", "1h", "4h"):
        d = pd.read_parquet(os.path.join(CACHE, f"btc_{H}.parquet"))
        d["g"], d["abs"] = np.sign(d.F) * d.r, d.F.abs()
        y = d.t.dt.year
        q = d["abs"][y == 2022].quantile([0, .9, .99]).values
        out["btc"][H] = {nm: {r: score(d[m & (d["abs"] >= c)], COST_BTC) for r, c in zip(("R0", "R1", "R2"), q * [0, 1, 1])}
                         for nm, m in (("find", y == 2022), ("test", y > 2022))}
    json.dump(out, open(os.path.join(REP, "POSTHOC_bets.json"), "w"), indent=1)
    print("written")


def extra():
    """Added AFTER the results of run() were seen (2027-01-02), to explain them; descriptive only. TEST bets of R1: average
    win and loss, share of long bets, and the years of data at which the same net edge would reach t = 2."""
    out = {}
    def line(b, cost, years):
        a = score(b, cost)
        net, t = a["net"], a["net_t"]
        return {"avg_win": float(b.g[b.g > 0].mean()), "avg_loss": float(-b.g[b.g < 0].mean()), "long_share": float((b.side > 0).mean()),
                "bets_per_week": len(b) / (years * 365.25 / 7), "years_to_t2": float(years * (2 / t) ** 2) if net > 0 else None}
    for H in HZ:
        fi, te = (prepare(pd.read_parquet(os.path.join(CACHE, f"{s}_{H}.parquet"))) for s in ("find", "test"))
        out[f"coins {H}h"] = line(te[te["abs"] >= fi["abs"].quantile(.9)], COST, 699 / 365.25)
    for H in ("15m", "1h", "4h"):
        d = pd.read_parquet(os.path.join(CACHE, f"btc_{H}.parquet"))
        d["side"] = np.sign(d.F)
        d["g"], y = d.side * d.r, d.t.dt.year
        out[f"BTC {H}"] = line(d[(y > 2022) & (d.F.abs() >= d.F.abs()[y == 2022].quantile(.9))], COST_BTC, 2.0)
    json.dump(out, open(os.path.join(REP, "POSTHOC_bets_extra.json"), "w"), indent=1)
    for k, v in out.items():
        print(k, {a: round(b, 2) if b is not None else None for a, b in v.items()})


def note():
    o = json.load(open(os.path.join(REP, "POSTHOC_bets.json")))
    x = json.load(open(os.path.join(REP, "POSTHOC_bets_extra.json")))
    names = {"R0": "every bet", "R1": "top 10% by confidence", "R2": "top 1% by confidence", "R3": "top 10%, all 3 models agree",
             "R4": "10 coins with the best past win rate", "R5": "learned chooser, top 10%", "R6": "learned chooser, top 1%"}
    L = ["# Frequent bets out of sample: can the better coinflips be found in advance? (EXPLORATORY)", "",
         "Written by `research/xasset2/posthoc_bets.py note` from `POSTHOC_bets.json` and `POSTHOC_bets_extra.json`. Not registered, no "
         "verdict, admits nothing; N unchanged at 97. The rules were committed in b90146bc before any figure was computed; the "
         "`extra` figures were added after. Owner's request, 2027-01-02.", "",
         "Coins: 30 most traded, each bet one coin against the basket; chosen on 2022-24, scored on 2025-01 to 2026-11. BTC alone: "
         "thresholds from 2022, scored on 2023-24. Costs 14 bp a bet (coins), 10 bp (BTC). Funding is not modelled. The test span was "
         "already read by xa-2, so it is out of sample but not unseen. t of net: the mean against its Newey-West error; 2 is the usual "
         "minimum for one test, and this note makes about 30.", "",
         "| bet | rule | bets | win rate: found | win rate: later | gross bp | net bp | t of net | pays below (bp per side) |",
         "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for lab, blk in [(f"coins {h} h", o["coins"][h]["rules"]) for h in o["coins"]] + [(f"BTC {h}", o["btc"][h]) for h in o["btc"]]:
        for r, v in blk["test"].items():
            f = blk["find"][r]
            fw = f"{f['win']:.1%}" if "win" in f else "too few"
            L.append(f"| {lab} | {names[r]} | {v['bets']:,} | {fw} | " + (
                f"{v['win']:.1%} | {v['gross']:+.1f} | {v['net']:+.1f} | {v['net_t']:+.1f} | {v['break_even_side']:.1f} |" if "win" in v
                else "too few | | | | |"))
    L += ["", "## Win rate by confidence (coins, later span; tenths cut on 2022-24)", "",
          "| tenth | 1 h | 4 h | 24 h |", "|---:|---:|---:|---:|"]
    L += [f"| {i + 1} | " + " | ".join(f"{o['coins'][h]['deciles']['test'][i]['win']:.1%} ({o['coins'][h]['deciles']['test'][i]['gross_bet']:+.1f} bp)"
                                       for h in ("1", "4", "24")) + " |" for i in range(10)]
    L += ["", "## Leverage (24 h books, gross 1 before leverage, 7 bp per side on changes)", "",
          "| book | Sharpe found | Sharpe later | half-Kelly leverage from 2022-24 | 1 becomes, unlevered | 1 becomes, at that leverage | "
          "worst fall at that leverage |", "|---|---:|---:|---:|---:|---:|---:|"]
    for k, b in o["coins"]["24"]["books"].items():
        h = b["test_at_half_kelly"]
        L.append(f"| {names.get(k, k)} | {b['find']['sharpe']:.2f} | {b['test']['sharpe']:.2f} | {b['half_kelly_from_find']:.2f} | "
                 f"{b['test']['end_of_1']:.2f} | {h['end_of_1']:.2f} | {h['max_dd']:.0%} |")
    L += ["", "Every 1 h and 4 h book lost money after costs in 2022-24, so the rule gave each of them leverage 0.", "",
          "## Why the win rate misleads (top 10% by confidence, later span)", "",
          "| bet | average win bp | average loss bp | long bets | bets a week | years of data for t = 2 at the same net |",
          "|---|---:|---:|---:|---:|---:|"]
    for k, v in x.items():
        L.append(f"| {k} | {v['avg_win']:.1f} | {v['avg_loss']:.1f} | {v['long_share']:.0%} | {v['bets_per_week']:.1f} | "
                 + (f"{v['years_to_t2']:.0f} |" if v["years_to_t2"] else "never: net below 0 |"))
    L += ["", "## Checks", "", "The xa-2 books recomputed here equal DEV2.json and READ2_test.json; the BTC rows and hit rates equal "
          "POSTHOC_direction.json; a planted score won every bet and a shuffled one " +
          ", ".join(f"{o['coins'][h]['controls']['shuffled']['win']:.1%}" for h in ("1", "4", "24")) + " (1, 4, 24 h)."]
    open(os.path.join(REP, "POSTHOC_bets.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    {"extract": extract, "btc": btc, "run": run, "extra": extra, "note": note}[sys.argv[1]]()
