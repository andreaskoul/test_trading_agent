"""Inspect pinned stock, intraday and calendar metadata only. Never open market rows."""
import csv
import hashlib
import io
import json
from pathlib import Path
import sys

PINS = {
    'data/raw/stocks/sp500_membership.csv':'656b033be9418db272f1903f4f8e79a2a8664e6a',
    'research/volforecast/COVERAGE.json':'bda0b46a63e23f788f2e572a3750248bbaec40e6',
    'research/volforecast/DATA_MANIFEST.json':'397961a2b9d81932cc3aa8ced90ced43b6fad727',
    'research/datastore/catalog.json':'6dc1acb8317001fafecd8bce78f6214d5002b668',
}


def get(root,path):
    b = (root/path).read_bytes()
    if hashlib.sha1(b'blob %d\0' % len(b)+b).hexdigest()!=PINS[path]:
        raise ValueError('wrong source snapshot: '+path)
    return b.decode()


def names(rows, files):
    lo, stop = '2016-01-04','2020-01-01'
    keep = [r for r in rows if r['date'] < stop]
    dates = [r['date'] for r in keep]
    if not dates or dates != sorted(set(dates)) or dates[0] > lo:
        raise ValueError('membership schedule')
    first = max(i for i,d in enumerate(dates) if d<=lo)
    overlaps = {}
    for i in range(first,len(keep)):
        a, b = max(lo,dates[i]), dates[i+1] if i+1<len(keep) else stop
        for s in keep[i]['tickers'].split(','):
            f = files.get(s)
            hit = bool(f and f['first'] < b and f['last'] >= a)
            overlaps[s] = overlaps.get(s, False) or hit
    return dict(member_symbols=len(overlaps), same_ticker_file_count=len(files.keys() & overlaps.keys()),
                with_any_membership_span_overlap=sum(overlaps.values()),
                unresolved_literal_tickers=sorted(k for k,v in overlaps.items() if not v))


def audit(root):
    cov=json.loads(get(root,'research/volforecast/COVERAGE.json'))['series']
    m=json.loads(get(root,'research/volforecast/DATA_MANIFEST.json'))
    cat=json.loads(get(root,'research/datastore/catalog.json'))['datasets']['volforecast']
    data={p.split('/')[-1][:-8]:v for p,v in cov.items()
          if p.startswith('daily/alpaca/') and p.endswith('.parquet')}
    bars={p for p in m['daily'] if p.startswith('daily/alpaca/') and p.endswith('.parquet')}
    if bars!={'daily/alpaca/'+k+'.parquet' for k in data} or m['alpaca_failed'] or m['alpaca_no_rows']:
        raise ValueError('coverage vs manifest')
    spy=data['SPY']
    stocks={s:v for s,v in data.items() if s not in ('SPY','QQQ','IWM','DIA')}
    rows=list(csv.DictReader(io.StringIO(get(root,'data/raw/stocks/sp500_membership.csv'))))
    report={k:m['stock_build']['report_coverage_by_year'][k] for k in ('2016','2017','2018','2019')}
    return dict(source_revision=cat['revision'], pinned_manifest=cat['manifest_sha256'],
                stock_files=len(stocks), spy_full_archive_metadata=spy, **names(rows,stocks),
                prior_report_screen=report, member_years=sum(v['member_years'] for v in report.values()),
                flagged=sum(v['defects'] for v in report.values()), session_coverage_verified=False)


if __name__ == '__main__':
    if len(sys.argv)!=2:
        sys.exit('usage: stock_inventory.py CLEAN_VOLFORECAST_ROOT_AT_c409464c')
    print(json.dumps(audit(Path(sys.argv[1])),indent=2,sort_keys=True))
