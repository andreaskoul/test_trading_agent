"""ne-2 (PREREG_ne2_clean.md): the ne-1 event study on hq-1 informative headlines only.

    CRYPTO_DATA=~/crypto_data python -I research/news_events_clean/run_ne2.py --dry OUTDIR   # 2020-Q1, no lock, no commit
    CRYPTO_DATA=~/crypto_data python -I research/news_events_clean/run_ne2.py                # 2020-04 – 2021-12, needs LOCK.json

Reuses research/news_events (ev, heads, run) unchanged. The locked run refuses unless
reports/research/news_events_clean/LOCK.json is committed and the code, the plan and the hq-1 scores match it. Records are
committed and pushed before the exit status reports a gate failure.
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
RES = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(RES, "news_events"))
sys.path.insert(0, os.path.join(RES, "headline_quality"))
import ev  # noqa: E402
import heads as HD  # noqa: E402
import run as RN  # noqa: E402
import apply as HQA  # noqa: E402

ROOT = os.path.dirname(RES)
REP = os.path.join(ROOT, "reports", "research", "news_events_clean")
PLAN = "reports/research/news_events_clean/PREREG_ne2_clean.md"
LOCK = "reports/research/news_events_clean/LOCK.json"
_FLAG = {}


def code_hash():
    h = hashlib.sha256()
    for d in ("news_events_clean", "news_events", "headline_quality"):
        for f in sorted(os.listdir(os.path.join(RES, d))):
            if f.endswith(".py"):
                h.update(f"{d}/{f}".encode() + b"\0" + open(os.path.join(RES, d, f), "rb").read())
    return h.hexdigest()


def git(*a):
    return subprocess.run(["git", "-C", ROOT, *a], capture_output=True, text=True)


def scores_sha():
    return json.load(open(os.path.join(ROOT, "reports", "research", "headline_quality", "APPLY.json")))["scores_sha256"]


def check_lock():
    if git("ls-files", "--error-unmatch", LOCK).returncode or git("diff", "--quiet", "HEAD", "--", LOCK).returncode:
        raise SystemExit("refused: LOCK.json is not committed as it stands")
    L = json.load(open(os.path.join(ROOT, LOCK)))
    bad = [n for n, a, b in (("code", L["code_hash"], code_hash()),
                             ("plan", L["plan_sha256"], RN.sha256(os.path.join(ROOT, PLAN))),
                             ("hq scores", L["hq_scores_sha256"], scores_sha())) if a != b]
    if bad:
        raise SystemExit(f"refused: {bad} differ from the lock")
    return L


def kept_flagged(sc):
    """HD.kept() with the hq-1 flag added by key; raises input_defect if any kept headline has no score."""
    import stream as ST  # on the path through heads
    s, _ = ST.stream(0, until=HD.END)
    s = s[(s["avail"] >= HD.START - pd.Timedelta(days=1)) & ~(s["dup_sim"] >= HD.THETA)].copy()
    s = s.rename(columns={"avail": "pub"}).sort_values("pub").reset_index(drop=True)
    k = s[["pub", "archive", "source", "title", "btc_t", "eth_t"]].copy()
    k["informative"] = flag_keys(s["key"], sc)
    return k


def flag_keys(keys, sc):
    """hq-1 flags for keys; an input_defect if any key has no score."""
    flag = pd.Series(keys).map(sc.set_index("key")["informative"])
    if flag.isna().any():
        raise RuntimeError(f"input_defect: {int(flag.isna().sum())} kept headlines have no hq-1 score")
    return flag.astype(bool).values


_orig_events = HD.events


def events_flagged(coin, iso_min=30, start=HD.START, end=HD.END):
    e = _orig_events(coin, iso_min, start, end)
    want = _FLAG.get("informative")
    if want is not None:
        e = e[e["informative"] == want]
    if _FLAG.get("off_hour"):
        e = e[e["m0"].dt.minute != 0]
    return e.reset_index(drop=True)


def install(sc):
    HD._KEPT = kept_flagged(sc)
    HD.events = events_flagged


def group(G, kp, coin, start, end, informative, off_hour=False, **kw):
    _FLAG.clear()
    _FLAG.update(informative=informative, off_hour=off_hour)
    try:
        return RN.group(G, kp, coin, start, end, **kw)
    finally:
        _FLAG.clear()


def write_md(doc, out):
    f3 = RN.fmt3
    L = [f"# ne-2: minute-scale reaction to informative headlines only: {doc['mode']} "
         f"({doc['start'][:10]} – {doc['end'][:10]})", "",
         f"Lock: {doc.get('lock_commit', 'none (dry run)')}. Minute coverage: " +
         ", ".join(f"{k} {v:.4%}" for k, v in doc["coverage"].items()) +
         f". Gate failures: {doc['gate_failures'] or 'none'}.", "",
         "Events: kept, coin-tagged headlines that hq-1 marks informative, with no kept headline of any kind in the 30 "
         "minutes before. Units and intervals as ne-1 (σ units; 95%, 10,000 day-clustered bootstrap draws).", ""]
    p = doc["groups"]["btc|informative|iso30"]
    if "Q15" in p:
        L += [f"* **Primary, BTC informative, minutes 0–14: {f3(p['Q15'])}** (scored {p['scored']} of {p['events']}). "
              f"Reaction present: **{'yes' if p['Q15'][1] > 0 else 'no'}**.",
              f"* Pipeline check (pseudo-events 8 days earlier): {f3(p['pseudo']['Q15'])} (n {p['pseudo']['scored']}).",
              f"* Informative − removed (BTC Q15): {f3(doc['diff_btc'])}.", ""]
    L += ["| group | scored / events | Q15 | pre [−15, 0) | share by 1 / 5 / 15 / 30 min | continuation [5, 30) | "
          "[30, 90) | tradable [30, 90) |", "|---|---|---|---|---|---|---|---|"]
    for g, r in doc["groups"].items():
        if "Q15" not in r:
            L.append(f"| {g} | {r['scored']} / {r['events']} | | | | | | |")
            continue
        sp = " / ".join(f"{r['speed'][str(c)][0]:.2f}" for c in RN.CUTS)
        L.append(f"| {g} | {r['scored']} / {r['events']} | {f3(r['Q15'])} | {f3(r['pre_[-15,0)'])} | {sp} | "
                 + " | ".join(f3(v) for v in r["cont"].values()) + " |")
    L += ["", "## Abnormal activity by bin (σ units)", "",
          "| group | " + " | ".join(f"[{a}, {b})" for a, b in ev.BINS) + " |", "|---|" + "---:|" * len(ev.BINS)]
    for g, r in doc["groups"].items():
        if "bins" in r:
            L.append(f"| {g} | " + " | ".join(f"{v[0]:+.3f}" for v in r["bins"].values()) + " |")
    if doc.get("inspection"):
        L += ["", "## Inspection: 20 seeded BTC informative events, raw closes from the kline files", ""] + doc["inspection"]
    open(os.path.join(out, "EVENTS.md"), "w").write("\n".join(L) + "\n")


def diff_boot(a, da, b, db, draws=10000, seed=ev.SEED):
    """Informative − removed mean, from independent day-clustered draws of each group."""
    def draws_of(v, d, s):
        r = np.random.default_rng(s)
        u, inv = np.unique(d, return_inverse=True)
        sums = np.bincount(inv, weights=v, minlength=len(u))
        cnts = np.bincount(inv, minlength=len(u))
        out = np.empty(draws)
        for i in range(draws):
            w = np.bincount(r.integers(0, len(u), len(u)), minlength=len(u))
            out[i] = (w @ sums) / (w @ cnts)
        return out
    x = draws_of(a, da, seed) - draws_of(b, db, seed + 1)
    return [float(np.mean(a) - np.mean(b)), float(np.quantile(x, 0.025)), float(np.quantile(x, 0.975))]


def main(dry=None):
    t0 = time.time()
    if dry:
        start, end, out, L = HD.START, pd.Timestamp("2020-03-31 23:59:59", tz="UTC"), dry, None
    else:
        L = check_lock()
        start, end, out = pd.Timestamp("2020-04-01", tz="UTC"), HD.END, REP
    install(HQA.scores())
    kept = HD.kept()
    grids = {c: ev.Grid(ev.minute_grid(RN.SYM[c])) for c in RN.SYM}
    kp = {c: np.sort(grids[c].pos(kept["pub"].dt.floor("min"))) for c in RN.SYM}
    cov = {c: RN.coverage(grids[c], start, end) for c in RN.SYM}
    groups, ins, raw = {}, None, {}
    for coin in RN.SYM:
        for nm, flag in (("informative", True), ("removed", False)):
            r, e, A = group(grids[coin], kp[coin], coin, start, end, flag, pseudo=True)
            groups[f"{coin}|{nm}|iso30"] = r
            if coin == "btc":
                raw[nm] = (A["first15"][A["keep"]], e["m0"].dt.floor("D").values)
                if nm == "informative" and len(e):
                    ins = RN.inspect(grids[coin], e, A, RN.SYM[coin])
        print(f"{coin} done ({time.time() - t0:.0f}s)", flush=True)
    G, k = grids["btc"], kp["btc"]
    rob = {"iso15": dict(iso=15), "iso60": dict(iso=60), "seconds_only": dict(sec=True), "squared": dict(sq=True),
           "off_hour": dict(off_hour=True)}
    rob.update({f"archive_{a}": dict(archive=a) for a in ("cryptocompare", "cryptovision", "cryptopanic")})
    for nm, kw in rob.items():
        groups[f"btc|informative|{nm}"] = group(G, k, "btc", start, end, True, **kw)[0]
    for y in (2020, 2021):
        s, e_ = max(start, pd.Timestamp(f"{y}-01-01", tz="UTC")), min(end, pd.Timestamp(f"{y}-12-31 23:59:59", tz="UTC"))
        if s < e_:
            groups[f"btc|informative|year{y}"] = group(G, k, "btc", s, e_, True)[0]
    prim = groups["btc|informative|iso30"]
    diff = (diff_boot(*raw["informative"], *raw["removed"])
            if len(raw["informative"][0]) and len(raw["removed"][0]) else None)
    fail = [f"minute coverage {c} {v:.4f}" for c, v in cov.items() if v < 0.99]
    if "pseudo" in prim and not (prim["pseudo"]["Q15"][1] <= 0 <= prim["pseudo"]["Q15"][2]):
        fail.append("pipeline check: the pseudo-event interval excludes 0")
    if prim["events"] and prim["scored"] < 0.9 * prim["events"]:
        fail.append(f"scored {prim['scored']} of {prim['events']} primary events (< 90%)")
    if not prim["events"]:
        fail.append("no primary events")
    doc = {"mode": "dry run" if dry else "locked run", "start": str(start), "end": str(end), "coverage": cov,
           "groups": groups, "diff_btc": diff, "gate_failures": fail, "inspection": ins,
           "hq_scores_sha256": scores_sha(), "secs": round(time.time() - t0)}
    if L:
        doc["lock_commit"] = git("log", "-n", "1", "--format=%h", "--", LOCK).stdout.strip()
        doc["lock"] = L
    os.makedirs(out, exist_ok=True)
    json.dump(doc, open(os.path.join(out, "EVENTS.json"), "w"), indent=1, default=float)
    write_md(doc, out)
    if dry:
        print(f"dry run written to {out}; gate failures {fail}; {doc['secs']}s", flush=True)
        sys.exit(1 if fail else 0)
    git("add", os.path.join(REP, "EVENTS.json"), os.path.join(REP, "EVENTS.md"))
    git("commit", "-q", "-m", "news_events_clean: locked ne-2 run 2020-04 - 2021-12 (records)\n\n"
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
