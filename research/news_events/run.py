"""The event study of PREREG_news_events.md.

    CRYPTO_DATA=~/crypto_data python -I research/news_events/run.py --dry OUTDIR   # 2020-Q1, no lock, no commit
    CRYPTO_DATA=~/crypto_data python -I research/news_events/run.py                # 2020-04 – 2021-12, needs LOCK.json

The locked run refuses unless reports/research/news_events/LOCK.json is committed and the code, the plan and the
classifier record match its hashes. Records (EVENTS.json / .md) are committed and pushed before the exit status
reports the gate (CLAUDE.md rule 9).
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
import ev  # noqa: E402
import heads as HD  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(ROOT, "reports", "research", "news_events")
PLAN = "reports/research/news_events/PREREG_news_events.md"
CLF = "reports/research/news_events/CLASSIFIER_CHECK.md"
LOCK = "reports/research/news_events/LOCK.json"
SYM = {"btc": "BTCUSDT", "eth": "ETHUSDT"}
CUTS = (1, 5, 15, 30)


def sha256(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def code_hash():
    h = hashlib.sha256()
    for f in sorted(os.listdir(HERE)):
        if f.endswith(".py"):
            h.update(f.encode() + b"\0" + open(os.path.join(HERE, f), "rb").read())
    return h.hexdigest()


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)


def check_lock():
    if git("ls-files", "--error-unmatch", LOCK).returncode or git("diff", "--quiet", "HEAD", "--", LOCK).returncode:
        raise SystemExit("refused: LOCK.json is not committed as it stands")
    L = json.load(open(os.path.join(ROOT, LOCK)))
    bad = [n for n, a, b in (("code", L["code_hash"], code_hash()),
                             ("plan", L["plan_sha256"], sha256(os.path.join(ROOT, PLAN))),
                             ("classifier record", L["classifier_sha256"], sha256(os.path.join(ROOT, CLF))))
           if a != b]
    if bad:
        raise SystemExit(f"refused: {bad} differ from the lock")
    return L


def group(G, kept_pos, coin, start, end, cls=None, iso=30, archive=None, sec=None, sq=False, pseudo=False):
    e = HD.events(coin, iso, start, end)
    n_all = len(e)
    e = e[e["m0"] <= HD.END.floor("min") - pd.Timedelta(minutes=ev.POST)]
    drop_end = n_all - len(e)
    if cls:
        e = e[e["cls"] == cls]
    if archive:
        e = e[e["archive"] == archive]
    if sec is not None:
        e = e[e["sec"] == sec]
    i0 = G.pos(e["m0"])
    A = ev.abnormal(G, i0, kept_pos, sq=sq)
    k = A["keep"]
    days = e["m0"].dt.floor("D").values[k]
    out = {"events": int(len(e)), "scored": int(k.sum()), "drop_missing_minutes": int(A["drop_missing"].sum()),
           "drop_few_controls": int(A["drop_controls"].sum()), "drop_window_end": int(drop_end),
           "days": int(len(np.unique(days))), "mean_controls": float(A["n_controls"][k].mean()) if k.any() else None}
    if not k.any():
        return out, e[k], A
    out["Q15"] = ev.boot(A["first15"][k], days)
    out["Q15_raw_event"] = float(np.mean(A["first15_raw"][k]))
    p, lo, hi = ev.boot(A["act"][k], days, stat=ev.mean_stat)
    out["bins"] = {f"[{a},{b})": [float(p[j]), float(lo[j]), float(hi[j])] for j, (a, b) in enumerate(ev.BINS)}
    p, lo, hi = ev.boot(A["act"][k], days, stat=ev.speed_stat(CUTS))
    out["speed"] = {str(c): [float(p[j]), float(lo[j]), float(hi[j])] for j, c in enumerate(CUTS)}
    p, lo, hi = ev.boot(A["cont"][k], days, stat=ev.mean_stat)
    out["cont"] = {nm: [float(p[j]), float(lo[j]), float(hi[j])] for j, nm in
                   enumerate(("c_w1_[5,30)", "c_w2_[30,90)", "c_tradable_[30,90)"))}
    out["pre_[-15,0)"] = ev.boot((10 * A["act"][k][:, 1] + 5 * A["act"][k][:, 2]) / 15, days)
    if pseudo:
        P = ev.abnormal(G, i0, kept_pos, sq=sq, pseudo=True)
        kp = P["keep"]
        out["pseudo"] = {"scored": int(kp.sum()),
                         "Q15": ev.boot(P["first15"][kp], e["m0"].dt.floor("D").values[kp])}
        out["pseudo"]["share_of_events"] = float(kp.mean()) if len(kp) else None
    return out, e[k], A


def coverage(G, start, end):
    i, j = G.pos([start])[0], G.pos([end.floor("min")])[0] + 1
    return float(1 - (G.cM[j] - G.cM[i]) / (j - i))


def inspect(G, e, A, sym, n=20):
    raw = ev.BL.klines(sym)[0]["close"].astype(float)
    r = np.random.default_rng(ev.SEED)
    idx = np.sort(r.choice(len(e), min(n, len(e)), replace=False))
    L = []
    for j in idx:
        row = e.iloc[j]
        m0 = row["m0"]
        offs = (-30, -5, 0, 1, 5, 15, 30, 60)
        closes = [raw.get(m0 + pd.Timedelta(minutes=o)) for o in offs]
        base = raw.get(m0 - pd.Timedelta(minutes=1))
        path = ", ".join(f"{o:+d}: {1e4 * (c / base - 1):+.1f}" if c and base else f"{o:+d}: –" for o, c in
                         zip(offs, closes))
        L.append(f"* {row['pub']} · {row['archive']} · {row['cls']} · \"{row['title']}\"  \n  close vs minute −1 (bp): "
                 f"{path}")
    return L


def fmt3(x, s=1.0, nd=3):
    return f"{x[0] * s:+.{nd}f} [{x[1] * s:+.{nd}f}, {x[2] * s:+.{nd}f}]"


def write_md(doc, out):
    L = [f"# Minute-scale price reaction to crypto headlines: {doc['mode']} ({doc['start'][:10]} – {doc['end'][:10]})",
         "", f"Lock: {doc.get('lock_commit', 'none (dry run)')}. Minute coverage: " +
         ", ".join(f"{k} {v:.4%}" for k, v in doc["coverage"].items()) + f". Gate failures: {doc['gate_failures'] or 'none'}.",
         "", "Activity is mean |r| per minute divided by the event's own σ (mean |r| over the 24 h ending 31 minutes "
         "before), minus the same for its quiet controls; intervals are 95%, from 10,000 day-clustered bootstrap draws.",
         "", "## Q1 and the pipeline check (BTC, *other* headlines, isolated 30 min)", ""]
    p = doc["groups"]["btc|other|iso30"]
    if "Q15" in p:
        L += [f"* **Q1, abnormal activity over minutes 0–14: {fmt3(p['Q15'])}** (events scored {p['scored']} of "
              f"{p['events']}; their raw activity {p['Q15_raw_event']:.3f} σ). Reaction present: "
              f"**{'yes' if p['Q15'][1] > 0 else 'no'}**.",
              f"* Pipeline check, pseudo-events (8 days earlier, ±60 min): {fmt3(p['pseudo']['Q15'])} "
              f"(n {p['pseudo']['scored']}); contains 0: **{'yes' if p['pseudo']['Q15'][1] <= 0 <= p['pseudo']['Q15'][2] else 'no'}**.", ""]
    L += ["## Every group", "", "| group | scored / events | Q15 | pre [−15, 0) | share by 1 / 5 / 15 / 30 min | "
          "continuation [5, 30) | [30, 90) | tradable [30, 90) |", "|---|---|---|---|---|---|---|---|"]
    for g, r in doc["groups"].items():
        if "Q15" not in r:
            L.append(f"| {g} | {r['scored']} / {r['events']} | | | | | | |")
            continue
        sp = " / ".join(f"{r['speed'][str(c)][0]:.2f}" for c in CUTS)
        L.append(f"| {g} | {r['scored']} / {r['events']} | {fmt3(r['Q15'])} | {fmt3(r['pre_[-15,0)'])} | {sp} | "
                 + " | ".join(fmt3(v) for v in r["cont"].values()) + " |")
    L += ["", "## Abnormal activity by bin (σ units)", "", "| group | " + " | ".join(f"[{a}, {b})" for a, b in ev.BINS) + " |",
          "|---|" + "---:|" * len(ev.BINS)]
    for g, r in doc["groups"].items():
        if "bins" in r:
            L.append(f"| {g} | " + " | ".join(f"{v[0]:+.3f}" for v in r["bins"].values()) + " |")
    if doc.get("inspection"):
        L += ["", "## Inspection: 20 seeded BTC *other* events, raw closes from the kline files", ""] + doc["inspection"]
    open(os.path.join(out, "EVENTS.md"), "w").write("\n".join(L) + "\n")


def main(dry=None):
    t0 = time.time()
    if dry:
        start, end, out, L = HD.START, pd.Timestamp("2020-03-31 23:59:59", tz="UTC"), dry, None
    else:
        L = check_lock()
        start, end, out = pd.Timestamp("2020-04-01", tz="UTC"), HD.END, REP
    kept = HD.kept()
    grids = {c: ev.Grid(ev.minute_grid(SYM[c])) for c in SYM}
    kp = {c: np.sort(grids[c].pos(kept["pub"].dt.floor("min"))) for c in SYM}
    cov = {c: coverage(grids[c], start, end) for c in SYM}
    groups, ins = {}, None
    for coin in SYM:
        for cls in ("other", "price"):
            r, e, A = group(grids[coin], kp[coin], coin, start, end, cls=cls, pseudo=True)
            groups[f"{coin}|{cls}|iso30"] = r
            if coin == "btc" and cls == "other" and len(e):
                ins = inspect(grids[coin], e, A, SYM[coin])
        print(f"{coin} done ({time.time() - t0:.0f}s)", flush=True)
    G, k = grids["btc"], kp["btc"]
    rob = {"iso15": dict(iso=15), "iso60": dict(iso=60), "seconds_only": dict(sec=True), "squared": dict(sq=True)}
    rob.update({f"archive_{a}": dict(archive=a) for a in ("cryptocompare", "cryptovision", "cryptopanic")})
    for nm, kw in rob.items():
        groups[f"btc|other|{nm}"] = group(G, k, "btc", start, end, cls="other", **kw)[0]
    for y in (2020, 2021):
        s, e_ = max(start, pd.Timestamp(f"{y}-01-01", tz="UTC")), min(end, pd.Timestamp(f"{y}-12-31 23:59:59", tz="UTC"))
        if s < e_:
            groups[f"btc|other|year{y}"] = group(G, k, "btc", s, e_, cls="other")[0]
    prim = groups["btc|other|iso30"]
    fail = [f"minute coverage {c} {v:.4f}" for c, v in cov.items() if v < 0.99]
    if "pseudo" in prim and not (prim["pseudo"]["Q15"][1] <= 0 <= prim["pseudo"]["Q15"][2]):
        fail.append("pipeline check: the pseudo-event interval excludes 0")
    if prim["events"] and prim["scored"] < 0.9 * prim["events"]:
        fail.append(f"scored {prim['scored']} of {prim['events']} primary events (< 90%)")
    doc = {"mode": "dry run" if dry else "locked run", "start": str(start), "end": str(end), "coverage": cov,
           "groups": groups, "gate_failures": fail, "inspection": ins, "secs": round(time.time() - t0)}
    if L:
        doc["lock_commit"] = git("log", "-n", "1", "--format=%h", "--", LOCK).stdout.strip()
        doc["lock"] = L
    json.dump(doc, open(os.path.join(out, "EVENTS.json"), "w"), indent=1, default=float)
    write_md(doc, out)
    if dry:
        print(f"dry run written to {out}; gate failures {fail}; {doc['secs']}s", flush=True)
        sys.exit(1 if fail else 0)
    git("add", os.path.join(REP, "EVENTS.json"), os.path.join(REP, "EVENTS.md"))
    git("commit", "-q", "-m", "news_events: locked event-study run 2020-04 - 2021-12 (records)\n\n"
        "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\n"
        "Claude-Session: https://claude.ai/code/session_019mcjbNHQt3p4897tt71xnJ")
    br = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    pushed = False
    for i in range(4):
        if git("push", "-q", "-u", "origin", br).returncode == 0:
            pushed = True
            break
        time.sleep(2 ** (i + 1))
    print(f"written and {'pushed' if pushed else 'NOT pushed'}; gate failures {fail}; {doc['secs']}s", flush=True)
    sys.exit(1 if (fail or not pushed) else 0)


if __name__ == "__main__":
    main(sys.argv[2] if len(sys.argv) > 2 and sys.argv[1] == "--dry" else None)
