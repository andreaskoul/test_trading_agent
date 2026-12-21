"""Annual capacity of two fully funded pairs. No data.
Total reserve 1. Each of the two spot notionals is 1/4 and perp units match spot.
Small price changes, no yield on idle cash, baseline and goal in annual bp of NAV.
Gain per cycle is measured per ONE leg's notional after fills, fees and net funding.
"""
from math import isfinite
import json
def needed(cycles,baseline=425.,goal=200.,legs_per_coin=2.,utilization=1.):
    if not all(isfinite(x) and x>0 for x in (cycles,legs_per_coin,utilization)) or utilization>1:
        raise ValueError('capacity units')
    return (baseline+goal)*legs_per_coin/(cycles*utilization)
def min_premium(cash=0.0425,fee_per_fill=12./10000,hold=7.):
    # Assume F>S, q=budget/F, no lot rounding. Exact entry frontier for (F-S)/S.
    # F-S > 2fee*(F+S) + 2F*cash*hold/365.
    a=2*fee_per_fill
    b=2*cash*hold/365
    if not (0<=a<1 and 0<=b<1-a):raise ValueError('rate or cost')
    return ((1+a)/(1-a-b)-1)*10000
def report():
    return dict(entry_bp_above_spot_full_size=min_premium(),
                required_net_bp_per_cycle_one_leg=[dict(trips_per_coin_year=j,
                    cash_only=needed(j,goal=0),cash_plus_2pp=needed(j),cash_plus_5pp=needed(j,goal=500),
                    cash_plus_2pp_half_size=needed(j,utilization=.5)) for j in (5,10,20,30,50,100)],
                note="Feasibility only. These frequencies, 425 bp cash, no collateral yield, full fills and same average profit per unit are assumptions. No age, volume or funding data were used.")
if __name__=='__main__':print(json.dumps(report(),indent=2))
