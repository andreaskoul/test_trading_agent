"""Expected scored rows of every cn-1h family (PLAN_H1_reruns.md C5; the form of PREREG A9 for sparse inputs).

    CRYPTO_DATA=/home/user/crypto_data_hq python3 -I research/crypto_news/checks/expected_rows_h1.py dry
    CRYPTO_DATA=/home/user/crypto_data_hq CRYPTO_READ_LOCK=reports/research/crypto_news/LOCK.json \
        python3 -I research/crypto_news/checks/expected_rows_h1.py validation

On informative headlines the news features are undefined at some candles, so some placebo images of candles defined
at t are undefined. Every cell, benchmark and placebo of a family is scored on the same rows (C4), so those candles
leave the family's rows. This script computes, with the read's own builders and row rule (read.family_rows), each
family's rows at t and its rows with every placebo image defined, and writes them to
reports/research/crypto_news_hq/EXPECTED_ROWS_hq.json, which LOCK_hq.json names and the read's gate checks (>= 99%).

What it reads: the informative headlines' features, and only whether the targets and benchmarks are defined at each
candle: no return value, forecast or score. Validation mode reads 2022-24 under cn-1's committed LOCK.json (end
2024-12-31), which already allows it.
"""
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import build as BD  # noqa: E402
import evaluate as EV  # noqa: E402
import guard  # noqa: E402
import market as MK  # noqa: E402
import read as RD  # noqa: E402
import secondary as SE  # noqa: E402

OUT = os.path.join(RD.REP, "EXPECTED_ROWS_hq.json")


def main(mode):
    if not RD.NL.HQ:
        raise SystemExit("refused: H1 only (CRYPTO_DATA must hold HQ.json)")
    t0 = time.time()
    cfg = RD.MODES[mode]
    end = guard.allowed_end()
    if mode == "dry" and end != guard.OPEN_END:
        raise SystemExit("dry: run without a lock, as the dry run is")
    if mode == "validation" and end < RD.ts(cfg["last"]):
        raise SystemExit("validation: needs cn-1's committed lock (end 2024-12-31)")
    q95 = {c: v["q95_far"] for c, v in json.load(open(os.path.join(RD.REP, "DEV_STATE.json"))).items()}
    news = BD.build_news(RD.THETA, cfg["start"], cfg["last"], q95=q95, maps=RD.MAPS)       # as read.prepare
    M, Y = BD.build_market("BTCUSDT", cfg["start"], cfg["last"])
    grid = M.index
    news["A1"] = EV.Cols(news["A1"])
    E = SE.eth(cfg["start"], cfg["last"], grid)
    T = {"btc": {H: Y[H][0] for H in MK.HORIZONS}, "eth": E["y_ETH"], "res": E["resid"],     # only .notna() is used
         "lrv": {H: SE.log_rv(Y[H][1]) for H in MK.HORIZONS}}
    B = {"M": [M], "M_ETH": [E["M_ETH"]], "M_RES": [E["M_RES"]]}
    FAM = RD.families(*RD.choices())
    win = (grid > RD.ts(cfg["first"])) & (grid <= RD.ts(cfg["last"]))
    res = {"code_sha256": RD.code_hash(), "mode": mode, "shifts_weeks": list(cfg["shifts"]), "candles": int(win.sum()),
           "rows": {}, "rows_at_t": {}}
    for f, fam in FAM.items():
        res["rows"][f] = {H: int(RD.family_rows(fam, H, win, T, B, news, cfg["shifts"]).sum()) for H in MK.HORIZONS}
        res["rows_at_t"][f] = {H: int(RD.family_rows(fam, H, win, T, B, news).sum()) for H in MK.HORIZONS}
        print(f, "rows", res["rows"][f], "at t", res["rows_at_t"][f], round(time.time() - t0), "s", flush=True)
    allm = json.load(open(OUT)) if os.path.exists(OUT) else {}
    allm[mode] = res
    json.dump(allm, open(OUT, "w"), indent=1)
    print("wrote", OUT)


if __name__ == "__main__":
    main(sys.argv[1])
