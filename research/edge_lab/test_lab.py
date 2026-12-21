"""Synthetic-only tests. No network. python3 -I test_lab.py"""
import csv
import gzip
import json
from pathlib import Path
import math
import random
import sys
import tempfile
import unittest
from dataclasses import replace
sys.path.insert(0,str(Path(__file__).resolve().parent))
import basis as b
import bounds
import quote_check
import financing
import exposure
import capacity
import reference

T=60_000
SYM='BTCUSDT'
def quote(t,leg,bid,ask,qty=100.):
    return b.Quote(SYM,leg,t,bid,ask,qty,qty)
S=quote(T,'spot',99.99,100.)
P=quote(T,'perp',101.,101.01)
def entry():
    return b.decide(T,S,P,budget=101.,common_step=1.)
def opened(costs=b.BASE):
    return b.execute(entry(),replace(P,seen=T+250),replace(S,seen=T+500),costs=costs)

class PairTest(unittest.TestCase):
    def test_premium_gate(self):
        self.assertEqual(entry().qty,1.)
        self.assertIsNone(b.decide(T,S,replace(P,bid=100.3)))
        self.assertIsNone(b.decide(T,S,replace(P,bid=99.9)))
        self.assertIsNone(b.decide(T,S,replace(P,bid_qty=0.1)))
    def test_exact_convergence_and_cost(self):
        for level in [35.,100.,157.]:
            x=opened()
            t=T+b.HOUR
            p=quote(t,'perp',level-.01,level)
            s=quote(t,'spot',level,level+.01)
            plan=b.decide(t,s,p,x.position)
            y=b.execute(plan,replace(p,seen=t+250),replace(s,seen=t+500),position=x.position)
            self.assertAlmostEqual(y.paired_move,1.)
            self.assertAlmostEqual(x.cash_pnl()+y.cash_pnl(),1.-.001*(100+level)-.0005*(101+level))
    def test_negative_basis_move_and_timeout(self):
        t=T+b.LIMIT
        p=quote(t,'perp',113.99,114.)
        s=quote(t,'spot',110.,110.01)
        x=opened()
        plan=b.decide(t,s,p,x.position)
        self.assertEqual(plan.reason,'timeout')
        y=b.execute(plan,replace(p,seen=t+250),replace(s,seen=t+500),position=x.position)
        self.assertAlmostEqual(y.paired_move,-3.)
        self.assertLess(x.cash_pnl()+y.cash_pnl(),-3.)
    def test_clock_and_units(self):
        for candidate in (replace(P,seen=T+1),replace(P,seen=T-1001),replace(P,seen=T-300),
                          replace(P,leg='spot'),replace(P,bid=0.),replace(P,bid_qty=float('nan')),
                          replace(P,symbol='ETHUSDT'),replace(P,ask=100.)):
            with self.assertRaises(b.Defect):b.decide(T,S,candidate)
        with self.assertRaises(b.Defect):b.decide(T+100,S,P)
    def test_no_peeking_at_fills(self):
        with self.assertRaises(b.Defect):b.execute(entry(),replace(P,seen=T+251),replace(S,seen=T+500))
        with self.assertRaises(b.Defect):b.execute(entry(),replace(P,seen=T+250),replace(S,seen=T+249))
    def test_first_order_unfilled(self):
        v=b.execute(entry(),replace(P,seen=T+250,bid_qty=.5),None)
        self.assertEqual((v.status,v.cash_pnl()),('first_unfilled',0.))
    def test_failed_hedge_pay_to_unwind(self):
        p=replace(P,seen=T+250)
        s=replace(S,seen=T+500,ask_qty=.01)
        u=quote(T+750,'perp',101.9,102.)
        with self.assertRaises(b.Defect):b.execute(entry(),p,s)
        with self.assertRaises(b.Defect):b.execute(entry(),p,s,replace(u,ask_qty=.5))
        v=b.execute(entry(),p,s,u)
        self.assertEqual(v.status,'emergency_unwind')
        self.assertAlmostEqual(v.cash_pnl(),-1.-.0005*203)
    def test_funding_calendar_and_sign(self):
        pos=opened().position
        end=10*b.HOUR
        sch=[8*b.HOUR]
        event=b.Settlement(SYM,sch[0]+3,.0001,110.)
        self.assertAlmostEqual(b.funding(pos,end,[event],sch),.011)
        self.assertAlmostEqual(b.funding(pos,end,[replace(event,rate=-.001)],sch),-.11)
        for events in [[],[event,event],[replace(event,paid_ms=sch[0]+20000)],[replace(event,symbol='ETHUSDT')]]:
            with self.assertRaises(b.Defect):b.funding(pos,end,events,sch)
    def test_exit_shortfall(self):
        pos=opened().position
        t=T+b.LIMIT
        x=replace(P,seen=t)
        y=replace(S,seen=t)
        plan=b.decide(t,y,x,pos)
        with self.assertRaises(b.Defect):
            b.execute(plan,replace(x,seen=t+250),replace(y,seen=t+500,bid_qty=.1),position=pos)
    def test_isolated_default_despite_paired_gain(self):
        pos=opened().position
        self.assertGreater(b.isolated_surplus(pos,150,100,0,.2,10.),0.)
        with self.assertRaises(b.Defect):b.isolated_surplus(pos,200,100,0,.2,10.)
    def test_stress_fee_and_risk(self):
        self.assertGreater(opened(b.STRESS).fees,opened().fees)
        self.assertTrue(b.risk_budget_ok(opened().position,0,500))
        self.assertFalse(b.risk_budget_ok(opened().position,1.8,500))
        self.assertAlmostEqual(b.cash_hurdle(10000.,8760,.0425),425.)
    def test_duplicate_open_rejected(self):
        with self.assertRaises(b.Defect):
            b.execute(entry(),replace(P,seen=T+250),replace(S,seen=T+500),position=opened().position)

class StockTest(unittest.TestCase):
    def test_warmup_and_strict_rule(self):
        with self.assertRaises(b.Defect):b.e2_targets([1.]*199,{})
        self.assertEqual(b.e2_targets([1.]*200,{})[0],{'SPY':.7,'SSO':0.})
        self.assertEqual(b.e2_targets([1.]*199+[2.],{})[0],{'SPY':.7,'SSO':.3})
    def test_netting_and_cap(self):
        v,k=b.e2_targets([1.]*199+[2.],{'SPY':-.3,'ABC':4.,'XYZ':-2.})
        self.assertAlmostEqual(sum(abs(w) for w in v.values()),1.9)
        self.assertAlmostEqual(v['SPY'],.7-.3*k)
        self.assertEqual(v['SSO'],.3)
    def test_target_freeze(self):
        s=dict(zip('ABCDEF',range(6,0,-1)))
        v=b.frozen_targets(s,list(s))
        self.assertEqual(v,{'A':1.,'F':-1.})
        with self.assertRaises(b.Defect):b.frozen_targets(s,list(s)+['unscored'])
    def test_hysteresis(self):
        s=dict(zip('ABCDEF',range(6,0,-1)))
        self.assertEqual(b.frozen_targets(s,list(s),['B'],['E']),{'A':.5,'B':.5,'E':-.5,'F':-.5})

def nw(x):
    n=len(x)
    mean=sum(x)/n
    e=[a-mean for a in x]
    q=sum(a*a for a in e)
    for lag in range(1,6):
        q+=2*(1-lag/6)*sum(a*c for a,c in zip(e[lag:],e))
    return mean,math.sqrt(q)/n

class Arithmetic(unittest.TestCase):
    def test_paper_identity(self):
        x=reference
        self.assertAlmostEqual(x.boundary()*100,179.361)
        self.assertAlmostEqual(x.boundary(2.25,.18)*100,53.217)
        self.assertAlmostEqual(x.wedge(1.,1.,.04),.5475-.04)
        self.assertAlmostEqual(x.wedge(1.,1.,.15),-.5475-.15)
        self.assertAlmostEqual(x.boundary(0,0,.4,.6),.1095)
        self.assertEqual([r['from_flat'] for r in x.examples()['examples']],[-1,0,1])
        self.assertEqual(x.signal(.01,x.boundary(),1),1)
        self.assertEqual(x.signal(-.01,x.boundary(),1),0)
        self.assertEqual(x.signal(-.01,x.boundary(),-1),-1)
        self.assertEqual(x.signal(0,x.boundary(),-1),0)
    def test_paired_grid(self):
        x=financing.CAPITAL['archived_grids']['core']
        for s,d in x.items():
            obs=financing.delta(x,float(s)*100)
            self.assertAlmostEqual(obs['gap_bp_year'],100*d['mean_pct_per_year'])
            self.assertAlmostEqual(obs['hac_se_bp_year'],100*d['hac_se_pct_per_year'])
        self.assertAlmostEqual(financing.crossing(x,0),1.4428962757)
        self.assertTrue(financing.delta(x,.5)['extrapolation'])
        key=max(x,key=float)
        for repl in (dict(n=4),dict(hac_se_pct_per_year=1.),dict(mean_pct_per_year=100.)):
            modified={**x,key:dict(x[key],**repl)}
            with self.assertRaises(ValueError):financing.delta(modified,2.1)
    def test_exposure_identity(self):
        from statistics import stdev,mean
        rng=random.Random(606)
        for rep in range(50):
            xs=[rng.gauss(.00031,.01) for _ in range(800)]
            fs=[.00015+.01*x+rng.gauss(0,.0001) for x in xs]
            def stats(w):
                e=[w*x-(w-1)*.01/252 for x in xs]
                return dict(vol=math.sqrt(252)*stdev([y+f for y,f in zip(e,fs)]),
                            sharpe=math.sqrt(252)*mean(e)/stdev(e),weight=round(w,3))
            c=rng.uniform(1.002,1.3)
            a=stats(1)
            m=exposure.recover(a,dict(vol=c*a['vol']),stats(c))
            self.assertAlmostEqual(m['excess_vol'],stdev(xs)*math.sqrt(252),places=8)
            self.assertAlmostEqual(m['rf_vol'],stdev(fs)*math.sqrt(252),places=7)
        r=exposure.report()['periods']
        self.assertLess(r['2000-2026']['net_timing_vs_same_mean_exposure_pp'][1],0.)
        self.assertGreater(r['full']['net_timing_vs_same_mean_exposure_pp'][0],0.)
    def test_capacity_identity(self):
        self.assertAlmostEqual(capacity.needed(20),62.5)
        for v in (0.,.0425,.1):
            x=capacity.min_premium(v)
            for dx in (-.001,.001):
                f=100.*(1+(x+dx)/10000)
                plan=b.decide(T,S,replace(P,bid=f,ask=f+.01),budget=f,common_step=1.,cash_apr=v)
                self.assertEqual(plan is not None,dx>0)
        with self.assertRaises(ValueError):capacity.needed(0)
    def test_bound_and_planted_cost(self):
        s=bounds.summary()
        self.assertAlmostEqual(s['xa2_max_zero_cost_t_upper_24h'],2.783293873)
        self.assertAlmostEqual(s['xa2_max_necessary_cost_for_1_4h'],.542217995)
        self.assertAlmostEqual(s['z'],3.084227265)
        with self.assertRaises(ValueError):bounds.bounds(dict(bounds.DATA['books'][0],net7=0))
    def test_random_hac_envelopes(self):
        rng=random.Random(3108)
        checked=0
        for rep in range(500):
            n=80
            u=[4*rng.betavariate(1.7,2.4) for _ in range(n)]
            g=[rng.gauss(3.,25.)+1.5*a for a in u]
            def sample(c):return nw([y-c*v for y,v in zip(g,u)])
            v7,s7=sample(7)
            v10,s10=sample(10)
            v,s=sample(0)
            if v<=0 or (10*s7-7*s10)/3<=0 or v7/s7>=bounds.Z:continue
            row=bounds.bounds(dict(n=n,u=sum(u)/n,g=v,se7=s7,se10=s10,net7=v7,net10=v10,H=1,read='test',key='test'))
            self.assertLessEqual(row['zero_cost_t_lower'],v/s+1e-10)
            self.assertLessEqual(v/s,row['zero_cost_t_upper']+1e-10)
            for c in [0,.5,1,2,3,4,5,6,7]:
                y,se=sample(c)
                if y/se>=bounds.Z:self.assertLessEqual(c,row['necessary_cost_ceiling_0_to_7_bp']+1e-9)
            checked+=1
        self.assertGreater(checked,400)
    def test_planning(self):
        self.assertAlmostEqual(bounds.power(50,bounds.Z/math.sqrt(50)),.5)
        self.assertLess(bounds.multi(4,1,1,2)['power_50y'],.5)
        self.assertAlmostEqual(bounds.external('BTC')['fee_rt_paper_bp'],16.38)
    def test_csv_fixture(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'toy.csv.gz'
            def write(limit):
                with gzip.open(p,'wt',newline='') as f:
                    w=csv.writer(f)
                    w.writerow('exchange symbol timestamp local_timestamp ask_amount ask_price bid_price bid_amount'.split())
                    for h in range(limit):
                        for i in range(4):
                            t=1704067200000000+h*3600000000+60000000+i*250000
                            w.writerow(['binance',SYM,t,t,3.,100.1,100.,2.])
            write(24)
            def process():return quote_check.inspect('2024-01-01','binance',SYM,p)
            self.assertEqual(process()['unsupported_ms_from_midnight'],[])
            with self.assertRaises(ValueError):quote_check.inspect('2024-01-01','binance-futures',SYM,p)
            write(23)
            self.assertEqual(len(process()['unsupported_ms_from_midnight']),4)
if __name__=='__main__':unittest.main(verbosity=2)
