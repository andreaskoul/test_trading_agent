"""xa-2 dry run (2024, open window) and the locked test read (2025-01-01 .. 2026-11-30), PREREG_xasset2.md §6–§8.

    CRYPTO_DATA=/home/user/crypto_data python3 -I -W ignore research/xasset2/read2.py dry
    CRYPTO_DATA=/home/user/crypto_data XA2_LOCK=reports/research/xasset2/LOCK.json \\
        python3 -I -W ignore research/xasset2/read2.py test

Quarterly refits on expanding windows from the first universe month (purge 24 h): 2024's four in the dry run, the
eight of §6 in the test. Each refit's forecasts are cached, so a restarted run resumes. The records
(READ2_<mode>.json / .md) are written, committed and pushed first; the run then exits non-zero if the quality gate
failed (CLAUDE.md rule 9). Input defects (a news file that differs from its run's manifest, a news run without the
§8 placement counts, a development universe or news run changed since the lock) refuse the run before anything is
computed.

News (§2.4, A7 item 2): the development run (2020-01-01 .. 2024-12-31) is frozen at first use; the test window's
values come from the post-lock run started 2024-12-31 23:00 (its first decision time is 2025-01-01 00:00; build.grid
gives it a 120-day warm-up). Each decision time reads the run that covers it.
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
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "xasset"))
import models as MD  # noqa: E402  (xa-1)
import models2 as M2  # noqa: E402
import panel2 as P2  # noqa: E402
import study2 as S2  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research", "xasset2")
LOCK = "reports/research/xasset2/LOCK.json"
MODES = {"dry": ("2024-01-01", "2024-12-31"), "test": ("2025-01-01", "2026-11-30")}
YEARS = {"dry": (2024,), "test": (2025, 2026)}
DEV_END = pd.Timestamp("2024-12-31 23:00", tz="UTC")              # the last development decision time
NEWS = {"dev": os.path.join(P2.XDIR, "news", "20200101_20241231"),
        "test": os.path.join(P2.XDIR, "news", "20241231_20261130")}
MODELS = os.path.join(P2.ROOT, "models")                           # the frozen news maps (crypto-news A2/A3)
HQ_SCORES = os.path.join(P2.ROOT, "hq", "scores.parquet")          # the frozen hq-1 scores (H1)
# §8 quality gate as amended by A7 item 1 (xa-1 A1 (a)-(c)), per year of the read and horizon: panel2.GATE, judged by
# panel2.coverage_conditions (the function dev_coverage.py records for the development years)
GATE = P2.GATE
CODE_FILES = [os.path.join(HERE, f) for f in ("universe.py", "hourly2.py", "panel2.py", "models2.py", "study2.py",
                                              "news2.py", "window.py", "dev2.py", "read2.py")] + \
             [os.path.join(os.path.dirname(HERE), "xasset", f) for f in ("evalx.py", "models.py", "study.py",
                                                                        "panel.py", "hourly.py")]
BRANCH = "local/elegant-thompson-cqowrb"


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def code_sha():
    h = hashlib.sha256()
    for p in CODE_FILES:
        h.update(open(p, "rb").read())
    return h.hexdigest()


def tracked(path):
    return subprocess.run(["git", "-C", REPO, "ls-files", "--error-unmatch", path], capture_output=True).returncode == 0


def refs():
    """The frozen files the gate compares with (§8): the news maps and the hq-1 scores. The lock records these."""
    return {"news_models": {"umap10": sha(os.path.join(MODELS, "umap10.pkl")),
                            "pca10": sha(os.path.join(MODELS, "pca10.pkl")),
                            "g11_axes": sha(os.path.join(MODELS, "g11_axes.npy"))},
            "hq_scores_sha256": sha(HQ_SCORES)}


def load_lock(mode):
    if mode == "dry":
        dev = json.load(open(os.path.join(REP, "DEV2.json")))
        return dict(refs(), cfg=dev["chosen"], power=dev["power"], confirmatory=dev["confirmatory"], buckets=None)
    if os.environ.get("XA2_LOCK") != LOCK or not tracked(LOCK):
        raise SystemExit(f"refused: the test read needs XA2_LOCK={LOCK}, a committed file")
    L = json.load(open(os.path.join(REPO, LOCK)))
    if L["code_sha256"] != code_sha():
        raise SystemExit("refused: the code differs from the lock")
    return L


def quarter_starts(start, stop):
    q = pd.date_range(pd.Timestamp(start, tz="UTC"), pd.Timestamp(stop, tz="UTC"), freq="QS")
    return list(q) if len(q) and q[0] == pd.Timestamp(start, tz="UTC") else [pd.Timestamp(start, tz="UTC")] + list(q)


# ---------------------------------------------------------------- inputs: refusals before anything is computed

def runs(mode):
    names = ["dev"] if mode == "dry" else ["dev", "test"]
    return [(n, NEWS[n], NEWS[n] + "_nocc") for n in names]


def check_inputs(mode, L):
    """input_defect refusals (CLAUDE.md rule 2): every news file equals its run's manifest; every run records the §8
    placement counts; in the test, the development universe months and news runs are unchanged since the lock."""
    bad = []
    for n, a, b in runs(mode):
        for folder in (a, b):
            mp = os.path.join(folder, "manifest.json")
            if not os.path.exists(mp):
                bad.append(f"news run {folder} has no manifest")
                continue
            man = json.load(open(mp))
            for f, h in man["files"].items():
                if sha(os.path.join(folder, f)) != h:
                    bad.append(f"news file {os.path.basename(folder)}/{f} differs from its manifest")
            if "unplaced" not in man:
                bad.append(f"news run {os.path.basename(folder)} has no placement counts (written before A7)")
    if mode == "test":
        cur = json.load(open(os.path.join(P2.XDIR, f"universe_{P2.W.last_month()}.json")))["universe"]
        changed = sorted(m for m, s in L["dev_universe"].items() if sorted(cur.get(m, [])) != sorted(s))
        if changed:
            bad.append(f"development universe months changed since the lock: {changed[:5]}")
        for folder in (NEWS["dev"], NEWS["dev"] + "_nocc"):              # frozen at first use (§2.4; CLAUDE.md rule 4)
            nm = os.path.basename(folder)
            if sha(os.path.join(folder, "manifest.json")) != L["dev_news"].get(nm):
                bad.append(f"development news run {nm} differs from the lock's manifest")
    if bad:
        raise SystemExit("input_defect: " + "; ".join(bad))


def news_for(mode):
    """Every set and flag from the run that covers each decision time: the development run to DEV_END, the test run
    after it. A run's frames are cut at the boundary, so no time is read from two runs."""
    parts = [M2.load_news(a, b) for _, a, b in runs(mode)]
    if len(parts) == 1:
        return parts[0]
    dv, ts = parts
    out = {"sets": {}, "flags": {}}
    for name in dv["sets"]:
        (c0, m0), (c1, m1) = dv["sets"][name], ts["sets"][name]
        t0 = c0.index.get_level_values("t")
        t1 = c1.index.get_level_values("t")
        coin = pd.concat([c0[t0 <= DEV_END], c1[t1 > DEV_END]]).sort_index()
        market = pd.concat([m0[m0.index <= DEV_END], m1[m1.index > DEV_END]])
        out["sets"][name] = (coin, market)
        f0, f1 = dv["flags"][name], ts["flags"][name]
        out["flags"][name] = pd.concat([f0[f0.index <= DEV_END], f1[f1.index > DEV_END]])
    return out


# ---------------------------------------------------------------- quality gate (§8)

def gate(P, D, ev_idx, preds, refit_ranges, L, mode):
    fails = []
    start, stop = MODES[mode]
    win = (P["dec"] >= pd.Timestamp(start, tz="UTC")) & (P["dec"] <= pd.Timestamp(stop, tz="UTC") + pd.Timedelta("23h"))
    rep, months = P2.coverage(dict(P, win=win))                    # the read's own years only
    a, b, small = P2.coverage_conditions(rep, {m: n for m, n in months.items() if start[:7] <= m <= stop[:7]}, GATE)
    for key, v in a.items():
        fails.append(f"{key}: unexplained loss {v['short']} rows / not expected {v['scored_not_expected']} (A7 1a)")
    for key, share in b.items():
        fails.append(f"{key}: scored {share:.4f} of eligible < {GATE['scored_min_share']} (A7 1b)")
    if small:
        fails.append(f"months with < {GATE['min_symbols']} eligible symbols: {small} (A7 1c)")
    for name, d in preds.items():
        for key, v in d.items():
            if not isinstance(v, np.ndarray) or len(v) != len(ev_idx):
                continue
            H = int("".join(ch for ch in key if ch.isdigit()) or 0)
            okH = D[f"ok{H}"][ev_idx] if H in S2.HZ else np.ones(len(ev_idx), bool)
            if not np.isfinite(v[okH]).all():
                fails.append(f"{name} {key}: non-finite forecasts on scored rows")
            for a, b in refit_ranges:
                seg = v[a:b][okH[a:b]]
                if len(seg) and np.nanstd(seg) == 0:
                    fails.append(f"{name} {key}: constant forecasts in a refit")
    if mode == "test":
        hm = json.load(open(os.path.join(P2.XDIR, f"hourly_manifest_{P2.W.last_month()}.json")))["files"]
        changed = sorted(k for k, h in L["dev_hourly"].items() if hm.get(k, {}).get("sha256") != h)
        if changed:
            fails.append(f"frozen development hourly files changed since the lock: {changed[:5]}")
    now = refs()
    if now != {k: L[k] for k in now}:
        fails.append(f"frozen news maps or hq-1 scores differ from the {'lock' if mode == 'test' else 'files'}")
    for n, a, b in runs(mode):
        for folder in (a, b):
            man = json.load(open(os.path.join(folder, "manifest.json")))
            nm = os.path.basename(folder)
            if man["models"] != L["news_models"]:
                fails.append(f"news run {nm}: frozen model files differ from the lock's sha256")
            if man["hq"] != L["hq_scores_sha256"]:
                fails.append(f"news run {nm}: hq-1 scores differ from the lock's sha256 (H1 rule)")
            if any(v != 0 for v in man["unplaced"].values()):
                fails.append(f"news run {nm}: kept headlines without a coordinate or an A3 assignment "
                             f"{man['unplaced']} (A7 item 3)")
    return fails, rep, months


def decide(prim, L, mode):
    """§7.2–7.3: Holm over the fifteen, the programme bar, the conditions, the confirmatory set; for the other cells
    the 95% interval and xa-1's precision rules (its §7.3; A2 item 11 for B-ret; A7 item 4 for the N cells)."""
    conf = set(L["confirmatory"])
    d = S2.decide(prim, YEARS[mode], conf)
    for c in S2.PRIMARY:
        stat, se, n = S2.stat_and_se(prim, c)
        lo, hi = stat - 1.96 * se, stat + 1.96 * se
        if c.startswith("P-ret"):
            hr = prim[c]["book"]["hR"]
            lo_r = hr["mean_net"] - 1.96 * hr["se"]
        elif c.startswith("N-ret"):
            hr = prim[c]["hR"]
            lo_r = hr["mean"] - 1.96 * hr["se"]
        if c.startswith(("P-ret", "N-ret")):
            rule = "stop" if hi < 0 else ("propose a powered read on new data" if lo_r > 0 else "measurement only")
        elif c.startswith("B-ret"):
            hb = prim[c]["books"]["hR"]
            rule = "stop" if hi < 0 else ("propose a powered read on new data"
                                          if lo > 0 and hb["timing_net"] > hb["long_net"] else "measurement only")
        else:
            rule = "stop" if hi < 0 else ("propose a powered read on new data" if lo > 0 else "measurement only")
        d[c].update({"stat": stat, "se": se, "n": n, "ci95": [lo, hi], "precision_rule": None if c in conf else rule})
    return d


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


# ---------------------------------------------------------------- main

def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode not in MODES:
        raise SystemExit(f"mode must be one of {list(MODES)}")
    import torch
    torch.set_num_threads(4)
    t0 = time.time()
    L = load_lock(mode)
    check_inputs(mode, L)
    start, stop = MODES[mode]
    uni, _ = P2.load_universe()
    dec_start = pd.Timestamp(min(uni) + "-01", tz="UTC")
    P = P2.build(str(dec_start.date()), stop)
    D = M2.assemble(P, dec_start, news_for(mode))
    dec = pd.DatetimeIndex(D["dec"])
    if L["buckets"] is None:                      # dry run: the lock's rule, all development decision times (A5 item 3)
        B = MD.fit_buckets(P["f"]["S"][np.unique(D["k"][dec <= DEV_END])])
    else:
        B = {k: np.array(v) for k, v in L["buckets"].items()}
    taus = quarter_starts(start, stop)
    cache = os.path.join(P2.XDIR, f"read2_{mode}_{code_sha()[:12]}")
    os.makedirs(cache, exist_ok=True)
    parts, ranges, metas, pos = [], [], [], 0
    end_t = pd.Timestamp(stop, tz="UTC") + pd.Timedelta("23h")
    for i, tau in enumerate(taus):
        nxt = taus[i + 1] if i + 1 < len(taus) else end_t + pd.Timedelta("1h")
        ev_idx = np.where((dec >= tau) & (dec < nxt))[0]
        f = os.path.join(cache, f"refit_{tau.date()}.pkl")
        if os.path.exists(f):
            idx, out, meta = pickle.load(open(f, "rb"))
            if not np.array_equal(idx, ev_idx):
                raise SystemExit(f"cached refit {f} has different rows")
            log(f"refit {tau.date()}: cached")
        else:
            log(f"refit {tau.date()}: {len(ev_idx)} forecast rows")
            t1 = time.time()
            out, meta = S2.fit_predict(D, tau, ev_idx, L["cfg"], B, dec_start, log=log)
            meta["seconds"] = round(time.time() - t1)
            pickle.dump((ev_idx, out, meta), open(f + ".tmp", "wb"))
            os.replace(f + ".tmp", f)
        parts.append((ev_idx, out))
        metas.append(meta)
        ranges.append((pos, pos + len(ev_idx)))
        pos += len(ev_idx)
    idx, preds = S2.concat_preds(parts)
    prim, sec = S2.evaluate(D, idx, preds, B, P)
    fails, cov, months = gate(P, D, idx, preds, ranges, L, mode)
    dec_ = decide(prim, L, mode)
    rec = {"mode": mode, "window": [start, stop], "code_sha256": code_sha(), "cfg": L["cfg"],
           "refits": [str(t) for t in taus], "meta": metas, "coverage": cov, "gate_rule": GATE,
           "buckets": {k: np.asarray(v).tolist() for k, v in B.items()},
           "universe_sizes": {m: n for m, n in months.items() if start[:7] <= m <= stop[:7]},
           "news_on_rows": {k[3:]: int((D[k][idx] > 0).sum()) for k in D if k.startswith("on_")},
           "forecast_rows": int(len(idx)), "primary": strip(prim), "secondary": strip(sec),
           "decisions": strip(dec_), "gate": {"passed": not fails, "failures": fails},
           "seconds": round(time.time() - t0)}
    tag = f"READ2_{mode}"
    json.dump(rec, open(os.path.join(REP, tag + ".json"), "w"), indent=1, default=float)
    write_md(rec, os.path.join(REP, tag + ".md"))
    log("records written; gate", "passed" if not fails else f"FAILED: {fails}")
    ok = commit_push([os.path.join(REP, tag + ".json"), os.path.join(REP, tag + ".md")],
                     f"xa-2: {mode} read records (gate {'passed' if not fails else 'FAILED'})")
    if not ok:
        print("push failed")
        sys.exit(1)
    sys.exit(1 if fails else 0)


def strip(d):
    if isinstance(d, dict):
        return {str(k): strip(v) for k, v in d.items() if not isinstance(v, (pd.DataFrame, pd.Series))}
    if isinstance(d, (list, tuple, set)):
        return [strip(v) for v in d]
    if isinstance(d, (np.floating, np.integer)):
        return d.item()
    if isinstance(d, np.bool_):
        return bool(d)
    return d


def write_md(r, path):
    title = "dry run (2024, open window; checks the pipeline and the gate only)" if r["mode"] == "dry" else \
        "locked test read (2025-01-01 – 2026-11-30)"
    L = [f"# xa-2 {title}", "", f"Written by `research/xasset2/read2.py`. Code {r['code_sha256'][:12]}. D-P and D-PN: "
         f"d = {r['cfg']['d']}, L = {r['cfg']['L']}; {len(r['refits'])} quarterly refits; {r['forecast_rows']:,} "
         "forecast rows.", "", f"Quality gate: {'passed' if r['gate']['passed'] else 'FAILED'}"]
    for f in r["gate"]["failures"]:
        L.append(f"* {f}")
    if r["mode"] == "dry":
        L += ["", "The B cells here are in-sample (centroids fitted on every development decision, A5 item 3) and no "
              "cell of this run is read as a result."]
    L += ["", "## Coverage (years of this read)", "", "| year, horizon | eligible | expected | scored | share |",
          "|---|---:|---:|---:|---:|"]
    for k, v in r["coverage"].items():
        L.append(f"| {k} | {v['eligible']:,} | {v['expected']:,} | {v['scored']:,} | {v['share']:.4f} |")
    L += ["", f"Eligible symbols by month: {r['universe_sizes']}.", "",
          f"News-on forecast rows by set: {r['news_on_rows']}.", "", "## Primary cells", "",
          "| cell | statistic | t | one-sided p | Holm p | conditions | confirmatory | passes | 95% interval | rule |",
          "|---|---:|---:|---:|---:|---|---|---|---|---|"]
    for c, d in r["decisions"].items():
        cond = ", ".join(f"{k} {'✓' if v else '✗'}" for k, v in d["conditions"].items())
        t = d["stat"] / d["se"] if d["se"] and d["se"] > 0 else float("nan")
        L.append(f"| {c} | {d['stat']:.6g} | {t:.2f} | {d['p']:.4g} | {d['holm']:.4g} | {cond} | "
                 f"{'yes' if d['confirmatory'] else 'no'} | {'**yes**' if d['pass'] else 'no'} | "
                 f"[{d['ci95'][0]:.4g}, {d['ci95'][1]:.4g}] | {d['precision_rule'] or '–'} |")
    pr = r["primary"]
    L += ["", "Volatility cells: QLIKE ratio and the statistic by year:", ""]
    for c in S2.PRIMARY:
        if "-vol-" in c:
            L.append(f"* {c}: ratio {pr[c]['ratio']:.4f}; by year "
                     f"{({y: round(v, 5) for y, v in pr[c]['years'].items()})}")
    L += ["", "Return cells:", ""]
    for c in ("P-ret-4", "P-ret-24"):
        x = pr[c]
        L.append(f"* {c}: rank IC {x['ic']['mean']:.4f} (t {x['ic']['t']:.2f}); net {x['book']['hL']['mean_net'] * 1e4:.2f}"
                 f" bp per period at 7 bp (gross {x['book']['hL']['mean_gross'] * 1e4:.2f}, turnover "
                 f"{x['book']['hL']['turnover']:.2f}), {x['book']['hR']['mean_net'] * 1e4:.2f} bp at 10 bp; by year at "
                 f"7 bp {({y: round(v * 1e4, 2) for y, v in x['years_hL'].items()})} bp")
    for c in ("B-ret-4", "B-ret-24"):
        x = pr[c]
        L.append(f"* {c}: R² gain {x['cw']['r2_gain']:.5f} (CW t {x['cw']['t']:.2f}); timing net at 10 bp "
                 f"{x['books']['hR']['timing_net'] * 1e4:.2f} bp vs long {x['books']['hR']['long_net'] * 1e4:.2f} bp")
    for c in ("N-ret-4", "N-ret-24"):
        x = pr[c]
        L.append(f"* {c}: difference {x['mean'] * 1e4:.2f} bp per covered period at 7 bp (t {x['t']:.2f}, "
                 f"{x['periods']} periods), {x['hR']['mean'] * 1e4:.2f} bp at 10 bp; D-PN's own net at 10 bp "
                 f"{x['pn_net_hR'] * 1e4:.2f} bp")
    L += ["", "## Secondary (measurement only)", ""]
    for k, v in r["secondary"].items():
        if "ratio" in v:
            L.append(f"* {k}: statistic {v['mean']:.6g} (t {v['t']:.2f}), ratio {v['ratio']:.4f}")
        elif "ic" in v:
            L.append(f"* {k}: IC {v['ic']['mean']:.4f} (t {v['ic']['t']:.2f}); net at 7 bp "
                     f"{v['book']['hL']['mean_net'] * 1e4:.2f} bp, at 10 bp {v['book']['hR']['mean_net'] * 1e4:.2f} bp")
        elif "cw" in v:
            L.append(f"* {k}: R² gain {v['cw']['r2_gain']:.5f}, CW t {v['cw']['t']:.2f}")
        elif "scaled" in v:
            L.append(f"* {k}: Sharpe scaled {v['scaled']['sharpe']:.2f}, unscaled {v['unscaled']['sharpe']:.2f}")
        elif "mean" in v:
            L.append(f"* {k}: {v['mean'] * 1e4:.2f} bp per period (t {v['t']:.2f})")
    L += ["", "## Refits", "", "| refit | train rows | fit | stop | seconds |", "|---|---:|---:|---:|---:|"]
    for m in r["meta"]:
        L.append(f"| {m['tau'][:10]} | {m['train_rows']} | {m['fit_rows']} | {m['stop_rows']} | {m.get('seconds', '')} |")
    L += ["", f"Run time {r['seconds']} s."]
    open(path, "w").write("\n".join(L) + "\n")


if __name__ == "__main__":
    main()
