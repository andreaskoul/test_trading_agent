"""xa-1 §2.2: hourly aggregates of Binance 1-minute spot klines, frozen at first use.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset/hourly.py [--workers 4]

For every symbol (BTC, ETH and the altcoins of binance_alts_manifest.json, less WBTC) and every month from FIRST to the
guard's allowed end, writes <ROOT>/xasset/hourly/<SYM>/<YYYY-MM>.parquet with one row per UTC hour that has bars:
minutes, close, last_open (open_time of the hour's last bar), rv, rv_down, n_ret, n_zero, qvol, trades, taker.

A minute's log return needs the previous minute's bar (also across month files); otherwise it is missing. Files that
exist are never recomputed (CLAUDE.md rule 4): they are checked against their symbol's manifest
(<SYM>/_manifest.json) instead. A file without an entry, or with a different hash, is a failure. The run writes the
combined manifest (<ROOT>/xasset/hourly_manifest.json) and exits non-zero if any expected file is missing or bad.
"""
import concurrent.futures as cf
import hashlib
import json
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "crypto_news"))
import binance_load as BL  # noqa: E402
import guard  # noqa: E402

ROOT = os.environ.get("CRYPTO_DATA", os.path.expanduser("~/crypto_data"))
OUT = os.path.join(ROOT, "xasset", "hourly")
MANIFEST = os.path.join(ROOT, "xasset", "hourly_manifest.json")
FIRST = "2019-07"
EXCLUDE = {"WBTC"}            # wrapped BTC (§2.1)
COLS = ["minutes", "close", "last_open", "rv", "rv_down", "n_ret", "n_zero", "qvol", "trades", "taker"]


def symbols():
    alts = json.load(open(os.path.join(ROOT, "binance_alts_manifest.json")))["universe"]
    return ["BTCUSDT", "ETHUSDT"] + [f"{c}USDT" for c in sorted(alts) if c not in EXCLUDE]


def months_allowed():
    end = guard.allowed_end()
    return [str(p) for p in pd.period_range(FIRST, end.tz_localize(None).to_period("M"), freq="M")]


def zip_path(sym, month):
    return os.path.join(ROOT, "binance", "spot", "monthly", "klines", sym, "1m", f"{sym}-1m-{month}.zip")


def aggregate(d, prev):
    """d: one month's bars indexed by open_time (UTC, sorted, unique). prev: (open_time, close) of the last bar before
    the month, or None. Returns the hourly frame and the month's last (open_time, close)."""
    t = d.index
    close = d["close"].to_numpy(float)
    prev_close = np.r_[np.nan, close[:-1]]
    prev_time = np.r_[np.datetime64("NaT"), t.values[:-1]].astype("datetime64[ns]")
    if prev is not None:
        prev_close[0], prev_time[0] = prev[1], np.datetime64(prev[0].tz_convert(None).to_datetime64(), "ns")
    consecutive = (t.values.astype("datetime64[ns]") - prev_time) == np.timedelta64(60, "s")
    r = np.where(consecutive & (prev_close > 0) & (close > 0), np.log(close / prev_close), np.nan)
    hour = t.floor("h")
    g = pd.DataFrame({"hour": hour, "close": close, "last_open": t, "r2": r ** 2,
                      "r2d": np.where(r < 0, r ** 2, 0.0), "ok": np.isfinite(r), "zero": r == 0,
                      "qvol": d["quote_volume"].to_numpy(float), "trades": d["trades"].to_numpy(float),
                      "taker": d["taker_buy_quote"].to_numpy(float)})
    g.loc[~g["ok"], ["r2", "r2d"]] = 0.0
    a = g.groupby("hour").agg(minutes=("close", "size"), close=("close", "last"), last_open=("last_open", "last"),
                              rv=("r2", "sum"), rv_down=("r2d", "sum"), n_ret=("ok", "sum"), n_zero=("zero", "sum"),
                              qvol=("qvol", "sum"), trades=("trades", "sum"), taker=("taker", "sum"))
    a["n_ret"] = a["n_ret"].astype(np.int32)
    a["n_zero"] = a["n_zero"].astype(np.int32)
    a["minutes"] = a["minutes"].astype(np.int32)
    return a[COLS], (t[-1], float(close[-1]))


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def sym_manifest_path(sym):
    return os.path.join(OUT, sym, "_manifest.json")


def dump_atomic(obj, path):
    tmp = path + ".tmp"
    json.dump(obj, open(tmp, "w"), indent=0)
    os.replace(tmp, path)


def build_symbol(sym, months):
    """Writes or verifies this symbol's months. Returns {"<sym>/<month>": {"sha256", "rows"} | {"status": ...}}.

    The symbol's manifest entry is written before the file is moved into place, so a crash leaves either nothing or
    an entry whose file is recomputed on the next run and must reproduce the recorded hash."""
    os.makedirs(os.path.join(OUT, sym), exist_ok=True)
    mp = sym_manifest_path(sym)
    man = json.load(open(mp)) if os.path.exists(mp) else {}
    out, prev = {}, None
    for m in months:
        k = f"{sym}/{m}"
        zp, hp = zip_path(sym, m), os.path.join(OUT, sym, f"{m}.parquet")
        if not os.path.exists(zp):
            prev = None                     # not listed this month (before listing, delisted, or a gap)
            continue
        if os.path.exists(hp):              # frozen: verify, never recompute
            rec = man.get(k)
            out[k] = rec if rec and rec.get("sha256") == sha256(hp) else {"status": "hash_mismatch_or_unrecorded"}
            a = pd.read_parquet(hp, columns=["close", "last_open"])
            prev = (a["last_open"].iloc[-1], float(a["close"].iloc[-1])) if len(a) else None
            continue
        d, _ = BL.read_zip(zp)
        d = d.drop_duplicates("open_time").set_index("open_time").sort_index()
        a, prev = aggregate(d, prev)        # aggregate() uses prev only if it is exactly the previous minute
        tmp = hp + ".tmp"
        a.to_parquet(tmp)
        h = sha256(tmp)
        if k in man and man[k]["sha256"] != h:
            out[k] = {"status": "recomputed_hash_differs"}
            os.remove(tmp)
            continue
        man[k] = {"sha256": h, "rows": int(len(a))}
        dump_atomic(man, mp)
        os.replace(tmp, hp)
        out[k] = man[k]
    return out


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    months = months_allowed()
    syms = symbols()
    res = {}
    with cf.ProcessPoolExecutor(workers) as ex:
        futs = {ex.submit(build_symbol, s, months): s for s in syms}
        for f in cf.as_completed(futs):
            res.update(f.result())
            print(futs[f], "done", flush=True)
    expected = sorted(f"{s}/{m}" for s in syms for m in months if os.path.exists(zip_path(s, m)))
    bad = sorted(k for k in expected if "sha256" not in res.get(k, {}))
    files = {k: v for k, v in sorted(res.items()) if "sha256" in v}
    dump_atomic({"first": FIRST, "allowed_end": str(guard.allowed_end()), "symbols": syms, "expected": len(expected),
                 "bad": bad, "files": files}, MANIFEST)
    print(f"expected {len(expected)} files; written or verified {len(expected) - len(bad)}; bad {len(bad)}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
