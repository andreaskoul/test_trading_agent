"""Offline inventory for the unsigned AMF draft. Never reads market rows.

An effective-date roster is a reference for reconciliation only. It has no
publication clock. No output is a tradable universe or accepts any price data.
"""
import argparse
from collections import Counter
import csv
from datetime import date, timedelta
import hashlib
import io
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "power_review"))
import stock_inventory as inventory

SNAPSHOT = "c409464c3b79c22c35857252a0e4d71f5634e150"
EVENTS_SHA256 = "cbdbf107da478d7911a8ce07f332f5161cdd5faf7f5ceb2740c404b780161f2e"
START, CUT, END = "2016-01-04", "2020-01-01", "2026-11-28"  # END exclusive
MEMBERSHIP = "data/raw/stocks/sp500_membership.csv"
COVERAGE = "research/volforecast/COVERAGE.json"
MANIFEST = "research/volforecast/DATA_MANIFEST.json"

# This list is for file verification ONLY. These are candidate names for
# independent provenance checks. Never substitute one time series for another.
REVIEW_FILES = "ILMN PSKY SKYD SATS ECHO SNDK BBT TFC WYND TNL IR TT ARNC HWM UA UAA".split()
# Flags apply only to the specified raw label interval. A spell may cross
# a regime boundary. Split the decision at the dates in the review note.
FLAGS = {
    "AABA": "YHOO_then_AABA",
    "WYND": "WYN_then_WYND",
    "TE": "TECO_vs_T1",
    "STI": "SunTrust_vs_Solidion",
    "BBT": "BBT_vs_Beacon",
    "TFC": "BBT_survivor_only",
    "SATS": "EchoStar_vs_Strive",
    "ECHO": "EchoStar_continuity",
    "IR": "two_IR_issuers_March_2020",
    "TT": "old_IR_survivor",
    "ARNC": "Alcoa_Arconic_Howmet",
    "HWM": "Howmet_start_check",
    "UA": "Under_Armour_class_C",
    "UAA": "Under_Armour_class_A",
    "AMCR": "BMS_then_AMCR",
    "APTV": "Delphi_parent_vs_spin",
    "BHGE": "BHI_combination",
    "FTI": "FMC_combination",
    "ANDV": "TSO_then_ANDV",
    "PSKY": "class_B_before_change",
    "SKYD": "class_B_after_change",
    "WBD": "merger_consideration",
    "CTVA": "distribution_check",
    "VYLR": "spin_short_history",
    "KVUE": "consideration_after_trading_ceased",
    "P": "PSTG_then_P",
}


def iso(s):
    if date.fromisoformat(s).isoformat() != s:
        raise ValueError("noncanonical date")
    return s


def event_data():
    raw = (HERE / "events.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != EVENTS_SHA256:
        raise ValueError("unreviewed event file")
    return json.loads(raw)


def apply_event(current, event):
    """Apply one effective-open change atomically, including ticker changes."""
    out = event["remove"] + list(event["rename"])
    into = event["add"] + list(event["rename"].values())
    if len(set(out + into)) != len(out + into) or not all(out + into):
        raise ValueError("duplicate or conflicting change")
    if set(out) - current or set(into) & current:
        raise ValueError("constituent mismatch")
    new = (current - set(out)) | set(into)
    if len(new) != event["expected"]:
        raise ValueError("unexpected constituent count")
    return new


def extend(rows, events):
    dates = [iso(r["date"]) for r in rows]
    if (not dates or dates != sorted(set(dates)) or dates[0] > START
            or dates[-1] != events["base"]
            or events["basis"] != "effective_open_only"
            or date.fromisoformat(events["through"]) + timedelta(days=1) != date.fromisoformat(END)):
        raise ValueError("membership timeline")
    index = max(i for i, d in enumerate(dates) if d <= START)
    history = {}
    for row in rows[index:]:
        symbols = row["tickers"].split(",")
        if len(set(symbols)) != len(symbols) or any(not s or s.strip() != s for s in symbols):
            raise ValueError("duplicate or empty roster name")
        history[max(START, row["date"])] = set(symbols)
    if len(history[dates[-1]]) != 503:
        raise ValueError("base count")
    last = dates[-1]
    for event in events["changes"]:
        d = iso(event["effective"])
        if not last < d < END or not event["sources"] or set(event["sources"]) - events["sources"].keys():
            raise ValueError("event order or source")
        history[d] = apply_event(history[last], event)
        last = d
    return history


def spells(history, stop=END):
    """Every uninterrupted raw symbol interval [from, until), including re-entry."""
    starts = {}
    dates = sorted(d for d in history if d < stop)
    for d in dates + [stop]:
        active = history[d] if d < stop else set()
        for s in sorted(starts.keys() - active):
            yield s, starts.pop(s), d
        for s in active - starts.keys():
            starts[s] = d


def flag(symbol, start, until):
    if symbol == "SNDK":
        if until <= CUT:
            return "old_SanDisk_only"
        if start >= "2025-02-24":
            return "new_Sandisk_only"
        raise ValueError("unclassified SNDK spell")
    return FLAGS.get(symbol, "")


def weekdays(start, until):
    d, end = date.fromisoformat(start), date.fromisoformat(until)
    while d < end:
        if d.weekday() < 5:
            yield d.isoformat()
        d += timedelta(days=1)


def inspect(symbol, start, until, files):
    if iso(start) >= iso(until):
        raise ValueError("reversed span")
    row = files.get(symbol)
    result = {"symbol": symbol, "start": start, "until_exclusive": until,
              "first": "", "last": "", "review": flag(symbol, start, until)}
    if row is None:
        return dict(result, span="absent")
    a, b = iso(row["first"]), iso(row["last"])
    if a > b:
        raise ValueError("reversed span")
    result.update(first=a, last=b)
    if b < start or a >= until:
        return dict(result, span="disjoint")
    # Weekdays only. Holidays, delistings and interior gaps require other evidence.
    d = date.fromisoformat(until) - timedelta(days=1)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    left, right = a > start, b < d.isoformat()
    span = ("both" if left and right else "late_start" if left else
            "early_end" if right else "encloses_endpoints")
    return dict(result, span=span)


def scan(history, files, stop=END):
    rows = [inspect(s, a, b, files) for s, a, b in sorted(spells(history, stop))]
    counts = Counter(x["span"] for x in rows)
    exceptions = {k: [r["symbol"] for r in rows if r["span"] == k]
                  for k in sorted(counts) if k != "encloses_endpoints"}
    return rows, dict(symbols=len({r["symbol"] for r in rows}), spells=len(rows),
                      counts=dict(counts), exceptions=exceptions)


def priority():
    with (HERE / "priority.csv").open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def validate_priority(cases, raw_rows, files):
    """Validate a partial exception list against raw intervals, never make a price join."""
    intervals = {}
    for r in cases:
        s, a, b = r["raw"], iso(r["start"]), iso(r["until_exclusive"])
        if a >= b or not any(x["symbol"] == s and x["start"] <= a and
                             b <= x["until_exclusive"] for x in raw_rows):
            raise ValueError("outside membership")
        if any(a < y and b > x for x, y in intervals.get(s, [])):
            raise ValueError("overlapping case")
        intervals.setdefault(s, []).append((a, b))
        cik, ref = r["cik"], r["issuer_reference"]
        if (len(cik) != 10 or not cik.isdigit() or not r["literal"] or not r["share_class"]
                or not ref.startswith(f"https://www.sec.gov/Archives/edgar/data/{int(cik)}/")):
            raise ValueError("issuer fields")
        action, file = r["action"], r["candidate_file"]
        if (action not in ("check", "hold", "missing") or
                (action == "check" and file != s) or (action == "missing" and file) or
                (action == "missing") != (s not in files)):
            raise ValueError("inconsistent action")
        if file and (file not in REVIEW_FILES or file not in files or
                     files[file]["first"] >= b or files[file]["last"] < a):
            raise ValueError("candidate cannot overlap")
    if {r["raw"] for r in cases if r["action"] == "missing"} != {
            r["symbol"] for r in raw_rows if r["span"] == "absent"}:
        raise ValueError("incomplete missing-file list")


def review_case(cases, raw, day):
    """Unknown intervals (including IR on 2020-03-02) deliberately have no default."""
    matches = [r for r in cases if r["raw"] == raw and r["start"] <= iso(day) < r["until_exclusive"]]
    if len(matches) != 1:
        raise ValueError("no unique reviewed interval")
    return matches[0]


def checksum_lines(out):
    return "".join(f"{r['sha256']}  {s}.parquet\n"
                   for s, r in sorted(out["candidate_files_only"].items()))


def audit(root):
    # Reuse the pre-existing Git blob pins. No directory traversal of bar caches.
    get = inventory.get
    roster = list(csv.DictReader(io.StringIO(get(root, MEMBERSHIP))))
    coverage = json.loads(get(root, COVERAGE))["series"]
    manifest = json.loads(get(root, MANIFEST))
    events = event_data()
    history = extend(roster, events)
    files = {Path(p).stem: v for p, v in coverage.items()
             if p.startswith("daily/alpaca/") and p.endswith(".parquet")}
    hashes = {Path(p).stem: h for p, h in manifest["daily"].items()
              if p.startswith("daily/alpaca/") and p.endswith(".parquet")}
    if (len(files) != 762 or hashes.keys() != files.keys()
            or manifest["alpaca_failed"] or manifest["alpaca_no_rows"]):
        raise ValueError("unexpected pinned inventory")
    rows, full = scan(history, files)
    _, dev = scan(history, files, CUT)
    cases = priority()
    validate_priority(cases, rows, files)
    counts = {d: len(history[d]) for d in sorted(history) if d >= events["base"]}
    verify = {s: dict(first=files[s]["first"], last=files[s]["last"], sha256=hashes[s])
              for s in REVIEW_FILES}
    out = dict(source_commit=SNAPSHOT, event_sha256=EVENTS_SHA256,
               priority_sha256=hashlib.sha256((HERE / "priority.csv").read_bytes()).hexdigest(),
               priority_counts=dict(Counter(r["action"] for r in cases)),
               from_inclusive=START, until_exclusive=END, effective_counts=counts,
               full=full, development=dev, candidate_files_only=verify,
               vylr_max_weekdays=len(list(weekdays("2026-10-01", END))),
               verified_security_ids=False, verified_sessions=False,
               verified_publication_times=False, cleared_for_model=False)
    return rows, out


def export(rows, dest):
    with dest.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="unchanged volforecast metadata at c409464c")
    parser.add_argument("--check", action="store_true", help="compare with committed metadata summary")
    parser.add_argument("--export", type=Path, help="new local CSV path for all raw spells")
    args = parser.parse_args()
    rows, out = audit(args.root)
    if args.check:
        if out != json.loads((HERE / "inventory.json").read_text(encoding="utf-8")):
            raise ValueError("metadata differs from pinned result")
        if checksum_lines(out) != (HERE / "candidate.sha256").read_text(encoding="utf-8"):
            raise ValueError("candidate hash list differs")
    if args.export:
        export(rows, args.export)
    print(json.dumps(out, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
