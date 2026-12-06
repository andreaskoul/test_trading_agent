"""The validation read (PREREG_crypto_news.md §5 with amendments A2–A4). One locked read.

    CRYPTO_READ_LOCK=reports/research/crypto_news/LOCK.json python -I research/crypto_news/read.py validation
    python -I research/crypto_news/read.py dry      # the same code on the development window (score 2021): content check

Primary family (A4, 28 cells): A1 with ridge; A2-umap10, A3-loose and A3-tight each with trees and with ridge; at
15 min, 1 h, 4 h and 1 day. Target: BTC log return. Stage 2: M + A_k against M with the same model. L = 30 min.
Registered table (A4.3, 16 cells): A1 ridge and A2-umap10 / A3-loose / A3-tight trees, with the A3 choices (tree
rounds floor 50) and conditions 1–4, Holm over 16. A record, not the decision.

Per cell: Clark–West (Newey–West HAC at lag H) one-sided p and Holm; R² gain over M; the gain in each year; the sign
strategy net of 5 and 10 bp per side; the gains of the four placebos (features moved by 52, 104, 156, 208 weeks over
2020-01-01 .. 2024-12-31, evaluate.placebo_shift). Pass (A4): Holm p <= 0.05; gain > 0; gain > 0 in at least 2 of
the 3 years; sign net > 0 at 5 bp and >= 0 at 10 bp; gain above every placebo gain.
Rows: per horizon, where the target, M and all four primary representations are defined; the same rows for every
cell, benchmark and placebo of that horizon. Hyper-parameters: DEV_MODELS_A4.json (trees) and DEV_MODELS.json
(ridge; the registered table's trees).

Order (CLAUDE.md rules 9–10): check the lock and the inputs; compute; write READ_<mode>.json/.md; in validation mode
commit and push them; then run the quality gate and exit non-zero if it fails.
"""
import hashlib
import json
import os
import subprocess
import sys
import time

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as BD  # noqa: E402
import evaluate as EV  # noqa: E402
import guard  # noqa: E402
import market as MK  # noqa: E402
import news_load as NL  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(ROOT, "reports", "research", "crypto_news")
PLAN = os.path.join(REP, "PREREG_crypto_news.md")
THETA = 0.94
PRIMARY = ("A1", "A2:umap10", "A3:loose", "A3:tight")
A4_CELLS = [("A1", "ridge"), ("A2:umap10", "trees"), ("A3:loose", "trees"), ("A3:tight", "trees"),
            ("A2:umap10", "ridge"), ("A3:loose", "ridge"), ("A3:tight", "ridge")]
REG_CELLS = [("A1", "ridge"), ("A2:umap10", "trees"), ("A3:loose", "trees"), ("A3:tight", "trees")]
MODES = {
    "validation": dict(start="2020-01-01", first="2022-01-01", last="2024-12-31 23:59:59",
                       periods=[("2022", "2022-01-01", "2022-12-31 23:59:59"), ("2023", "2023-01-01", "2023-12-31 23:59:59"),
                                ("2024", "2024-01-01", "2024-12-31 23:59:59")],
                       shifts=(52, 104, 156, 208), years=("2022", "2023", "2024")),
    "dry": dict(start="2020-01-01", first="2021-01-01", last="2021-12-31 23:59:59",
                periods=[("2021-01..04", "2021-01-01", "2021-04-30 23:59:59"), ("2021-05..08", "2021-05-01", "2021-08-31 23:59:59"),
                         ("2021-09..12", "2021-09-01", "2021-12-31 23:59:59")],
                shifts=(26, 52, 78), years=("2021",)),
}
# Quality gate: candles with a complete target and M >= 95% of the window's candles; scored rows (news defined too)
# >= 99% of those; kept headlines per year >= 80% of the plan's unique-title counts (§2: 2021 34,972; 2022 52,252;
# 2023 79,334; 2024 164,994).
TARGET_MIN, SCORED_MIN, KEPT_MIN = 0.95, 0.99, 0.80
UNIQUE_TITLES = {"2021": 34972, "2022": 52252, "2023": 79334, "2024": 164994}
ALPHA = 0.05


def ts(x):
    return BD.utc(x)


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def code_hash():
    """sha256 over the source files of research/crypto_news, in name order."""
    h = hashlib.sha256()
    for f in sorted(os.listdir(HERE)):
        if f.endswith(".py"):
            h.update(f.encode())
            h.update(open(os.path.join(HERE, f), "rb").read())
    return h.hexdigest()


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)


def check_lock():
    """Validation only: the lock is committed, names this code and this plan, and the store revisions in STORE.json."""
    lock = os.environ.get("CRYPTO_READ_LOCK")
    if not lock:
        raise SystemExit("validation needs CRYPTO_READ_LOCK naming the committed lock file")
    L = json.load(open(os.path.join(ROOT, lock)))
    guard.allowed_end()                                                     # refuses an uncommitted lock
    if git("diff", "--quiet", L["commit"], "HEAD", "--", "research/crypto_news").returncode != 0:
        raise SystemExit("the code differs from the locked commit")
    if git("status", "--porcelain", "--", "research/crypto_news").stdout.strip():
        raise SystemExit("uncommitted changes in research/crypto_news")
    br = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()                # §6: committed and pushed
    if git("fetch", "-q", "origin", br).returncode != 0 or \
            git("diff", "--quiet", "FETCH_HEAD", "HEAD", "--", lock, "research/crypto_news").returncode != 0:
        raise SystemExit("the lock and the code must be pushed to origin as they are here")
    if sha256(PLAN) != L["plan_sha256"]:
        raise SystemExit("the plan differs from the locked plan")
    store = json.load(open(os.path.join(REP, "STORE.json")))["datasets"]
    for ds, rev in L["store"].items():
        if store[ds]["revision"] != rev:
            raise SystemExit(f"{ds}: STORE.json revision differs from the lock")
    return L


def verify_inputs(L):
    """Local inputs against the store manifests at the locked revisions (sha256 of every file)."""
    from huggingface_hub import hf_hub_download
    repo = json.load(open(os.path.join(REP, "STORE.json")))["repo"]
    bad = []
    for ds, rev in L["store"].items():
        p = hf_hub_download(repo, f"{ds}/MANIFEST.json", repo_type="dataset", revision=rev,
                            token=os.environ.get("HF_TOKEN"))
        man = json.load(open(p))
        for rel, m in man["files"].items():
            f = os.path.join(man["source_dir"], rel)
            if not os.path.exists(f) or os.path.getsize(f) != m["size"] or sha256(f) != m["sha256"]:
                bad.append(f"{ds}/{rel}")
    if bad:
        raise SystemExit(f"input_defect: {len(bad)} local files differ from the locked store, e.g. {bad[:3]}")
    return len(bad)


def choices():
    a3 = json.load(open(os.path.join(REP, "DEV_MODELS.json")))["cells"]
    a4 = json.load(open(os.path.join(REP, "DEV_MODELS_A4.json")))["cells"]

    def hp(b):
        return tuple(b) if isinstance(b, list) else float(b)
    reg = {k: hp(v["best"]) for k, v in a3.items()}
    new = {k: hp(a4[k]["best"]) if k.endswith("|trees") else hp(a3[k]["best"]) for k in a4}
    return reg, new


def holm(p):
    """Holm-adjusted p-values for a dict name -> p."""
    keys = sorted(p, key=lambda k: p[k])
    m, run, out = len(keys), 0.0, {}
    for i, k in enumerate(keys):
        run = max(run, min(1.0, (m - i) * p[k]))
        out[k] = run
    return out


class Forecasts:
    """Out-of-sample forecasts, one per (horizon, representation, model, hyper-parameter, shift), cached on disk."""

    def __init__(self, mode, M, Y, news, cfg):
        self.M, self.Y, self.news, self.cfg = M, Y, news, cfg
        # Keyed on the code: a forecast cached by other code (or other features) is never reused.
        self.dir = os.path.join(NL.ROOT, "feat", f"read_{mode}_{code_hash()[:12]}")
        os.makedirs(self.dir, exist_ok=True)
        self.first, self.last, self.start = ts(cfg["first"]), ts(cfg["last"]), ts(cfg["start"])

    def get(self, H, rep, kind, hp, shift=0):
        name = f"{H}_{rep.replace(':', '-')}_{kind}_{str(hp).replace(' ', '')}_{shift}.pkl"
        p = os.path.join(self.dir, name)
        if os.path.exists(p):
            return pd.read_pickle(p)
        t0 = time.time()
        n, y = MK.HORIZONS[H], self.Y[H][0]
        parts = [self.M]
        if rep != "M":
            F = self.news[rep]
            parts.append(EV.placebo_shift(F, shift) if shift else F)
        if kind == "ridge":
            f = EV.ridge_stream(parts, y, n, hp, self.first, self.last, self.start)
        else:
            X = pd.concat(parts, axis=1)
            f = EV.oos(X, y, n, "trees", [hp], self.first, self.last, self.start)[str(hp)]
        pd.to_pickle(f, p)
        print(f"  {name} {round(time.time() - t0)} s", flush=True)
        return f


def score(fc, H, rows, rep, kind, hp, hp_M, cfg, with_placebo=True):
    n, y = MK.HORIZONS[H], fc.Y[H][0]
    yr = y[rows]
    f0, f1 = fc.get(H, "M", kind, hp_M)[rows], fc.get(H, rep, kind, hp)[rows]
    r2M, r2A = EV.r2_oos(yr.values, f0.values), EV.r2_oos(yr.values, f1.values)
    t, p, nn = EV.clark_west(yr.values, f0.values, f1.values, n)
    per = {}
    for lab, a, b in cfg["periods"]:
        m = (yr.index >= ts(a)) & (yr.index <= ts(b))
        per[lab] = EV.r2_oos(yr.values[m], f1.values[m]) - EV.r2_oos(yr.values[m], f0.values[m])
    c = {"hp": hp, "hp_M": hp_M, "n": nn, "r2_M": r2M, "r2": r2A, "gain": r2A - r2M, "cw_t": t, "p": p,
         "gain_by_period": per, "sign_5bp": EV.sign_pnl(yr, f1, n, 5), "sign_10bp": EV.sign_pnl(yr, f1, n, 10),
         "finite": bool(np.isfinite(f0.values).all() and np.isfinite(f1.values).all())}
    if with_placebo:
        c["placebo_gain"] = {}
        for w in cfg["shifts"]:
            fp = fc.get(H, rep, kind, hp, w)[rows]
            c["finite"] &= bool(np.isfinite(fp.values).all())
            c["placebo_gain"][str(w)] = EV.r2_oos(yr.values, fp.values) - r2M
    return c


def verdicts(cells, conditions5):
    hp_ = holm({k: c["p"] for k, c in cells.items()})
    for k, c in cells.items():
        c["holm_p"] = hp_[k]
        cond = {"1_holm": hp_[k] <= ALPHA, "2_gain": c["gain"] > 0,
                "3_periods": sum(g > 0 for g in c["gain_by_period"].values()) >= 2,
                "4_sign": c["sign_5bp"] > 0 and c["sign_10bp"] >= 0}
        if conditions5:
            cond["5_placebo"] = all(c["gain"] > g for g in c["placebo_gain"].values())
        c["conditions"], c["pass"] = cond, all(cond.values())


def table(title, cells, cfg):
    per = [lab for lab, _, _ in cfg["periods"]]
    head = ["horizon", "cell", "R² gain", "CW t", "Holm p"] + [f"gain {x}" for x in per] + ["sign 5 bp", "10 bp"]
    head += ["placebo gains"] + ["pass"]
    L = [f"## {title}", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for k, c in cells.items():
        H, rep, kind = k.split("|")
        pl = ", ".join(f"{v:.5f}" for v in c.get("placebo_gain", {}).values())
        failed = [x for x, ok in c["conditions"].items() if not ok]
        L.append(f"| {H} | {rep} {kind} | {c['gain']:.5f} | {c['cw_t']:.2f} | {c['holm_p']:.4f} | "
                 + " | ".join(f"{c['gain_by_period'][x]:.5f}" for x in per)
                 + f" | {c['sign_5bp'] * 1e4:.2f} bp | {c['sign_10bp'] * 1e4:.2f} bp | {pl} | "
                 + ("**yes**" if c["pass"] else "no (" + ", ".join(failed) + ")") + " |")
    return L + [""]


def gate(res, cfg, kept):
    """Quality gate (rule 9): expected coverage, finite forecasts, expected headline volume."""
    fails = []
    for H, r in res["rows"].items():
        if r["target_and_M"] < TARGET_MIN * r["candles"]:
            fails.append(f"{H}: {r['target_and_M']} candles with target and M of {r['candles']}")
        if r["scored"] < SCORED_MIN * r["target_and_M"]:
            fails.append(f"{H}: {r['scored']} scored rows of {r['target_and_M']} with target and M (news missing)")
    for tab in ("a4", "registered"):
        for k, c in res[tab].items():
            if not c["finite"]:
                fails.append(f"{tab} {k}: a forecast is missing on a scored row")
    for y in cfg["years"]:
        if kept.get(y, 0) < KEPT_MIN * UNIQUE_TITLES[y]:
            fails.append(f"kept headlines {y}: {kept.get(y, 0)} < {KEPT_MIN:.0%} of {UNIQUE_TITLES[y]}")
    return fails


def commit_and_push(paths, msg):
    git("add", *paths)
    if git("commit", "-q", "-m", msg).returncode != 0:
        raise SystemExit("commit of the read failed")
    br = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    pushed = ""
    for i in range(4):
        if git("push", "-q", "-u", "origin", br).returncode == 0:
            pushed = "yes"
            break
        time.sleep(2 ** (i + 1))
    if not pushed:
        raise SystemExit("push of the read failed after 4 tries (records are committed locally)")


def main(mode):
    cfg = MODES[mode]
    L = check_lock() if mode == "validation" else None
    if L:
        verify_inputs(L)
    elif guard.allowed_end() != guard.OPEN_END:
        raise SystemExit("dry runs only without a lock")
    t0 = time.time()
    q95 = {c: v["q95_far"] for c, v in json.load(open(os.path.join(REP, "DEV_STATE.json"))).items()}
    news = BD.build_news(THETA, cfg["start"], cfg["last"], q95=q95, maps=("umap10",))
    # The features exactly as build_news returns them, as in the development pass (A1 and A2 keep five float64
    # columns). A cast to float32 moved tree splits (dry run, 2026-12-06: up to 3.7% at 1 day for A2-umap10).
    M, Y = BD.build_market("BTCUSDT", cfg["start"], cfg["last"])
    for F in news.values():
        if not F.index.equals(M.index):
            raise SystemExit("input_defect: news and market grids differ")
    print("features", {k: v.shape for k, v in news.items()}, round(time.time() - t0), "s", flush=True)
    import stream as STR
    st, _ = STR.stream(30, until=ts(cfg["last"]))
    kp = st[(st["dup_sim"] < THETA) & (st["avail"] > ts(cfg["first"]))]
    kept = kp["avail"].dt.year.astype(str).value_counts().to_dict()
    reg_hp, a4_hp = choices()
    fc = Forecasts(mode, M, Y, news, cfg)
    first, last = ts(cfg["first"]), ts(cfg["last"])
    res = {"mode": mode, "code_sha256": code_hash(), "theta": THETA, "window": [cfg["first"], cfg["last"]], "train_start": cfg["start"],
           "shifts_weeks": cfg["shifts"], "lock": L, "kept_headlines": kept, "rows": {}, "a4": {}, "registered": {}}
    for H, n in MK.HORIZONS.items():
        y = Y[H][0]
        win = (M.index > first) & (M.index <= last)
        tm = win & y.notna() & M.notna().all(axis=1)
        rows = tm.copy()
        for r in PRIMARY:
            rows &= news[r].notna().all(axis=1)
        res["rows"][H] = {"candles": int(win.sum()), "target_and_M": int(tm.sum()), "scored": int(rows.sum()),
                          "target_missing_minute": int((win & y.isna()).sum())}
        for rep, kind in A4_CELLS:
            res["a4"][f"{H}|{rep}|{kind}"] = score(fc, H, rows, rep, kind, a4_hp[f"{H}|{rep}|{kind}"],
                                                   a4_hp[f"{H}|M|{kind}"], cfg)
        for rep, kind in REG_CELLS:
            res["registered"][f"{H}|{rep}|{kind}"] = score(fc, H, rows, rep, kind, reg_hp[f"{H}|{rep}|{kind}"],
                                                           reg_hp[f"{H}|M|{kind}"], cfg)
        print(H, "scored", round(time.time() - t0), "s", flush=True)
    verdicts(res["a4"], True)
    verdicts(res["registered"], False)
    fails = gate(res, cfg, kept)
    res["gate"] = {"passed": not fails, "failures": fails}
    out = [f"# Crypto headline geometry: {'validation read' if mode == 'validation' else 'DRY RUN on the development window (not evidence)'}",
           "", f"Window scored: {cfg['first']} – {cfg['last']}; training from {cfg['start']}; θ {THETA}; "
           f"placebo shifts {cfg['shifts']} weeks. Gains are out-of-sample R² minus that of M with the same model.", "",
           f"Rows per horizon: {res['rows']}", "", f"Quality gate: {'passed' if not fails else 'FAILED: ' + '; '.join(fails)}", ""]
    out += table("Primary family (A4: 28 cells, Holm over 28, conditions 1–5)", res["a4"], cfg)
    out += table("As registered on 2026-12-05 (16 cells, Holm over 16, conditions 1–4; a record, not the decision)",
                 res["registered"], cfg)
    passed = [k for k, c in res["a4"].items() if c["pass"]]
    out += [f"Cells passing the primary family: {', '.join(passed) if passed else 'none'}."]
    jp, mp = os.path.join(REP, f"READ_{mode}.json"), os.path.join(REP, f"READ_{mode}.md")
    json.dump(res, open(jp, "w"), indent=1, default=str)
    open(mp, "w").write("\n".join(out) + "\n")
    print("\n".join(out), flush=True)
    if mode == "validation":
        commit_and_push([jp, mp], "crypto_news: validation read (locked)\n\nWritten by read.py; quality gate "
                        + ("passed" if not fails else "FAILED"))
    if fails:
        raise SystemExit("quality gate failed: " + "; ".join(fails))


if __name__ == "__main__":
    main(sys.argv[1])
