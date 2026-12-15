"""Fictional operational cases plus checks against the previously published summary."""
from pathlib import Path
import math
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ops_review as O


class Ops(unittest.TestCase):
    def setUp(self):
        def order(sym, side, n):
            return dict(symbol=sym, side=side, qty=n, filled_qty=n, status='filled')
        self.a = dict(day='2026-12-09', status='submitted', current_qty={'A':'1','B':'-3'},
                      orders=[order('A','sell',1),order('B','buy',1),order('C','buy',2)],
                      reconciled=dict(n_filled=3,n_not_filled=0))
        self.b = dict(day='2026-12-11', status='submitted', current_qty={'B':-2,'C':2})
        self.rec = dict(asof=O.DAYS[0], dry=False, expected_names=100, coverage={'master_h5': 95},
                        books={'fw_master_h5':dict(model='master_h5',strategy='S1',h=5,scale=1,
                                weights={'A':.5,'B':-.5}, w_spy=.1)})

    def test_positions(self):
        self.assertEqual(O.bridge(self.a,self.b)['matching_nonzero_positions'],2)

    def test_missing_position(self):
        del self.b['current_qty']['B']
        self.assertRaises(ValueError,O.bridge,self.a,self.b)

    def test_partial(self):
        self.a['orders'][0]['filled_qty'] = .5
        self.assertRaises(ValueError,O.bridge,self.a,self.b)

    def test_change_with_exit_and_hedge(self):
        x = O.change(({'A':.5,'B':-.5},.1), ({'C':.5,'B':-.5},-.2))
        self.assertAlmostEqual(x['turnover_x'],1.3)
        self.assertAlmostEqual(x['modeled_cost_bp'],6.5)
        self.assertEqual(set(x),{'turnover_x','modeled_cost_bp','stocks_x','spy_x'})

    def test_targets_without_scores_or_outcomes(self):
        self.assertAlmostEqual(O.target(self.rec,O.DAYS[0])[1],.1)
        self.rec['coverage']['master_h5'] = 94
        self.assertRaises(ValueError,O.target,self.rec,O.DAYS[0])

    def test_bad_hedge(self):
        self.rec['books']['fw_master_h5']['w_spy'] = math.inf
        self.assertRaises(ValueError,O.target,self.rec,O.DAYS[0])

    def test_published(self):
        r = O.prior()
        self.assertAlmostEqual(r['matched_annual_sd_bp'],149.65750,places=4)
        self.assertAlmostEqual(r['matched_NW4_long_run_sd_ann_bp'],153.30865,places=4)
        self.assertAlmostEqual(r['years_to_52bp'],33.39049,places=4)
        self.assertAlmostEqual(r['prior_book_cost_saved_bp_per_year'],71.97202,places=4)

    def test_wrong_cost_scale(self):
        wrong = dict(O.PINS['prior_input'], base_cost_pct=100)
        self.assertRaises(ValueError,O.pnl_precision_from_published,wrong)


if __name__ == '__main__':
    unittest.main()
