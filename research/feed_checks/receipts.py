"""Audit one authorized feed day for fresh messages. No cross-feed joins or returns.

Use the same arguments as research/edge_lab/quote_check.py. This audit asks
a stricter question than quote age. The preceding endpoint cannot count twice.
"""
import argparse
import csv
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "edge_lab"))
import quote_check

STEP = 250_000
HOUR = 3_600_000_000
AT = 60_000_000
STEPS = 3


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def inspect(day, exchange, symbol, path):
    """Reuse the original schema, age and hash checks, then examine receipt times."""
    path = Path(path)
    if not path.is_file():
        raise ValueError("expected one regular source file")
    before = path.stat()
    original = quote_check.inspect(day, exchange, symbol, path)
    start = int(datetime.strptime(day, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()) * 1_000_000
    windows = [[0] * STEPS for _ in range(24)]
    count = same_clock = repeated_receipt = 0
    last = None
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream)
        if set(rows.fieldnames or ()) != quote_check.KEYS or len(rows.fieldnames) != len(quote_check.KEYS):
            raise ValueError("expected exactly the documented book_ticker fields")
        for r in rows:
            if None in r or None in r.values():
                raise ValueError("wrong number of fields")
            seen = int(r["local_timestamp"])
            repeated_receipt += seen == last
            same_clock += int(r["timestamp"]) == seen
            last = seen
            count += 1
            hour, subhour = divmod(seen - start, HOUR)
            if not 0 <= hour < 24:
                raise ValueError("receipt outside requested day")
            # At t+250, include the message in (t,t+250] only.
            elapsed = subhour - AT
            if 0 < elapsed <= STEPS * STEP:
                windows[hour][(elapsed - 1) // STEP] += 1
    if count != original["messages"] or digest(path) != original["sha256"]:
        raise ValueError("source changed between passes")
    after = path.stat()
    if (before.st_dev, before.st_ino, before.st_mtime_ns, before.st_size) != (
            after.st_dev, after.st_ino, after.st_mtime_ns, after.st_size):
        raise ValueError("source changed during inspection")
    missing = [(h * HOUR + AT + (j + 1) * STEP) // 1_000
               for h, row in enumerate(windows) for j, n in enumerate(row) if not n]
    ok = not missing and not original["unsupported_ms_from_midnight"]
    return dict(day=day, exchange=exchange, symbol=symbol, sha256=original["sha256"],
                messages=count, original_age_checks=original["expected_instants"],
                age_misses_ms=original["unsupported_ms_from_midnight"],
                expected_fresh_intervals=24 * STEPS,
                no_update_endpoints_ms_from_midnight=missing,
                coincident_exchange_and_receipt=same_clock, repeated_receipt_times=repeated_receipt,
                scope="One feed. Missing updates do not distinguish quiet books from outages. "
                      "No verification of cross-feed timing, sequence, fill, venue or market outcome.",
                status="SCHEDULE COVERED ONLY" if ok else "REVIEW")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("day")
    parser.add_argument("exchange", choices=["binance", "binance-futures"])
    parser.add_argument("symbol", choices=["BTCUSDT", "ETHUSDT"])
    parser.add_argument("path", type=Path)
    args = parser.parse_args()
    try:
        row = inspect(**vars(args))
    except (ValueError, KeyError, TypeError, csv.Error, EOFError, OSError) as exc:
        # Keep malformed values and private paths out of the report.
        print(json.dumps(dict(status="DEFECT", error_type=type(exc).__name__)))
        return 2
    print(json.dumps(row, indent=2))
    return 0 if row["status"] == "SCHEDULE COVERED ONLY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
