"""The lock-2 read (PREREG_crypto_news.md A6 §4, A8, A9). One locked read (lock 2); measurement only.

    CRYPTO_READ_LOCK=reports/research/crypto_news/LOCK2.json python -I research/crypto_news/read2.py validation
    python -I research/crypto_news/read2.py dry     # the same code on the development window (score 2021): content check

Seven families, 124 tests, Holm within each family (A6 §4); every target is the BTC log return.
    L15, L60       the stream rebuilt with L = 15 / 60 min (θ, maps, axes and novelty thresholds of L = 30); 20 cells:
                   A1 ridge, A2-umap10 trees and ridge, A3-loose trees and ridge, at 15 min, 1 h, 4 h, 1 day
    noCC, CV       the union without CryptoCompare / CryptoVision alone, near duplicates recomputed in the subset; 20 each
    W30            A3-loose with a 30-day state window (its own novelty threshold and choices, DEV_LOCK2.json); 8 cells
    MPvsM          M+ against M, trees and ridge; both from 2020-09-01; no news, so no placebo (condition 5 undefined)
    MPplus         M+ + A_k against M+ for the seven A4 cell types (L = 30, the union); from 2020-09-01; 28 cells
The decision comparison (A8): each cell X + A_k against X fitted with the same model and the same hyper-parameter
(conditions 1–3); conditions 4 (sign strategy of the cell) and 5 (the cell above each of its placebos) as in A6. The
A6 comparison, X at X's own choice, is kept as a record (gain, Clark–West t, p, Holm p) and decides nothing.
Hyper-parameters: the A4 choices of the same cell type (DEV_MODELS_A4.json, DEV_MODELS.json) for L15, L60, noCC and CV;
DEV_LOCK2.json for W30, M+ and M+ + A_k. Record benchmarks: M at the A4 choice for M; M from 2020-09-01 at that choice
(MPvsM); M+ at its own choice (MPplus).
Memory: one A1 matrix is about 2.2 GB over 2019-09 .. 2024-12, so the news variants are built and forecast one at a
time; between variants only the forecasts (cached on disk) and each representation's row mask are kept.
Order (CLAUDE.md rules 9–10): check the lock and the inputs; compute; write READ2_<mode>.json/.md; in validation mode
commit and push them; then the quality gate, which exits non-zero if it fails.
"""
import gc
import json
import os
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
import mplus as MP  # noqa: E402
import read as RD  # noqa: E402

REP, THETA, ALPHA = RD.REP, RD.THETA, RD.ALPHA
CELLS5 = [("A1", "ridge"), ("A2:umap10", "trees"), ("A2:umap10", "ridge"), ("A3:loose", "trees"), ("A3:loose", "ridge")]
BASE5 = ("A1", "A2:umap10", "A3:loose")
SUBSETS = {"noCC": ("cryptovision", "cryptopanic", "katelabs"), "CV": ("cryptovision",)}
# news variants, in the order they are built; each is a build_news call (A6 §4)
VARIANTS = {
    "L30": dict(cadences=("loose", "tight"), maps=("umap10",)),                  # M+ + A_k: the registered stream
    "L15": dict(L_min=15, cadences=("loose",), maps=("umap10",)),
    "L60": dict(L_min=60, cadences=("loose",), maps=("umap10",)),
    "noCC": dict(archives=SUBSETS["noCC"], cadences=("loose",), maps=("umap10",)),
    "CV": dict(archives=SUBSETS["CV"], cadences=("loose",), maps=("umap10",)),
    "W30": dict(W_days=30, cadences=("loose",), maps=(), with_a1=False),
}
FAMILIES = ("L15", "L60", "W30", "noCC", "CV", "MPvsM", "MPplus")
N_TESTS = 124


def base(rep):
    """'L15:A2:umap10' -> 'A2:umap10'; 'MPX' -> 'MPX'."""
    v = rep.split(":")[0]
    return rep[len(v) + 1:] if v in VARIANTS else rep


def variant(rep):
    v = rep.split(":")[0]
    return v if v in VARIANTS else None


def choices():
    """A4 choices (as lock 1's primary family) and the lock-2 development choices."""
    _, a4, _ = RD.choices()
    d2 = json.load(open(os.path.join(REP, "DEV_LOCK2.json")))
    dev2 = {t: {k: RD.hp_of(v["best"]) for k, v in d2[t].items()} for t in ("W30", "MP", "MPplus")}
    return a4, dev2, d2


def families(a4_hp, dev2):
    a4 = lambda H, r, k: a4_hp[f"{H}|{base(r)}|{k}"]  # noqa: E731
    a4M = lambda H, k: a4_hp[f"{H}|M|{k}"]  # noqa: E731
    mp = lambda H, k: dev2["MP"][f"{H}|MP|{k}"]  # noqa: E731
    F = {}
    for v in ("L15", "L60", "noCC", "CV"):
        F[v] = dict(target="btc", bench="M", cells=[(f"{v}:{r}", k) for r, k in CELLS5],
                    reps=tuple(f"{v}:{r}" for r in BASE5), hp=a4, hp0=a4M, placebo=True)
    F["W30"] = dict(target="btc", bench="M", cells=[("W30:A3:loose", "trees"), ("W30:A3:loose", "ridge")],
                    reps=("W30:A3:loose",), hp=lambda H, r, k: dev2["W30"][f"{H}|A3:loose|{k}"], hp0=a4M,
                    placebo=True)
    F["MPvsM"] = dict(target="btc", bench="M9", cells=[("MPX", "trees"), ("MPX", "ridge")], reps=("MPX",),
                      hp=lambda H, r, k: mp(H, k), hp0=a4M, placebo=False)
    F["MPplus"] = dict(target="btc", bench="MP", cells=[(f"L30:{r}", k) for r, k in RD.A4_CELLS],
                       reps=tuple(f"L30:{r}" for r in RD.PRIMARY),
                       hp=lambda H, r, k: dev2["MPplus"][f"{H}|{base(r)}|{k}"], hp0=mp, placebo=True)
    return F


class Forecasts(RD.Forecasts):
    """read.Forecasts with a training start per benchmark (M: 2020-01-01; M9 and MP: 2020-09-01, A6 §1) and the news
    of one variant at a time (self.news is replaced between variants; the cache is keyed on the job)."""

    def __init__(self, mode, cfg, grid, targets, benches, starts, news):
        super().__init__(f"lock2_{mode}", cfg, grid, targets, benches, news, {})
        self.starts = {b: RD.ts(s) for b, s in starts.items()}
        self.base_news = dict(news)

    def compute(self, job):
        target, H, bench, rep, kind, hp, shift = job
        n, y = MK.HORIZONS[H], self.T[target][H]
        start = self.starts[bench]
        parts = list(self.B[bench])
        if rep != "BENCH":
            parts.append(self.news[rep])
        if kind == "ridge":
            perms = [None] * len(parts)
            if shift:
                if rep == "BENCH":
                    raise ValueError(f"job {job}: a placebo of the benchmark alone")
                perms[-1] = EV.placebo_index(len(self.grid), shift)
            return EV.ridge_stream(parts, y, n, hp, self.first, self.last, start, perms=perms)
        if any(isinstance(p, EV.Cols) for p in parts):
            raise ValueError(f"job {job}: trees on a Cols part (A1 is ridge only)")
        if shift:
            parts[-1] = EV.placebo_shift(parts[-1], shift)
        X = pd.concat(parts, axis=1) if len(parts) > 1 else parts[0]
        return EV.oos(X, y, n, "trees", [hp], self.first, self.last, start)[str(hp)]


def bench_jobs(fam, H, kind, hp, hp0):
    """The A8 decision benchmark (the cell's hyper-parameter) and the A6 record benchmark (the benchmark's own)."""
    return ((fam["target"], H, fam["bench"], "BENCH", kind, hp, 0), (fam["target"], H, fam["bench"], "BENCH", kind, hp0, 0))


def jobs_for(fam, H, cfg):
    out = []
    for rep, kind in fam["cells"]:
        hp, hp0 = fam["hp"](H, rep, kind), fam["hp0"](H, kind)
        out += list(bench_jobs(fam, H, kind, hp, hp0))
        for w in (0,) + (tuple(cfg["shifts"]) if fam["placebo"] else ()):
            out.append((fam["target"], H, fam["bench"], rep, kind, hp, w))
    return out


def score(fc, fam, H, rows, rep, kind, hp, hp0, cfg):
    n, y = MK.HORIZONS[H], fc.T[fam["target"]][H]
    yr = y[rows]
    jd, jr = bench_jobs(fam, H, kind, hp, hp0)
    f0, fr = fc.get(*jd)[rows], fc.get(*jr)[rows]
    f1 = fc.get(fam["target"], H, fam["bench"], rep, kind, hp, 0)[rows]
    r2d, r2r, r2c = (EV.r2_oos(yr.values, f.values) for f in (f0, fr, f1))
    t, p, nn = EV.clark_west(yr.values, f0.values, f1.values, n)
    tr, pr, _ = EV.clark_west(yr.values, fr.values, f1.values, n)
    per = {}
    for lab, a, b in cfg["periods"]:
        m = (yr.index >= RD.ts(a)) & (yr.index <= RD.ts(b))
        per[lab] = EV.r2_oos(yr.values[m], f1.values[m]) - EV.r2_oos(yr.values[m], f0.values[m])
    c = {"hp": hp, "hp_bench": hp, "n": nn, "r2_bench": r2d, "r2": r2c, "gain": r2c - r2d, "cw_t": t, "p": p,
         "gain_by_period": per, "sign_5bp": EV.sign_pnl(yr, f1, n, 5), "sign_10bp": EV.sign_pnl(yr, f1, n, 10),
         "long_share": float((f1 > 0).mean()),
         "a6_record": {"hp_bench": hp0, "r2_bench": r2r, "gain": r2c - r2r, "cw_t": tr, "p": pr},
         "finite": bool(np.isfinite(f0.values).all() and np.isfinite(fr.values).all() and np.isfinite(f1.values).all())}
    # directional record (A9; decides nothing): the cell's calls, the decision benchmark's, and their difference
    c["direction"], c["direction_bench"] = EV.direction(yr.values, f1.values, n), EV.direction(yr.values, f0.values, n)
    nz = yr.values != 0
    h1 = ((yr.values > 0) == (f1.values > 0))[nz].astype(float)
    h0 = ((yr.values > 0) == (f0.values > 0))[nz].astype(float)
    dt, dp, _, _ = EV.diebold_mariano(h1 - h0, n) if (h1 != h0).any() else (float("nan"),) * 4
    c["direction"].update({"hit_minus_bench": float(h1.mean() - h0.mean()), "vs_bench_t": dt, "vs_bench_p": dp})
    if fam["placebo"]:
        c["placebo_gain"] = {}
        for w in cfg["shifts"]:
            fp = fc.get(fam["target"], H, fam["bench"], rep, kind, hp, w)[rows]
            c["finite"] &= bool(np.isfinite(fp.values).all())
            c["placebo_gain"][str(w)] = EV.r2_oos(yr.values, fp.values) - r2d
    return c


def verdicts(cells, placebo):
    """A8: conditions 1–3 against the decision benchmark, 4 and 5 as A6; the A6 record gets its own Holm p."""
    RD.verdicts(cells, placebo, sign=True)
    hr = RD.holm({k: c["a6_record"]["p"] for k, c in cells.items()})
    hd = RD.holm({k: c["direction"]["p"] for k, c in cells.items() if np.isfinite(c["direction"]["p"])})
    for k, c in cells.items():
        c["a6_record"]["holm_p"] = hr[k]
        c["direction"]["holm_p"] = hd.get(k, float("nan"))          # NaN: every call the same, no test


def family_rows(fam, H, win, T, B, masks, shifts=()):
    """A6 §2: candles where the target, the benchmark's features and every representation of the family are defined.
    With `shifts` (a family with placebos), also where each representation's placebo image at every shift is defined
    (EV.placebo_index on the read's grid), so that every cell, benchmark and placebo is scored on the same rows (A6 §2,
    A9). Without `shifts`: the rows at t alone (the data-quality count of the gate)."""
    r = win & T[fam["target"]][H].notna().values
    for b in B[fam["bench"]]:
        r &= b.notna().all(axis=1).values
    for rep in fam["reps"]:
        m = masks[rep]
        r &= m
        for w in (shifts if fam["placebo"] else ()):
            r &= m[EV.placebo_index(len(m), w)]
    return r


def mask(F):
    return F.notna.copy() if isinstance(F, EV.Cols) else F.notna().all(axis=1).values


def kept_by_year(avail, first, years):
    a = avail[avail > first]
    c = a.dt.year.astype(str).value_counts().to_dict()
    return {y: int(c.get(y, 0)) for y in years}


ROWS_MIN = 0.99          # A9: scored rows (placebo images included) against their expected count
# A10: Binance's metrics files leave M+'s top-trader and taker ratios blank for most of 2022, so the M+ families are
# scored where all ten M+ columns are defined; their rows at t are gated against a count computed from coverage
# before the read (EXPECTED_ROWS_lock2.json), not against 94% of the candles.
COVERAGE_FLOOR = ("MPvsM", "MPplus")
# H1 (PLAN_H1_reruns.md C6): on informative headlines the union streams are sparse too; their scored rows are gated
# against EXPECTED_ROWS_lock2.json, and in H1 a family with no expected count fails.
UNION_FAMILIES = ("L15", "L60", "W30")


def gate(res, cfg, expected, expected_rows=None, expected_at_t=None):
    """Quality gate (rule 9): expected candles; every family's rows at t (>= 94% of candles; for the M+ families,
    >= 99% of their count from coverage in EXPECTED_ROWS_lock2.json, A10); the scored rows, which also need every
    placebo image defined, against their expected count (>= 99%): for the subsets and the M+ families, the count of
    EXPECTED_ROWS_lock2.json (computed before the lock from coverage); for every other family, its rows at t; finite
    forecasts on scored rows; and the kept headlines of every news variant against its expected count (the plan's §2
    table for the union streams; DEV_LOCK2.json for the subsets)."""
    fails = []
    expected_rows = expected_rows or {}
    expected_at_t = expected_at_t or {}
    for H, r in res["rows"].items():
        if r["target_and_M"] < RD.TARGET_MIN * r["candles"]:
            fails.append(f"{H}: {r['target_and_M']} candles with target and M of {r['candles']}")
    for f, byH in res["family_rows"].items():
        for H, r in byH.items():
            if f in expected_at_t:
                if r["rows_at_t"] < ROWS_MIN * expected_at_t[f][H]:
                    fails.append(f"{f} {H}: {r['rows_at_t']} rows at t < {ROWS_MIN:.0%} of {expected_at_t[f][H]} "
                                 f"expected from coverage")
            elif r["rows_at_t"] < RD.FAMILY_MIN * r["candles"]:
                fails.append(f"{f} {H}: {r['rows_at_t']} rows at t of {r['candles']} candles")
            if RD.NL.HQ and f not in expected_rows:
                fails.append(f"{f} {H}: no expected row count (EXPECTED_ROWS_lock2.json; H1 C6)")
                continue
            want = expected_rows[f][H] if f in expected_rows else r["rows_at_t"]
            if r["rows"] < ROWS_MIN * want:
                fails.append(f"{f} {H}: {r['rows']} scored rows < {ROWS_MIN:.0%} of {want} expected")
    for f, cells in res["families"].items():
        for k, c in cells.items():
            if not c["finite"]:
                fails.append(f"{f} {k}: a forecast is missing on a scored row")
    for v, byY in res["kept_headlines"].items():
        for y in cfg["years"]:
            if byY.get(y, 0) < RD.KEPT_MIN * expected[v][y]:
                fails.append(f"{v} kept headlines {y}: {byY.get(y, 0)} < {RD.KEPT_MIN:.0%} of {expected[v][y]}")
    return fails


def expected_titles(d2):
    """Expected unique titles per year: §2's table for the union streams, DEV_LOCK2.json for the subsets."""
    e = {v: dict(RD.UNIQUE_TITLES) for v in ("L30", "L15", "L60", "W30")}
    for v in SUBSETS:
        e[v] = RD.NL.HQ["subset_titles"][v] if RD.NL.HQ else d2["titles"][v]     # H1: informative counts
    return e


def builder(v, cfg, q95, d2, grid):
    """A loader for variant v: builds its frames (A1 as EV.Cols) and its kept-headline times."""
    def load():
        info = {}
        q = {"loose": d2["W30_state"]["q95_far"]} if v == "W30" else q95
        news = BD.build_news(THETA, cfg["start"], cfg["last"], q95=q, info=info, **VARIANTS[v])
        for F in news.values():
            if not F.index.equals(grid):
                raise SystemExit(f"input_defect: {v} news and market grids differ")
        if "A1" in news:
            news["A1"] = EV.Cols(news["A1"])
        return {f"{v}:{k}": F for k, F in news.items()}, info["kept_avail"]
    return load


CHOICES = ("DEV_MODELS.json", "DEV_MODELS_A4.json", "DEV_SECONDARY.json", "DEV_STATE.json", "DEV_LOCK2.json",
           "EXPECTED_ROWS_lock2.json")


def check_choices(L, rep=REP):
    """Validation only: every development-choice file this read opens is named in the lock, with its sha256."""
    missing = [f for f in CHOICES if f not in L.get("choices", {})]
    if missing:
        raise SystemExit(f"the lock does not name the choice files {missing}")
    for f in CHOICES:
        if RD.sha256(os.path.join(rep, f)) != L["choices"][f]:
            raise SystemExit(f"{f} differs from the locked choices")


def prepare(mode, t0):
    cfg = RD.MODES[mode]
    L = RD.check_lock("EXPECTED_ROWS_lock2.json") if mode == "validation" else None      # H1 C7
    if L:
        check_choices(L)
        RD.verify_inputs(L)
    elif guard.allowed_end() != guard.OPEN_END:
        raise SystemExit("dry runs only without a lock")
    q95 = {c: v["q95_far"] for c, v in json.load(open(os.path.join(REP, "DEV_STATE.json"))).items()}
    a4, dev2, d2 = choices()
    M, Y = BD.build_market("BTCUSDT", cfg["start"], cfg["last"])
    grid = M.index
    d = np.diff(grid.values).astype("timedelta64[m]").astype(np.int64)
    if not (d == 15).all():
        raise SystemExit("input_defect: the candle grid is not the full 15-minute grid")
    X = MP.extras(grid, cfg["last"])
    print("M+ columns defined (share of scored candles):",
          {c: round(float(X.loc[grid > RD.ts(cfg["first"]), c].notna().mean()), 4) for c in X.columns}, flush=True)
    T = {"btc": {H: Y[H][0] for H in MK.HORIZONS}}
    fc = Forecasts(mode, cfg, grid, T, {"M": [M], "M9": [M], "MP": [M, X]},
                   {"M": cfg["start"], "M9": MP.START, "MP": MP.START}, {"MPX": X})
    loaders = {v: builder(v, cfg, q95, d2, grid) for v in VARIANTS}
    ER = json.load(open(os.path.join(REP, "EXPECTED_ROWS_lock2.json")))[mode]
    eat = {f: ER["rows_at_t"][f] for f in COVERAGE_FLOOR}
    return cfg, L, fc, families(a4, dev2), M, loaders, expected_titles(d2), ER["rows"], eat


def main(mode):
    t0 = time.time()
    cfg, L, fc, FAM, M, loaders, expected, expected_rows, expected_at_t = prepare(mode, t0)
    run_read(mode, cfg, L, fc, FAM, M, loaders, expected, REP, t0, expected_rows, expected_at_t)


def run_read(mode, cfg, L, fc, FAM, M, loaders, expected, out_dir, t0, expected_rows=None, expected_at_t=None):
    """Forecast every job (variant by variant), score, write READ2_<mode>.json / .md; in validation mode commit and
    push them; then the quality gate. Returns the result dict (tests run it end to end on synthetic data)."""
    grid, T, B = fc.grid, fc.T, fc.B
    first, last = RD.ts(cfg["first"]), RD.ts(cfg["last"])
    win = (grid > first) & (grid <= last)
    n_tests = sum(len(FAM[f]["cells"]) for f in FAMILIES) * len(MK.HORIZONS)
    res = {"mode": mode, "code_sha256": RD.code_hash(), "theta": THETA, "window": [cfg["first"], cfg["last"]],
           "train_start": {b: str(s) for b, s in fc.starts.items()}, "shifts_weeks": cfg["shifts"], "lock": L,
           "kept_headlines": {}, "rows": {}, "family_rows": {f: {} for f in FAMILIES},
           "families": {f: {} for f in FAMILIES}}
    jobs = sorted({j for H in MK.HORIZONS for f in FAMILIES for j in jobs_for(FAM[f], H, cfg)}, key=str)
    masks = {r: mask(F) for r, F in fc.base_news.items()}
    RD.run_jobs(fc, [j for j in jobs if variant(j[3]) is None], RD.WORKERS)       # benchmarks and M+
    for v, load in loaders.items():
        frames, avail = load()
        res["kept_headlines"][v] = kept_by_year(avail, first, cfg["years"])
        masks.update({r: mask(F) for r, F in frames.items()})
        fc.news = {**fc.base_news, **frames}
        print(v, "built", {r: (F.index.size, len(F.columns)) for r, F in frames.items()},
              round(time.time() - t0), "s", flush=True)
        RD.run_jobs(fc, [j for j in jobs if variant(j[3]) == v], RD.WORKERS)
        fc.news = dict(fc.base_news)
        del frames
        gc.collect()
    print("forecasts done", round(time.time() - t0), "s", flush=True)
    for H in MK.HORIZONS:
        y = T["btc"][H]
        res["rows"][H] = {"candles": int(win.sum()),
                          "target_and_M": int((win & y.notna().values & M.notna().all(axis=1).values).sum())}
        for f in FAMILIES:
            fam = FAM[f]
            r0 = family_rows(fam, H, win, T, B, masks)
            r = family_rows(fam, H, win, T, B, masks, cfg["shifts"])
            res["family_rows"][f][H] = {"candles": int(win.sum()), "rows_at_t": int(r0.sum()), "rows": int(r.sum())}
            rows = pd.Series(r, index=grid)
            for rep, kind in fam["cells"]:
                res["families"][f][f"{H}|{rep}|{kind}"] = score(fc, fam, H, rows, rep, kind, fam["hp"](H, rep, kind),
                                                               fam["hp0"](H, kind), cfg)
        print(H, "scored", round(time.time() - t0), "s", flush=True)
    for f in FAMILIES:
        verdicts(res["families"][f], FAM[f]["placebo"])
    ps = [c["p"] for f in FAMILIES for c in res["families"][f].values()]
    if len(ps) != n_tests:
        raise SystemExit(f"internal: {len(ps)} tests scored, {n_tests} defined")
    bonf = ALPHA / n_tests
    res["summary"] = {"n_families": len(FAMILIES), "n_tests": n_tests, "bonferroni_threshold": bonf, "families": {
        f: {"tests": len(res["families"][f]),
            "holm_le_0.05": sum(c["holm_p"] <= ALPHA for c in res["families"][f].values()),
            "all_conditions": [k for k, c in res["families"][f].items() if c["pass"]],
            "raw_p_le_bonferroni": [k for k, c in res["families"][f].items() if c["p"] <= bonf],
            "a6_record_holm_le_0.05": sum(c["a6_record"]["holm_p"] <= ALPHA for c in res["families"][f].values())}
        for f in FAMILIES}}
    fails = gate(res, cfg, expected, expected_rows, expected_at_t)
    res["gate"] = {"passed": not fails, "failures": fails}
    out = report(res, cfg, mode, fails)
    jp, mp_ = os.path.join(out_dir, f"READ2_{mode}.json"), os.path.join(out_dir, f"READ2_{mode}.md")
    json.dump(res, open(jp, "w"), indent=1, default=str)
    open(mp_, "w").write("\n".join(out) + "\n")
    print("\n".join(out), flush=True)
    if mode == "validation":
        RD.commit_and_push([jp, mp_], "crypto_news: lock-2 validation read\n\nWritten by read2.py; quality gate "
                           + ("passed" if not fails else "FAILED") + RD.TRAILER)
    if fails:
        raise SystemExit("quality gate failed: " + "; ".join(fails))
    return res


TITLES = {
    "L15": "L = 15 min (20 cells; M + A_k against M at the cell's hyper-parameter; Holm over 20; conditions 1–5)",
    "L60": "L = 60 min (20 cells; as L15)",
    "W30": "A3-loose with W = 30 days (8 cells; Holm over 8; conditions 1–5)",
    "noCC": "The union without CryptoCompare (20 cells; Holm over 20; conditions 1–5)",
    "CV": "CryptoVision alone (20 cells; Holm over 20; conditions 1–5)",
    "MPvsM": "M+ against M (8 cells; both from 2020-09-01; M at the M+ cell's hyper-parameter; Holm over 8; "
             "conditions 1–4, no placebo)",
    "MPplus": "M+ + A_k against M+ (28 cells; from 2020-09-01; Holm over 28; conditions 1–5)"}


def report(res, cfg, mode, fails):
    head = "lock-2 validation read" if mode == "validation" else "lock-2 DRY RUN on the development window (not evidence)"
    per = [lab for lab, _, _ in cfg["periods"]]
    s = res["summary"]
    out = [f"# Crypto headline geometry: {head}", "",
           f"Window scored: {cfg['first']} – {cfg['last']}; training from {res['train_start']}; θ {THETA}; placebo "
           f"shifts {cfg['shifts']} weeks. Code sha256 {res['code_sha256'][:12]}.", "",
           f"Quality gate: {'passed' if not fails else 'FAILED: ' + '; '.join(fails)}", "",
           f"{s['n_families']} families, {s['n_tests']} tests; Holm within each family. Bonferroni over all "
           f"{s['n_tests']} (diagnostic): p ≤ {s['bonferroni_threshold']:.6f}. Decision comparison (A8): each cell "
           "against its benchmark fitted with the cell's own hyper-parameter. The A6 comparison (the benchmark at "
           "its own choice) is a record and decides nothing.", "",
           "Kept headlines by year (scored window): " + "; ".join(
               f"{v} " + ", ".join(f"{y}: {n:,}" for y, n in byY.items()) for v, byY in res["kept_headlines"].items()),
           "", "Rows per family and horizon: scored rows (target, benchmark features and every representation "
           "defined at t and, with placebos, at every placebo image; A9) / rows at t / candles:", "",
           "| family | " + " | ".join(MK.HORIZONS) + " |", "|---|" + "---:|" * len(MK.HORIZONS)]
    for f in FAMILIES:
        out.append(f"| {f} | " + " | ".join(f"{res['family_rows'][f][H]['rows']:,} / "
                                            f"{res['family_rows'][f][H]['rows_at_t']:,} / "
                                            f"{res['family_rows'][f][H]['candles']:,}" for H in MK.HORIZONS) + " |")
    out.append("")
    for f in FAMILIES:
        cells = res["families"][f]
        head = (["horizon", "cell", "hp", "R² gain", "CW t", "Holm p"] + [f"gain {x}" for x in per]
                + ["sign 5 bp", "10 bp", "placebo gains", "all conditions", "A6 record: hp of benchmark",
                   "gain", "Holm p"])
        out += [f"## {f}: {TITLES[f]}", "", "| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
        for k, c in cells.items():
            H, rep, kind = k.split("|")
            pl = ", ".join(f"{v:.5f}" for v in c.get("placebo_gain", {}).values())
            failed = [x for x, ok in c["conditions"].items() if not ok]
            a6 = c["a6_record"]
            out.append(f"| {H} | {rep} {kind} | {c['hp']} | {c['gain']:.5f} | {c['cw_t']:.2f} | "
                       f"{c['holm_p']:.4f} | " + " | ".join(f"{c['gain_by_period'][x]:.5f}" for x in per)
                       + f" | {c['sign_5bp'] * 1e4:.2f} bp | {c['sign_10bp'] * 1e4:.2f} bp | {pl} | "
                       + ("**yes**" if c["pass"] else "no (" + ", ".join(failed) + ")")
                       + f" | {a6['hp_bench']} | {a6['gain']:.5f} | {a6['holm_p']:.4f} |")
        out += ["", f"Direction of the calls, {f} (A9 record; decides nothing): hit = share of candles where the sign "
                "of the forecast is the sign of the return; expected = calls unrelated to the outcome with the same "
                "shares of long calls and of rises; slope t = Newey–West t (lag H) of P(up | long) − P(up | short), "
                "Holm within the family; the last two columns compare with the decision benchmark's calls.", "",
                "| horizon | cell | long calls | hit | expected | slope t | Holm p | gross bp | hit − benchmark | t |",
                "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
        for k, c in cells.items():
            H, rep, kind = k.split("|")
            d = c["direction"]
            st = "n/a" if not np.isfinite(d["slope_t"]) else f"{d['slope_t']:+.2f}"
            hp_ = "n/a" if not np.isfinite(d["holm_p"]) else f"{d['holm_p']:.4f}"
            vt = "n/a" if not np.isfinite(d["vs_bench_t"]) else f"{d['vs_bench_t']:+.2f}"
            out.append(f"| {H} | {rep} {kind} | {d['long_share']:.1%} | {d['hit']:.2%} | {d['hit_expected']:.2%} | "
                       f"{st} | {hp_} | {d['gross_bp']:+.2f} | {d['hit_minus_bench'] * 100:+.2f} pp | {vt} |")
        sf = s["families"][f]
        out += ["", f"{f}: Holm p ≤ 0.05 in {sf['holm_le_0.05']} of {sf['tests']}; all conditions met: "
                f"{', '.join(sf['all_conditions']) or 'none'}; raw p ≤ Bonferroni: "
                f"{', '.join(sf['raw_p_le_bonferroni']) or 'none'}; A6 record Holm p ≤ 0.05: "
                f"{sf['a6_record_holm_le_0.05']}.", ""]
    return out


if __name__ == "__main__":
    main(sys.argv[1])
