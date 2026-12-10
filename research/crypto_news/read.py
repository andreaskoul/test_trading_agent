"""The validation read (PREREG_crypto_news.md §5 with amendments A2–A6). One locked read (lock 1).

    CRYPTO_READ_LOCK=reports/research/crypto_news/LOCK.json python -I research/crypto_news/read.py validation
    python -I research/crypto_news/read.py dry      # the same code on the development window (score 2021): content check

Primary family (A4, 28 cells): A1 with ridge; A2-umap10, A3-loose and A3-tight each with trees and with ridge; at
15 min, 1 h, 4 h and 1 day. Target: BTC log return. Stage 2: M + A_k against M with the same model. L = 30 min.
Pass (A4): Holm p <= 0.05 over 28; gain > 0; gain > 0 in at least 2 of the 3 years; sign net > 0 at 5 bp and >= 0
at 10 bp; gain above every placebo gain (features moved by 52, 104, 156, 208 weeks over 2020-01-01 .. 2024-12-31).
Registered table (A4.3, 16 cells): A1 ridge and A2-umap10 / A3-loose / A3-tight trees, with the A3 choices (tree
rounds floor 50) and conditions 1–4, Holm over 16. A record, not the decision.
Secondary families (A6 §3; measurement only, Holm within each family, 8 families, 144 tests):
    S1 news alone vs the prevailing mean; S2 ETH; S3 the ETH residual (hedged sign strategy); S4 UMAP-5, UMAP-20 and
    PCA-10 (three families) and S4c the UMAP-10 / PCA-10 contrast (Diebold–Mariano, two-sided); S5 log realised
    variance (QLIKE, one-sided Diebold–Mariano, smearing).
Rows: per family and horizon, where the family's target, benchmark features and representations are all defined; the
same rows for every cell, benchmark and placebo of that family and horizon. Hyper-parameters: DEV_MODELS_A4.json
(trees), DEV_MODELS.json (ridge; the registered table's trees), DEV_SECONDARY.json (S1, S5).

Every forecast is a job (target, horizon, benchmark, representation, model, hyper-parameter, shift), computed once in
a pool of forked one-thread workers and cached under a directory keyed on the code; scoring then reads the caches.
Order (CLAUDE.md rules 9–10): check the lock and the inputs; compute; write READ_<mode>.json/.md; in validation mode
commit and push them; then run the quality gate and exit non-zero if it fails.
"""
import hashlib
import json
import multiprocessing as mp
import os
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build as BD  # noqa: E402
import evaluate as EV  # noqa: E402
import guard  # noqa: E402
import market as MK  # noqa: E402
import news_load as NL  # noqa: E402
import secondary as SE  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(ROOT, "reports", "research", "crypto_news" + NL.SUFFIX)   # H1: crypto_news_hq
PLAN = os.path.join(REP, "PREREG_crypto_news.md")
THETA = 0.94
PRIMARY = ("A1", "A2:umap10", "A3:loose", "A3:tight")
MAPS = ("umap10", "umap5", "umap20", "pca10")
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
# >= 99% of those; every secondary family's rows >= 94% of the candles (0.95 x 0.99); kept headlines per year >= 80%
# of the plan's unique-title counts (§2: 2021 34,972; 2022 52,252; 2023 79,334; 2024 164,994).
TARGET_MIN, SCORED_MIN, KEPT_MIN, FAMILY_MIN = 0.95, 0.99, 0.80, 0.94
SCORED_PLACEBO_MIN = 0.99            # H1 C5: scored rows (placebo images defined) against EXPECTED_ROWS_hq.json (A9)
UNIQUE_TITLES = {"2021": 34972, "2022": 52252, "2023": 79334, "2024": 164994}
if NL.HQ:                                   # H1 §3: the informative kept counts of APPLY.json; the 80% bar stays
    UNIQUE_TITLES = dict(NL.HQ["unique_titles"])
ALPHA = 0.05
# H1 §5 and Clarification C2 (PLAN_H1_reruns.md): admission of the primary cells when HQ.json is present.
N_STAR = 147                                                # 95 + 28 + 24: the most cells H1 could spend
VAL_ROWS = {"15m": 105190, "1h": 105187, "4h": 105163, "1d": 105003}   # cn-1 validation scored rows per horizon
WORKERS = int(os.environ.get("CRYPTO_READ_WORKERS", "4"))
TRAILER = ("\n\nCo-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"
           "Claude-Session: https://claude.ai/code/session_019mcjbNHQt3p4897tt71xnJ")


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


def h1_choices(L, required, rep=None):
    """H1 (C5, C7): every locked choice file matches its sha256, and the lock names the read's own expected-rows file."""
    rep = rep or REP
    for f, s in L.get("choices", {}).items():
        if sha256(os.path.join(rep, f)) != s:
            raise SystemExit(f"{f} differs from the locked choices")
    if required not in L.get("choices", {}):
        raise SystemExit(f"an H1 lock needs {required} in its choices")


def check_lock(required="EXPECTED_ROWS_hq.json"):
    """Validation only: the lock is committed, names this code and this plan, and the store revisions in STORE.json.
    In H1, `required` is the read's own expected-rows file (read.py: EXPECTED_ROWS_hq.json; read2.py:
    EXPECTED_ROWS_lock2.json; C7)."""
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
    if NL.HQ:                                                               # H1 C5, C7: every locked choice file
        h1_choices(L, required)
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


def hp_of(b):
    return tuple(b) if isinstance(b, list) else float(b)


def choices():
    """Hyper-parameters: registered table (A3 choices), A4 family (trees from the A4 grid), S1 and S5 (DEV_SECONDARY)."""
    a3 = json.load(open(os.path.join(REP, "DEV_MODELS.json")))["cells"]
    a4 = json.load(open(os.path.join(REP, "DEV_MODELS_A4.json")))["cells"]
    sec = json.load(open(os.path.join(REP, "DEV_SECONDARY.json")))
    reg = {k: hp_of(v["best"]) for k, v in a3.items()}
    new = {k: hp_of(a4[k]["best"]) if k.endswith("|trees") else hp_of(a3[k]["best"]) for k in a4}
    s = {fam: {k: hp_of(v["best"]) for k, v in sec[fam].items()} for fam in ("S1", "S5")}
    return reg, new, s


def families(reg_hp, a4_hp, sec_hp):
    """Every scored family: target, benchmark, stage, cells, representations that define its rows, loss, hp."""
    a4 = lambda H, r, k: a4_hp[f"{H}|{r}|{k}"]  # noqa: E731
    a4M = lambda H, k: a4_hp[f"{H}|M|{k}"]  # noqa: E731
    F = {
        "primary": dict(target="btc", bench="M", cells=A4_CELLS, reps=PRIMARY, loss="mse", hp=a4, hp0=a4M,
                        placebo=True),
        "registered": dict(target="btc", bench="M", cells=REG_CELLS, reps=PRIMARY, loss="mse", placebo=False,
                           hp=lambda H, r, k: reg_hp[f"{H}|{r}|{k}"], hp0=lambda H, k: reg_hp[f"{H}|M|{k}"]),
        "S1_news_alone": dict(target="btc", bench=None, cells=A4_CELLS, reps=PRIMARY, loss="mse", placebo=True,
                              hp=lambda H, r, k: sec_hp["S1"][f"{H}|{r}|{k}"], hp0=lambda H, k: None),
        "S2_eth": dict(target="eth", bench="M_ETH", cells=A4_CELLS, reps=PRIMARY, loss="mse", hp=a4, hp0=a4M,
                       placebo=True),
        "S3_eth_residual": dict(target="res", bench="M_RES", cells=A4_CELLS, reps=PRIMARY, loss="mse", hp=a4,
                                hp0=a4M, placebo=True, hedge=True),
    }
    for m in ("umap5", "umap20", "pca10"):
        F[f"S4_{m}"] = dict(target="btc", bench="M", cells=[(f"A2:{m}", "trees"), (f"A2:{m}", "ridge")],
                            reps=(f"A2:{m}",), loss="mse", hp=a4, hp0=a4M, placebo=True)
    F["S4c_contrast"] = dict(target="btc", bench="M", cells=[("A2:umap10", "trees"), ("A2:umap10", "ridge")],
                             reps=("A2:umap10", "A2:pca10"), loss="contrast", hp=a4, hp0=a4M, placebo=False)
    F["S5_variance"] = dict(target="lrv", bench="M", cells=A4_CELLS, reps=PRIMARY, loss="qlike", placebo=True,
                            hp=lambda H, r, k: sec_hp["S5"][f"{H}|{r}|{k}"],
                            hp0=lambda H, k: sec_hp["S5"][f"{H}|M|{k}"])
    return F


SECONDARY = ("S1_news_alone", "S2_eth", "S3_eth_residual", "S4_umap5", "S4_umap20", "S4_pca10", "S4c_contrast",
             "S5_variance")


def holm(p):
    """Holm-adjusted p-values for a dict name -> p."""
    keys = sorted(p, key=lambda k: p[k])
    m, run, out = len(keys), 0.0, {}
    for i, k in enumerate(keys):
        run = max(run, min(1.0, (m - i) * p[k]))
        out[k] = run
    return out


class Forecasts:
    """Out-of-sample forecasts, one per job (target, H, bench, rep, kind, hp, shift), cached on disk.

    bench None (stage 1) with rep 'PM' and kind 'pm' is the prevailing mean. rep 'BENCH' is the benchmark alone.
    news: DataFrames, except A1, held as EV.Cols (ridge only). Placebos: ridge maps rows (EV.placebo_index), trees
    get EV.placebo_shift of the frame; both equal the shifted frame (test_cols_and_placebo_rows_equal_the_frames).
    """

    def __init__(self, mode, cfg, grid, targets, benches, news, rv):
        self.cfg, self.grid, self.T, self.B, self.news, self.RV = cfg, grid, targets, benches, news, rv
        self.dir = os.path.join(NL.ROOT, "feat", f"read_{mode}_{code_hash()[:12]}")   # keyed on the code
        os.makedirs(self.dir, exist_ok=True)
        self.first, self.last, self.start = ts(cfg["first"]), ts(cfg["last"]), ts(cfg["start"])

    def path(self, job):
        target, H, bench, rep, kind, hp, shift = job
        name = f"{target}_{H}_{bench}_{rep}_{kind}_{hp}_{shift}".replace(":", "-").replace(" ", "")
        return os.path.join(self.dir, name + ".pkl")

    def compute(self, job):
        target, H, bench, rep, kind, hp, shift = job
        n, y = MK.HORIZONS[H], self.T[target][H]
        link = "log_smear" if target == "lrv" else "identity"
        if kind == "pm":
            return EV.prevailing_mean(y, n, self.first, self.last, self.start)
        parts = list(self.B[bench]) if bench != "none" else []            # "none": stage 1 (S1), news alone
        if rep != "BENCH":
            parts.append(self.news[rep])
        if not parts:
            raise ValueError(f"job {job} has no features")
        if kind == "ridge":
            perms = [None] * len(parts)
            if shift:
                perms[-1] = EV.placebo_index(len(self.grid), shift)
            return EV.ridge_stream(parts, y, n, hp, self.first, self.last, self.start, link=link, perms=perms)
        if any(isinstance(p, EV.Cols) for p in parts):
            raise ValueError(f"job {job}: trees on a Cols part (A1 is ridge only)")
        if shift:
            parts[-1] = EV.placebo_shift(parts[-1], shift)
        X = pd.concat(parts, axis=1) if len(parts) > 1 else parts[0]
        return EV.oos(X, y, n, "trees", [hp], self.first, self.last, self.start, link=link)[str(hp)]

    def get(self, *job):
        p = self.path(job)
        if not os.path.exists(p):
            pd.to_pickle(self.compute(job), p)
        return pd.read_pickle(p)


_FC = None


def _init_worker():
    from threadpoolctl import threadpool_limits
    threadpool_limits(1)                                           # one BLAS thread per worker


def _work(job):
    t0 = time.time()
    p = _FC.path(job)
    if not os.path.exists(p):
        f = _FC.compute(job)
        tmp = p + f".tmp{os.getpid()}"
        pd.to_pickle(f, tmp)
        os.replace(tmp, p)                                         # a killed run leaves no half-written cache
    return round(time.time() - t0)


def run_jobs(fc, jobs, workers):
    """Compute the missing jobs, heaviest first (A1 ridge), in a pool of forked one-thread workers."""
    global _FC
    todo = sorted({j for j in jobs if not os.path.exists(fc.path(j))},
                  key=lambda j: (j[3] != "A1", j[4] != "ridge", str(j)))
    print(f"jobs: {len(set(jobs))}, to compute: {len(todo)}, workers: {workers}", flush=True)
    _FC = fc
    if workers <= 1:
        for j in todo:
            print("  ", j, _work(j), "s", flush=True)
        return
    with ProcessPoolExecutor(workers, mp_context=mp.get_context("fork"), initializer=_init_worker) as ex:
        for j, sec in zip(todo, ex.map(_work, todo, chunksize=1)):
            print("  ", j, sec, "s", flush=True)


def bench_job(fam, H, kind, hp0):
    if fam["bench"] is None:
        return (fam["target"], H, "none", "PM", "pm", None, 0)
    return (fam["target"], H, fam["bench"], "BENCH", kind, hp0, 0)


def jobs_for(fam, H, cfg):
    """Every forecast a family needs at horizon H: its benchmark, each cell, and each cell's placebos."""
    out = []
    for rep, kind in fam["cells"]:
        if fam["loss"] == "contrast":                               # S4c reads forecasts that other families make
            out += [("btc", H, "M", r, kind, fam["hp"](H, r, kind), 0) for r in ("A2:umap10", "A2:pca10")]
            continue
        out.append(bench_job(fam, H, kind, fam["hp0"](H, kind)))
        h = fam["hp"](H, rep, kind)
        for w in (0,) + (tuple(cfg["shifts"]) if fam["placebo"] else ()):
            out.append((fam["target"], H, fam["bench"] or "none", rep, kind, h, w))
    return out


def score_mse(fc, fam, H, rows, rep, kind, hp, hp0, cfg, hedge=None):
    n, y = MK.HORIZONS[H], fc.T[fam["target"]][H]
    yr = y[rows]
    f0 = fc.get(*bench_job(fam, H, kind, hp0))[rows]
    f1 = fc.get(fam["target"], H, fam["bench"] or "none", rep, kind, hp, 0)[rows]
    r2M, r2A = EV.r2_oos(yr.values, f0.values), EV.r2_oos(yr.values, f1.values)
    t, p, nn = EV.clark_west(yr.values, f0.values, f1.values, n)
    per = {}
    for lab, a, b in cfg["periods"]:
        m = (yr.index >= ts(a)) & (yr.index <= ts(b))
        per[lab] = EV.r2_oos(yr.values[m], f1.values[m]) - EV.r2_oos(yr.values[m], f0.values[m])
    hg = hedge[rows] if hedge is not None else None
    c = {"hp": hp, "hp_bench": hp0, "n": nn, "r2_bench": r2M, "r2": r2A, "gain": r2A - r2M, "cw_t": t, "p": p,
         "gain_by_period": per, "sign_5bp": EV.sign_pnl(yr, f1, n, 5, hedge=hg),
         "sign_10bp": EV.sign_pnl(yr, f1, n, 10, hedge=hg),
         "long_share": float((f1 > 0).mean()),
         "finite": bool(np.isfinite(f0.values).all() and np.isfinite(f1.values).all())}
    if fam["placebo"]:
        c["placebo_gain"] = {}
        for w in cfg["shifts"]:
            fp = fc.get(fam["target"], H, fam["bench"] or "none", rep, kind, hp, w)[rows]
            c["finite"] &= bool(np.isfinite(fp.values).all())
            c["placebo_gain"][str(w)] = EV.r2_oos(yr.values, fp.values) - r2M
    return c


def score_qlike(fc, fam, H, rows, rep, kind, hp, hp0, cfg):
    n = MK.HORIZONS[H]
    rv = fc.RV[H][rows]
    h0 = fc.get(*bench_job(fam, H, kind, hp0))[rows].values
    h1 = fc.get("lrv", H, "M", rep, kind, hp, 0)[rows].values
    l0, l1 = EV.qlike(rv.values, h0), EV.qlike(rv.values, h1)
    t, p1, p2, nn = EV.diebold_mariano(l0 - l1, n)
    per = {}
    for lab, a, b in cfg["periods"]:
        m = (rv.index >= ts(a)) & (rv.index <= ts(b))
        per[lab] = float(1 - l1[m].mean() / l0[m].mean())
    ok = lambda h: bool(np.isfinite(h).all() and (h > 0).all())  # noqa: E731
    c = {"hp": hp, "hp_bench": hp0, "n": nn, "qlike_bench": float(l0.mean()), "qlike": float(l1.mean()),
         "gain": float(1 - l1.mean() / l0.mean()), "dm_t": t, "p": p1, "gain_by_period": per,
         "finite": ok(h0) and ok(h1), "placebo_gain": {}}
    for w in cfg["shifts"]:
        hpl = fc.get("lrv", H, "M", rep, kind, hp, w)[rows].values
        c["finite"] &= ok(hpl)
        c["placebo_gain"][str(w)] = float(1 - EV.qlike(rv.values, hpl).mean() / l0.mean())
    return c


def score_contrast(fc, fam, H, rows, kind, cfg):
    """S4c: UMAP-10 against PCA-10, same model and horizon; d = sq. error(PCA) - sq. error(UMAP); two-sided DM."""
    n, y = MK.HORIZONS[H], fc.T["btc"][H]
    yr = y[rows].values
    hu, hp_ = fam["hp"](H, "A2:umap10", kind), fam["hp"](H, "A2:pca10", kind)
    fu = fc.get("btc", H, "M", "A2:umap10", kind, hu, 0)[rows].values
    fp = fc.get("btc", H, "M", "A2:pca10", kind, hp_, 0)[rows].values
    d = (yr - fp) ** 2 - (yr - fu) ** 2
    t, p1, p2, nn = EV.diebold_mariano(d, n)
    return {"hp_umap10": hu, "hp_pca10": hp_, "n": nn, "r2_umap10": EV.r2_oos(yr, fu), "r2_pca10": EV.r2_oos(yr, fp),
            "dm_t": t, "p": p2, "finite": bool(np.isfinite(fu).all() and np.isfinite(fp).all())}


def verdicts(cells, conditions5, sign=True):
    hp_ = holm({k: c["p"] for k, c in cells.items()})
    for k, c in cells.items():
        c["holm_p"] = hp_[k]
        cond = {"1_holm": hp_[k] <= ALPHA, "2_gain": c["gain"] > 0,
                "3_periods": sum(g > 0 for g in c["gain_by_period"].values()) >= 2}
        if sign:
            cond["4_sign"] = c["sign_5bp"] > 0 and c["sign_10bp"] >= 0
        if conditions5:
            cond["5_placebo"] = all(c["gain"] > g for g in c["placebo_gain"].values())
        c["conditions"], c["pass"] = cond, all(cond.values())


def h1_power(c, H, n_star=N_STAR):
    """Rule-3 power of one A4 cell from its dry-run record (C2): P = Φ(δ/SE_val − z), δ = gain/2,
    SE_val = |gain/cw_t| × √(n_dry/n_val), z = Φ⁻¹(1 − 0.10/N*). cw_t = 0 gives SE_val = ∞ and P = Φ(−z)."""
    from scipy.stats import norm
    z = float(norm.isf(0.10 / n_star))
    g, t, n = float(c["gain"]), float(c["cw_t"]), float(c["n"])
    if not (np.isfinite(g) and np.isfinite(t)):
        return 0.0
    if t == 0 or g == 0:
        return float(norm.cdf(-z))
    se = abs(g / t) * np.sqrt(n / VAL_ROWS[H])
    return float(norm.cdf(0.5 * g / se - z))


def h1_admission(cells, mode, L):
    """Condition 6 of H1 (C2): P >= 0.5 and one-sided p <= 0.10/N. Dry: P computed here, N = N*. Validation: P and N
    from the lock, which must hold a power entry for every cell."""
    if mode == "validation":
        if not L or "N" not in L or set(L.get("power", {})) != set(cells):
            raise SystemExit("refused: an H1 lock needs N and a power entry for each of the primary cells")
        N, power = int(L["N"]), {k: float(L["power"][k]) for k in cells}
    else:
        N, power = N_STAR, {k: h1_power(c, k.split("|")[0]) for k, c in cells.items()}
    for k, c in cells.items():
        c["power_P"] = power[k]
        c["conditions"]["6_admission"] = bool(power[k] >= 0.5 and c["p"] <= 0.10 / N)
        c["pass"] = all(c["conditions"].values())
    return {"N": N, "alpha": 0.10 / N, "N_star": N_STAR, "val_rows": VAL_ROWS, "power": power,
            "spent": sorted(k for k, v in power.items() if v >= 0.5)}


def table(title, cells, cfg, loss="mse"):
    per = [lab for lab, _, _ in cfg["periods"]]
    if loss == "contrast":
        L = [f"## {title}", "", "| horizon | model | R² UMAP-10 | R² PCA-10 | DM t (positive: UMAP better) | p two-sided | "
             "Holm p |", "|---|---|---:|---:|---:|---:|---:|"]
        for k, c in cells.items():
            H, kind = k.split("|")
            L.append(f"| {H} | {kind} | {c['r2_umap10']:.5f} | {c['r2_pca10']:.5f} | {c['dm_t']:.2f} | {c['p']:.4f} | "
                     f"{c['holm_p']:.4f} |")
        return L + [""]
    stat = "DM t" if loss == "qlike" else "CW t"
    head = ["horizon", "cell", "gain" if loss == "qlike" else "R² gain", stat, "Holm p"] + [f"gain {x}" for x in per]
    head += ([] if loss == "qlike" else ["sign 5 bp", "10 bp"]) + ["placebo gains", "all conditions"]
    L = [f"## {title}", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    for k, c in cells.items():
        H, rep, kind = k.split("|")
        pl = ", ".join(f"{v:.5f}" for v in c.get("placebo_gain", {}).values())
        failed = [x for x, ok in c["conditions"].items() if not ok]
        t = c["dm_t"] if loss == "qlike" else c["cw_t"]
        row = (f"| {H} | {rep} {kind} | {c['gain']:.5f} | {t:.2f} | {c['holm_p']:.4f} | "
               + " | ".join(f"{c['gain_by_period'][x]:.5f}" for x in per))
        if loss != "qlike":
            row += f" | {c['sign_5bp'] * 1e4:.2f} bp | {c['sign_10bp'] * 1e4:.2f} bp"
        L.append(row + f" | {pl} | " + ("**yes**" if c["pass"] else "no (" + ", ".join(failed) + ")") + " |")
    return L + [""]


def gate(res, cfg, kept):
    """Quality gate (rule 9): expected coverage, finite forecasts, expected headline volume."""
    fails = []
    for H, r in res["rows"].items():
        if r["target_and_M"] < TARGET_MIN * r["candles"]:
            fails.append(f"{H}: {r['target_and_M']} candles with target and M of {r['candles']}")
        if r["scored"] < SCORED_MIN * r["target_and_M"]:
            fails.append(f"{H}: {r['scored']} scored rows of {r['target_and_M']} with target and M (news missing)")
    for fam, byH in res.get("family_rows", {}).items():
        for H, r in byH.items():
            if r["rows"] < FAMILY_MIN * r["candles"]:
                fails.append(f"{fam} {H}: {r['rows']} rows of {r['candles']} candles")
            if "scored" in r:                                       # H1 C5: A9's bar for sparse inputs
                if r.get("expected") is None:
                    fails.append(f"{fam} {H}: no expected row count in EXPECTED_ROWS_hq.json")
                elif r["scored"] < SCORED_PLACEBO_MIN * r["expected"]:
                    fails.append(f"{fam} {H}: {r['scored']} scored rows (placebo images defined) < 99% of "
                                 f"{r['expected']} expected from coverage")
    tabs = [("a4", res["a4"]), ("registered", res["registered"])]
    tabs += [(f, res["secondary"][f]) for f in res.get("secondary", {})]
    for tab, cells in tabs:
        for k, c in cells.items():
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


def contrast_verdicts(cells):
    """S4c: Holm over the family on the two-sided p; the only defined condition is condition 1."""
    hp_ = holm({k: c["p"] for k, c in cells.items()})
    for k, c in cells.items():
        c["holm_p"] = hp_[k]
        c["conditions"] = {"1_holm": hp_[k] <= ALPHA}
        c["pass"] = c["conditions"]["1_holm"]
        c["direction"] = "UMAP-10 better" if c["dm_t"] > 0 else "PCA-10 better"


def family_rows(fam, H, win, T, B, news, shifts=()):
    """A6 §2: candles where the family's target, its benchmark features and every representation are defined. With
    `shifts` (H1 C4, lock 2's A9 rule; a family with placebos only), also where each representation's placebo image at
    every shift is defined (EV.placebo_index, the map the placebo forecasts use)."""
    r = win & T[fam["target"]][H].notna().values
    if fam["bench"]:
        for b in B[fam["bench"]]:
            r &= b.notna().all(axis=1).values
    for rep in fam["reps"]:
        F = news[rep]
        m = F.notna if isinstance(F, EV.Cols) else F.notna().all(axis=1).values
        r &= m
        for w in (shifts if fam["placebo"] else ()):
            r &= m[EV.placebo_index(len(m), w)]
    return r


def prepare(mode, t0):
    """Features, targets and benchmarks of the read, after the lock and input checks (validation) or the guard (dry)."""
    cfg = MODES[mode]
    L = check_lock() if mode == "validation" else None
    if L:
        verify_inputs(L)
    elif guard.allowed_end() != guard.OPEN_END:
        raise SystemExit("dry runs only without a lock")
    q95 = {c: v["q95_far"] for c, v in json.load(open(os.path.join(REP, "DEV_STATE.json"))).items()}
    news = BD.build_news(THETA, cfg["start"], cfg["last"], q95=q95, maps=MAPS)
    # The features exactly as build_news returns them (dry run 1, 2026-12-06: a float32 cast moved tree splits).
    # A1 is held as EV.Cols (same values, one array per dtype): the pool's workers share it without float64 copies.
    M, Y = BD.build_market("BTCUSDT", cfg["start"], cfg["last"])
    grid = M.index
    d = np.diff(grid.values).astype("timedelta64[m]").astype(np.int64)
    if not (d == 15).all():
        raise SystemExit("input_defect: the candle grid is not the full 15-minute grid")
    for F in news.values():
        if not F.index.equals(grid):
            raise SystemExit("input_defect: news and market grids differ")
    print("features", {k: v.shape for k, v in news.items()}, round(time.time() - t0), "s", flush=True)
    news["A1"] = EV.Cols(news["A1"])
    E = SE.eth(cfg["start"], cfg["last"], grid)
    import stream as STR
    st, _ = STR.stream(30, until=ts(cfg["last"]))
    kp = st[(st["dup_sim"] < THETA) & (st["avail"] > ts(cfg["first"]))]
    kept = kp["avail"].dt.year.astype(str).value_counts().to_dict()
    del st, kp
    T = {"btc": {H: Y[H][0] for H in MK.HORIZONS}, "eth": E["y_ETH"], "res": E["resid"],
         "lrv": {H: SE.log_rv(Y[H][1]) for H in MK.HORIZONS}}
    B = {"M": [M], "M_ETH": [E["M_ETH"]], "M_RES": [E["M_RES"]]}
    fc = Forecasts(mode, cfg, grid, T, B, news, {H: Y[H][1] for H in MK.HORIZONS})
    return cfg, L, fc, M, E, kept


def main(mode):
    t0 = time.time()
    cfg, L, fc, M, E, kept = prepare(mode, t0)
    run_read(mode, cfg, L, fc, families(*choices()), M, E, kept, REP, t0)


def run_read(mode, cfg, L, fc, FAM, M, E, kept, out_dir, t0):
    """Compute every job, score every family, write READ_<mode>.json / .md in out_dir; in validation mode commit and
    push them; then the quality gate. Returns the result dict (tests run it end to end on synthetic data)."""
    grid, T, B, news = fc.grid, fc.T, fc.B, fc.news
    first, last = ts(cfg["first"]), ts(cfg["last"])
    win = ((grid > first) & (grid <= last))
    n_tests = sum(len(FAM[f]["cells"]) * len(MK.HORIZONS) for f in SECONDARY)
    ER = {}
    if NL.HQ:                                                               # H1 C5: computed before the read
        ep = os.path.join(REP, "EXPECTED_ROWS_hq.json")
        ER = json.load(open(ep)).get(mode, {}) if os.path.exists(ep) else {}
    res = {"mode": mode, "code_sha256": code_hash(), "theta": THETA, "window": [cfg["first"], cfg["last"]],
           "train_start": cfg["start"], "shifts_weeks": cfg["shifts"], "lock": L, "kept_headlines": kept,
           "rows": {}, "family_rows": {f: {} for f in FAM}, "a4": {}, "registered": {},
           "secondary": {f: {} for f in SECONDARY}}
    jobs = []
    for H in MK.HORIZONS:
        for f, fam in FAM.items():
            jobs += jobs_for(fam, H, cfg)
    run_jobs(fc, jobs, WORKERS)
    print("forecasts done", round(time.time() - t0), "s", flush=True)
    for H, n in MK.HORIZONS.items():
        y = T["btc"][H]
        tm = win & y.notna().values & M.notna().all(axis=1).values
        R = {f: family_rows(fam, H, win, T, B, news) for f, fam in FAM.items()}
        RS = ({f: family_rows(fam, H, win, T, B, news, cfg["shifts"]) for f, fam in FAM.items()}   # H1 C4 (A9 rule)
              if NL.HQ else R)
        res["rows"][H] = {"candles": int(win.sum()), "target_and_M": int(tm.sum()), "scored": int(R["primary"].sum()),
                          "target_missing_minute": int((win & y.isna().values).sum())}
        if NL.HQ:
            res["rows"][H]["scored_placebo_images"] = int(RS["primary"].sum())
        for f in FAM:
            res["family_rows"][f][H] = {"candles": int(win.sum()), "rows": int(R[f].sum())}
            if NL.HQ:                                       # H1 C4, C5: scored rows and their expected count (A9)
                res["family_rows"][f][H]["scored"] = int(RS[f].sum())
                res["family_rows"][f][H]["expected"] = ER.get("rows", {}).get(f, {}).get(H)
        for f, fam in FAM.items():
            tab = res["a4"] if f == "primary" else res["registered"] if f == "registered" else res["secondary"][f]
            rows = pd.Series(RS[f], index=grid)
            for rep, kind in fam["cells"]:
                if fam["loss"] == "contrast":
                    tab[f"{H}|{kind}"] = score_contrast(fc, fam, H, rows, kind, cfg)
                    continue
                hp, hp0 = fam["hp"](H, rep, kind), fam["hp0"](H, kind)
                if fam["loss"] == "qlike":
                    tab[f"{H}|{rep}|{kind}"] = score_qlike(fc, fam, H, rows, rep, kind, hp, hp0, cfg)
                else:
                    tab[f"{H}|{rep}|{kind}"] = score_mse(fc, fam, H, rows, rep, kind, hp, hp0, cfg,
                                                         hedge=E["beta"] if fam.get("hedge") else None)
        print(H, "scored", round(time.time() - t0), "s", flush=True)
    verdicts(res["a4"], True)
    if NL.HQ:                                                               # H1 §5, C2
        res["h1_admission"] = h1_admission(res["a4"], mode, L)
    verdicts(res["registered"], False)
    for f in SECONDARY:
        if FAM[f]["loss"] == "contrast":
            contrast_verdicts(res["secondary"][f])
        else:
            verdicts(res["secondary"][f], FAM[f]["placebo"], sign=FAM[f]["loss"] == "mse")
    sec_p = [c["p"] for f in SECONDARY for c in res["secondary"][f].values()]
    if len(sec_p) != n_tests:
        raise SystemExit(f"internal: {len(sec_p)} secondary tests scored, {n_tests} defined")
    bonf = ALPHA / n_tests
    res["summary"] = {
        "primary_pass": [k for k, c in res["a4"].items() if c["pass"]],
        "registered_pass": [k for k, c in res["registered"].items() if c["pass"]],
        "n_secondary_families": len(SECONDARY), "n_secondary_tests": n_tests, "bonferroni_threshold": bonf,
        "secondary": {f: {"tests": len(res["secondary"][f]),
                          "holm_le_0.05": sum(c["holm_p"] <= ALPHA for c in res["secondary"][f].values()),
                          "all_conditions": [k for k, c in res["secondary"][f].items() if c["pass"]],
                          "raw_p_le_bonferroni": [k for k, c in res["secondary"][f].items() if c["p"] <= bonf]}
                      for f in SECONDARY}}
    fails = gate(res, cfg, kept)
    res["gate"] = {"passed": not fails, "failures": fails}
    head = "validation read" if mode == "validation" else "DRY RUN on the development window (not evidence)"
    out = [f"# Crypto headline geometry: {head}", "",
           f"Window scored: {cfg['first']} – {cfg['last']}; training from {cfg['start']}; θ {THETA}; placebo shifts "
           f"{cfg['shifts']} weeks. Code sha256 {res['code_sha256'][:12]}.", "",
           f"Quality gate: {'passed' if not fails else 'FAILED: ' + '; '.join(fails)}", "",
           "Rows per family and horizon (A6 §2: target, benchmark features and every representation defined):", "",
           "| family | " + " | ".join(MK.HORIZONS) + " |", "|---|" + "---:|" * len(MK.HORIZONS)]
    for f in FAM:
        out.append(f"| {f} | " + " | ".join(f"{res['family_rows'][f][H]['rows']:,} of {res['family_rows'][f][H]['candles']:,}"
                                          for H in MK.HORIZONS) + " |")
    out += [""]
    out += table("Primary family (A4: 28 cells, Holm over 28, conditions 1–5). Gain: out-of-sample R² of M + A_k "
                 "minus that of M, same model", res["a4"], cfg)
    if "h1_admission" in res:
        ad = res["h1_admission"]
        out += [f"## H1 admission (PLAN_H1 §5, C2): power at N* = {ad['N_star']}; N = {ad['N']}, α = {ad['alpha']:.6f}",
                "", "| cell | gain | CW t | one-sided p | power P | P ≥ 0.5 | p ≤ α |", "|---|---:|---:|---:|---:|---|---|"]
        for k, c in res["a4"].items():
            out.append(f"| {k} | {c['gain']:.5f} | {c['cw_t']:.2f} | {c['p']:.4f} | {c['power_P']:.3f} | "
                       f"{'yes' if c['power_P'] >= 0.5 else 'no'} | {'yes' if c['p'] <= ad['alpha'] else 'no'} |")
        out += ["", f"Cells with P ≥ 0.5 (spent): {', '.join(ad['spent']) or 'none'}.", ""]
    out += table("As registered on 2026-12-05 (16 cells, Holm over 16, conditions 1–4; a record, not the decision)",
                 res["registered"], cfg)
    titles = {
        "S1_news_alone": "S1 news alone, BTC (28 cells; benchmark the prevailing mean; Holm over 28; conditions 1–5)",
        "S2_eth": "S2 ETH (28 cells; M_ETH + A_k against M_ETH; Holm over 28; conditions 1–5)",
        "S3_eth_residual": "S3 ETH residual to β·BTC (28 cells; M_RES + A_k against M_RES; hedged sign strategy, both "
                           "legs charged; Holm over 28; conditions 1–5)",
        "S4_umap5": "S4 UMAP-5 (8 cells; Holm over 8; conditions 1–5)",
        "S4_umap20": "S4 UMAP-20 (8 cells; Holm over 8; conditions 1–5)",
        "S4_pca10": "S4 PCA-10 (8 cells; Holm over 8; conditions 1–5)",
        "S4c_contrast": "S4c UMAP-10 against PCA-10 (8 tests; Diebold–Mariano on squared errors, two-sided; Holm over 8)",
        "S5_variance": "S5 log realised variance (28 cells; gain 1 − QLIKE(M + A_k)/QLIKE(M); one-sided "
                       "Diebold–Mariano; Holm over 28; conditions 1, 2, 3, 5)"}
    out += ["# Secondary families (A6; measurement only: no secondary result changes a primary verdict)", "",
            f"{len(SECONDARY)} families, {n_tests} tests; Holm within each family. Bonferroni over all {n_tests} "
            f"(diagnostic): p ≤ {bonf:.6f}.", ""]
    for f in SECONDARY:
        out += table(titles[f], res["secondary"][f], cfg, loss=FAM[f]["loss"])
        s = res["summary"]["secondary"][f]
        out += [f"{f}: Holm p ≤ 0.05 in {s['holm_le_0.05']} of {s['tests']}; all conditions met: "
                f"{', '.join(s['all_conditions']) or 'none'}; raw p ≤ Bonferroni: "
                f"{', '.join(s['raw_p_le_bonferroni']) or 'none'}.", ""]
    out += [f"Cells passing the primary family: {', '.join(res['summary']['primary_pass']) or 'none'}."]
    jp, mp = os.path.join(out_dir, f"READ_{mode}.json"), os.path.join(out_dir, f"READ_{mode}.md")
    json.dump(res, open(jp, "w"), indent=1, default=str)
    open(mp, "w").write("\n".join(out) + "\n")
    print("\n".join(out), flush=True)
    if mode == "validation":
        commit_and_push([jp, mp], "crypto_news: validation read (locked)\n\nWritten by read.py; quality gate "
                        + ("passed" if not fails else "FAILED") + TRAILER)
    if fails:
        raise SystemExit("quality gate failed: " + "; ".join(fails))
    return res


if __name__ == "__main__":
    main(sys.argv[1])
