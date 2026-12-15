"""Fictional byte envelopes only. The copy needs no parquet engine or credentials."""
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preserve_etfs as R


class Copy(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        home = Path(tmp.name)
        self.amf, self.dst = home / 'work' / 'amf', home / 'safe'
        self.src = self.amf / 'etf15'
        self.src.mkdir(parents=True)
        self.ids = ['T%03d' % i for i in range(757)]
        self.index = self.amf / 'etf_selected.json'
        data = json.dumps(self.ids).encode()
        self.index.write_bytes(data)
        pin = patch.object(R, 'PIN', hashlib.sha256(data).hexdigest())
        pin.start()
        self.addCleanup(pin.stop)
        self.one = self.add(0)

    def add(self, i):
        p = self.src / (self.ids[i]+'.parquet')
        p.write_bytes(b'PAR1madeup-' + str(i).encode() + b'PAR1')
        return p

    def test_partial(self):
        for i in range(1, 266):
            self.add(i)
        (self.src / 'T266.parquet.part').write_bytes(b'unfinished')
        snap, info = R.preserve(self.amf, self.dst)
        self.assertEqual(info['found'], 266)
        self.assertEqual(info['missing'], self.ids[266:])
        self.assertEqual((snap / 'missing.txt').read_text().splitlines(), self.ids[266:])
        self.assertFalse(info['defects'])
        self.assertTrue(self.one.exists())
        self.assertFalse((snap / 'etf15'/self.one.name).samefile(self.one))
        self.amf.rename(self.amf.with_name('offline'))
        self.assertEqual(R.verify(snap), info)

    def test_idempotent(self):
        snap, info = R.preserve(self.amf, self.dst)
        before = (snap / 'receipt.json').stat().st_mtime_ns
        self.assertEqual(R.preserve(self.amf, self.dst), (snap, info))
        self.assertEqual((snap / 'receipt.json').stat().st_mtime_ns, before)
        self.add(1)
        self.assertNotEqual(R.preserve(self.amf, self.dst)[0], snap)
        self.assertEqual(R.verify(snap), info)

    def test_corruption(self):
        snap, _ = R.preserve(self.amf, self.dst)
        bad = snap / 'etf15' / self.one.name
        bad.write_bytes(b'corrupted')
        self.assertRaises(ValueError, R.verify, snap)
        self.assertRaises(ValueError, R.preserve, self.amf, self.dst)
        self.assertEqual(bad.read_bytes(), b'corrupted')

    def test_no_index(self):
        self.index.unlink()
        snap, info = R.preserve(self.amf, self.dst)
        self.assertTrue(info['defects'])
        self.assertIsNone(info['missing'])
        self.assertFalse((snap / 'missing.txt').exists())
        self.assertEqual((snap / 'etf15' / self.one.name).read_bytes(), self.one.read_bytes())

    def test_revised_index(self):
        self.index.write_text('[]')
        self.assertIsNone(R.preserve(self.amf, self.dst)[1]['missing'])

    def test_extras(self):
        (self.src / 'OTHER.parquet').write_bytes(b'bad')
        snap, info = R.preserve(self.amf, self.dst)
        self.assertEqual(len(info['defects']), 2)
        self.assertEqual(len(info['missing']), 756)
        self.assertEqual(R.verify(snap), info)

    def test_bad_path(self):
        self.assertRaises(ValueError, R.preserve, self.amf, self.amf / 'cache')
        (self.src / 'T001.parquet').symlink_to(self.one)
        self.assertRaises(ValueError, R.preserve, self.amf, self.dst)

    def test_changed_source(self):
        orig = R.put
        def race(*args, **kw):
            orig(*args, **kw)
            self.one.write_bytes(b'PAR1newerdataPAR1')
        with patch.object(R, 'put', race):
            self.assertRaises(ValueError, R.preserve, self.amf, self.dst)
        self.assertFalse(list(self.dst.rglob('receipt.json')))

    def test_tampered_receipt(self):
        snap, _ = R.preserve(self.amf, self.dst)
        (snap/'receipt.json').write_text('{}')
        self.assertRaises(ValueError, R.verify, snap)


if __name__ == '__main__':
    unittest.main()
