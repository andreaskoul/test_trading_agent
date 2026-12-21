"""Offline data feasibility checks. Uses invented records and vendor file sizes only."""
import csv
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "microstructure")]
import receipts
from flow import Event, SECOND, Tape, pressure, agrees

DAY = "2024-01-01"
START = int(datetime.strptime(DAY, "%Y-%m-%d").replace(tzinfo=timezone.utc).timestamp()) * SECOND
END = 2 * SECOND
HEADER = ("exchange", "symbol", "timestamp", "local_timestamp", "ask_amount",
          "ask_price", "bid_amount", "bid_price")
# Vendor directory sizes for all US SIP files, decimal GB as displayed.
# See reports/research/edge_lab/DATA_COSTS.md. These are storage, not outcome inputs.
GB = {2021: (1150,327), 2022: (1710,372), 2023: (1320,344),
      2024: (1310,392), 2025: (1630,547)}


def stock_tape(mid_size):
    # The two one-second snapshots, prices at every event, and all timestamps
    # are identical. Only a transient bid quantity differs.
    def quote(i, bid, size):
        t = SECOND + (0, 200_000, 500_000, SECOND)[i]
        return Event(i, t, t, bid, 102, size, 80)
    return Tape("FICTION", .01, (quote(0,100,100), quote(1,100,mid_size),
                                quote(2,101,100), quote(3,100,120)), END, END)


def write_book(path, offsets, symbol="BTCUSDT", exchange="binance", bad=False):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(HEADER)
        for h in range(24):
            for dt in offsets:
                t = START + h * receipts.HOUR + receipts.AT + dt
                writer.writerow([exchange, symbol, t, t, 3, 100, 4, 101 if bad else 99])


def examples():
    a,b = stock_tape(160),stock_tape(40)
    with tempfile.TemporaryDirectory() as d:
        path = Path(d)/"example.csv"
        write_book(path,[0,500_000])
        report = receipts.inspect(DAY,"binance","BTCUSDT",path)
    return dict(example="Artificial quotes. No market data or PnL.",
                order_flow=[pressure(x,END)[0] for x in (a,b)],
                final_queue=[pressure(x,END)[1] for x in (a,b)],
                long_confirmed=[agrees(x,END,1) for x in (a,b)],
                missing_age_checks=len(report["age_misses_ms"]),
                missing_fresh_intervals=len(report["no_update_endpoints_ms_from_midnight"]),
                published_storage_GB_2021_25=dict(quotes=sum(q for q,_ in GB.values()),
                                                  trades=sum(t for _,t in GB.values())))


class Feasibility(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/"example.csv"

    def test_same_samples_opposite_signal(self):
        a,b = stock_tape(160),stock_tape(40)
        self.assertEqual((a.events[0],a.events[-1]),(b.events[0],b.events[-1]))
        self.assertEqual(pressure(a,END),(60,.2))
        self.assertEqual(pressure(b,END),(-60,.2))
        self.assertTrue(agrees(a,END,1))
        self.assertFalse(agrees(b,END,1))

    def test_exact_boundaries_do_not_count_twice(self):
        write_book(self.path,[0,500_000])
        r = receipts.inspect(DAY,"binance","BTCUSDT",self.path)
        self.assertEqual(r["age_misses_ms"],[])
        self.assertEqual(r["status"],"REVIEW")
        self.assertEqual(r["no_update_endpoints_ms_from_midnight"],
                         [h*3_600_000+x for h in range(24) for x in (60_250,60_750)])

    def test_fresh_right_endpoints_and_ties(self):
        write_book(self.path,[0,250_000,250_000,500_000,750_000])
        r = receipts.inspect(DAY,"binance","BTCUSDT",self.path)
        self.assertEqual(r["status"],"SCHEDULE COVERED ONLY")
        self.assertEqual(r["coincident_exchange_and_receipt"],120)
        self.assertEqual(r["repeated_receipt_times"],24)

    def test_gzip_and_strict_left_bound(self):
        path = self.path.with_suffix(".csv.gz")
        write_book(path,[0,1,250_001,500_001],symbol="ETHUSDT",exchange="binance-futures")
        r = receipts.inspect(DAY,"binance-futures","ETHUSDT",path)
        self.assertEqual(r["status"],"SCHEDULE COVERED ONLY")
        with self.assertRaises(ValueError):
            receipts.inspect(DAY,"binance","ETHUSDT",path)

    def test_no_decision_quote(self):
        write_book(self.path,[1,250_001,500_001])
        r = receipts.inspect(DAY,"binance","BTCUSDT",self.path)
        self.assertEqual(len(r["age_misses_ms"]),24)
        self.assertFalse(r["no_update_endpoints_ms_from_midnight"])
        self.assertEqual(r["status"],"REVIEW")

    def test_bad_book_and_disorder(self):
        for offsets, bad in [([1],True),([2,1],False)]:
            write_book(self.path,offsets,bad=bad)
            with self.assertRaises(ValueError):
                receipts.inspect(DAY,"binance","BTCUSDT",self.path)

    def test_cli_review_and_invalid_input(self):
        cmd = [sys.executable,"-I","-B",str(HERE/"receipts.py"),DAY,
               "binance","BTCUSDT",str(self.path)]
        for offsets, expected, code in [([0,500_000],"REVIEW",2),
                                        ([0,1,250_001,500_001],"SCHEDULE COVERED ONLY",0),
                                        ([],"DEFECT",2)]:
            write_book(self.path,offsets)
            r = subprocess.run(cmd,text=True,capture_output=True)
            self.assertEqual(r.returncode,code)
            self.assertEqual(json.loads(r.stdout)["status"],expected)

    def test_size_math(self):
        self.assertEqual(examples()["published_storage_GB_2021_25"],
                         dict(quotes=7120,trades=1982))


if __name__ == "__main__":
    result = unittest.main(exit=False)
    if not result.result.wasSuccessful():
        raise SystemExit(1)
    print(json.dumps(examples(),indent=2))
