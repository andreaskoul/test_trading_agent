"""Content check of the lock-2 dry run (CLAUDE.md rule 11; PREREG A9): every dry-run forecast that has a development
counterpart must reproduce it.

    CRYPTO_DATA=... python3 -I research/crypto_news/checks/dry2_compare.py [forecast directory]

Counterparts (same model, hyper-parameter, training start and scored window 2021):
    dry ("btc", H, "MP", "BENCH", kind, hp, 0)            dev_lock2/MP_{H}_{kind}.pkl          M+ from 2020-09-01
    dry ("btc", H, "M9", "MPX", kind, hp, 0)              dev_lock2/MP_{H}_{kind}.pkl          the same model
    dry ("btc", H, "M9", "BENCH", kind, hp, 0)            dev_lock2/M9_{H}_{kind}.pkl          M from 2020-09-01
    dry ("btc", H, "MP", "L30:rep", kind, hp, 0)          dev_lock2/MP+rep_{H}_{kind}.pkl      M+ + A_k
    dry ("btc", H, "M", "W30:A3:loose", kind, hp, 0)      dev_lock2/W30_{H}_{kind}.pkl         M + A3-loose (W = 30)
    dry ("btc", H, "M", "BENCH", kind, hp, 0)             dev_oos_0.94/{H}_M_{kind}[_a4].pkl   M from 2020-01-01
Trees must be identical; ridge (streamed in the read, in-memory in development) must agree to 1e-9 relative to the
forecast's scale. Exit 1 on any difference, on a dry forecast that cannot be read, or if fewer than 40 pairs exist.
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import news_load as NL  # noqa: E402
import read as RD  # noqa: E402

FEAT = os.path.join(NL.ROOT, "feat")


def dev_path(bench, rep, H, kind):
    if bench == "M" and rep == "BENCH":
        return os.path.join(FEAT, "dev_oos_0.94", f"{H}_M_{kind}{'_a4' if kind == 'trees' else ''}.pkl")
    name = {("MP", "BENCH"): "MP", ("M9", "MPX"): "MP", ("M9", "BENCH"): "M9",
            ("M", "W30:A3:loose"): "W30"}.get((bench, rep))
    if name is None and bench == "MP" and rep.startswith("L30:"):
        name = f"MP+{rep[4:]}"
    return None if name is None else os.path.join(FEAT, "dev_lock2", f"{name.replace(':', '-')}_{H}_{kind}.pkl")


def main(d=None):
    """d: the dry run's forecast directory (default: the newest read_lock2_dry_*); a copy with a planted
    difference is the failure control."""
    if d is None:
        ds = sorted(glob.glob(os.path.join(FEAT, "read_lock2_dry_*")), key=os.path.getmtime)
        if not ds:
            raise SystemExit("no dry-run forecasts")
        d = ds[-1]
    first, last = RD.ts(RD.MODES["dry"]["first"]), RD.ts(RD.MODES["dry"]["last"])
    pairs, worst, bad = 0, {"trees": 0.0, "ridge": 0.0}, []
    for f in sorted(os.listdir(d)):
        parts = f[:-4].split("_")
        target, H, bench, rep, kind, shift = parts[0], parts[1], parts[2], parts[3].replace("-", ":"), parts[4], parts[-1]
        hp = "_".join(parts[5:-1])
        if shift != "0":
            continue
        p = dev_path(bench, rep, H, kind)
        if p is None:
            continue
        if not os.path.exists(p):
            bad.append(f"{f}: development file missing {p}")
            continue
        D = pd.read_pickle(p)
        col = hp if hp in D.columns else hp.replace(",", ", ")
        if col not in D.columns:
            continue
        a = pd.read_pickle(os.path.join(d, f))
        a, b = a[(a.index > first) & (a.index <= last)], D[col].reindex(a.index)[(a.index > first) & (a.index <= last)]
        if not np.array_equal(np.isfinite(a.values), np.isfinite(b.values)):
            bad.append(f"{f}: finite rows differ ({int(np.isfinite(a.values).sum())} vs {int(np.isfinite(b.values).sum())})")
            continue
        m = np.isfinite(a.values)
        rel = float(np.max(np.abs(a.values[m] - b.values[m])) / np.std(b.values[m]))
        worst[kind] = max(worst[kind], rel)
        if (kind == "trees" and rel != 0.0) or rel > 1e-9:
            bad.append(f"{f}: max difference {rel:.2e} of the forecast's sd")
        pairs += 1
    print(f"dry dir {os.path.basename(d)}: {pairs} pairs with a development counterpart; worst relative difference "
          f"trees {worst['trees']:.1e}, ridge {worst['ridge']:.1e}")
    for b in bad:
        print("DIFF", b)
    if bad or pairs < 40:
        sys.exit(1)
    print("dry run reproduces every development counterpart")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
