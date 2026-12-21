"""xa-1 dry run (2021, open window) and the locked validation read (2022-01-01 .. 2024-12-31), §6–§8.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset/read.py dry
    CRYPTO_DATA=/home/user/crypto_data CRYPTO_READ_LOCK=reports/research/xasset/LOCK.json \\
        python -I research/xasset/read.py validation

Quarterly refits on expanding windows from 2020-02-01 (purge 24 h). Each refit's forecasts are cached, so a restarted
run resumes. The records (READ_<mode>.json / .md) are written, committed and pushed first; the run then exits
non-zero if the quality gate failed (CLAUDE.md rule 9).
"""
import hashlib
import json
import os
import pickle
import subprocess
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import evalx as EV  # noqa: E402
import hourly as HR  # noqa: E402
import models as MD  # noqa: E402
import panel as PN  # noqa: E402
import study as SD  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research", "xasset")
LOCK = "reports/research/xasset/LOCK.json"
MODES = {"dry": ("2021-01-01", "2021-12-31"), "validation": ("2022-01-01", "2024-12-31")}
CODE_FILES = ("hourly.py", "news.py", "panel.py", "models.py", "evalx.py", "study.py", "read.py")
BRANCH = "local/elegant-thompson-cqowrb"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def code_sha():
    h = hashlib.sha256()
    for f in CODE_FILES:
        h.update(open(os.path.join(HERE, f), "rb").read())
    return h.hexdigest()


def tracked(path):
    return subprocess.run(["git", "-C", REPO, "ls-files", "--error-unmatch", path], capture_output=True).returncode == 0


def load_lock(mode):
    if mode == "dry":
        dev = json.load(open(os.path.join(REP, "DEV.json")))
        return {"cfg": dev["chosen"], "sub": dev["sub"], "buckets": None, "power": dev["power"]}
    if os.environ.get("CRYPTO_READ_LOCK") != LOCK or not tracked(LOCK):
        raise SystemExit(f"refused: the validation read needs CRYPTO_READ_LOCK={LOCK}, a committed file")
    L = json.load(open(os.path.join(REPO, LOCK)))
    if L["code_sha256"] != code_sha():
        raise SystemExit("refused: the code differs from the lock")
    return L


def quarter_starts(start, stop):
    q = pd.date_range(pd.Timestamp(start, tz="UTC"), pd.Timestamp(stop, tz="UTC"), freq="QS")
    return list(q) if q[0] == pd.Timestamp(start, tz="UTC") else [pd.Timestamp(start, tz="UTC")] + list(q)


def manifest_unchanged(L):
    if not L.get("dev_manifest"):
        return []
    cur = json.load(open(HR.MANIFEST))["files"]
    return sorted(k for k, h in L["dev_manifest"].items() if cur.get(k, {}).get("sha256") != h)


def decide(prim, L, mode):
    p = SD.primary_p(prim)
    holm = dict(zip(SD.PRIMARY, EV.holm([p[c] for c in SD.PRIMARY])))
    cond = SD.conditions(prim)
    bar = 0.10 / 105
    out = {}
    for c in SD.PRIMARY:
        stat, se, n = SD.stat_and_se(prim, c)
        conf = bool(L["power"][c]["confirmatory"])
        passed = conf and holm[c] <= 0.05 and p[c] <= bar and all(cond[c].values())
        lo, hi = stat - 1.96 * se, stat + 1.96 * se
        if c.startswith("D-ret"):
            hr = prim[c]["book"]["hR"]
            lo_r = hr["mean_net"] - 1.96 * hr["se"]
            rule = "stop" if hi < 0 else ("propose a powered read on new data" if lo_r > 0 else "measurement only")
        elif c.startswith("B-ret"):                 # A2 item 11: CW interval, and the timing book at h_R
            hr = prim[c]["books"]["hR"]
            rule = "stop" if hi < 0 else ("propose a powered read on new data"
                                          if lo > 0 and hr["timing_net"] > hr["long_net"] else "measurement only")
        else:
            rule = "stop" if hi < 0 else ("propose a powered read on new data" if lo > 0 else "measurement only")
        out[c] = {"stat": stat, "se": se, "n": n, "p": p[c], "holm_p": float(holm[c]), "bar": bar,
                  "conditions": cond[c], "confirmatory": conf, "passes": bool(passed),
                  "ci95": [lo, hi], "precision_rule": None if conf else rule}
    return out


def gate(P, D, ev_idx, preds, refit_ranges, L, mode):
    fails = []
    rep, months = PN.coverage(P)
    for key, v in rep.items():
        if v["expected"] - v["scored"] > 0.001 * v["eligible"] or v["scored_not_expected"] > 0:
            fails.append(f"{key}: unexplained loss {v['expected'] - v['scored']} rows / not expected "
                         f"{v['scored_not_expected']} (A1 a)")
        if v["scored"] < 0.95 * v["eligible"]:
            fails.append(f"{key}: scored {v['share']:.4f} of eligible < 0.95 (A1 b)")
    start, stop = MODES[mode]
    small = {m: n for m, n in months.items() if start[:7] <= m <= stop[:7] and n < 25}
    if small:
        fails.append(f"months with < 25 eligible symbols: {small} (A1 c)")
    for name, d in preds.items():
        for key, v in d.items():
            if not isinstance(v, np.ndarray) or len(v) != len(ev_idx):
                continue
            H = int("".join(ch for ch in key if ch.isdigit()) or 0)
            okH = D[f"ok{H}"][ev_idx] if H in SD.HZ else np.ones(len(ev_idx), bool)
            if not np.isfinite(v[okH]).all():
                fails.append(f"{name} {key}: non-finite forecasts on scored rows")
            for a, b in refit_ranges:
                seg = v[a:b][okH[a:b]]
                if len(seg) and np.nanstd(seg) == 0:
                    fails.append(f"{name} {key}: constant forecasts in a refit")
    z = np.load(P["news_path"])
    last = pd.to_datetime(z["hours"][-1], utc=True)
    if last < pd.Timestamp(stop, tz="UTC") + pd.Timedelta("23h"):
        fails.append(f"news arrays {os.path.basename(P['news_path'])} end {last}, before the read window ends")
    bad = manifest_unchanged(L)
    if bad:
        fails.append(f"hourly files changed since the lock: {bad[:5]}")
    return fails, rep, months


def commit_push(paths, msg):
    subprocess.run(["git", "-C", REPO, "add"] + paths, check=True)
    subprocess.run(["git", "-C", REPO, "commit", "-q", "-m", msg + "\n\nCo-Authored-By: Claude Opus 5.5 "
                    "<noreply@anthropic.com>\nClaude-Session: https://claude.ai/code/session_019mcjbNHQt3p4897tt71xnJ"],
                   check=True)
    for i in range(1, 5):
        if subprocess.run(["git", "-C", REPO, "push", "-q", "-u", "origin", BRANCH]).returncode == 0:
            return True
        time.sleep(2 ** i)
    return False


def main():
    mode = sys.argv[1]
    if mode not in MODES:
        raise SystemExit(f"mode must be one of {list(MODES)}")
    import torch
    torch.set_num_threads(4)
    t0 = time.time()
    L = load_lock(mode)
    start, stop = MODES[mode]
    P = PN.build(str(PN.DEC_START.date()), stop)
    D = MD.assemble(P)
    dec = pd.DatetimeIndex(D["dec"])
    if L["buckets"] is None:                       # dry run: the same frozen-centroid rule on development decisions
        dev_k = np.unique(D["k"][dec <= pd.Timestamp("2021-12-31 23:00", tz="UTC")])
        B = MD.fit_buckets(P["f"]["S"][dev_k])
    else:
        B = {k: np.array(v) for k, v in L["buckets"].items()}
    taus = quarter_starts(start, stop)
    cache = os.path.join(PN.XDIR, f"read_{mode}_{code_sha()[:12]}")
    os.makedirs(cache, exist_ok=True)
    parts, ranges, metas, pos = [], [], [], 0
    end_t = pd.Timestamp(stop, tz="UTC") + pd.Timedelta("23h")
    for i, tau in enumerate(taus):
        nxt = taus[i + 1] if i + 1 < len(taus) else end_t + pd.Timedelta("1h")
        ev_idx = np.where((dec >= tau) & (dec < nxt) & (dec <= end_t))[0]
        f = os.path.join(cache, f"refit_{tau.date()}.pkl")
        if os.path.exists(f):
            idx, out, meta = pickle.load(open(f, "rb"))
            if not np.array_equal(idx, ev_idx):
                raise SystemExit(f"cached refit {f} has different rows")
            log(f"refit {tau.date()}: cached")
        else:
            log(f"refit {tau.date()}: {len(ev_idx)} forecast rows")
            t1 = time.time()
            sd_ = L.get("seeds", {"D": 5, "DnoNews": 3, "DnoX": 3})
            out, meta = SD.fit_predict(D, tau, ev_idx, L["cfg"], B, seeds_d=sd_["D"], seeds_ab=sd_["DnoNews"],
                                       sub=L["sub"], log=log)
            meta["seconds"] = round(time.time() - t1)
            pickle.dump((ev_idx, out, meta), open(f + ".tmp", "wb"))
            os.replace(f + ".tmp", f)
        parts.append((ev_idx, out))
        metas.append(meta)
        ranges.append((pos, pos + len(ev_idx)))
        pos += len(ev_idx)
    idx, preds = SD.concat_preds(parts)
    prim, sec = SD.evaluate(D, idx, preds, B, P)
    fails, cov, months = gate(P, D, idx, preds, ranges, L, mode)
    dec_ = decide(prim, L, mode)
    rec = {"mode": mode, "window": [start, stop], "code_sha256": code_sha(), "cfg": L["cfg"], "sub": L["sub"],
           "refits": [str(t) for t in taus], "meta": metas, "coverage": cov,
           "buckets": {k: np.asarray(v).tolist() for k, v in B.items()}, "news_file": os.path.basename(P["news_path"]),
           "universe_sizes": {m: n for m, n in months.items() if start[:7] <= m <= stop[:7]},
           "primary": strip(prim), "secondary": strip(sec), "decisions": dec_, "gate": {"passed": not fails,
                                                                                         "failures": fails},
           "seconds": round(time.time() - t0)}
    tag = "READ_dry" if mode == "dry" else "READ_validation"
    json.dump(rec, open(os.path.join(REP, tag + ".json"), "w"), indent=1, default=float)
    write_md(rec, os.path.join(REP, tag + ".md"))
    log("records written; gate", "passed" if not fails else f"FAILED: {fails}")
    ok = commit_push([os.path.join(REP, tag + ".json"), os.path.join(REP, tag + ".md")],
                     f"xa-1: {mode} read records (gate {'passed' if not fails else 'FAILED'})")
    if not ok:
        print("push failed")
        sys.exit(1)
    sys.exit(1 if fails else 0)


def strip(d):
    if isinstance(d, dict):
        return {str(k): strip(v) for k, v in d.items() if not isinstance(v, (pd.DataFrame, pd.Series))}
    if isinstance(d, (list, tuple)):
        return [strip(v) for v in d]
    if isinstance(d, (np.floating, np.integer)):
        return d.item()
    if isinstance(d, np.bool_):
        return bool(d)
    return d


def write_md(r, path):
    title = "dry run (2021, open window)" if r["mode"] == "dry" else "locked validation read (2022–24)"
    L = [f"# xa-1 {title}", "", f"Written by `research/xasset/read.py`. Code {r['code_sha256'][:12]}. D: d = "
         f"{r['cfg']['d']}, L = {r['cfg']['L']}; trained on every {r['sub']}nd decision time; {len(r['refits'])} "
         "quarterly refits.", "", f"Quality gate: {'passed' if r['gate']['passed'] else 'FAILED'}"]
    for f in r["gate"]["failures"]:
        L.append(f"* {f}")
    L += ["", "## Coverage (A1)", "", "| year, horizon | eligible | expected | scored | share |", "|---|---:|---:|---:|---:|"]
    for k, v in r["coverage"].items():
        L.append(f"| {k} | {v['eligible']:,} | {v['expected']:,} | {v['scored']:,} | {v['share']:.4f} |")
    L += ["", "## Primary cells", "",
          "| cell | statistic | t | one-sided p | Holm p | conditions | confirmatory | passes | 95% interval | rule |",
          "|---|---:|---:|---:|---:|---|---|---|---|---|"]
    for c, d in r["decisions"].items():
        cond = ", ".join(f"{k} {'✓' if v else '✗'}" for k, v in d["conditions"].items())
        L.append(f"| {c} | {d['stat']:.6g} | {d['stat'] / d['se']:.2f} | {d['p']:.4g} | {d['holm_p']:.4g} | {cond} | "
                 f"{'yes' if d['confirmatory'] else 'no'} | {'**yes**' if d['passes'] else 'no'} | "
                 f"[{d['ci95'][0]:.4g}, {d['ci95'][1]:.4g}] | {d['precision_rule'] or '–'} |")
    pr = r["primary"]
    L += ["", "Volatility cells: QLIKE ratio (model / V0) and the statistic by year:", ""]
    for c in SD.PRIMARY[:6]:
        L.append(f"* {c}: ratio {pr[c]['ratio']:.4f}; by year {({y: round(v, 5) for y, v in pr[c]['years'].items()})}")
    L += ["", "Return cells:", ""]
    for c in ("D-ret-4", "D-ret-24"):
        x = pr[c]
        L.append(f"* {c}: rank IC {x['ic']['mean']:.4f} (t {x['ic']['t']:.2f}); net {x['book']['hL']['mean_net'] * 1e4:.2f}"
                 f" bp per period at 7 bp (gross {x['book']['hL']['mean_gross'] * 1e4:.2f}, turnover "
                 f"{x['book']['hL']['turnover']:.2f}), {x['book']['hR']['mean_net'] * 1e4:.2f} bp at 10 bp; by year at "
                 f"7 bp {({y: round(v * 1e4, 2) for y, v in x['years_hL'].items()})} bp")
    for c in ("B-ret-4", "B-ret-24"):
        x = pr[c]
        L.append(f"* {c}: R² gain {x['cw']['r2_gain']:.5f} (CW t {x['cw']['t']:.2f}); timing net at 10 bp "
                 f"{x['books']['hR']['timing_net'] * 1e4:.2f} bp vs long {x['books']['hR']['long_net'] * 1e4:.2f} bp per "
                 "period")
    L += ["", "## Secondary (measurement only)", ""]
    for k, v in r["secondary"].items():
        if "ratio" in v:
            L.append(f"* {k}: statistic {v['mean']:.6g} (t {v['t']:.2f}), ratio {v['ratio']:.4f}")
        elif "ic" in v:
            L.append(f"* {k}: IC {v['ic']['mean']:.4f} (t {v['ic']['t']:.2f}); net {v['book']['hL']['mean_net'] * 1e4:.2f}"
                     f" bp at 7 bp, {v['book']['hR']['mean_net'] * 1e4:.2f} bp at 10 bp")
        elif "scaled" in v:
            L.append(f"* {k}: scaled Sharpe {v['scaled']['sharpe']:.2f} ({v['scaled']['ann_return']:.1%}/yr, leverage "
                     f"{v['scaled']['mean_leverage']:.2f}); unscaled Sharpe {v['unscaled']['sharpe']:.2f}")
        elif "hL" in v:
            L.append(f"* {k}: net {v['hL']['mean_net'] * 1e4:.2f} bp at 7 bp (t {v['hL']['t']:.2f}), "
                     f"{v['hR']['mean_net'] * 1e4:.2f} bp at 10 bp; turnover {v['hL']['turnover']:.2f}")
        elif "cw" in v:
            L.append(f"* {k}: R² gain {v['cw']['r2_gain']:.5f} (CW t {v['cw']['t']:.2f})")
        elif "mean" in v:
            L.append(f"* {k}: {v['mean'] * 1e4:.2f} bp per period (t {v['t']:.2f})")
    L += ["", f"Run time {r['seconds']} s."]
    open(path, "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
