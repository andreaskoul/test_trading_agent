"""Weekly forward snapshot of the registered post-mortem rules (PREREG.md; research only, never read by the fund).

    python3 research/postmortem/forward.py [--state DIR] --out fund_state/live/research/postmortem [--today YYYY-MM-DD]

For every lot of the live model book entered on or after the forward start (2026-11-30), it records what each
registered rule and the adaptive manager would have done, and the lot's residual path, under the frozen code
(frozen.py). The file <out>/<today>.json is append-only evidence, committed to `research-data` by the weekly job.

Fails loudly, after saving:
* exit 2, writing nothing, if the code no longer matches the registered hash;
* exit 1 after writing if anything is wrong with the records:
  * revised_record / revised_input: a recorded day's return, P&L or news verdict, or a lot's input (pre-entry move,
    desk weight, sector, frozen sigma and beta), differs from its FIRST-SEEN value in any earlier snapshot, so a
    revision is flagged every week, not once;
  * missing_session: an NYSE session (independent calendar) the model book has no row for; stale_state: the book's
    state was not updated in the last 4 days; calendar_expired: the holiday list needs extending;
  * missing_lot: an entry in state.json the ledger did not rebuild;
  * input_defect: a lot without its frozen entry volatility (no rule can be judged on it; counted, not dropped);
  * ledger_mismatch: the rebuilt lots do not reproduce the book's daily lot P&L to $1;
  * snapshot_exists: today's file exists with different content (never overwritten).
"""
import argparse
import glob
import hashlib
import json
import math
import os
import subprocess
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import adapt                                                      # noqa: E402
import frozen                                                     # noqa: E402
import ledger                                                     # noqa: E402

START = "2026-11-30"
# NYSE full-day closures over the forward sample (nyse.com holiday calendar). The session check uses this independent
# calendar, not returns.csv, which the same lifecycle run writes as the book's rows (a stopped job leaves both stale).
NYSE_HOLIDAYS = {"2026-11-26", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31",
                 "2027-06-18", "2027-07-05", "2027-09-06", "2027-11-25", "2027-12-24"}
CALENDAR_END = "2027-12-31"
STALE_DAYS = 4
PATH_FIELDS = ("e", "pnl_e", "verdict")
INPUT_FIELDS = ("pre_entry_move", "desk_weight", "sector", "sigma_e", "beta", "entry_day", "side")
H_RULES = ("cap5", "cap3_unless_news", "skip_disagreed", "skip_crowded", "no_recycled_inc")
ALL_RULES = tuple(adapt.RULES)


def clean(x):
    """JSON-safe: NaN and inf become None, numpy scalars become Python numbers."""
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return None if not math.isfinite(float(x)) else float(x)
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def _load_json(p):
    return json.load(open(p)) if os.path.exists(p) else {}


def batch_hash(snap):
    body = {k: v for k, v in snap.items() if k != "batch_sha256"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def action(rule_out, n):
    if rule_out is None:
        return "none"
    s = np.asarray(rule_out[0], float)
    if not s.any():
        return "skip"
    nz = np.nonzero(s)[0]
    k = int(nz[-1]) + 1
    if k < n and np.all(s[:k] == 1.0):
        return f"close_after_{k}"
    return "scale"


def previous(out_dir, today):
    files = sorted(f for f in glob.glob(os.path.join(out_dir, "20*.json")) if os.path.basename(f)[:10] < today)
    return json.load(open(files[-1])) if files else None


def sessions_expected(start, today):
    """NYSE sessions from `start` whose close is before `today` (the snapshot runs after the last reconcile)."""
    days = pd.bdate_range(start, pd.Timestamp(today) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    return [d for d in days if d not in NYSE_HOLIDAYS]


def first_seen(out_dir, before):
    """First-seen values from every snapshot earlier than `before`: {(id, day): {field: value}} for the paths and
    {id: {field: value}} for the lot inputs. Records are frozen at first use, so later values are compared with these."""
    paths, inputs = {}, {}
    for f in sorted(glob.glob(os.path.join(out_dir, "20*.json"))):
        if os.path.basename(f)[:10] >= before:
            continue
        s = json.load(open(f))
        for a, d, e, pnl, v in s.get("paths", []):
            paths.setdefault((a, d), {"e": e, "pnl_e": pnl, "verdict": v})
        for lot in s.get("lots", []):
            if lot.get("inputs"):
                inputs.setdefault(lot["id"], lot["inputs"])
    return paths, inputs


def revisions(paths, lots, seen_paths, seen_inputs):
    """Typed defects for every recorded value that differs from its first-seen value."""
    out, now = [], {(a, d): {"e": e, "pnl_e": p, "verdict": v} for a, d, e, p, v in paths}
    for k, old in seen_paths.items():
        cur = now.get(k)
        for f in PATH_FIELDS:
            a, b = old.get(f), (cur or {}).get(f)
            same = (a == b) if not isinstance(a, float) or not isinstance(b, float) else abs(a - b) <= 1e-12
            if cur is None or not same:
                out.append({"kind": "revised_record", "id": k[0], "day": k[1], "field": f, "was": a, "now": b})
                if cur is None:
                    break
    for lot in lots:
        old = seen_inputs.get(lot["id"])
        for f in INPUT_FIELDS if old else ():
            a, b = old.get(f), (lot.get("inputs") or {}).get(f)
            same = (a == b) if not isinstance(a, float) or not isinstance(b, float) else abs(a - b) <= 1e-12
            if not same:
                out.append({"kind": "revised_input", "id": lot["id"], "field": f, "was": a, "now": b})
    return out


def snapshot(base, out_dir, today, start=START, fund_data_sha=None):
    T, P, S = ledger.build(base)
    defects = []
    book = pd.DataFrame(S["rows"]).set_index("date")["pnl_lots"]
    mine = P.groupby("day")["pnl_raw"].sum().reindex(book.index).fillna(0.0) if len(P) else book * 0
    gap = float((book - mine).abs().max()) if len(book) else 0.0
    if gap > 1.0:
        defects.append({"kind": "ledger_mismatch", "max_gap_usd": gap})
    rows = {r["date"] for r in S["rows"]}
    if today > CALENDAR_END:
        defects.append({"kind": "calendar_expired", "why": f"NYSE_HOLIDAYS ends {CALENDAR_END}: extend it"})
    for d in sessions_expected(start, today):
        if d not in rows:
            defects.append({"kind": "missing_session", "day": d})
    upd = str(S.get("updated") or "")[:10]
    if not upd or (pd.Timestamp(today) - pd.Timestamp(upd)).days > STALE_DAYS:
        defects.append({"kind": "stale_state", "updated": S.get("updated")})
    expected = {e["id"] for e in S["events"] if e.get("action") == "entry" and e["day"] >= start and "|" in str(e.get("id"))}
    F = T[T["entry_day"] >= start]
    for i in sorted(expected - set(F["id"])):
        defects.append({"kind": "missing_lot", "id": i})
    ok = F[np.isfinite(F["sigma_e"].astype(float))]
    for i in sorted(set(F["id"]) - set(ok["id"])):
        defects.append({"kind": "input_defect", "id": i, "why": "no frozen entry volatility (entries.json)"})
    ctx = adapt.context(T, adapt.load_novelty())
    G = {k: g.sort_values("k") for k, g in P.groupby("id")} if len(P) else {}
    Tok = T[np.isfinite(T["sigma_e"].astype(float))]
    log, O = adapt.manager(Tok, P, ctx)
    mgr = dict(zip(O["id"], O["delta"])) if len(O) else {}
    lots = []
    for _, t in F.iterrows():
        p = G.get(t["id"], pd.DataFrame(columns=P.columns))
        good = t["id"] in set(ok["id"])
        rules = {}
        for nm in ALL_RULES:
            if not good:
                rules[nm] = {"action": None, "delta": None}
                continue
            new, _ = adapt.apply(t, p, [nm], ctx)
            rules[nm] = {"action": action(adapt.RULES[nm][0](t, p, ctx), len(p)), "delta": new - float(t["net"])}
        lots.append({"id": t["id"], "cohort": t["cohort"], "entry_day": t["entry_day"], "closed": bool(t["closed"]),
                     "exit_day": t["exit_day"] if t["closed"] else None, "net": float(t["net"]),
                     "status": "ok" if good else "input_defect", "rules": rules,
                     "inputs": {f: t[f] for f in INPUT_FIELDS},
                     "manager_delta": mgr.get(t["id"]) if good else None})
    fp = P[P["id"].isin(set(F["id"]))] if len(P) else P
    paths = [[r.id, r.day, float(r.e), float(r.pnl_e), r.verdict if isinstance(r.verdict, str) else None]
             for r in fp.sort_values(["id", "k"]).itertuples()]
    prev = previous(out_dir, today)
    lots = clean(lots)
    defects += revisions(clean(paths), lots, *first_seen(out_dir, today))
    snap = clean({"today": today, "start": start, "code_hash": frozen.code_hash(), "fund_data_sha": fund_data_sha,
                  "state_updated": S.get("updated"), "hypotheses": list(H_RULES) + ["manager"], "lots": lots,
                  "paths": paths, "manager_log": log, "previous": prev.get("today") if prev else None,
                  "defects": defects})
    snap["batch_sha256"] = batch_hash(snap)
    path = os.path.join(out_dir, f"{today}.json")
    if os.path.exists(path):
        old = json.load(open(path))
        if old.get("batch_sha256") != snap["batch_sha256"]:
            snap["defects"].append({"kind": "snapshot_exists", "path": path, "kept": old.get("batch_sha256")})
            return snap
    else:
        json.dump(snap, open(path, "w"), indent=1)
    return snap


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--state")
    ap.add_argument("--out", required=True)
    ap.add_argument("--today", default=pd.Timestamp.now("UTC").strftime("%Y-%m-%d"))
    ap.add_argument("--start", default=START)
    a = ap.parse_args(argv)
    if frozen.code_hash() != frozen.REGISTERED:
        print(f"code hash {frozen.code_hash()} is not the registered {frozen.REGISTERED}: no snapshot", flush=True)
        return 2
    sha = None
    base = a.state
    if not base:
        base = ledger.extract_state()
        sha = subprocess.run(["git", "rev-parse", "origin/fund-data"], capture_output=True, text=True).stdout.strip()
    os.makedirs(a.out, exist_ok=True)
    s = snapshot(base, a.out, a.today, a.start, sha)
    print(f"post-mortem snapshot {a.today}: {len(s['lots'])} forward lots, {len(s['defects'])} defects, "
          f"batch {s['batch_sha256'][:12]}")
    for d in s["defects"]:
        print("DEFECT", json.dumps(d))
    return 1 if s["defects"] else 0


if __name__ == "__main__":
    sys.exit(main())
