"""xa-2 §2.2: hourly aggregates of the 1-minute klines with xa-1's code, for xa-2's symbols and months.

    CRYPTO_DATA=/home/user/crypto_data python -I research/xasset2/hourly2.py [--workers 4]

The aggregation and the freeze-and-verify rule are xa-1's (`research/xasset/hourly.py`: aggregate and build_symbol),
unchanged; only the output folder differs: <ROOT>/xasset2/hourly/<SYM>/<YYYY-MM>.parquet, with each symbol's
_manifest.json. Pairs: the minute manifest's needed (symbol, month) pairs whose zip was verified. Files are written
once and verified on later runs (CLAUDE.md rule 4).

Where xa-1 froze the same (symbol, month), the two sha256 are compared and reported. They differ only in a month's first
hour, where one of the two studies built that month without its predecessor (the return across the month boundary);
`hourly_compare.py` checks every such file (DEV_HOURLY.md).

Writes <ROOT>/xasset2/hourly_manifest_<last>.json; exits 1 if any expected file is missing or bad.
"""
import concurrent.futures as cf
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(1, os.path.join(os.path.dirname(HERE), "xasset"))
import hourly as HR  # noqa: E402  (xa-1)
import window as W  # noqa: E402

ROOT = HR.ROOT
OUT2 = os.path.join(ROOT, "xasset2", "hourly")
XA1_OUT = HR.OUT


def init():
    HR.OUT = OUT2                     # xa-1's build_symbol writes under HR.OUT: point it at xa-2's folder


def build(args):
    sym, months = args
    init()
    return HR.build_symbol(sym, months)


def compare_xa1(files):
    """{key: xa-1 sha256 == xa-2 sha256} for keys frozen by both."""
    out = {}
    for sym in sorted({k.split("/")[0] for k in files}):
        p = os.path.join(XA1_OUT, sym, "_manifest.json")
        if not os.path.exists(p):
            continue
        m1 = json.load(open(p))
        for k, v in files.items():
            if k.startswith(sym + "/") and k in m1:
                out[k] = m1[k]["sha256"] == v["sha256"]
    return out


def main():
    workers = int(sys.argv[sys.argv.index("--workers") + 1]) if "--workers" in sys.argv else 4
    last = W.last_month()
    man = json.load(open(os.path.join(ROOT, "xasset2", f"min_manifest_{last}.json")))
    ok = {r["rel"] for r in man["files"].values() if r["status"] in ("ok", "have")}
    pairs = {}
    for s, ms in man["needed"].items():
        for m in ms:
            rel = f"spot/monthly/klines/{s}/1m/{s}-1m-{m}.zip"
            if rel in ok:
                pairs.setdefault(s, []).append(m)
    init()
    res = {}
    with cf.ProcessPoolExecutor(workers, initializer=init) as ex:
        futs = {ex.submit(build, (s, ms)): s for s, ms in sorted(pairs.items())}
        for f in cf.as_completed(futs):
            res.update(f.result())
    expected = sorted(f"{s}/{m}" for s, ms in pairs.items() for m in ms)
    bad = sorted(k for k in expected if "sha256" not in res.get(k, {}))
    files = {k: v for k, v in sorted(res.items()) if "sha256" in v}
    same = compare_xa1(files)
    differ = sorted(k for k, v in same.items() if not v)
    HR.dump_atomic({"source_manifest": f"min_manifest_{last}.json", "symbols": sorted(pairs), "expected": len(expected),
                    "bad": bad, "files": files, "xa1_overlap": len(same), "xa1_differ": differ},
                   os.path.join(ROOT, "xasset2", f"hourly_manifest_{last}.json"))
    print(f"expected {len(expected)} files; written or verified {len(expected) - len(bad)}; bad {len(bad)}; "
          f"xa-1 overlap {len(same)}, differ {len(differ)} {differ[:10]}", flush=True)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
