"""The locked validation read, 2022-01-01 – 2024-12-31, under revision R3 (PREREG_news_buckets.md §0c, §7, §9, §11).

    CRYPTO_READ_LOCK=reports/research/news_buckets/LOCK.json CRYPTO_DATA=~/crypto_data \
        python -I research/news_buckets/read_buckets.py
    CRYPTO_DATA=~/crypto_data python -I research/news_buckets/read_buckets.py --dry OUTDIR
The dry run reads no validation data: on the development build only, it refits on 2020-04 – 2020-12, scores 2021 and
writes the same records to OUTDIR (no lock, no commit), for inspection of the code path (CLAUDE.md rule 11).

Refuses unless LOCK.json is committed and the code, the plan and both frozen development model files match the hashes
it records. Builds the states through 2024-12-31 and checks that the development rows are unchanged. Then, for each
test year Y: the pooled BTC+ETH models fitted on 2020-04-01 – (Y−1)-12-31 (2022: the frozen development models;
2023, 2024: refitted here by the same code) score year Y only. The per-year series are joined and every family is
scored. The fit-once BTC-only family uses the frozen R1/R2 development models. Records (READ_BUCKETS.json / .md) are
committed and pushed before the exit status reports the quality gate (CLAUDE.md rule 9).
"""
import hashlib
import json
import os
import pickle
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bk  # noqa: E402
import build_states as BS  # noqa: E402
import dev_buckets as DB  # noqa: E402
import pool  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(ROOT, "reports", "research", "news_buckets" + bk.NL.SUFFIX)     # H1: news_buckets_hq
LOCK = f"reports/research/news_buckets{bk.NL.SUFFIX}/LOCK.json"
PLAN = f"reports/research/news_buckets{bk.NL.SUFFIX}/PREREG_news_buckets.md"
YEARS = (2022, 2023, 2024)
ARMS = [("C", a) for a in bk.ALGS] + [("Mk", a) for a in bk.ALGS] + [("N", a) for a in bk.ALGS] + [("C", "U")]


def sha256(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def code_hash():
    h = hashlib.sha256()
    for f in sorted(os.listdir(HERE)):
        if f.endswith(".py"):
            h.update(f.encode() + b"\0" + open(os.path.join(HERE, f), "rb").read())
    return h.hexdigest()


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)


def check_lock():
    if os.environ.get("CRYPTO_READ_LOCK") != LOCK:
        raise SystemExit(f"refused: CRYPTO_READ_LOCK must be {LOCK}")
    if git("ls-files", "--error-unmatch", LOCK).returncode or git("diff", "--quiet", "HEAD", "--", LOCK).returncode:
        raise SystemExit("refused: LOCK.json is not committed as it stands")
    L = json.load(open(os.path.join(ROOT, LOCK)))
    bad = []
    if L["code_hash"] != code_hash():
        bad.append("code hash")
    if L["plan_sha256"] != sha256(os.path.join(ROOT, PLAN)):
        bad.append("plan")
    if L["pooled_models_sha256"] != sha256(os.path.join(bk.CACHE, "dev_pooled.pkl")):
        bad.append("pooled development models")
    if L["fit_once_models_sha256"] != sha256(os.path.join(bk.CACHE, "dev_models.pkl")):
        bad.append("fit-once development models")
    if bad:
        raise SystemExit(f"refused: {bad} differ from the lock")
    return L


def series_job(args):
    key, z = args
    z = np.asarray(z, float)
    if len(z) < 10 or np.allclose(z, 0):
        return key, {"p_nw": np.nan, "p_boot": np.nan, "p": np.nan}
    pn, pb = bk.nw_p(z), bk.stationary_bootstrap_p(z)
    return key, {"p_nw": pn, "p_boot": pb, "p": max(pn, pb)}


def by_year(s):
    return {int(y): float(s[s.index.year == y].mean()) if (s.index.year == y).any() else np.nan for y in YEARS}


def ci(z, lvl=0.95):
    z = np.asarray(z, float)
    if len(z) < 3:
        return [np.nan, np.nan]
    se = bk.nw_se(z)
    q = norm.isf((1 - lvl) / 2)
    return [float(z.mean() - q * se), float(z.mean() + q * se)] if np.isfinite(se) else [np.nan, np.nan]


def vol_economics(G, adj_ser, sig_star, cost=bk.COST):
    """Always-long, sized to a volatility target: exposure = min(2, σ*/√forecast), with ĥ and with h."""
    out = {}
    rows = G.loc[adj_ser.index]
    ppy = {1: 8766, 4: 2191.5, 24: 365.25}[int(round((rows.index[1] - rows.index[0]).total_seconds() / 3600))] \
        if len(rows) > 1 else 365.25
    for nm, f in (("buckets", rows["h"].values * np.exp(adj_ser["d"].values)), ("har", rows["h"].values)):
        e = np.minimum(2.0, sig_star / np.sqrt(f))
        g = np.exp(rows["y"].values) - 1
        ok = np.isfinite(g)
        net = e * np.where(ok, g, 0) - cost * np.abs(e - np.r_[e[0], e[:-1]])
        net = net[ok]
        cum = np.cumsum(np.log1p(net))
        out[nm] = {"mean_bp": float(net.mean() * 1e4), "sharpe": float(net.mean() / net.std() * np.sqrt(ppy)),
                   "max_dd_log": float((np.maximum.accumulate(cum) - cum).max()),
                   "turnover": float(np.abs(np.diff(e)).mean())}
    return out


def placebo_frame(g, S):
    """The 52-week placebo: news columns (and n24) taken from 364 days earlier; market columns and targets kept."""
    sh = S[bk.NEWS + ["n24"]].copy()
    sh.index = sh.index + pd.Timedelta(days=364)
    gp = g.copy()
    gp[bk.NEWS + ["n24"]] = sh.reindex(g.index).values
    gp["defined"] = gp[bk.NEWS + bk.MKT].notna().all(axis=1) & (gp["n24"] >= 5)
    return gp


def score_year(g, m, prep, arm):
    """One year scored by one model. A refit with no admissible K holds no position that year (§0c)."""
    if m.K:
        return pool.score(g, m, prep, arm)
    lab = np.full(len(g), -1)
    return (lab, bk.return_series(lab, np.zeros(0), g), bk.return_series(lab, np.zeros(0), g, cost=1e-3),
            bk.vol_series(lab, np.zeros(0), g))


def join(parts):
    """parts: per year (lab, R, R10, V, g, m, prep). Joined series and the per-year model facts."""
    lab = np.concatenate([p[0] for p in parts])
    R, R10, V = (pd.concat([p[i] for p in parts]) for i in (1, 2, 3))
    g = pd.concat([p[4] for p in parts])
    years = []
    for y, (la, _, _, _, gy, m, prep) in zip(YEARS, parts):
        d = gy["defined"].values
        cal = []
        for k in range(m.K or 0):
            i = la == k
            cal.append({"k": k, "n_val": int(i.sum()), "side": float(m.side[k]), "adj": float(m.adj[k]),
                        "m_val": float(np.nanmean((gy["y"].values - prep.ybar)[i])) if i.any() else np.nan,
                        "q_val": float(np.nanmean((gy["rv"] / gy["h"]).values[i])) if i.any() else np.nan})
        years.append({"year": y, "K": m.K, "n_fit": m.n_fit, "chosen_R": int((m.side != 0).sum()),
                      "chosen_V": int((m.adj != 0).sum()), "abstain_share": float((la[d] < 0).mean()) if d.any()
                      else np.nan, "calibration": cal})
    return lab, R, R10, V, g, years


def summarise(R, R10, V, years):
    out = {"years": years, "K_any": any(y["K"] for y in years)}
    sub = R.index.year >= 2023
    subv = V.index.year >= 2023
    out["R"] = {"mu": float(R["z"].mean()), "net5": float(R["net"].mean()), "net10": float(R10["net"].mean()),
                "bet_periods": int((R["d"] != 0).sum()), "bet_episodes": bk.bet_episodes(R["d"].values),
                "turnover": float(np.abs(np.diff(R["d"].values)).mean()), "mu_by_year": by_year(R["z"]),
                "net5_by_year": by_year(R["net"]), "ci95": ci(R["z"].values), "ci95_10bp": ci(R10["z"].values),
                "mu_2023_24": float(R["z"][sub].mean()), "ci95_2023_24": ci(R["z"].values[sub]), "n": int(len(R))}
    out["V"] = {"mu": float(V["z"].mean()), "adj_periods": int((V["d"] != 0).sum()),
                "adj_episodes": bk.bet_episodes(V["d"].values), "mu_by_year": by_year(V["z"]),
                "ci95": ci(V["z"].values), "mu_2023_24": float(V["z"][subv].mean()),
                "ci95_2023_24": ci(V["z"].values[subv]), "n": int(len(V))}
    return out


def commit_and_push(paths, msg):
    git("add", *paths)
    if git("commit", "-q", "-m", msg + "\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"
           "Claude-Session: https://claude.ai/code/session_019mcjbNHQt3p4897tt71xnJ").returncode:
        print("nothing to commit or commit failed", flush=True)
    br = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    for i in range(4):
        if git("push", "-q", "-u", "origin", br).returncode == 0:
            return True
        time.sleep(2 ** (i + 1))
    return False


def integrity_checks(S, Sdev):
    """Largest absolute change of a development row (states, and grid targets per window) between the development
    build and the build through 2024."""
    out = {}
    for coin in S:
        common = Sdev[coin].index[Sdev[coin].index >= bk.DEV0]
        a, b = S[coin].loc[common, bk.NEWS + bk.MKT].values, Sdev[coin].loc[common, bk.NEWS + bk.MKT].values
        both = np.isfinite(a) & np.isfinite(b)
        out[f"{coin}|states"] = float(np.abs(a - b)[both].max()) if both.any() else np.nan
        out[f"{coin}|states_nan_pattern"] = int((np.isfinite(a) != np.isfinite(b)).sum())
        for H in bk.WINDOWS:
            ga, gb = bk.grid(S[coin], H, bk.DEV0, bk.DEV1), bk.grid(Sdev[coin], H, bk.DEV0, bk.DEV1)
            if bk.NL.HQ:                    # H1 §4: the last development row of each window is excluded
                ga, gb = ga.iloc[:-1], gb.iloc[:-1]
            x, y = ga[["y", "rv", "h"]].values, gb[["y", "rv", "h"]].values
            ok = np.isfinite(x) & np.isfinite(y)
            out[f"{coin}|{H}|targets"] = float(np.abs(x - y)[ok].max()) if len(ga) == len(gb) and ok.any() else np.inf
            out[f"{coin}|{H}|targets_nan_pattern"] = int((np.isfinite(x) != np.isfinite(y)).sum()) \
                if len(ga) == len(gb) else -1
    return out


def main(dry=None):
    global YEARS
    t0 = time.time()
    if dry:
        YEARS = (2021,)
        L = {"N": int(json.load(open(os.path.join(REP, "DEV_POOLED.json")))["N"]), "power": {}, "code_commit": "dry"}
        v0, v1, end, refit_years, out = pd.Timestamp("2021-01-01", tz="UTC"), bk.DEV1, bk.DEV1, YEARS, dry
    else:
        L = check_lock()
        v0, v1, end, refit_years, out = bk.VAL0, bk.VAL1, bk.VAL1, (2023, 2024), REP
        BS.build(bk.VAL1)
    N = int(L["N"])
    alpha = 0.10 / N
    S, Sdev = {}, {}
    for coin in ("btc", "eth"):
        s, _ = BS.load(coin, end)
        s.index = pd.DatetimeIndex(s.index)
        sd, _ = BS.load(coin, bk.DEV1)
        sd.index = pd.DatetimeIndex(sd.index)
        S[coin], Sdev[coin] = s, sd
    integrity = integrity_checks(S, Sdev)
    print(f"integrity {integrity} ({time.time() - t0:.0f}s)", flush=True)
    pooled = {} if dry else {2022: pickle.load(open(os.path.join(bk.CACHE, "dev_pooled.pkl"), "rb"))}
    gate, model_shas = [], {}
    GA = {(c, H): bk.grid(S[c], H, bk.DEV0, end) for c in S for H in bk.WINDOWS}
    for (c, H), g in GA.items():
        v = g[g.index >= v0]
        gate.append({"coin": c, "H": H, "rows": len(v), "expected": DB.expected_rows(H, v0, v1),
                     "defined": round(float(v["defined"].mean()), 4)})
    for Y in refit_years:
        dev_end = pd.Timestamp(f"{Y - 1}-12-31 23:59:59", tz="UTC")
        M = {}
        for H in bk.WINDOWS:
            Gs = {c: GA[(c, H)][GA[(c, H)].index <= dev_end] for c in S}
            for arm, alg in ARMS:
                m, preps, _ = pool.fit_from_grids(Gs, arm, alg, dev_end)
                M[(arm, alg, H)] = (m, preps)
                print(f"refit {Y} {arm} {alg} {H}: K {m.K} chosen R {int((m.side != 0).sum())} V "
                      f"{int((m.adj != 0).sum())} ({time.time() - t0:.0f}s)", flush=True)
        mp = os.path.join(bk.CACHE if not dry else out, f"read_pooled_{Y}.pkl")
        pickle.dump(M, open(mp, "wb"))
        model_shas[Y] = sha256(mp)
        pooled[Y] = M
    res, jobs = {}, []
    for H in bk.WINDOWS:
        for arm, alg in ARMS:
            for coin in ("btc", "eth"):
                if coin == "eth" and not (arm == "C" and alg in bk.ALGS):
                    continue
                parts, pparts = [], []
                for Y in YEARS:
                    m, preps = pooled[Y][(arm, alg, H)]
                    g = GA[(coin, H)][GA[(coin, H)].index.year == Y]
                    parts.append((*score_year(g, m, preps[coin], arm), g, m, preps[coin]))
                    if coin == "btc" and arm == "C" and alg in bk.ALGS:
                        gp = placebo_frame(g, S[coin])
                        pparts.append((*score_year(gp, m, preps[coin], arm), gp, m, preps[coin]))
                lab, R, R10, V, g, years = join(parts)
                key = f"{coin}|{arm}|{alg}|{H}"
                res[key] = summarise(R, R10, V, years)
                jobs += [(key + "|R", R["z"].values), (key + "|V", V["z"].values)]
                if pparts:
                    gd = GA[(coin, H)][GA[(coin, H)].index <= bk.DEV1]
                    sig = float(np.nanmedian(np.sqrt(gd.loc[gd["defined"], "h"])))
                    res[key]["V"]["economics"] = vol_economics(g, V, sig)
                    _, Rp, Rp10, Vp, _, yp = join(pparts)
                    pk = f"btc|placebo|{alg}|{H}"
                    res[pk] = summarise(Rp, Rp10, Vp, yp)
                    jobs += [(pk + "|R", Rp["z"].values), (pk + "|V", Vp["z"].values)]
        print(f"scored pooled {H} ({time.time() - t0:.0f}s)", flush=True)
    fit_once = {} if dry else pickle.load(open(os.path.join(bk.CACHE, "dev_models.pkl"), "rb"))
    for alg in (bk.ALGS if not dry else ()):
        for H in bk.WINDOWS:
            m, prep = fit_once[("btc", "C", alg, H)], fit_once[("btc", "prep", H)]
            g = GA[("btc", H)][GA[("btc", H)].index >= v0]
            lab, R, R10, V = score_year(g, m, prep, "C")
            _, R, R10, V, _, years = join([(lab[g.index.year == y], R[R.index.year == y], R10[R10.index.year == y],
                                            V[V.index.year == y], g[g.index.year == y], m, prep) for y in YEARS])
            key = f"btc|fit_once|{alg}|{H}"
            res[key] = summarise(R, R10, V, years)
            jobs += [(key + "|R", R["z"].values), (key + "|V", V["z"].values)]
    with ProcessPoolExecutor(4) as ex:
        P = dict(ex.map(series_job, jobs))
    print(f"p-values done ({time.time() - t0:.0f}s)", flush=True)
    cellk = lambda pre, algs: [f"{pre}|{a}|{H}|{t}" for a in algs for H in bk.WINDOWS for t in "RV"]  # noqa: E731
    fams = {"primary": cellk("btc|C", bk.ALGS), "eth": cellk("eth|C", bk.ALGS),
            "market_alone": cellk("btc|Mk", bk.ALGS), "news_alone": cellk("btc|N", bk.ALGS),
            "combined_unsupervised": cellk("btc|C", ["U"]), "placebo_52w": cellk("btc|placebo", bk.ALGS),
            "fit_once_btc": cellk("btc|fit_once", bk.ALGS if not dry else [])}
    power = L["power"]
    table = {}
    for fam, keys in fams.items():
        ps = np.array([P.get(k, {}).get("p", np.nan) for k in keys])
        adj = bk.holm(ps)
        for k, pa in zip(keys, adj):
            base, t = k.rsplit("|", 1)
            r = res[base]
            cell = {"family": fam, "p": P[k]["p"], "p_nw": P[k]["p_nw"], "p_boot": P[k]["p_boot"], "p_holm": pa,
                    "K_by_year": [y["K"] for y in r["years"]], **{kk: v for kk, v in r[t].items() if kk != "economics"}}
            if fam == "primary":
                _, _, alg, H = base.split("|")
                mu_mk = res[f"btc|Mk|{alg}|{H}"][t]["mu"]
                pw = power.get(f"{alg}|{H}|{t}", 0.0)
                c = {"1_holm": bool(np.isfinite(pa) and pa <= alpha),
                     "2_news_adds": bool(r[t]["mu"] > mu_mk),
                     "3_net": bool(t == "V" or (r["R"]["net5"] > 0 and r["R"]["net10"] >= 0)),
                     "4_years": bool(sum(v > 0 for v in r[t]["mu_by_year"].values()) >= 2),
                     "5_support": bool(r[t].get("bet_periods", r[t].get("adj_periods", 0)) >= 40 and
                                       r[t].get("bet_episodes", r[t].get("adj_episodes", 0)) >= 10),
                     "6_power": bool(pw >= 0.5)}
                cell.update(conditions=c, P=pw, mu_mk=mu_mk, passes=all(c.values()))
                active = r[t].get("bet_periods", r[t].get("adj_periods", 0)) > 0
                if pw < 0.5 and not active:
                    cell["precision"] = "no bets or adjustments"
                elif pw < 0.5:
                    lo10 = r["R"]["ci95_10bp"][0] if t == "R" else r["V"]["ci95"][0]
                    hi = r[t]["ci95"][1]
                    cell["precision"] = ("stop" if hi < 0 else
                                         "propose a powered read on new data" if lo10 > 0 else "measurement only")
            table[k] = cell
    doc = {"lock": L, "N": N, "alpha": alpha, "integrity": integrity, "gate": gate, "refit_models_sha256": model_shas,
           "cells": table, "detail": res, "secs": round(time.time() - t0)}
    fail = [g for g in gate if g["rows"] != g["expected"] or g["defined"] < 0.99]
    fail += [f"integrity {c}: {v}" for c, v in integrity.items() if not (v <= 1e-6)]
    doc["gate_failures"] = fail
    json.dump(doc, open(os.path.join(out, "READ_BUCKETS.json"), "w"), indent=1, default=float)
    write_md(doc, fams, out)
    if dry:
        print(f"dry run written to {out}; gate failures {fail}; {doc['secs']}s", flush=True)
        sys.exit(1 if fail else 0)
    pushed = commit_and_push([os.path.join(REP, "READ_BUCKETS.json"), os.path.join(REP, "READ_BUCKETS.md")],
                             "news_buckets: locked validation read 2022-24, R3 pooled annual refit (records)")
    print(f"written and {'pushed' if pushed else 'NOT pushed'}; gate failures {fail}; {doc['secs']}s", flush=True)
    sys.exit(1 if (fail or not pushed) else 0)


def fmt(x, scale=1.0, nd=2):
    return "" if x is None or not np.isfinite(x) else f"{x * scale:+.{nd}f}"


def write_md(doc, fams, out):
    L = ["# News-state buckets: locked validation read, 2022-01-01 – 2024-12-31 (R3: BTC+ETH pooled, annual refit)", "",
         f"Lock: code commit `{doc['lock'].get('code_commit', '?')}`; N = {doc['N']}, admission α = {doc['alpha']:.6f}, "
         "Holm within each family. Integrity (largest change of a development row; NaN-pattern changes): "
         + ", ".join(f"{k} {v:g}" for k, v in doc["integrity"].items()) + ".",
         "Gate: " + "; ".join(f"{g['coin']} {g['H']} {g['rows']}/{g['expected']} defined {g['defined']:.2%}"
                              for g in doc["gate"]) + f". Failures: {doc['gate_failures'] or 'none'}.", ""]
    for fam, keys in fams.items():
        prim = fam == "primary"
        L += [f"## {fam}", "", "| cell | K 2022/23/24 | μ | p | Holm p | net 5 bp (bp) | bet / adjusted periods | "
              "episodes | μ by year | μ 2023–24 |" + (" conditions | passes | precision |" if prim else ""),
              "|---|---|---:|---:|---:|---:|---:|---:|---|---:|" + ("---|---|---|" if prim else "")]
        for k in keys:
            c = doc["cells"][k]
            t = k[-1]
            sc, nd = (1e4, 2) if t == "R" else (1.0, 4)
            p = "" if not np.isfinite(c["p"]) else f"{c['p']:.4f}"
            ph = "" if not np.isfinite(c["p_holm"]) else f"{c['p_holm']:.4f}"
            row = (f"| {k} | {'/'.join(str(x) if x else '–' for x in c['K_by_year'])} | {fmt(c['mu'], sc, nd)}"
                   f"{' bp' if t == 'R' else ''} | {p} | {ph} | {fmt(c.get('net5', np.nan), 1e4)} | "
                   f"{c.get('bet_periods', c.get('adj_periods'))} | {c.get('bet_episodes', c.get('adj_episodes'))} | "
                   + ", ".join(f"{y}: {fmt(v, sc, nd)}" for y, v in c["mu_by_year"].items())
                   + f" | {fmt(c['mu_2023_24'], sc, nd)} |")
            if prim:
                row += (f" {''.join('✓' if v else '✗' for v in c['conditions'].values())} | "
                        f"{'**yes**' if c['passes'] else 'no'} | {c.get('precision', '')} |")
            L.append(row)
        L.append("")
    L += ["Conditions, in order: 1 Holm p ≤ α; 2 news adds (μ above the market-only arm's, same algorithm); 3 net at 5 bp "
          "> 0 and at 10 bp ≥ 0 (return cells); 4 μ > 0 in ≥ 2 of 3 years; 5 ≥ 40 periods from ≥ 10 episodes; "
          "6 power ≥ 0.5. Return μ in bp per period; volatility μ is the QLIKE gain over HAR per period.", ""]
    open(os.path.join(out, "READ_BUCKETS.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main(sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == "--dry" else None)
