"""Signal identities in He et al., Sept 2026, eqs. 17, 19, 23 and Table 3.
Only evaluates algebra on a supplied point. No history, fees on actual fills,
execution, position sizing or claim to reproduce Table 9.
"""
from math import isfinite
import json

KAPPA=3*365
IOTA=.0001*KAPPA
GAMMA=.0005*KAPPA

def wedge(spot,perp,annual_rate):
    """Provide the applicable annual cash borrowing or supply rate as a decimal.
    Per the paper r is the financing input, not a predicted perpetual funding rate.
    """
    if not all(map(isfinite,(spot,perp,annual_rate))) or min(spot,perp)<=0:
        raise ValueError('invalid price or interest rate')
    sign=(IOTA>annual_rate)-(IOTA<annual_rate)
    return KAPPA*(perp-spot)/perp + sign*GAMMA - annual_rate

def boundary(spot_fee_bp=6.75,perp_fee_bp=1.44,spot_full_spread_bp=0.,perp_full_spread_bp=0.):
    """Approximation used for the published trading boundary, kappa * c.
    Each spread is the full effective width, with half paid on each of two fills.
    """
    vals=(spot_fee_bp,perp_fee_bp,spot_full_spread_bp,perp_full_spread_bp)
    if not all(isfinite(x) and x>=0 for x in vals):raise ValueError('costs in bp')
    return KAPPA*(2*(spot_fee_bp+perp_fee_bp)+spot_full_spread_bp+perp_full_spread_bp)*.0001

def signal(rho,threshold,previous=0):
    """Convention +1 is long spot and short perp. -1 needs shortable spot.
    First zero crossing ends a position. No reversal in the closing decision.
    """
    if previous not in (-1,0,1) or not all(map(isfinite,(rho,threshold))) or threshold<0:
        raise ValueError('bad state')
    if previous:return previous if previous*rho>0 else 0
    return (rho>threshold)-(rho < -threshold)

def examples():
    # Entirely fictional prices and cash rate. The default 16.38 bp excludes spreads.
    a=.0425
    k=boundary()
    p=(k-wedge(1.,1.,a))/KAPPA
    return dict(assumed_annual_rate=a,annualized_wedge_threshold_pp=100*k,
                rich_perp_entry_premium_bp_over_spot_fee_only=10000*p/(1-p),
                examples=[dict(spot=100,perp=f,rho=wedge(100.,f,a),from_flat=signal(wedge(100.,f,a),k))
                          for f in (99.5,100.,100.3)])
if __name__=='__main__':print(json.dumps(examples(),indent=2))
