"""The locked validation read, 2022-01-01 – 2024-12-31 (PREREG_news_buckets.md R1, §7, §9, §11).

    CRYPTO_READ_LOCK=reports/research/news_buckets/LOCK.json CRYPTO_DATA=~/crypto_data \
        python -I research/news_buckets/read_buckets.py

Refuses unless LOCK.json is committed and the code, the plan and the frozen development models match the hashes it
records. Builds the states through 2024-12-31, checks that the development rows are unchanged, applies the frozen
buckets and chosen sides, and scores every family. Records (READ_BUCKETS.json / .md) are committed and pushed before
the exit status reports the quality gate (CLAUDE.md rule 9).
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

ROOT = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(ROOT, "reports", "research", "news_buckets")
LOCK = "reports/research/news_buckets/LOCK.json"
PLAN = "reports/research/news_buckets/PREREG_news_buckets.md"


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
    if L["models_sha256"] != sha256(os.path.join(bk.CACHE, "dev_models.pkl")):
        bad.append("frozen models")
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
    return {int(y): float(v) for y, v in s.groupby(s.index.year).mean().items()}


def ci(z, lvl=0.95):
    z = np.asarray(z, float)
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


def score(G, m, prep, arm, news_from=None):
    X = prep.x(G, arm, news_from=news_from)
    lab = m.assign(X, G["defined"].values)
    R = bk.return_series(lab, m.side, G) if m.K else None
    R10 = bk.return_series(lab, m.side, G, cost=1e-3) if m.K else None
    V = bk.vol_series(lab, m.adj, G) if m.K else None
    return lab, R, R10, V


def summarise(lab, R, R10, V, G, m, prep):
    if m.K is None:
        return {"K": None, "note": "no buckets"}
    d = G["defined"].values
    yr = G.index.year
    out = {"K": m.K, "abstain_share_by_year": {int(y): float((lab[(yr == y) & d] < 0).mean()) for y in (2022, 2023, 2024)},
           "defined_share": float(d.mean())}
    cal = []
    for k in range(m.K):
        i = lab == k
        cal.append({"k": k, "n_val": int(i.sum()),
                    "m_val": float(np.nanmean((G["y"].values - prep.ybar)[i])) if i.any() else np.nan,
                    "g_val": float(np.nanmean(G["e"].values[i])) if i.any() else np.nan,
                    "side": float(m.side[k]), "adj": float(m.adj[k])})
    out["calibration"] = cal
    out["R"] = {"mu": float(R["z"].mean()), "net5": float(R["net"].mean()), "net10": float(R10["net"].mean()),
                "bet_periods": int((R["d"] != 0).sum()), "bet_episodes": bk.bet_episodes(R["d"].values),
                "turnover": float(np.abs(np.diff(R["d"].values)).mean()), "mu_by_year": by_year(R["z"]),
                "net5_by_year": by_year(R["net"]), "ci95": ci(R["z"].values), "ci95_10bp": ci(R10["z"].values),
                "n": int(len(R))}
    out["V"] = {"mu": float(V["z"].mean()), "adj_periods": int((V["d"] != 0).sum()),
                "adj_episodes": bk.bet_episodes(V["d"].values), "mu_by_year": by_year(V["z"]),
                "ci95": ci(V["z"].values), "n": int(len(V))}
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


def main():
    L = check_lock()
    t0 = time.time()
    N = int(L["N"])
    alpha = 0.10 / N
    BS.build(bk.VAL1)
    models = pickle.load(open(os.path.join(bk.CACHE, "dev_models.pkl"), "rb"))
    S, Sdev, integrity = {}, {}, {}
    for coin in ("btc", "eth"):
        s, _ = BS.load(coin, bk.VAL1)
        s.index = pd.DatetimeIndex(s.index)
        sd, _ = BS.load(coin, bk.DEV1)
        sd.index = pd.DatetimeIndex(sd.index)
        S[coin], Sdev[coin] = s, sd
        common = sd.index[(sd.index >= bk.DEV0)]
        a, b = s.loc[common, bk.NEWS + bk.MKT].values, sd.loc[common, bk.NEWS + bk.MKT].values
        integrity[coin] = float(np.nanmax(np.abs(a - b))) if np.isfinite(a).any() else np.nan
    gate = []
    G = {}
    for coin in ("btc", "eth"):
        for H in bk.WINDOWS:
            g = bk.grid(S[coin], H, bk.VAL0, bk.VAL1)
            G[(coin, H)] = g
            gate.append({"coin": coin, "H": H, "rows": len(g), "expected": DB.expected_rows(H, bk.VAL0, bk.VAL1),
                         "defined": round(float(g["defined"].mean()), 4)})
    res, jobs = {}, []
    for (coin, arm, alg) in DB.cells():
        for H in bk.WINDOWS:
            m, prep, g = models[(coin, arm, alg, H)], models[(coin, "prep", H)], G[(coin, H)]
            lab, R, R10, V = score(g, m, prep, arm)
            key = f"{coin}|{arm}|{alg}|{H}"
            res[key] = summarise(lab, R, R10, V, g, m, prep)
            if m.K:
                jobs += [(key + "|R", R["z"].values), (key + "|V", V["z"].values)]
                if coin == "btc" and arm == "C" and alg in bk.ALGS:
                    gd = bk.grid(Sdev[coin], H, bk.DEV0, bk.DEV1)
                    sig = float(np.nanmedian(np.sqrt(gd.loc[gd["defined"], "h"])))
                    res[key]["V"]["economics"] = vol_economics(g, V, sig)
                    sh = S[coin][bk.NEWS + ["n24"]].copy()
                    sh.index = sh.index + pd.Timedelta(days=364)
                    gp = g.copy()
                    gp[bk.NEWS + ["n24"]] = sh.reindex(g.index).values
                    gp["defined"] = gp[bk.NEWS + bk.MKT].notna().all(1) & (gp["n24"] >= 5)
                    labp, Rp, Rp10, Vp = score(gp, m, prep, arm)
                    pk = f"btc|placebo|{alg}|{H}"
                    res[pk] = summarise(labp, Rp, Rp10, Vp, gp, m, prep)
                    jobs += [(pk + "|R", Rp["z"].values), (pk + "|V", Vp["z"].values)]
        print(f"scored {coin} {arm} {alg} ({time.time() - t0:.0f}s)", flush=True)
    with ProcessPoolExecutor(4) as ex:
        P = dict(ex.map(series_job, jobs))
    print(f"p-values done ({time.time() - t0:.0f}s)", flush=True)
    fams = {"primary": [f"btc|C|{a}|{H}|{t}" for a in bk.ALGS for H in bk.WINDOWS for t in "RV"],
            "market_alone": [f"btc|Mk|{a}|{H}|{t}" for a in bk.ALGS for H in bk.WINDOWS for t in "RV"],
            "news_alone": [f"btc|N|{a}|{H}|{t}" for a in bk.ALGS for H in bk.WINDOWS for t in "RV"],
            "combined_unsupervised": [f"btc|C|U|{H}|{t}" for H in bk.WINDOWS for t in "RV"],
            "placebo_52w": [f"btc|placebo|{a}|{H}|{t}" for a in bk.ALGS for H in bk.WINDOWS for t in "RV"],
            "eth": [f"eth|C|{a}|{H}|{t}" for a in bk.ALGS for H in bk.WINDOWS for t in "RV"]}
    power = L["power"]
    table = {}
    for fam, keys in fams.items():
        ps = np.array([P.get(k, {}).get("p", np.nan) for k in keys])
        adj = bk.holm(ps)
        for k, pa in zip(keys, adj):
            base, t = k.rsplit("|", 1)
            r = res.get(base, {})
            cell = {"family": fam, "p": P.get(k, {}).get("p", np.nan), "p_nw": P.get(k, {}).get("p_nw", np.nan),
                    "p_boot": P.get(k, {}).get("p_boot", np.nan), "p_holm": pa}
            if r.get("K"):
                cell.update({kk: r[t][kk] for kk in r[t] if kk != "economics"})
            else:
                cell["note"] = "no buckets"
            if fam == "primary":
                coin, arm, alg, H = base.split("|")
                mk = res.get(f"btc|Mk|{alg}|{H}", {})
                mu_mk = mk.get(t, {}).get("mu", np.nan) if mk.get("K") else 0.0
                pw = power.get(f"{alg}|{H}|{t}", 0.0)
                c = {"1_holm": bool(np.isfinite(pa) and pa <= alpha),
                     "2_news_adds": bool(r.get("K") and r[t]["mu"] > mu_mk),
                     "3_net": bool(r.get("K") and (t == "V" or (r["R"]["net5"] > 0 and r["R"]["net10"] >= 0))),
                     "4_years": bool(r.get("K") and sum(v > 0 for v in r[t]["mu_by_year"].values()) >= 2),
                     "5_support": bool(r.get("K") and (r[t].get("bet_periods", r[t].get("adj_periods", 0)) >= 40 and
                                                        r[t].get("bet_episodes", r[t].get("adj_episodes", 0)) >= 10)),
                     "6_power": bool(pw >= 0.5)}
                cell.update(conditions=c, P=pw, mu_mk=mu_mk, passes=all(c.values()))
                if pw < 0.5 and r.get("K"):
                    lo10 = r["R"]["ci95_10bp"][0] if t == "R" else r["V"]["ci95"][0]
                    hi = r[t]["ci95"][1]
                    cell["precision"] = ("stop" if hi < 0 else "propose a powered read on new data" if lo10 > 0
                                         else "measurement only")
            table[k] = cell
    doc = {"lock": L, "N": N, "alpha": alpha, "integrity_max_abs_diff_dev_rows": integrity, "gate": gate,
           "cells": table, "detail": res, "secs": round(time.time() - t0)}
    fail = [g for g in gate if g["rows"] != g["expected"] or g["defined"] < 0.99]
    fail += [f"integrity {c}: {v}" for c, v in integrity.items() if not (v <= 1e-6)]
    doc["gate_failures"] = fail
    json.dump(doc, open(os.path.join(REP, "READ_BUCKETS.json"), "w"), indent=1, default=float)
    write_md(doc, fams)
    pushed = commit_and_push([os.path.join(REP, "READ_BUCKETS.json"), os.path.join(REP, "READ_BUCKETS.md")],
                             "news_buckets: locked validation read 2022-24 (records)")
    print(f"written and {'pushed' if pushed else 'NOT pushed'}; gate failures {fail}; {doc['secs']}s", flush=True)
    sys.exit(1 if (fail or not pushed) else 0)


def fmt(x, scale=1.0, nd=2):
    return "" if x is None or not np.isfinite(x) else f"{x * scale:+.{nd}f}"


def write_md(doc, fams):
    L = ["# News-state buckets: locked validation read, 2022-01-01 – 2024-12-31", "",
         f"Lock commit `{doc['lock'].get('commit', '?')}`; N = {doc['N']}, admission α = {doc['alpha']:.6f}, Holm "
         f"within each family. Integrity (largest change of a development state row): {doc['integrity_max_abs_diff_dev_rows']}.",
         f"Gate: " + "; ".join(f"{g['coin']} {g['H']} {g['rows']}/{g['expected']} defined {g['defined']:.2%}"
                               for g in doc["gate"]) + f". Failures: {doc['gate_failures'] or 'none'}.", ""]
    for fam, keys in fams.items():
        L += [f"## {fam}", "", "| cell | μ | p | Holm p | net 5 bp (bp) | bet / adjusted periods | episodes | μ by year | "
              + ("conditions | passes | precision |" if fam == "primary" else ""),
              "|---|---:|---:|---:|---:|---:|---:|---|" + ("---|---|---|" if fam == "primary" else "")]
        for k in keys:
            c = doc["cells"][k]
            t = k[-1]
            sc = 1e4 if t == "R" else 1.0
            if "mu" not in c:
                L.append(f"| {k} | no buckets | | | | | | |" + (" | | |" if fam == "primary" else ""))
                continue
            row = (f"| {k} | {fmt(c['mu'], sc, 2 if t == 'R' else 4)}{' bp' if t == 'R' else ''} | "
                   f"{c['p']:.4f} | {c['p_holm']:.4f} | {fmt(c.get('net5', np.nan), 1e4)} | "
                   f"{c.get('bet_periods', c.get('adj_periods'))} | {c.get('bet_episodes', c.get('adj_episodes'))} | "
                   + ", ".join(f"{y}: {fmt(v, sc, 2 if t == 'R' else 4)}" for y, v in c["mu_by_year"].items()) + " |")
            if fam == "primary":
                row += (f" {''.join('✓' if v else '✗' for v in c['conditions'].values())} | "
                        f"{'**yes**' if c['passes'] else 'no'} | {c.get('precision', '')} |")
            L.append(row)
        L.append("")
    L += ["Conditions, in order: 1 Holm p ≤ α; 2 news adds (μ above the market-only arm's); 3 net at 5 bp > 0 and at "
          "10 bp ≥ 0 (return cells); 4 μ > 0 in ≥ 2 of 3 years; 5 ≥ 40 periods from ≥ 10 episodes; 6 power ≥ 0.5.", ""]
    open(os.path.join(REP, "READ_BUCKETS.md"), "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
