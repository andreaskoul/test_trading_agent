"""Interpolate the already archived financing comparison, without cash flows or market prices.
The paired per-observation E2 minus margin gap is affine in the financing spread.
Its fixed-lag HAC variance is a quadratic. Verify on the fourth archived scenario.
All spread arguments in percentage points over the bill proxy.
"""
import json
import math
from pathlib import Path
from statistics import NormalDist
CAPITAL=json.loads(Path(__file__).with_name('inputs.json').read_text())['capital']
Z=NormalDist().inv_cdf(1-.1/98)
def delta(table,x):
    if not (0<=x<=5 and math.isfinite(x)):raise ValueError('spread units in percent points')
    if len(set(d['n'] for d in table.values()))!=1:raise ValueError('unpaired samples')
    points=sorted((float(a)*100,b['mean_pct_per_year'],b['hac_se_pct_per_year']**2) for a,b in table.items())
    if len(points)!=4:raise ValueError('grid incomplete')
    def pol(u,k):
        anchors=points[:k+1]
        return sum(y[k]*math.prod((u-z[0])/(y[0]-z[0]) for z in anchors if y!=z) for y in anchors)
    for s,m,v in points:
        if not math.isclose(pol(s,1),m,abs_tol=1e-10) or not math.isclose(pol(s,2),v,abs_tol=1e-10):
            raise ValueError('fourth grid check or linearity failed')
    mu,se=pol(x,1),math.sqrt(pol(x,2))
    if se<=0:raise ValueError('SE failure')
    return dict(spread_pp=x,gap_bp_year=100*mu,hac_se_bp_year=100*se,ratio=mu/se,
                extrapolation=x<points[0][0] or x>points[-1][0])
def crossing(table,target=Z):
    lo,hi=0.,5.
    if delta(table,lo)['ratio']>=target or delta(table,hi)['ratio']<target:return None
    # Mean minus nonnegative multiple of a standard error is concave in the spread.
    for _ in range(55):
        m=(lo+hi)/2
        if delta(table,m)['ratio']<target:lo=m
        else:hi=m
    return hi
def report():
    return {name:dict(economic_break_even_pp=crossing(t,0.),diagnostic_z_crossing_pp=crossing(t),
                      scenarios=[delta(t,x) for x in (.50,1.,1.5,2.,2.43,3.)])
            for name,t in CAPITAL['archived_grids'].items()}
if __name__=='__main__':print(json.dumps(report(),indent=2))
