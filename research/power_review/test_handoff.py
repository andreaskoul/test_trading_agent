"""Fictional byte receipts, archive and development calendar tests, fully offline."""
from pathlib import Path
import io
import json
import sys
import tarfile
import tempfile
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parent))
import amf_check as A
import stock_inventory as S
import preserve_etfs as R


class Handoff(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.files = {'etf15/T%03d.parquet'%i: ('invented-%s'%i).encode() for i in range(757)}
        self.result = dict(files={p[6:]:dict(size=len(b),sha256=A.hashlib.sha256(b).hexdigest())
                                  for p,b in self.files.items()},shortlist_sha256=R.PIN,
                           defects=[],missing=[])
        self.seed = dict(files=dict(list(self.result['files'].items())[:266]),
                         missing=['T%03d'%i for i in range(266,757)])
        self.m = dict(files={'etf_selected.json':R.PIN,**{'etf15/'+k:v['sha256']
                          for k,v in self.result['files'].items()}},selected={'n':757},
                      bars15_failed=[],coverage={'selected':757,'bars15_have':757})

    def test_complete(self):
        r = A.reconcile(self.seed,self.result,self.m)
        self.assertEqual((r['new_verified'],r['changed_seed'],r['blockers']),(491,0,[]))
        self.assertFalse(r['power_authorized'])

    def test_no_rows_counted_as_success(self):
        del self.result['files']['T500.parquet']
        del self.m['files']['etf15/T500.parquet']
        self.m['coverage']['bars15_have']=756
        r = A.reconcile(self.seed,self.result,self.m)
        self.assertEqual(r['missing'],1)
        self.assertIn('incomplete or unexpected files',r['blockers'])

    def test_seed_drift(self):
        self.result['files']['T010.parquet'] = dict(size=1,sha256='b'*64)
        self.m['files']['etf15/T010.parquet']='b'*64
        self.assertEqual(A.reconcile(self.seed,self.result,self.m)['changed_seed'],1)

    def test_stale_manifest(self):
        del self.m['files']['etf15/T320.parquet']
        self.assertIn('manifest hash map differs from disk',
                      A.reconcile(self.seed,self.result,self.m)['blockers'])

    def archive(self, duplicate=False, omitted=False, wrong=False):
        items={'etf15/A.parquet':b'invented ETF bytes','missing.txt':b'B'}
        local={k:dict(size=len(v),sha256=A.hashlib.sha256(v).hexdigest()) for k,v in items.items()}
        ds='amf-example'
        tar='shards/0000.tar'
        dest=self.root/tar
        dest.parent.mkdir()
        (self.root/'files').mkdir()
        (self.root/'files/missing.txt').write_bytes(items['missing.txt'])
        with tarfile.open(dest,'w') as t:
            for _ in range(0 if omitted else 2 if duplicate else 1):
                name='etf15/A.parquet'
                member=tarfile.TarInfo(name)
                b=items[name]
                member.size=len(b)
                t.addfile(member,io.BytesIO(b if not wrong else b'X'*len(b)))
        m=self.root/'MANIFEST.json'
        m.write_text(json.dumps(dict(dataset=ds,files={
            k:dict(**v,where=tar if k.startswith('etf15') else 'files/'+k)
            for k,v in local.items()})))
        entry=dict(n_files=len(local),bytes=sum(map(len,items.values())),revision='a'*40,
                   manifest_sha256=R.digest(m)['sha256'],shards={tar:R.digest(dest)['sha256']})
        return A.remote_check(ds,entry,local,lambda p:self.root/p)

    def test_archive(self):
        out=self.archive()
        self.assertEqual((out['restored_files'],out['objects_including_manifest']),(2,3))

    def test_duplicate(self):
        self.assertRaises(ValueError,self.archive,duplicate=True)

    def test_missing(self):
        self.assertRaises(ValueError,self.archive,omitted=True)

    def test_bad_member(self):
        self.assertRaises(ValueError,self.archive,wrong=True)

    def test_empty_verify(self):
        self.assertRaises(ValueError,A.remote_check,'a',{}, {},lambda p:None)

    def test_calendar(self):
        rows=[dict(date='2015-12-01',tickers='A,B,C'),dict(date='2017-02-01',tickers='A'),
              dict(date='2020-01-01',tickers='D')]
        f={'A':dict(first='2016-01-04',last='2019-12-31'),
           'B':dict(first='2017-02-01',last='2019-12-31')}
        out=S.names(rows,f)
        self.assertEqual(out['unresolved_literal_tickers'],['B','C'])
        self.assertEqual(out['member_symbols'],3)
        self.assertRaises(ValueError,S.names,rows[::-1],f)


if __name__ == '__main__':
    unittest.main()
