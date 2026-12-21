"""One-file coverage check for Tardis native book_ticker CSV(.gz).
Read-only. Streams rows, checks typed fields and hourly receipt-time support.
Does not pair legs, calculate spreads, rank opportunities, or save prices.
Run: python3 -I quote_check.py 2026-01-01 binance BTCUSDT file.csv.gz
"""
import argparse
import csv
from datetime import datetime,timezone
import gzip
import hashlib
import json
from math import isfinite
from pathlib import Path
KEYS={'exchange','symbol','timestamp','local_timestamp','ask_amount','ask_price','bid_price','bid_amount'}
def inspect(day,exchange,symbol,path):
    if exchange not in ('binance','binance-futures') or symbol not in ('BTCUSDT','ETHUSDT'):
        raise ValueError('unsupported symbol or exchange')
    start=int(datetime.strptime(day,'%Y-%m-%d').replace(tzinfo=timezone.utc).timestamp()*1e6)
    end=start+86400_000_000
    ticks=[start+h*3600_000_000+60_000_000+i*250000 for h in range(24) for i in range(4)]
    digest=hashlib.sha256()
    original=path.stat()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):
            digest.update(chunk)
    last=None
    n=i=0
    missed=[]
    def evaluate(t,previous):
        allowed_age=1_000_000 if (t-start)%3600_000_000==60_000_000 else 250_000
        if previous is None or t-previous>allowed_age:
            missed.append((t-start)//1000)
    op=gzip.open if path.suffix=='.gz' else open
    with op(path,'rt',encoding='utf-8',newline='') as f:
        rd=csv.DictReader(f)
        if not rd.fieldnames or len(set(rd.fieldnames))!=len(rd.fieldnames) or not KEYS.issubset(rd.fieldnames):
            raise ValueError('wrong source schema')
        for d in rd:
            if d['exchange']!=exchange or d['symbol']!=symbol:raise ValueError('wrong typed market')
            t=int(d['local_timestamp'])
            if not start<=t<end or (last is not None and t<last) or abs(int(d['timestamp'])-t)>86_400_000_000:
                raise ValueError('clock order, units or file date')
            b,a,qb,qa=[float(d[k]) for k in ('bid_price','ask_price','bid_amount','ask_amount')]
            if not all(isfinite(x) and x>0 for x in (b,a,qb,qa)) or b>=a:raise ValueError('bad book')
            while i<len(ticks) and ticks[i]<t:
                evaluate(ticks[i],last)
                i+=1
            last=t
            n+=1
    while i<len(ticks):
        evaluate(ticks[i],last)
        i+=1
    if not n:raise ValueError('empty')
    if (original.st_mtime_ns,original.st_size)!=(path.stat().st_mtime_ns,path.stat().st_size):
        raise ValueError('file changed during check')
    return dict(day=day,exchange=exchange,symbol=symbol,sha256=digest.hexdigest(),messages=n,
                expected_instants=len(ticks),unsupported_ms_from_midnight=missed,
                status='DEFECT' if missed else 'COVERED AT SCHEDULED INSTANTS ONLY')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('day','exchange','symbol','path'):p.add_argument(key)
    a=p.parse_args()
    res=inspect(a.day,a.exchange,a.symbol,Path(a.path))
    print(json.dumps(res,indent=2))
    if res['unsupported_ms_from_midnight']:raise SystemExit(2)
