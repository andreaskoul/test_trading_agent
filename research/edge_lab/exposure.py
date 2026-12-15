"""Separate market size from timing using summary moments only.
Algebraic intervals are not confidence intervals. No market data or model fitting.
Assumes the exact stats/weights/risk_matched_P0 conventions in the pinned exposure.py.
"""
from pathlib import Path
import math
import json
CORE=json.loads(Path(__file__).with_name("inputs.json").read_text())["core"]
SPREAD=.01
COST=.0002

def recover(base,trend,matched):
    # X = market minus risk free, f = daily risk-free rate, c is constant.
    # cX + f - (c-1)spread/252 has Sharpe S0 - (c-1)spread/(c*sigma_X).
    c=trend['vol']/base['vol']
    if c<=1.00001 or abs(c-matched['weight'])>.00051 or matched['sharpe']>=base['sharpe']:
        raise ValueError('needs an above-one constant control with unrounded moments')
    sx=(c-1)*SPREAD/(c*(base['sharpe']-matched['sharpe']))
    vf=c*sx**2-(matched['vol']**2-c*base['vol']**2)/(c-1)
    if not (0<vf and abs(base['vol']-sx)<=math.sqrt(vf)<=base['vol']+sx):
        raise ValueError('inconsistent full period covariances')
    return dict(control_weight=c,excess_vol=sx,rf_vol=math.sqrt(vf))

def decompose(v,fullyears,moments,full=False):
    a,b=v['P0'],v['P3']
    yr=a['years']
    if yr!=b['years'] or yr<=1 or not 1<=b['avg_w']<=1.3:raise ValueError('sample or weights')
    # Archive rounds n/252 to one decimal. Subset centered SS cannot exceed total.
    lo=math.floor(252*(yr-.05))
    hi=math.ceil(252*(fullyears+.05))
    sf=(moments['rf_vol']+1e-8)*(math.sqrt((hi-1)/(lo-1)) if not full else 1.)
    w=b['avg_w']
    # Risk-free volatility bounds the difference between total and excess volatility.
    mu3=b['sharpe']*b['vol']
    mu0=a['sharpe']*(moments['excess_vol'] if full else a['vol'])
    err3=abs(b['sharpe'])*sf
    err0=abs(a['sharpe'])*(1e-8 if full else sf)
    def interval(x,e,scale=100):return [(x-e)*scale,(x+e)*scale]
    static=w*mu0-(w-1)*SPREAD
    diff=mu3-static
    uncertainty=err3+w*err0
    p=(w-.7)/.6
    cost=.3*p*SPREAD+COST*b['turnover_per_yr']
    # First day in a slice can include a switch from the preceding segment.
    boundary=.6*COST*252/lo
    gross=mu3-w*mu0+cost
    return dict(time_above=p,mean_weight=w,archived_CAGR_gap_pp=100*(b['cagr']-a['cagr']),
                upper_bound_RF_vol_pct=100*sf,net_mean_gap_vs_one_pp=interval(mu3-mu0,err3+err0),
                static_leverage_contribution_pp=interval(static-mu0,(w-1)*err0),
                net_timing_vs_same_mean_exposure_pp=interval(diff,uncertainty),
                gross_weight_return_covariance_pp=[100*(gross-uncertainty),100*(gross+uncertainty+boundary)],
                matched_weight_static_vol_pct=interval(w*a['vol'],(w-1)*sf),trend_vol_pct=b['vol']*100)
def report():
    v=CORE['full']
    m=recover(v['P0'],v['P3'],CORE['risk_matched_full'])
    yrs=v['P0']['years']
    return dict(full_moments=m,periods={k:decompose(r,yrs,m,k=='full') for k,r in
                [('full',v),*CORE['sub_periods'].items()]},
                note='Arithmetic percentage points under the archive financing convention. Same-mean control uses hindsight for attribution only. Algebraic bounds conditional on the archived moments. No sampling uncertainty or significance implied.')
if __name__=='__main__':print(json.dumps(report(),indent=2))
