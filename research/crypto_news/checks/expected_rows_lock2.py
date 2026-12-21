"""Expected rows of the subset families (noCC, CV) and the M+ families (MPvsM, MPplus) for the lock-2 read's gate
(PREREG A9, A10; CLAUDE.md rule 3).

    python3 -I research/crypto_news/checks/expected_rows_lock2.py dry
    CRYPTO_READ_LOCK=reports/research/crypto_news/LOCK.json python3 -I research/crypto_news/checks/expected_rows_lock2.py validation

The subsets have sparse coverage in parts of 2019–20, so some placebo images of scored candles fall where a subset's
features are undefined. A9 scores every cell, benchmark and placebo of a family on the same rows, so those candles
leave the family's rows. This script computes the rows the read will score, with the read's own builder, masks and
row rule (read2.builder, read2.mask, read2.family_rows), and writes them to EXPECTED_ROWS_lock2.json, which the lock
names and the read's gate checks (>= 99%).

H1 (PLAN_H1_reruns.md C6): with HQ.json present, the union-stream families L15, L60 and W30 are computed too; on
informative headlines their placebo images are also sparse.

A10: Binance's metrics files leave M+'s top-trader and taker ratios blank for most of 2022, so the M+ families have
far fewer rows at t than 94% of the candles. Their rows (at t and scored) are computed here too, with the read's own
M+ columns (mplus.extras), the L = 30 frames (builder("L30")) and the same row rule; the gate checks both counts.

What it reads: the headlines and features of the subsets and of L = 30, the M+ columns, and only whether the BTC
target and M are defined at each candle; no return, forecast or score. Validation mode reads 2022–24 under lock 1's
committed lock (end 2024-12-31), which already allows it.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build as BD  # noqa: E402
import guard  # noqa: E402
import market as MK  # noqa: E402
import mplus as MP  # noqa: E402
import read as RD  # noqa: E402
import read2 as R2  # noqa: E402

OUT = os.path.join(RD.REP, "EXPECTED_ROWS_lock2.json")


def main(mode):
    t0 = time.time()
    cfg = RD.MODES[mode]
    end = guard.allowed_end()
    if mode == "dry" and end != guard.OPEN_END:
        raise SystemExit("dry: run without a lock, as the dry run is")
    if mode == "validation" and end < RD.ts(cfg["last"]):
        raise SystemExit("validation: needs lock 1's committed lock (end 2024-12-31)")
    q95 = {c: v["q95_far"] for c, v in json.load(open(os.path.join(RD.REP, "DEV_STATE.json"))).items()}
    a4, dev2, d2 = R2.choices()
    M, Y = BD.build_market("BTCUSDT", cfg["start"], cfg["last"])
    grid = M.index
    T = {"btc": {H: Y[H][0] for H in MK.HORIZONS}}                  # family_rows uses only .notna()
    X = MP.extras(grid, cfg["last"])
    B = {"M": [M], "M9": [M], "MP": [M, X]}                         # as read2.prepare
    FAM = R2.families(a4, dev2)
    win = (grid > RD.ts(cfg["first"])) & (grid <= RD.ts(cfg["last"]))
    res = {"code_sha256": RD.code_hash(), "mode": mode, "shifts_weeks": list(cfg["shifts"]), "rows": {},
           "rows_at_t": {}, "candles": int(win.sum())}
    for v in tuple(R2.SUBSETS) + (R2.UNION_FAMILIES if RD.NL.HQ else ()):   # H1 C6: the union streams too
        frames, _ = R2.builder(v, cfg, q95, d2, grid)()
        masks = {r: R2.mask(F) for r, F in frames.items()}
        del frames
        res["rows"][v] = {H: int(R2.family_rows(FAM[v], H, win, T, B, masks, cfg["shifts"]).sum()) for H in MK.HORIZONS}
        res["rows_at_t"][v] = {H: int(R2.family_rows(FAM[v], H, win, T, B, masks).sum()) for H in MK.HORIZONS}
        print(v, "rows", res["rows"][v], "rows at t", res["rows_at_t"][v], round(time.time() - t0), "s", flush=True)
    frames, _ = R2.builder("L30", cfg, q95, d2, grid)()           # the M+ families (A10)
    masks = {"MPX": R2.mask(X), **{r: R2.mask(F) for r, F in frames.items()}}
    del frames
    for f in R2.COVERAGE_FLOOR:
        res["rows"][f] = {H: int(R2.family_rows(FAM[f], H, win, T, B, masks, cfg["shifts"]).sum()) for H in MK.HORIZONS}
        res["rows_at_t"][f] = {H: int(R2.family_rows(FAM[f], H, win, T, B, masks).sum()) for H in MK.HORIZONS}
        print(f, "rows", res["rows"][f], "rows at t", res["rows_at_t"][f], round(time.time() - t0), "s", flush=True)
    allm = json.load(open(OUT)) if os.path.exists(OUT) else {}
    allm[mode] = res
    json.dump(allm, open(OUT, "w"), indent=1)
    print("wrote", OUT)


if __name__ == "__main__":
    main(sys.argv[1])
