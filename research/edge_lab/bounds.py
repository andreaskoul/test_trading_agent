"""Arithmetic on published and already-archived summaries. Does not read prices.
python3 -I bounds.py                 -> JSON on stdout
python3 -I bounds.py --csv           -> all 39 static fee bounds on stdout
Independent of the repository, brokerage and network. Python 3.9+ standard library.
"""
import csv
import json
import math
from pathlib import Path
from statistics import NormalDist
import sys
DATA=json.loads((Path(__file__).with_name('inputs.json')).read_text())
N=DATA['memo']['n']+1
Z=NormalDist().inv_cdf(1-.10/N)

def bounds(d,z=Z):
    # Units: basis points. Newey-West lag 5, turnover in [0,4], identical books at 7 and 10.
    g,u,n,s7,s10=(d[k] for k in ('g','u','n','se7','se10'))
    if not (0<u<=4 and n>5 and s7>0 and s10>0 and g>0):
        raise ValueError('bad aggregate')
    for c in (7,10):
        if not math.isclose(d['net'+str(c)],g-c*u,abs_tol=1e-8,rel_tol=0):
            raise ValueError('different cost paths or units')
    # At zero the reverse triangle inequality gives se >= floor.
    floor=(10*s7-7*s10)/3
    # More exact lower bound follows from var(T) >= (s7-s10)^2/9.
    # The upper bound follows from the HAC operator norm <= 6 and Var(T)<=mean*(4-mean).
    ceiling=math.sqrt((10*s7**2-7*s10**2)/3 + 70*6*u*(4-u)/n)
    if not 0<floor<=ceiling+1e-9:
        raise ValueError('bound does not identify a positive floor')
    # For 0<=c<=7, se(c)>=floor+c*(s10-s7)/3.
    den=u+z*(s10-s7)/3
    if den<=0:
        raise ValueError('not monotone in this bound')
    lim=(g-z*floor)/den
    if lim>=7:
        raise ValueError('threshold not excluded at c=7')
    return dict(sample=d['read'],label=d['key'],hours=d['H'],n=n,
                gross_bp=g,turnover=u,net_7bp=d['net7'],net_10bp=d['net10'],
                t_7=d['net7']/s7,t_10=d['net10']/s10,
                break_even_bp_per_side=g/u,zero_cost_t_lower=g/ceiling,
                zero_cost_t_upper=g/floor,necessary_cost_ceiling_0_to_7_bp=(lim if lim>=0 else None),
                status='possible only at or below ceiling' if lim>=0 else 'excluded for all c in [0,7]')

def external(a):
    # Equal-sized leg proxy, unchanged trades and factor residual SE. These are sensitivities only.
    v=DATA['paper'][a]
    cycles=8760*(v['active_pct']/100)/v['hours']
    fees=2*sum(DATA['paper']['fee_side_bp'])
    alpha=v['alpha_pct']*100
    alpha_se=alpha/v['t_alpha']
    room=(alpha-Z*alpha_se)/cycles
    return dict(cycles_per_year_proxy=cycles,fee_rt_paper_bp=fees,
                extra_bp_to_zero_mean=v['ann_pct']*100/cycles,
                extra_bp_to_z_alpha=room,fee_ceiling_for_z_before_extra_spread=fees+room,
                t_proxy_after_half_alpha=v['t_alpha']/2,
                pct_retained_alpha_needed_at_30_bp=100*(Z*alpha_se+cycles*(30-fees))/alpha,
                t_proxy_if_only_fee_equivalent_changes={str(cost):(alpha-cycles*(cost-fees))/alpha_se
                                                       for cost in (30,38,40,48)},
                note='Includes original effective spreads. Each cost replaces paper fees only and can include extra slippage. Unchanged turnover, alpha SE and one unit per leg per return denominator assumed.')

def power(years,ratio,design_effect=1,z=Z):
    if years<=0 or design_effect<=0:raise ValueError('bad horizon or dependence')
    return NormalDist().cdf(ratio*math.sqrt(years/design_effect)-z)

def multi(eq,rates,fx,other,common=False):
    # Positive definite block structure, using memo inputs. Each other market is its own class.
    x=DATA['memo']
    rh=sum(x['class_corr'])/len(x['class_corr'])
    k=eq+rates+fx+other
    v=k+rh*k*(k-1)
    if not common:
        for size,key in ((eq,'equity_pair'),(rates,'rate_pair'),(fx,'fx_pair')):
            v+=size*(size-1)*(x[key]-rh)
            if size>0 and 1+(size-1)*x[key]-size*rh<=0:
                raise ValueError('block PSD requires a separate check')
    gross=x['published_single']*k/math.sqrt(v)
    decayed=gross*x['ratio'][0]/x['ratio'][1]
    return dict(groups=[eq,rates,fx,other],flat_rho=common,diversification=k*k/v,
                pre_cost_SR_after_decay=decayed,power_50y=power(50,decayed),
                power_half_50y=power(50,gross*.5),
                cost_headroom_bp_at_150bp_vol=150*(decayed-Z/math.sqrt(50)))

def summary():
    c=DATA['capital']
    sp=c['critical_spread_pp']
    one=DATA['core']
    allrows=[bounds(d) for d in DATA['books']]
    if len(allrows)!=39:raise ValueError('incomplete read summaries')
    x2=[d for d in allrows if d['sample']=='xa-2']
    if any(len([d for d in x2 if d['hours']==h])!=8 for h in (1,4,24)):raise ValueError('incomplete xa-2')
    return dict(n_if_one=N,alpha=.1/N,z=Z,
                one_sided_false_positive_demo_98_independent=1-math.prod(1-.10/i for i in range(1,99)),
                new_data_net_IR_for_50pct={str(t):Z/math.sqrt(t) for t in (1,2,3,5,7.2,25,50)},
                synthetic_planning=[dict(years=t,design_effect=D,IR=IR,power=power(t,IR,D))
                                    for t in (2,3,5) for D in (1,2) for IR in (1,1.5,2)],
                estimated_95pct_half_width_for_3y_if_vol_pct_4_D2=1.96*4*math.sqrt(2/3),
                archived_cagr_gap_pp={k:100*(one[k]['P3']['cagr']-one[k]['P0']['cagr'])
                                      for k in ('full','2000on','modern')},
                E2_historical_pct_at_243bp=c['old_test'],
                E2_borrow_scenarios=[dict(annual_rate_pct=a,spread_over_discount_bill_pp=a-c['bill_discount_pct'],
                                       cushion_vs_full_sample_bp=100*(a-c['bill_discount_pct']-sp['all']),
                                       cushion_vs_2022on_bp=100*(a-c['bill_discount_pct']-sp['2022-03..2026-11']))
                                     for a in c['rate_scenarios_pct']],
                multiasset_planning=[multi(2,1,1,2,True),multi(2,1,1,2),multi(4,1,1,2,True),multi(4,1,1,2),
                                     multi(2,1,3,2),multi(7,3,2,1),multi(7,3,2,1,True)],
                xa2_max_zero_cost_t_upper_24h=max(d['zero_cost_t_upper'] for d in x2 if d['hours']==24),
                xa2_max_necessary_cost_for_1_4h=max(d['necessary_cost_ceiling_0_to_7_bp'] or 0
                                                    for d in x2 if d['hours'] in (1,4)),
                external_cost_sensitivity={s:external(s) for s in ('BTC','ETH')})

if __name__=='__main__':
    if sys.argv[1:]==['--csv']:
        rows=[bounds(d) for d in DATA['books']]
        out=csv.DictWriter(sys.stdout,fieldnames=rows[0].keys(),lineterminator='\n')
        out.writeheader()
        out.writerows(rows)
    elif not sys.argv[1:]:
        print(json.dumps(summary(),indent=2,allow_nan=False))
    else:
        sys.exit('Only --csv is supported. No market-data mode.')
