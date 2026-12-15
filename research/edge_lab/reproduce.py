"""Audit the archived research using synthetic prices only. No raw market data is opened.
Usage: python3 reproduce.py /path/to/checkout   (numpy, pandas)
Source files must match the pinned hashes in inputs.json. A mismatched checkout fails closed.
"""
import ast
import hashlib
import json
import sys
import types
import warnings
from pathlib import Path
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
def check(ok, msg):
    if not ok:
        raise ValueError(msg)

def pinned(root, manifest, name):
    buf = (root / name).read_bytes()
    check(hashlib.sha256(buf).hexdigest() == manifest[name], 'source mismatch: '+name)
    return buf

def functions(buf, names, context):
    # Execute only pure function definitions in the verified file. No runner imports.
    body = [f for f in ast.parse(buf).body if isinstance(f, ast.FunctionDef) and f.name in names]
    check({f.name for f in body} == set(names), 'missing function')
    exec(compile(ast.Module(body=body, type_ignores=[]), '<verified research function>', 'exec'), context)

def audit(root):
    pin = json.loads((HERE/'inputs.json').read_text())['sha256']
    read = lambda k: pinned(root,pin,k)
    lock = json.loads(read('reports/research/xasset2/LOCK.json'))
    result = json.loads(read('reports/research/xasset2/READ2_test.json'))
    check(lock['code_sha256'] == result['code_sha256'], 'read is for another lock')
    check(len(lock['code_files']) == 14, 'unexpected file count')
    for k,v in lock['code_files'].items():
        check(hashlib.sha256(read(k)).hexdigest()==v, 'lock mismatch: '+k)
    context = dict(pd=pd,np=np,W=types.SimpleNamespace(check=lambda x:None),TREND=200,
                   CAP=1.5,TARGET=0.16,SPREAD=0.01)
    for path, names in [('xasset/panel',['wsum']), ('xasset2/panel2',['targets']),
                        ('xasset/study',['periods']), ('xasset/evalx',['ls_book']),
                        ('exposure/exposure',['weights','policy_returns','stats'])]:
        functions(read('research/'+path+'.py'),names,context)
    hours=pd.date_range('2001-01-01',periods=3,freq='h',tz='UTC')
    forecast=np.arange(6,0,-1)
    def example(future_minutes):
        # Decision at end of hour 0. Only hour 1 coverage of coin A changes.
        a={'minutes':np.full((3,6),60.),'n_ret':np.full((3,6),60.),'rv':np.full((3,6),0.002)}
        a['minutes'][1,0]=future_minutes
        f={'lc':np.zeros((3,6)), 'feat_ok':np.ones((3,6),bool),'sig30':np.ones((3,6))}
        f['lc'][1:,0]=np.log(0.9)
        with warnings.catch_warnings():
            # The final synthetic row has no subsequent horizon by construction.
            warnings.filterwarnings("ignore",message="Mean of empty slice",category=RuntimeWarning)
            t=context['targets'](a,hours,f,f['feat_ok'],1,hours[-1]+pd.Timedelta('1h'))
        d={'k':np.zeros(6,int),'j':np.arange(6),'ok1':t['ok'][0], 'R1':t['R'][0]}
        rows=context['periods'](d,np.arange(6),forecast,1,[0])
        book=context['ls_book'](rows,0.0007)
        _,coins,scores,_=rows[0]
        return dict(minutes_after_decision=future_minutes,selected_long='ABCDEF'[coins[scores.argmax()]],
                    available_for_ranking=len(coins),toy_gross=float(book['gross'].iloc[0]))
    cases=[example(60),example(53)]
    check([c['selected_long'] for c in cases]==['A','B'],'filter did not reproduce')
    check(np.allclose([c['toy_gross'] for c in cases],[-0.1,0.0]),'unexpected toy result')
    # Demonstrate the warm-up issue on a synthetic 2016-start series. Does not infer actual cache dates.
    idx=pd.bdate_range('2016-01-04',periods=720)
    rs=pd.Series(0.0004+0.003*np.cos(np.arange(len(idx))),index=idx)
    rf=rs*0
    warmup={}
    for k,v in context['weights'](rs).items():
        rp=context['policy_returns'](rs,rf,v,0.0002).loc['2016-03-01':]
        st=context['stats'](rp,rf.loc['2016-03-01':],v.loc['2016-03-01':])
        warmup[k]=dict(rows=len(rp),finite=int(rp.notna().sum()),first=str(rp.first_valid_index().date()),
                       years_in_report=st['years'])
    check(warmup['P0']['finite']>warmup['P3']['finite'],'warm-up did not reproduce')
    return dict(test='synthetic only',verified_xa2_files=14,selection=cases,warmup=warmup)

if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
