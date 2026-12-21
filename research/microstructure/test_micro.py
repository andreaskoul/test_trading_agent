"""Run with python3 -I -B research/microstructure/test_micro.py."""
import json
import math
from dataclasses import replace
from pathlib import Path
import random
from statistics import mean, stdev
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import evidence as ev
from flow import Defect, agrees, child, increment, pressure, required_fill
from fixtures import (CUT, FLAT, HIT, NAV, OPEN, ORDER, breakout, event, plan, routing,
                      snapshot, stream)
from opening import day, freeze, replay
from diagnostics import illustration, power, veto_attribution
from accounts import Order, StockDay, orders, stocks
from datetime import date


def change(t, i, **kwargs):
    e = list(t.events)
    e[i] = replace(e[i], **kwargs)
    return replace(t,events=tuple(e))


class Input(unittest.TestCase):
    def test_bad_tape(self):
        for fault in (dict(seq=37),dict(bid=10001),dict(bid_qty=-1),
                      dict(bid=True),dict(aggressor=1),dict(seen=0),dict(ask=0)):
            with self.subTest(fault=fault),self.assertRaises(Defect):
                change(routing(),1,**fault)

    def test_short_or_stale(self):
        t = routing()
        with self.assertRaises(Defect):
            replace(t,through_exchange=ORDER)
        with self.assertRaises(Defect):
            t.at(ORDER+500000)
        with self.assertRaises(Defect):
            t.at(ORDER,age=10)
        with self.assertRaises(Defect):
            pressure(t,ORDER-900000)

    def test_receipt_clock(self):
        t = change(routing(),1,seen=ORDER+1)
        t = stream([t.events[0],event(ORDER-500_000,10000),*t.events[1:]],t.through_seen)
        self.assertEqual(t.at(ORDER).bid_qty,100)
        self.assertEqual(t.at(ORDER,venue=True).bid_qty,10)
        self.assertFalse(agrees(t,ORDER,-1))
        self.assertTrue(agrees(t,ORDER+1,-1))

    def test_ofi_price_change(self):
        a,b = event(0,100,10,5), event(1,101,12,8)
        self.assertEqual(increment(a,b),17)
        self.assertEqual(increment(b,a),-17)
        self.assertEqual(increment(a,replace(a,bid_qty=11,ask_qty=9)),-3)
        self.assertEqual(pressure(routing(),ORDER),(-90,-90/110))

    def test_both_conditions(self):
        t = change(routing(),0,bid_qty=2)
        self.assertGreater(pressure(t,ORDER)[0],0)
        self.assertFalse(agrees(t,ORDER,-1))
        self.assertFalse(agrees(t,ORDER,1))


class Routes(unittest.TestCase):
    def test_cost_sign_and_volume(self):
        for n in range(25):
            r = child(routing(n),ORDER,1,5)
            f = min(max(n-10,0),5)
            self.assertEqual(r["passive_lots"],f)
            self.assertEqual(r["fallback_lots"],5-f)
            expected = 5*10001*1.0005-f*10000*1.0002-(5-f)*10004*1.0005
            self.assertAlmostEqual(r["gain_bp_vs_cross"],expected*10000/(5*10000.5))
            self.assertAlmostEqual(r["gain_bp_vs_cross"],
                 r["delay_only_bp_vs_cross"] + r["gain_bp_vs_delay_only"])
            self.assertAlmostEqual(r["gain_bp_vs_cross"],
                 r["always_post_bp_vs_cross"] + r["gain_bp_vs_always_post"])

    def test_route_comparison_all_orders(self):
        r = child(routing(120,good_queue=False),ORDER,1,5)
        self.assertEqual(r["immediate_lots"],5)
        self.assertEqual(r["passive_lots"],0)
        self.assertEqual(r["always_post_passive_lots"],5)
        self.assertEqual(r["gain_bp_vs_cross"],0)
        self.assertLess(r["gain_bp_vs_always_post"],0)

    def test_ack_and_cancel_race(self):
        for t,expected in [(25_000,0),(25_001,5),(260_000,5),(275_000,5),(275_001,0)]:
            v = child(routing(15,print_time=t),ORDER,1,5)
            self.assertEqual(v["passive_lots"],expected)

    def test_multiple_partial(self):
        t = routing(7)
        data = list(t.events)
        data.insert(-1,replace(data[-2],exchange=ORDER+200000,seen=ORDER+200000,lots=5))
        u = stream(data,t.through_seen)
        self.assertEqual(child(u,ORDER,1,5)["passive_lots"],2)

    def test_sell(self):
        rows = [event(ORDER-1_100_000,10000),event(ORDER-10_000,10000,100,10),
                event(ORDER+100_000,10000,100,10,trade=10001,lots=15,sign=1)]
        r = child(stream(rows,ORDER+400_000),ORDER,-1,5)
        self.assertEqual(r["passive_lots"],5)
        self.assertAlmostEqual(r["gain_bp_vs_cross"],(10001*.9998-10000*.9995)*10000/10000.5)

    def test_no_fill_on_queue_shrink(self):
        u = change(routing(1),2,trade=0,aggressor=0,lots=0,bid_qty=1)
        r = child(u,ORDER,1,5)
        self.assertEqual(r["passive_lots"],0)
        self.assertLess(r["gain_bp_vs_cross"],-3)

    def test_sign_through_and_unknown_print(self):
        with self.assertRaises(Defect):
            child(change(routing(15),2,aggressor=0),ORDER,1,5)
        r = child(change(routing(2),2,trade=9999,bid=9998,ask=9999),ORDER,1,5)
        self.assertEqual(r["passive_lots"],5)
        with self.assertRaises(Defect):
            child(change(routing(2),2,bid=9998,ask=9999),ORDER,1,5)

    def test_moved_quote(self):
        t = routing(15)
        u = stream([*t.events[:2],event(ORDER+20_000,10001),*t.events[2:]],ORDER+400_000)
        r = child(u,ORDER,1,5)
        self.assertFalse(r["posted_at_touch"])
        self.assertEqual(r["fallback_lots"],5)

    def test_no_silent_fallback(self):
        with self.assertRaises(Defect):
            child(change(routing(),-1,ask_qty=1),ORDER,1,5)
        with self.assertRaises(Defect):
            child(routing(),ORDER,1,5,ack=230_000)

    def test_fee_and_break_even(self):
        r = child(routing(15),ORDER,1,5)
        b = child(routing(15),ORDER,1,5,maker_bp=-.5)
        self.assertAlmostEqual(b["gain_bp_vs_cross"]-r["gain_bp_vs_cross"],2.5*10000/10000.5)
        self.assertAlmostEqual(required_fill(4,3),3/7)
        self.assertGreater(required_fill(4,3,5),1)
        with self.assertRaises(Defect):
            required_fill(0,0)


class Opening(unittest.TestCase):
    def test_budget_and_fixed_rank(self):
        names = ["X%02d"%i for i in range(25)]
        rows = [snapshot(s) for s in reversed(names)]
        p = freeze(rows,names,OPEN,NAV,1.)
        self.assertEqual([x.symbol for x in p],names[:20])
        self.assertTrue(all(x.qty==49 for x in p))
        self.assertLessEqual(sum((x.trigger+x.stop_dist)*x.tick*x.qty for x in p),NAV)
        self.assertEqual(freeze(rows,names,OPEN,NAV,0.),())
        with self.assertRaises(Defect):
            freeze(rows,names,OPEN,NAV,1.9)

    def test_future_trigger_cannot_resize(self):
        def run(second):
            return day([snapshot(),snapshot("TWO")],["TWO","TOY"],
                       {"TOY":breakout(),"TWO":breakout(trigger=second,symbol="TWO")},
                       OPEN,FLAT,NAV,1.)
        a,b=run(False),run(True)
        self.assertEqual(a["events"]["TOY"],b["events"]["TOY"])
        self.assertAlmostEqual(b["control"],2*a["control"])
        self.assertEqual(a["events"]["TWO"][0].state,"no_break")

    def test_data_coverage(self):
        for fault in (dict(available=CUT+1),dict(history_through=OPEN),dict(volume=-1),
                      dict(prior_first5=(0,)*14),dict(op=12000),dict(prior_ranges=(10,)*13)):
            with self.subTest(fault=fault),self.assertRaises(Defect):
                plan(**fault)
        with self.assertRaises(Defect):
            freeze([snapshot()],["TOY","MISSING"],OPEN,NAV,1.)
        with self.assertRaises(Defect):
            day([snapshot()],["TOY"],{},OPEN,FLAT,NAV,1.)

    def test_filters(self):
        for attr in (dict(close=9999,can_short=False),dict(close=10000),dict(eligible=False),
                     dict(prior_volumes=(999999,)*14),dict(prior_ranges=(50,)*14),dict(volume=9999)):
            rows = freeze([snapshot(**attr)],["TOY"],OPEN,NAV,1.)
            self.assertEqual(rows,())

    def test_short_borrow(self):
        rows=[event(CUT,9994),event(HIT-1_100_000,9990),event(HIT-100_000,9990,100,200),
              event(HIT,9988,trade=9989,lots=10,sign=-1),event(FLAT,9970)]
        t = stream(rows,FLAT+100000)
        p = plan(close=9993)
        vanilla = replay(p,t,FLAT)[1]
        paid = replay(replace(p,short_cost_bp=8.),t,FLAT)[1]
        self.assertGreater(vanilla.net,0)
        self.assertAlmostEqual(vanilla.net-paid.net, .0008*9988*.01*p.qty)
        with self.assertRaises(Defect):
            replay(p,change(t,3,bid=10010,ask=10011),FLAT)

    def test_breakout_only_cannot_confirm_itself(self):
        u = change(breakout(False),3,bid_qty=100000)
        p,c = replay(plan(),u,FLAT)
        self.assertEqual(c.state,"flow_veto")
        self.assertGreater(p.net,0)
        self.assertEqual(c.net,0.)
        d=day([snapshot()],["TOY"],{"TOY":u},OPEN,FLAT,NAV,1.)
        self.assertAlmostEqual(d["difference"],-p.net/NAV)

    def test_tied_timestamp_and_future_invariance(self):
        t = breakout(True)
        t = change(t,2,seen=HIT)
        t = stream([*t.events[:2],event(HIT-500_000,10009),*t.events[2:]],t.through_seen)
        self.assertEqual(replay(plan(),t,FLAT)[1].state,"flow_veto")
        no_stop = replay(plan(),breakout(),FLAT)[1]
        stop = replay(plan(),breakout(gap=True),FLAT)[1]
        self.assertEqual((no_stop.entry_at,no_stop.entry),(stop.entry_at,stop.entry))

    def test_entry_latency_and_fees(self):
        p,c = replay(plan(),breakout(),FLAT)
        self.assertEqual(p,c)
        self.assertEqual((p.entry,p.exit),(10013,10030))
        self.assertAlmostEqual(p.fees,49*(.007+.0002*(100.13+100.30)))
        self.assertAlmostEqual(p.net,6.022786)
        fast = replay(plan(),breakout(),FLAT,latency=10000)[0]
        self.assertEqual(fast.entry,10012)

    def test_gap_stop(self):
        p = replay(plan(),breakout(gap=True),FLAT)[0]
        self.assertEqual((p.state,p.entry,p.exit,p.exit_at),("stop",10013,9990,HIT+85000))
        self.assertAlmostEqual(p.net,-13.573294)
        self.assertLess(p.price_pnl,-plan().stop_dist*plan().tick*plan().qty)

    def test_no_made_up_fills(self):
        for t in (change(breakout(),4,ask_qty=1), change(breakout(),4,ask=10050)):
            self.assertEqual(replay(plan(),t,FLAT)[0].state,"fok_missed")
        with self.assertRaises(Defect):
            replay(plan(),change(breakout(),-1,bid_qty=1),FLAT)
        with self.assertRaises(Defect):
            replay(plan(),replace(breakout(),through_exchange=FLAT),FLAT)

    def test_early_stop_on_fill_report(self):
        t = breakout(gap=True)
        t = change(t,5,exchange=HIT+40000,seen=HIT+40000)
        p = replay(plan(),t,FLAT)[0]
        self.assertEqual((p.exit_at,p.exit),(HIT+75000,10002))


class Attribution(unittest.TestCase):
    def test_selection_cost_of_veto(self):
        events = {i:replay(plan(),t,FLAT) for i,t in enumerate((
            breakout(False),breakout(True,gap=True),breakout(trigger=False),
            change(breakout(),4,ask_qty=1)))}
        v=veto_attribution(events)
        self.assertEqual((v["attempts"],v["confirmed"],v["no_break"]),(3,2,1))
        self.assertAlmostEqual(v["random_subset_mean"],v["base"]*2/3)
        self.assertAlmostEqual(v["winners_missed"],6.022786)
        self.assertAlmostEqual(v["gain"],v["selection"]+v["thinning"])
        self.assertLess(v["selection"],0)

    def test_all_vetoed(self):
        a = veto_attribution({"A":replay(plan(),breakout(False,gap=True),FLAT)})
        self.assertGreater(a["gain"],0)
        self.assertEqual(a["selection"],0.)
        self.assertEqual(veto_attribution({})["gain"],0.)

    def test_paired_arms(self):
        a,b = replay(plan(),breakout(),FLAT)
        with self.assertRaises(Defect):
            veto_attribution({"TOY":(a,replace(b,net=b.net+.01))})

    def test_power_arithmetic(self):
        r=illustration()
        self.assertEqual(r["stock_bp_daily"]["n50_live"],13212)
        self.assertEqual(r["route_bp_daily"]["n50_live"],685)
        self.assertAlmostEqual(r["fill_if_fitted"],.52641631926)
        a=power(3,2,4,10,1,100)
        self.assertIsNone(a["n50_live"])
        self.assertEqual(a["delta"],1.5)
        b=power(3,2,6,10,1,100,from_fit=False)
        self.assertLess(b["power_both"],b["power_live"])
        self.assertEqual(b["unshrunk_for_even_odds"],6)

    def test_power_multiplicity(self):
        p=power(3,0,0,5,1.3,200,cells=2,family=2)
        self.assertEqual(p["N"],99)
        self.assertAlmostEqual(p["first_holm_level"],.1/(2*99))
        self.assertGreater(p["z"],ev.Z)
        with self.assertRaises(Defect):
            power(3,0,0,5,1.3,200,cells=1,family=2)


class Calendar(unittest.TestCase):
    a,b,c = date(2000,1,3),date(2000,1,4),date(2000,1,5)

    def test_idle_overnight_and_growth(self):
        x=stocks([self.a,self.b],[StockDay(self.a,.1,.2,0.,0.,.04),
                                 StockDay(self.b,0.,-.1,.001,0.,.07)])
        self.assertAlmostEqual(x["series"]["confirmed"]["total"],1.1*1.001-1)
        self.assertAlmostEqual(x["series"]["plain"]["max_drawdown"],-.1)
        self.assertAlmostEqual(x["series"]["vs_spy"]["relative_wealth"],1.1*1.001/(1.04*1.07)-1)
        self.assertAlmostEqual(x["series"]["vs_spy"]["mean_daily_bp"],-45)

    def test_notional_weights_and_idle(self):
        f=child(routing(15),ORDER,1,5)
        m=child(routing(0),ORDER,1,5)
        r=orders([self.a,self.b,self.c],{"f":(self.a,100.),"m":(self.c,900.)},
                 [Order("f",self.a,100.,f),Order("m",self.c,900.,m)])
        self.assertEqual(r["daily"][1],("2000-01-04",0,0,0,0))
        k="gain_bp_vs_cross"
        self.assertAlmostEqual(r["weighted_bp"][k],.1*f[k]+.9*m[k])
        self.assertLess(r["dollars"]["cross"],0.)

    def test_drop_miss(self):
        o=Order("f",self.a,100.,child(routing(15),ORDER,1,5))
        for records in [[o],[o,o],[replace(o,decision_usd=120.)]]:
            with self.assertRaises(Defect):
                orders([self.a,self.b],{"f":(self.a,100.),"m":(self.b,200.)},records)

    def test_calendar_integrity(self):
        a=StockDay(self.a,.01,.01,0.,0.,.01)
        b=replace(a,session=self.b)
        for rows in [[a],[b,a],[a,replace(b,spy_total=math.nan)],[a,replace(b,plain_trading=-1.)]]:
            with self.assertRaises(Defect):
                stocks([self.a,self.b],rows)


class Published(unittest.TestCase):
    def test_exact_inputs(self):
        r=ev.make()
        self.assertAlmostEqual(r["qqq"]["primary"]["net_naive_t"],1.2416058978)
        self.assertEqual(r["qqq"]["primary"]["naive_n_for_equal_odds"],5591)
        self.assertAlmostEqual(r["xrp_fixed_5_bp_per_turnover"]["with_2bp_fee"],-4.685087605)
        self.assertAlmostEqual(r["btc_30s_taker_bp_per_roundtrip"]["fee_break_even_per_leg"],.421)
        self.assertAlmostEqual(r["maker_paper_bp_per_roundtrip"]["stress_two_2bp_charges"],-4.29)

    def test_bad_aggregates(self):
        for args in [(25,.5,1,2),(24,.5,1,2,2),(24,.5,1,1)]:
            with self.assertRaises(ValueError):
                ev.iid_upper_bound(*args)

    def test_grid_and_archived_bound(self):
        r=ev.make()
        p=r["maker_paper_bp_per_roundtrip"]
        self.assertAlmostEqual(p["highest_grid_fee_ceiling_each"],.105)
        self.assertAlmostEqual(p["highest_grid_stress_two_2bp_charges"],-3.79)
        self.assertGreater(p["best_p_vs_naive"],.1/98)
        a=r["archived_xa2_fixed_cost_sensitivity"]
        self.assertAlmostEqual(a["net_bp_per_hour_if_4bp_saved_on_every_unit"],-1.036342411)
        self.assertGreater(a["saving_needed_for_z_at_least"],a["saving_for_zero_mean"])

    def test_ceiling(self):
        rng=random.Random(92)
        for _ in range(100):
            xs=[rng.uniform(.5,2) for _ in range(70)]+[-rng.uniform(0,1) for _ in range(30)]
            pf=sum(xs[:70])/-sum(xs[70:])
            ys=[x-rng.uniform(0,.35) for x in xs]
            upper=ev.iid_upper_bound(len(xs),.7,mean(xs),pf,mean(ys))
            self.assertLessEqual(10*mean(ys)/stdev(ys),upper+1e-10)
        self.assertAlmostEqual(ev.iid_upper_bound(4,.5,.5,2),math.sqrt(3)/3)

    def test_rebuild(self):
        self.assertEqual(json.loads(json.dumps(ev.make())),json.loads((HERE/"evidence.json").read_text()))


if __name__=="__main__":
    unittest.main()
