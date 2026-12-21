"""Evaluation of PREREG_VOL.md §6–§8 with Amendments 2 and 3.

    PY=~/.fund-runner/venv-vol/bin/python
    $PY -I research/volforecast/evaluate.py dev     # development read (open), every class in one run -> DEV_VOL.json
    $PY -I research/volforecast/evaluate.py read    # THE out-of-sample read, once -> RESULT_VOL.json / .md

Targets (Amendment 3 (1)): the primary is the close-to-close residual variance `cc` (y_H_r2), the quantity the stops
face; realised variance `rv` (y_H) is secondary. The development run truncates each panel at its development end and
must run on committed code; it stamps the commit. The read refuses unless the study's code is committed, unchanged
since that stamp, the panels match the committed manifest, the contract tests pass and no lock exists here or on the
remote; it commits and pushes READ_VOL.lock before computing anything.
"""
import json
import math
import os
import subprocess
import sys
from datetime import datetime, timezone

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import data as DATA  # noqa: E402
import features as FE  # noqa: E402
import models as M  # noqa: E402
import noise as NZ  # noqa: E402

OOS_END = "2026-11-27"
WINDOWS = {"stock": {"dev": ("2019-01-02", "2021-12-31"), "oos": ("2022-01-03", OOS_END)},
           "etf": {"dev": ("2019-01-02", "2021-12-31"), "oos": ("2022-01-03", OOS_END)},
           "index": {"dev": ("1995-01-02", "2021-12-31"), "oos": ("2022-01-03", OOS_END)},
           "crypto": {"dev": ("2019-07-01", "2021-12-31"), "oos": ("2022-01-01", OOS_END)}}
FRESH = ("2026-01-01", OOS_END)
N_PROGRAMME = 44
ALPHA_PRIMARY = 0.10 / N_PROGRAMME
C2_HALF, C2_BURN = 252, 252
C3_ETA, C3_ALPHA = 0.5, 1 / 252
SEED = 20261128
LOCK = os.path.join(HERE, "READ_VOL.lock")
BRANCH = "research/volforecast-20261128"
CODE = ["PREREG_VOL.md", "data.py", "features.py", "models.py", "evaluate.py", "noise.py", "test_vol.py",
        "test_noise.py", "DATA_MANIFEST.json"]
TARGETS = {"cc": "_r2", "rv": ""}                    # suffix of the target column: y{H}{suffix}


# ===================================================================================== guards
def git(*a, cwd=ROOT):
    return subprocess.run(["git", *a], capture_output=True, text=True, cwd=cwd)


def dirty(paths, cwd=ROOT):
    """Paths with uncommitted changes (or untracked) under `cwd`."""
    out = []
    for p in paths:
        r = git("status", "--porcelain", "--", p, cwd=cwd)
        if r.stdout.strip():
            out.append(p)
    return out


def head(cwd=ROOT):
    return git("rev-parse", "HEAD", cwd=cwd).stdout.strip()


def lock_exists(cwd=ROOT, lock_rel="research/volforecast/READ_VOL.lock", refs=None):
    """A lock in the working tree, in HEAD, or on any remote ref of this study (a second read is refused)."""
    if os.path.exists(os.path.join(cwd, lock_rel)):
        return "working tree"
    for ref in refs if refs is not None else ["HEAD", f"origin/{BRANCH}", "origin/main"]:
        if git("cat-file", "-e", f"{ref}:{lock_rel}", cwd=cwd).returncode == 0:
            return ref
    return None


def load_panel(cls):
    """A panel only if its sha256 matches the committed manifest (rule 4; review must-fix 4)."""
    p = os.path.join(DATA.CACHE, f"panel_{cls}.parquet")
    want = DATA.load_manifest().get("panels", {}).get(cls)
    if want is None or not os.path.exists(p) or DATA.sha(p) != want:
        raise SystemExit(f"refusing: panel_{cls}.parquet does not match the manifest")
    return pd.read_parquet(p)


def study_paths():
    return [os.path.join("research", "volforecast", f) for f in CODE]


# ===================================================================================== losses and tests
def qlike(y, f):
    with np.errstate(divide="ignore", invalid="ignore"):
        return y / f - np.log(y / f) - 1


def lstar(y, f):
    """y/f + log f: QLIKE minus a term in y only; identical differentials, defined at y = 0."""
    return y / f + np.log(f)


def nw_se(d, lag):
    d = np.asarray(d, float)
    d = d - d.mean()
    n = len(d)
    v = d @ d / n
    for k in range(1, lag + 1):
        v += 2 * (1 - k / (lag + 1)) * (d[k:] @ d[:-k]) / n
    return math.sqrt(max(v, 0) / n)


def dm(daily_ref, daily_m, H):
    d = (daily_ref - daily_m).dropna()
    n = len(d)
    lag = max(2 * H, math.ceil(n ** (1 / 3)))
    se = nw_se(d.values, lag)
    t = d.mean() / se if se > 0 else np.nan
    return {"mean_gain": float(d.mean()), "se": float(se), "t": float(t), "n_days": int(n), "nw_lag": lag,
            "p_one_sided": float(1 - stats.norm.cdf(t)), "p_two_sided": float(2 * (1 - stats.norm.cdf(abs(t))))}


def holm(ps):
    keys = sorted(ps, key=ps.get)
    m, out, run = len(keys), {}, 0.0
    for i, k in enumerate(keys):
        run = max(run, min(1.0, (m - i) * ps[k]))
        out[k] = run
    return out


# ===================================================================================== combinations C2, C3
def adaptive(F, Y, end, cls, H):
    """C2 (discounted inverse-QLIKE, half-life 252 days of the class calendar, 252 scored days of burn-in) and C3
    (fixed share, eta 1/2, alpha 1/252), scored on the primary (close-to-close) target. Amendment 3 (3): weights at
    origin t use only scores dated strictly before t, so a target closing later on t's date (a US close after an
    Asian origin) never informs the weight."""
    comps = M.COMBO[cls]
    ok = F[comps].notna().all(1) & np.isfinite(Y) & (Y > 0) & end.notna()
    L = pd.DataFrame({m: qlike(Y[ok], F.loc[ok, m]) for m in comps})
    L["sd"] = end[ok].values
    daily = L.groupby("sd")[comps].mean().sort_index()
    origins = np.sort(F.index.get_level_values("date").unique().values)
    cal = np.union1d(origins, daily.index.values)
    dl = daily.reindex(cal)
    delta = 0.5 ** (1 / C2_HALF)
    num = np.zeros(len(comps))
    den, scored = 0.0, 0
    w3 = np.full(len(comps), 1 / len(comps))
    W2, W3 = {}, {}
    for d in cal:
        num *= delta
        den *= delta
        # weights for origins on d are fixed BEFORE d's own scores are added
        W2[d] = (1 / (num / den)) / (1 / (num / den)).sum() if scored >= C2_BURN else np.full(len(comps), 1 / len(comps))
        W3[d] = w3.copy()
        row = dl.loc[d].values
        if np.isfinite(row).all():
            num += row
            den += 1
            scored += 1
            v = w3 * np.exp(-C3_ETA * row)
            v /= v.sum()
            w3 = (1 - C3_ALPHA) * v + C3_ALPHA / len(comps)
    dates = F.index.get_level_values("date").values
    w2 = np.array([W2[d] for d in dates])
    w3a = np.array([W3[d] for d in dates])
    X = F[comps].values
    return pd.Series((w2 * X).sum(1), index=F.index), pd.Series((w3a * X).sum(1), index=F.index), \
        {"C2_last": dict(zip(comps, np.round(W2[cal[-1]], 4))), "C3_last": dict(zip(comps, np.round(W3[cal[-1]], 4)))}


# ===================================================================================== economic measures
def forward_sum(ret, H):
    """Sum of returns over t+1..t+H, complete windows only (NaN on any missing or masked day)."""
    v = ret.shift(-1)
    return v[::-1].rolling(H, min_periods=H).sum()[::-1]


def stop_hits(P, F, H, models, rows):
    """Random-direction positions, barrier -2W at closes, W = sqrt(forecast): share of windows that hit, both sides."""
    from numpy.lib.stride_tricks import sliding_window_view as swv
    out = {m: [0, 0] for m in models}
    Fr = F.loc[rows, models]
    for a, g in Fr.groupby(level="asset", sort=False):
        r = P.loc[a, "ret"].astype(float)
        rv = r.values
        T = len(rv)
        if T < H + 2:
            continue
        c = np.r_[0.0, np.nancumsum(rv)]                                         # c[q] = sum r[0..q-1]
        isn = np.r_[0, np.cumsum(np.isnan(rv))]
        pos = r.index.get_indexer(g.index.get_level_values("date"))
        ok = (pos >= 0) & (pos + H < T)
        pos_ok = pos[ok]
        ok_idx = np.where(ok)[0]
        clean = isn[pos_ok + H + 1] - isn[pos_ok + 1] == 0                          # no missing/masked day in t+1..t+H
        pos_ok, ok_idx = pos_ok[clean], ok_idx[clean]
        if not len(pos_ok):
            continue
        win = swv(c[2:], H)                                                          # win[p] = c[p+2 .. p+H+1]
        base = c[pos_ok + 1]
        lo = win[pos_ok].min(1) - base
        hi = win[pos_ok].max(1) - base
        for m in models:
            W = np.sqrt(g[m].values[ok_idx])
            out[m][0] += int((lo <= -2 * W).sum() + (hi >= 2 * W).sum())
            out[m][1] += 2 * len(W)
    theory = 2 * stats.norm.cdf(-(2 + 0.5826 / math.sqrt(H)))
    return {m: (v[0] / v[1] if v[1] else None) for m, v in out.items()}, theory


# ===================================================================================== scoring one target
def score(F, Yt, H, cols, which):
    """Every loss-based statistic of one target on the common rows."""
    Ls = pd.DataFrame({m: lstar(Yt.values, F[m].values) for m in cols}, index=F.index)
    daily = Ls.groupby(level="date").mean()
    pos = Yt.values > 0
    lev = {m: float(np.mean(qlike(Yt.values[pos], F[m].values[pos]))) for m in cols}
    r = {"n_days": int(len(daily)), "mean_qlike": lev,
         "ratio_to_S0": {m: lev[m] / lev["S0"] for m in cols}, "ratio_to_S1": {m: lev[m] / lev["S1"] for m in cols}}
    for ref in ("S0", "S1"):
        tests = {m: dm(daily[ref], daily[m], H) for m in cols if m != ref}
        adj = holm({m: t["p_two_sided"] for m, t in tests.items()})
        for m in tests:
            tests[m]["p_holm"] = float(adj[m])
        r[f"vs_{ref}"] = tests
    from arch.bootstrap import MCS
    mcs = MCS(daily, size=0.10, reps=1000, block_size=max(5, H), method="R", bootstrap="stationary", seed=SEED)
    mcs.compute()
    r["mcs_90_included"] = sorted(mcs.included)
    r["mcs_pvalues"] = {k: float(v) for k, v in mcs.pvalues["Pvalue"].items()}
    r["realised_over_forecast"] = {m: float(Yt.sum() / F[m].sum()) for m in cols}
    r["mz_slope_intercept"] = {m: [float(x) for x in np.polyfit(F[m].values, Yt.values, 1)] for m in cols}
    if which == "oos":
        fresh = (daily.index >= pd.Timestamp(FRESH[0])) & (daily.index <= pd.Timestamp(FRESH[1]))
        df = daily[fresh]
        r["fresh_2026"] = {"n_days": int(len(df)), "vs_S0": {m: dm(df["S0"], df[m], H) for m in cols if m != "S0"}}
    return r, daily


# ===================================================================================== one class, one window
def truncate(P, until, horizons):
    P = P[P.index.get_level_values("date") <= pd.Timestamp(until)].copy()
    for H in horizons:
        late = pd.to_datetime(P[f"end{H}"]) > pd.Timestamp(until)
        P.loc[late, [f"y{H}", f"y{H}_r2"]] = np.nan
    return P


def evaluate_class(cls, which, P=None):
    a, b = WINDOWS[cls][which]
    horizons = FE.HORIZONS_BY_CLASS[cls]
    P = load_panel(cls) if P is None else P
    if which == "dev":
        P = truncate(P, b, horizons)
    garch = M.garch_states(P) if "S2" in M.CLASS_MODELS[cls] else None
    res = {"garch": dict(M.GARCH_LOG)}
    Nn = NZ.intraday_noise_cached(cls) if cls != "index" else None
    for H in horizons:
        F = M.forecasts(P, cls, H, b, garch)
        Ycc = P[f"y{H}_r2"].astype(float).reindex(F.index)
        Yrv = P[f"y{H}"].astype(float).reindex(F.index)
        end = pd.to_datetime(P[f"end{H}"]).reindex(F.index)
        F["C2"], F["C3"], wts = adaptive(F, Ycc, end, cls, H)
        dates = F.index.get_level_values("date")
        win = (dates >= pd.Timestamp(a)) & (dates <= pd.Timestamp(b)) & (end <= pd.Timestamp(b)).values
        if cls == "stock":
            win &= P["member"].reindex(F.index).fillna(False).astype(bool).values
            win &= ~P["masked"].reindex(F.index).fillna(False).astype(bool).values
        cols = list(F.columns)
        fin = np.isfinite(F[cols].values).all(1) & (F[cols].values > 0).all(1)
        good = win & fin & np.isfinite(Ycc.values) & (Ycc.values >= 0) & np.isfinite(Yrv.values) & (Yrv.values >= 0)
        Fg = F[good]
        rH = {"n_rows": int(good.sum()), "n_assets": int(Fg.index.get_level_values("asset").nunique()),
              "adaptive_weights_last": wts}
        for tg, Yt in (("cc", Ycc[good]), ("rv", Yrv[good])):
            rH[tg], daily = score(Fg, Yt, H, cols, which)
            if tg == "cc" and cls == "stock" and H == 22 and which == "dev":
                rH["daily_gain_C1_vs_S0_cc"] = (daily["S0"] - daily["C1"]).to_dict()
        if cls == "index":
            rH["rv"] = "identical to cc for indices (the daily proxy is the squared return)"
        z = (P["ret"].astype(float).groupby(level="asset", group_keys=False).apply(lambda s: forward_sum(s, H))
             .reindex(Fg.index).values)
        okz = np.isfinite(z)
        rH["tracking_std_z"] = {m: float(np.std(z[okz] / np.sqrt(Fg[m].values[okz]))) for m in cols}
        if cls == "stock" and H == 22:
            hits, theory = stop_hits(P, Fg, H, ["S0", "S1", "C1", "C2", "C3"], Fg.index)
            rH["stop_hit"] = {"rates": hits, "theory": theory}
        # ---- Amendment 2: noise
        nz = {"A1_rv_target": NZ.measurement_share(P, cls, H, Fg, Fg.index)}
        if Nn is not None:
            nz["A2"] = NZ.microstructure_summary(Nn, Fg.index, P if cls == "stock" else None)
            nz["B1"] = NZ.measurement_predictability(P, cls, Fg.index, b)
            nz["B1_harq_gap_by_noise_quintile"] = NZ.harq_gain_by_noise(P, F, Yrv, Fg.index, cls)
        s, s0, e, coefs = NZ.error_scale(P, F, Ycc, end, cls, H, b)
        nz["B2_cc"] = NZ.forecast_noise_eval(F, Ycc, Fg.index, s, s0, e, H, P, cls)
        nz["B2_coefs_last_year"] = coefs[max(coefs)] if coefs else None
        rH["noise"] = nz
        res[f"H{H}"] = rH
        print(f"{cls} {which} H={H}: rows {rH['n_rows']:,}, days {rH['cc']['n_days']}, C1/S0 cc "
              f"{rH['cc']['ratio_to_S0']['C1']:.3f}, MCS {rH['cc']['mcs_90_included']}", flush=True)
    return res


# ===================================================================================== dev and power
def nyse_sessions(a, b):
    import pandas_market_calendars as mcal
    return len(mcal.get_calendar("NYSE").valid_days(a, b))


def power(dev_stock):
    """DESIGN_RULES rule 3 from the development read, as registered: delta = min(0.5 x development gain, 0.05 x the
    development mean QLIKE of S0) on the primary (cc) target; the out-of-sample day count from the NYSE calendar."""
    d = pd.Series(dev_stock["H22"]["daily_gain_C1_vs_S0_cc"])
    H = 22
    lag = max(2 * H, math.ceil(len(d) ** (1 / 3)))
    sd_lr = nw_se(d.values, lag) * math.sqrt(len(d))
    base = dev_stock["H22"]["cc"]["mean_qlike"]["S0"]
    delta = min(0.5 * d.mean(), 0.05 * base)
    n_oos = nyse_sessions(WINDOWS["stock"]["oos"][0], OOS_END) - H
    z = stats.norm.ppf(1 - ALPHA_PRIMARY)
    P_ = float(stats.norm.cdf(delta * math.sqrt(n_oos) / sd_lr - z)) if sd_lr > 0 else 0.0
    return {"dev_mean_gain": float(d.mean()), "dev_long_run_sd": float(sd_lr), "delta": float(delta),
            "delta_rule": "min(0.5 x development gain, 0.05 x development mean QLIKE of S0), cc target",
            "n_oos_days": n_oos, "alpha": ALPHA_PRIMARY, "power": P_, "rule_3_met": P_ >= 0.5}


def dev():
    bad = dirty(study_paths())
    if bad:
        raise SystemExit(f"refusing: the development read runs on committed code only; uncommitted: {bad}")
    out = {"commit": head(), "written_utc": None,
           "note": "development read (open): windows of PREREG_VOL.md §5, panels truncated at each class's dev end; "
                   "all classes in one run on the commit above"}
    for cls in WINDOWS:
        out[cls] = evaluate_class(cls, "dev")
    out["power_primary"] = power(out["stock"])
    out["stock"]["H22"].pop("daily_gain_C1_vs_S0_cc", None)
    out["stock_build"] = DATA.load_manifest().get("stock_build")
    out["written_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json.dump(out, open(os.path.join(HERE, "DEV_VOL.json"), "w"), indent=1, default=float)


# ===================================================================================== the read
def read_guard():
    """Every reason the read must not run; empty when it may."""
    why = []
    b = dirty(study_paths() + [os.path.join("research", "volforecast", "DEV_VOL.json")])
    if b:
        why.append(f"uncommitted: {b}")
    where = lock_exists()
    if where:
        why.append(f"READ_VOL.lock already exists ({where}): the read is spent")
    dp = os.path.join(HERE, "DEV_VOL.json")
    if not os.path.exists(dp):
        why.append("DEV_VOL.json missing")
    else:
        dv = json.load(open(dp))
        if "power_primary" not in dv or not all(c in dv for c in WINDOWS):
            why.append("DEV_VOL.json lacks a class or the power table")
        stamp = dv.get("commit")
        if not stamp or git("merge-base", "--is-ancestor", stamp, "HEAD").returncode != 0:
            why.append("DEV_VOL.json's commit is not an ancestor of HEAD")
        elif git("diff", "--quiet", stamp, "HEAD", "--", *[p for p in study_paths()
                                                            if not p.endswith(("PREREG_VOL.md", "DATA_MANIFEST.json"))]).returncode:
            why.append("study code changed since the development read")
    for cls in WINDOWS:
        p = os.path.join(DATA.CACHE, f"panel_{cls}.parquet")
        if DATA.load_manifest().get("panels", {}).get(cls) != (DATA.sha(p) if os.path.exists(p) else None):
            why.append(f"panel_{cls}.parquet does not match the manifest")
    for t in ("test_vol.py", "test_noise.py"):
        if subprocess.run([sys.executable, "-I", os.path.join(HERE, t)], capture_output=True).returncode:
            why.append(f"{t} fails")
    return why


def write_md(res):
    lines = ["# Out-of-sample read: volatility forecasts (RESULT_VOL.json)", "",
             f"Commit {res['commit']}; lock READ_VOL.lock. Primary target: close-to-close residual variance.", "",
             "## Primary", "", "```", json.dumps(res["primary"], indent=1, default=float), "```", "",
             "## Equal-weight combination C1 / fund rule S0, QLIKE ratio on the primary target", "",
             "| Class | " + " | ".join(f"H{H}" for H in (1, 5, 22, 55)) + " |", "|---|---|---|---|---|"]
    for cls in WINDOWS:
        if cls not in res:
            continue
        cells = [f"{res[cls][k]['cc']['ratio_to_S0']['C1']:.3f}" for k in res[cls] if k.startswith("H")]
        lines.append(f"| {cls} | " + " | ".join(cells) + " |")
    open(os.path.join(HERE, "RESULT_VOL.md"), "w").write("\n".join(lines) + "\n")


def read():
    why = read_guard()
    if why:
        raise SystemExit("refusing:\n  " + "\n  ".join(why))
    # the lock is committed and pushed BEFORE any out-of-sample number exists
    fd = os.open(LOCK, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, json.dumps({"locked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                             "commit": head()}).encode())
    os.close(fd)
    led = os.path.join(ROOT, "reports", "research", "DATA_USE.md")
    with open(led, "a") as f:
        f.write(f"| vol-1 | 2022-01-03 – {OOS_END} | S&P 500 point in time; US index ETFs; 9 indices; 8 coins | "
                "volatility forecasts (PREREG_VOL.md): primary C1 vs fund rule, stocks H 22 (1); secondary families "
                "and the noise family (measurement) | 1 | locked | 2026-11 | `research/volforecast/READ_VOL.lock` |\n")
    rel = "research/volforecast/READ_VOL.lock"
    if git("add", rel, "reports/research/DATA_USE.md").returncode or \
            git("commit", "-q", "-m", "Volatility study: READ_VOL.lock (the out-of-sample read starts) and DATA_USE row").returncode:
        raise SystemExit("could not commit the lock; nothing was computed")
    if git("push", "-q", "origin", BRANCH).returncode:
        raise SystemExit("could not push the lock; nothing was computed (the local lock stands: the read is spent)")
    res = {"commit": head(), "lock": "READ_VOL.lock"}
    part = os.path.join(HERE, "RESULT_VOL.partial.json")
    for cls in WINDOWS:
        res[cls] = evaluate_class(cls, "oos")
        json.dump(res, open(part, "w"), indent=1, default=float)            # a crash leaves what was computed
    dv = json.load(open(os.path.join(HERE, "DEV_VOL.json")))
    h = res["stock"]["H22"]
    p = h["cc"]["vs_S0"]["C1"]
    cal = h["cc"]["realised_over_forecast"]["C1"]
    hit = h["stop_hit"]
    hit_ok = abs(hit["rates"]["C1"] - hit["theory"]) <= 0.01
    gain_hi = p["mean_gain"] + stats.norm.ppf(0.95) * p["se"]
    base = h["cc"]["mean_qlike"]["S0"]
    if p["p_one_sided"] <= ALPHA_PRIMARY and 0.9 <= cal <= 1.1 and hit_ok:
        verdict = "supported"
    elif gain_hi < 0.01 * base:
        verdict = "rejected"
    else:
        verdict = "inconclusive"
    res["primary"] = {"test": "stocks H=22, C1 vs S0, one-sided panel DM, close-to-close target",
                      "p": p["p_one_sided"], "alpha": ALPHA_PRIMARY, "gain": p["mean_gain"], "t": p["t"],
                      "realised_over_forecast_C1": cal, "stop_hit_C1": hit["rates"]["C1"], "theory": hit["theory"],
                      "upper_90_gain": gain_hi, "one_percent_of_S0": 0.01 * base, "verdict": verdict,
                      "precision_estimate": not dv["power_primary"]["rule_3_met"]}
    res["written_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json.dump(res, open(os.path.join(HERE, "RESULT_VOL.json"), "w"), indent=1, default=float)
    write_md(res)
    os.remove(part)
    print(json.dumps(res["primary"], indent=1, default=float))


if __name__ == "__main__":
    {"dev": dev, "read": read}[sys.argv[1]]()
