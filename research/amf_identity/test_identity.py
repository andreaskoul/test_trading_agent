"""Offline contracts. Optional --metadata ROOT also replays the pinned inventory."""
import copy
import csv
import json
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit as A

ROOT = None
if len(sys.argv) >= 3 and sys.argv[1] == "--metadata":
    ROOT = Path(sys.argv[2])
    del sys.argv[1:3]


def base():
    names = "BLDR TAP TTD CTVA WBD PSKY KVUE".split() + ["X%d" % i for i in range(496)]
    return [{"date": s, "tickers": ",".join(names)} for s in ("2015-12-31", "2026-08-18")]


class Events(unittest.TestCase):
    def setUp(self):
        self.events = A.event_data()
        self.timeline = A.extend(base(), self.events)

    def test_september(self):
        d = self.timeline["2026-09-21"]
        self.assertTrue({"BE", "P", "ILMN"} <= d)
        self.assertTrue({"TAP", "TTD", "BLDR"}.isdisjoint(d))
        self.assertEqual(len(d), 503)

    def test_spinoff_overlap(self):
        d = self.timeline["2026-10-01"]
        self.assertTrue({"CTVA", "WBD", "PSKY", "VYLR"} <= d)
        self.assertEqual(len(d), 504)
        self.assertNotIn("VYLR", self.timeline["2026-09-21"])

    def test_october_sixth(self):
        d = self.timeline["2026-10-06"]
        self.assertTrue({"SKYD", "TWLO", "VYLR"} <= d)
        self.assertTrue({"PSKY", "CTVA", "WBD"}.isdisjoint(d))
        self.assertEqual(len(d), 503)

    def test_november(self):
        d = self.timeline["2026-11-04"]
        self.assertIn("KVUE", self.timeline["2026-10-06"])
        self.assertNotIn("KVUE", d)
        self.assertIn("OKTA", d)
        self.assertEqual(len(d), 503)

    def test_bad_event(self):
        for mutation in ({"add": ["PSKY"]}, {"remove": ["MISSING"]}, {"expected": 503},
                         {"rename": {"PSKY": "VYLR"}}, {"add": ["VYLR", "VYLR"]},
                         {"effective": "2026-08-18"}, {"sources": ["unknown"]}):
            events = copy.deepcopy(self.events)
            events["changes"][1].update(mutation)
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                A.extend(base(), events)

    def test_input_order_and_duplicates(self):
        for rows in (base()[::-1], base()[1:], base() + base()[-1:],
                     [dict(base()[0], tickers="A,A"), base()[1]]):
            with self.assertRaises(ValueError):
                A.extend(rows, self.events)

    def test_short_listing_bound(self):
        self.assertEqual(len(list(A.weekdays("2026-10-01", A.END))), 42)
        self.assertLess(42, 50)


class Coverage(unittest.TestCase):
    def test_spells_not_symbols(self):
        h = {A.START: {"A", "B"}, "2016-01-05": {"A"}, "2016-01-06": {"A", "B"}}
        self.assertEqual(sorted(A.spells(h, "2016-01-08")), [
            ("A", A.START, "2016-01-08"), ("B", A.START, "2016-01-05"),
            ("B", "2016-01-06", "2016-01-08")])

    def test_cut_has_no_post_cut_transitions(self):
        h = {A.START: {"A"}, A.CUT: {"B"}, "2021-01-01": {"C"}}
        self.assertEqual(list(A.spells(h, A.CUT)), [("A", A.START, A.CUT)])

    def test_exclusive_end_and_prior_last(self):
        for first, last in [("2016-02-01", "2016-02-05"), ("2015-12-01", "2016-01-03")]:
            f = {"X": dict(first=first, last=last)}
            self.assertEqual(A.inspect("X", A.START, "2016-02-01", f)["span"], "disjoint")

    def test_sndk_is_two_cases(self):
        h = {A.START: {"SNDK"}, "2016-05-12": set(), "2025-11-28": {"SNDK"}}
        rows, summary = A.scan(h, {"SNDK": dict(first="2025-02-13", last="2026-11-27")})
        self.assertEqual(summary["symbols"], 1)
        self.assertEqual([r["span"] for r in rows], ["disjoint", "encloses_endpoints"])
        self.assertNotEqual(rows[0]["review"], rows[1]["review"])

    def test_overlap_does_not_clear_bbt(self):
        row = A.inspect("BBT", A.START, "2019-12-09", {"BBT": dict(first=A.START, last="2026-11-27")})
        self.assertEqual(row["span"], "encloses_endpoints")
        self.assertTrue(row["review"])

    def test_no_alias_fill(self):
        self.assertEqual(A.inspect("SATS", "2026-03-23", "2026-06-24",
                                   {"ECHO": dict(first=A.START, last=A.END)})["span"], "absent")

    def test_weekend_and_partial_edges(self):
        for left, right, expected in [(4, 8, "encloses_endpoints"), (5, 8, "late_start"),
                                      (4, 7, "early_end"), (5, 7, "both")]:
            f = {"X": dict(first="2016-01-0%d" % left, last="2016-01-0%d" % right)}
            self.assertEqual(A.inspect("X", A.START, "2016-01-11", f)["span"], expected)

    def test_bad_range(self):
        with self.assertRaises(ValueError):
            A.inspect("X", A.START, A.END, {"X": dict(first=A.END, last=A.START)})

    def test_hash_rejection(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / A.MEMBERSHIP
            p.parent.mkdir(parents=True)
            p.write_text("date,tickers\n2015-12-31,A\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "wrong source snapshot"):
                A.audit(Path(folder))

    def test_append_only_export(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "spells.csv"
            rows = [A.inspect("X", A.START, A.END, {})]
            A.export(rows, path)
            with self.assertRaises(FileExistsError):
                A.export(rows, path)
            with path.open(encoding="utf-8") as f:
                self.assertEqual(list(csv.DictReader(f)), rows)


class Priority(unittest.TestCase):
    def test_two_issuers_one_symbol(self):
        cases = A.priority()
        old = A.review_case(cases, "IR", "2020-02-28")
        new = A.review_case(cases, "IR", "2020-03-03")
        self.assertNotEqual(old["cik"], new["cik"])
        self.assertEqual(old["cik"], A.review_case(cases, "TT", "2020-03-03")["cik"])
        with self.assertRaises(ValueError):
            A.review_case(cases, "IR", "2020-03-02")

    def test_class_change(self):
        cases = A.priority()
        a = A.review_case(cases, "UAA", "2016-12-06")
        c = A.review_case(cases, "UA", "2016-12-07")
        self.assertEqual((a["cik"], a["literal"]), (c["cik"], c["literal"]))
        self.assertEqual((a["share_class"], c["share_class"]), ("A", "C"))

    def test_rename(self):
        cases = A.priority()
        p = A.review_case(cases, "PSKY", "2026-10-05")
        s = A.review_case(cases, "SKYD", "2026-10-06")
        self.assertEqual((p["cik"], p["share_class"]), (s["cik"], "B"))
        with self.assertRaises(ValueError):
            A.review_case(cases, "SKYD", "2026-10-05")

    def test_spinoff_and_reuse(self):
        cases = A.priority()
        self.assertNotEqual(A.review_case(cases, "SNDK", "2016-02-08")["cik"],
                            A.review_case(cases, "SNDK", "2026-02-09")["cik"])
        self.assertEqual(A.review_case(cases, "SATS", "2026-06-23")["action"], "hold")
        with self.assertRaises(ValueError):
            A.review_case(cases, "SATS", "2026-10-20")

    def test_reject_bad_contracts(self):
        case = A.review_case(A.priority(), "BE", "2026-10-01")
        rows = [A.inspect("BE", case["start"], A.END, {})]
        A.validate_priority([case], rows, {})
        for bad in ([], [case, case], [dict(case, cik="0000000000")],
                    [dict(case, action="check")], [dict(case, start=A.START)],
                    [dict(case, candidate_file="ILMN")], [dict(case, share_class="")]):
            with self.assertRaises(ValueError):
                A.validate_priority(bad, rows, {})

    def test_bad_alias(self):
        case = A.review_case(A.priority(), "BBT", "2017-01-03")
        files = {"BBT": dict(first=A.START, last="2019-12-06"),
                 "TFC": dict(first=case["until_exclusive"], last="2026-11-27")}
        rows = [A.inspect("BBT", A.START, case["until_exclusive"], files)]
        with self.assertRaisesRegex(ValueError, "cannot overlap"):
            A.validate_priority([case], rows, files)


@unittest.skipIf(ROOT is None, "pass --metadata ROOT for a pinned, metadata-only replay")
class Pinned(unittest.TestCase):
    def test_replay(self):
        rows, out = A.audit(ROOT)
        self.assertEqual(out, json.loads((HERE / "inventory.json").read_text(encoding="utf-8")))
        self.assertEqual(len(rows), 760)
        self.assertEqual(out["development"]["spells"], 613)
        self.assertEqual(out["full"]["exceptions"]["absent"], ["BE", "OKTA", "P", "TWLO", "VYLR"])
        self.assertEqual(out["full"]["exceptions"]["disjoint"], ["AABA", "SATS", "SNDK", "STI", "TE", "WYND"])
        self.assertFalse(out["cleared_for_model"])
        self.assertEqual(A.checksum_lines(out), (HERE / "candidate.sha256").read_text(encoding="utf-8"))
        self.assertEqual([r["start"] for r in rows if r["symbol"] == "ILMN"], [A.START, "2026-09-21"])


if __name__ == "__main__":
    unittest.main()
