"""Evaluation of PREREG_TEXT.md §4–§6.

    PY=~/.fund-runner/venv-vol/bin/python
    $PY -I research/sentiment/text_eval.py dev     # development (open, implementation checks) -> DEV_TEXT.json
    $PY -I research/sentiment/text_eval.py read    # THE out-of-sample read, once -> RESULT_TEXT.json
"""
import json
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
sys.path.insert(0, os.path.join(ROOT, "research", "volforecast"))
import evaluate as EV  # noqa: E402
import sent_eval as SE  # noqa: E402
import sent_models as SM  # noqa: E402
import text_features as TF  # noqa: E402
import text_score as TS  # noqa: E402

HORIZONS = (1, 7, 31)
WIN = {"dev": ("2020-07-01", "2021-12-31"), "oos": ("2022-01-01", "2024-12-31")}
YEARS = ("2022", "2023", "2024")
ALPHA = 0.10 / 46
LOCK_REL = "research/sentiment/READ_TEXT.lock"
BRANCH = "research/volforecast-20261128"
CODE = ["research/sentiment/" + f for f in ("PREREG_TEXT.md", "text_score.py", "text_features.py", "text_eval.py",
                                            "test_text.py", "TEXT_MANIFEST.json", "sent_models.py", "sent_eval.py")] + \
       ["research/volforecast/" + f for f in ("models.py", "features.py", "evaluate.py", "data.py")]
FAMS = ("Q1", "Q2", "Q3", "Q4", "Q5")
PRIMARY = ("A", 0, 1, "rv", "Y1_vs_B")


def load_panel():
    p = os.path.join(TS.TDIR, "panel_text.parquet")
    m = TS.man()
    for rel in TS.RAW.values():
        TS.checked(rel)
    for rel, h in m.get("scores", {}).items():
        if TS.sha(os.path.join(TS.TDIR, rel)) != h:
            raise SystemExit(f"refusing: {rel} does not match TEXT_MANIFEST")
    if m.get("panel_text") is None or not os.path.exists(p) or TS.sha(p) != m["panel_text"]:
        raise SystemExit("refusing: panel_text.parquet does not match TEXT_MANIFEST")
    if m.get("panel_crypto_from_vol") != EV.DATA.load_manifest()["panels"]["crypto"]:
        raise SystemExit("refusing: panel_text was built from a crypto panel the volatility manifest does not hold")
    return pd.read_parquet(p)


def forecasts(P, H, until, arch, lag):
    """{B, Y1..Y5, B_full} at the close-to-close level (times kappa). B and every Y_k carry the zero indicator, so they
    train and forecast on exactly the text rows (§4)."""
    K = SM.kappa_all(P, H)
    ok = [TF.ok_col(arch, lag)]
    F = {"B": SM.pooled_loghar(P, H, until, ok)}
    for k in FAMS:
        F["Y" + k[1]] = SM.pooled_loghar(P, H, until, TF.cols(arch, lag, k) + ok)
    F["B_full"] = SM.pooled_loghar(P, H, until)
    return {k: v * K for k, v in F.items()}


def coefs(P, H, until, zcols):
    """End-of-window OLS coefficients of the pooled log-HAR-X (descriptive): rows whose target closed by `until`."""
    m = SM.centre(P)
    base = [np.log(P[c].astype(float).where(P[c] > 0)) - m for c in ("rv_d", "rv_w", "rv_m")]
    X = np.column_stack([np.ones(len(P))] + [b.values for b in base] + [P[c].astype(float).values for c in zcols])
    yl = P[f"y{H}"].astype(float).values / H
    y = np.log(np.where(yl > 0, yl, np.nan)) - m.values
    end = pd.to_datetime(P[f"end{H}"]).values
    r = np.isfinite(X).all(1) & np.isfinite(y) & (end <= np.datetime64(until))
    b, *_ = np.linalg.lstsq(X[r], y[r], rcond=None)
    e = y[r] - X[r] @ b
    se = np.sqrt(np.diag(np.linalg.pinv(X[r].T @ X[r])) * (e @ e) / max(r.sum() - X.shape[1], 1))   # iid; descriptive
    names = ["const", "rv_d", "rv_w", "rv_m"] + list(zcols)
    return {n: {"b": float(bb), "t_iid": float(bb / s)} for n, bb, s in zip(names, b, se)}


def evaluate(which, P=None):
    a, b = WIN[which]
    P = load_panel() if P is None else P
    if which == "dev":
        P = EV.truncate(P, b, HORIZONS)
    d = P.index.get_level_values("date")
    res = {}
    for arch in TF.ARCH:
        for lag in TF.LAGS:
            for H in HORIZONS:
                F = pd.DataFrame(forecasts(P, H, b, arch, lag))
                end = pd.to_datetime(P[f"end{H}"])
                win = ((d >= pd.Timestamp(a)) & (d <= pd.Timestamp(b)) & (end <= pd.Timestamp(b)).values)
                cell = {}
                for tg, Y in (("rv", P[f"y{H}"].astype(float)), ("cc", P[f"y{H}_r2"].astype(float))):
                    tests = {f"Y{k[1]}_vs_B": SE.pair_stats(F, Y, end, f"Y{k[1]}", "B", win, H, which) for k in FAMS}
                    ps = {k: v["dm"]["p_two_sided"] for k, v in tests.items() if "dm" in v}
                    adj = EV.holm(ps) if ps else {}
                    for k in tests:
                        if k in adj:
                            tests[k]["dm"]["p_holm"] = float(adj[k])
                    tests["B_full_vs_B"] = SE.pair_stats(F, Y, end, "B_full", "B", win, H, which)
                    if arch == "A" and lag == 0 and which == "oos":
                        tests["Y1_vs_B_by_year"] = {
                            yr: SE.pair_stats(F, Y, end, "Y1", "B",
                                              win & (d >= pd.Timestamp(f"{yr}-01-01")) & (d <= pd.Timestamp(f"{yr}-12-31")),
                                              H, which) for yr in YEARS}
                    cell[tg] = tests
                if arch == "A":
                    cell["coefs"] = {k: coefs(P, H, b, TF.cols(arch, lag, k)) for k in ("Q1", "Q5")}
                res[f"{arch}{lag}_H{H}"] = cell
                y1 = cell["rv"]["Y1_vs_B"]
                print(f"{which} {arch} lag{lag} H={H}: Y1 vs B rv: rows {y1.get('rows')}, ratio "
                      f"{y1.get('ratio', float('nan')):.4f}, t {y1.get('dm', {}).get('t', float('nan')):+.2f}", flush=True)
    return res


def dev():
    bad = EV.dirty(CODE)
    if bad:
        raise SystemExit(f"refusing: commit first: {bad}")
    out = {"commit": EV.head(), "note": "development (open): implementation checks only; precision estimate registered"}
    out["results"] = evaluate("dev")
    out["written_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json.dump(out, open(os.path.join(HERE, "DEV_TEXT.json"), "w"), indent=1, default=float)


def read_guard():
    why = []
    b = EV.dirty(CODE + ["research/sentiment/DEV_TEXT.json"])
    if b:
        why.append(f"uncommitted: {b}")
    w = EV.lock_exists(lock_rel=LOCK_REL, refs=["HEAD", f"origin/{BRANCH}", "origin/main"])
    if w:
        why.append(f"READ_TEXT.lock exists ({w})")
    dp = os.path.join(HERE, "DEV_TEXT.json")
    if not os.path.exists(dp):
        why.append("DEV_TEXT.json missing")
    else:
        st = json.load(open(dp)).get("commit")
        if not st or EV.git("merge-base", "--is-ancestor", st, "HEAD").returncode:
            why.append("DEV_TEXT.json's commit is not an ancestor of HEAD")
        elif EV.git("diff", "--quiet", st, "HEAD", "--", *[p for p in CODE if not p.endswith((".md", ".json"))]).returncode:
            why.append("code changed since the development run")
    try:
        load_panel()
    except SystemExit as e:
        why.append(str(e))
    if subprocess.run([sys.executable, "-I", os.path.join(HERE, "test_text.py")], capture_output=True).returncode:
        why.append("test_text.py fails")
    return why


def verdict(p):
    dmv = p["dm"]
    hi = dmv["mean_gain"] + stats.norm.ppf(0.95) * dmv["se"]
    base = p["qlike"]["B"]
    v = ("supported" if dmv["p_one_sided"] <= ALPHA and dmv["mean_gain"] > 0 else
         "rejected" if hi < 0.01 * base else "inconclusive")
    return {"gain": dmv["mean_gain"], "t": dmv["t"], "p": dmv["p_one_sided"], "alpha": ALPHA, "upper_90": hi,
            "one_percent_of_B": 0.01 * base, "ratio": p["ratio"], "rows": p["rows"], "verdict": v}


def read():
    why = read_guard()
    if why:
        raise SystemExit("refusing:\n  " + "\n  ".join(why))
    lock = os.path.join(ROOT, LOCK_REL)
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    os.write(fd, json.dumps({"locked_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                             "commit": EV.head()}).encode())
    os.close(fd)
    with open(os.path.join(ROOT, "reports", "research", "DATA_USE.md"), "a") as f:
        f.write("| text-1 | 2022-01-01 – 2024-12-31 | 8 coins (Binance spot); CryptoCompare and Yahoo crypto headlines | "
                "headline-text sentiment (CryptoBERT, FinBERT-tone, FinLang probe) and news volume as volatility "
                "features (PREREG_TEXT.md): primary Y1 vs B, H 1, rv, lag 0 (1); secondary (measurement) | 1 | locked | "
                "2026-11 | `research/sentiment/READ_TEXT.lock` |\n")
    if EV.git("add", LOCK_REL, "reports/research/DATA_USE.md").returncode or \
            EV.git("commit", "-q", "-m", "Headline-text sentiment study: READ_TEXT.lock (the out-of-sample read starts) and DATA_USE row").returncode:
        raise SystemExit("could not commit the lock; nothing was computed")
    if EV.git("push", "-q", "origin", BRANCH).returncode:
        raise SystemExit("could not push the lock; nothing was computed (the local lock stands)")
    res = {"commit": EV.head(), "results": evaluate("oos")}
    arch, lag, H, tg, key = PRIMARY
    res["primary"] = {"test": "Y1 (CryptoBERT) vs B, H = 1 day, realised-variance target, lag 0, archive A, one-sided panel DM",
                      **verdict(res["results"][f"{arch}{lag}_H{H}"][tg][key]), "precision_estimate": True}
    res["written_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    json.dump(res, open(os.path.join(HERE, "RESULT_TEXT.json"), "w"), indent=1, default=float)
    print(json.dumps(res["primary"], indent=1, default=float))


if __name__ == "__main__":
    {"dev": dev, "read": read}[sys.argv[1]]()
