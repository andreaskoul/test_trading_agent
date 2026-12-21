"""Synthetic fixtures only. Optional --code ROOT compares the pinned production rank function."""
import ast
import copy
import hashlib
import math
import sys
import unittest
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hedge as H
import paired as P
import power as Q
import planning
import slots

CODE = None
if len(sys.argv) >= 3 and sys.argv[1] == '--code':
    CODE = Path(sys.argv[2])
    del sys.argv[1:3]


class Guard(unittest.TestCase):
    def test_receipts(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            for name in ('lifecycle-20261210-1615.log', 'spx-20261204-0345.log',
                         'spx-20261211-0345.log.tmp', 'reconcile-20261211-0110.log'):
                (d/name).write_text('never read this', encoding='utf8')
            self.assertEqual({k:len(v) for k,v in slots.receipts(d).items()},
                             dict(lifecycle=1, spx=0, reconcile=1))

    def test_stale_green(self):
        start = '2026-12-11T03:45:00+00:00'
        h = dict(at='2026-12-15T00:00:00+00:00', jobs={
            k:dict(slot=start, started=start, status='ok', late_min=600) for k in slots.JOBS})
        h['jobs']['spx']['started'] = '2026-12-04T03:45:00+00:00'
        h['jobs']['reconcile']['status'] = 'failed'
        self.assertEqual([x['flag'] for x in slots.freshness(h).values()],
                         ['matched_start','review_status','no_current_start'])
        h['jobs']['spx']['started'] = None
        h['at'] = start
        self.assertEqual(slots.freshness(h)['spx']['flag'], 'pending')

    def test_unknown_sd(self):
        self.assertAlmostEqual(planning.unknown_sd(26)['standardized'], .85160526)
        self.assertRaises(ValueError, planning.unknown_sd, 1)

    def test_joint(self):
        a = np.random.default_rng(23).normal(size=(120, 3))
        d = Q.from_dev(a[:, 0], 350)
        hi = planning.joint_screen(a+3., 350, d['se'], draws=1999)
        self.assertEqual(hi['lower'], 1.)
        a[:, 1] -= 8.
        lo = planning.joint_screen(a+3., 350, d['se'], draws=1999)
        self.assertEqual(lo['lower'], 0.)
        self.assertRaises(ValueError, planning.joint_screen, a[:15], 350, d['se'])


class Power(unittest.TestCase):
    def test_bar_and_years(self):
        self.assertAlmostEqual(Q.zbar(), 3.0842272651)
        self.assertGreater(Q.zbar(99), Q.zbar())
        self.assertEqual([math.ceil(x) for x in Q.report()['independent_years80'].values()],
                         [62, 28, 16, 7])

    def test_inverse(self):
        for k in (13, 26, 350):
            for prob in (.5, .8):
                out = Q.design(2 * Q.mde(k, prob) + 1, 1, 4, k, 1)
                self.assertAlmostEqual(out['normal_power'], prob)

    def test_dependence(self):
        x = [v for i in range(10) for v in [0.] * 10 + [2.] * 10]
        d = Q.from_dev(x, 350)
        self.assertEqual(d['delta'], .5)
        self.assertGreater(d['D'], 2.)
        self.assertLess(d['normal_power'], Q.design(.5, d['sigma'], 1, 350)['normal_power'])

    def test_invalid(self):
        for f, args in [(Q.from_dev, ([.2]*104, 26)), (Q.mde, (0,)),
                        (Q.design, (.1, 0, 1, 10)), (Q.zbar, (0,))]:
            self.assertRaises(ValueError, f, *args)

    def test_inventory(self):
        d = dict(files={}, selected={'n': 1})
        self.assertEqual(len(Q.inventory(d)['inventory_warnings']), 3)
        d.update(files={'etf15/A.parquet': 'a'*64}, bars15_failed=[],
                 coverage={'bars15_have': 1, 'selected': 1})
        self.assertFalse(Q.inventory(d)['inventory_warnings'])
        d['files']['etf15/A.parquet'] = '??'
        self.assertRaises(ValueError, Q.inventory, d)


class Hedge(unittest.TestCase):
    def setUp(self):
        gen = np.random.default_rng(451)
        self.day = np.repeat(np.arange(63), 8)
        m = self.m = gen.normal(size=len(self.day)) * .001
        self.x = gen.normal(size=(len(m), 8))*.001 + m[:, None] * .7
        self.y = .3*m + self.x[:, 2] * 1.2 + gen.normal(size=len(m))*.00001
        self.keep = np.ones(63, bool)
        self.keep[20:24] = False

    def test_b1_asof(self):
        x = self.x[:100, :3]
        end = np.arange(100)
        t = 1. + x @ np.arange(3)
        t[51:] = 9999
        np.testing.assert_allclose(H.b1_at(x, t, end, 50), [1, 0, 1, 2], atol=1e-10)
        self.assertRaises(ValueError, H.b1_at, x, t, end, 1)

    def test_selection_and_shrinkage(self):
        b, g, _ = H.select(self.y, self.m, self.x, self.day, self.keep)
        self.assertAlmostEqual(b[2], .6, delta=.01)
        self.assertLessEqual(np.count_nonzero(b), 20)
        self.assertAlmostEqual(g[2], .7, delta=.15)
        b2 = H.select(self.y, self.m, self.x, self.day, self.keep, b)[0]
        self.assertAlmostEqual(b2[2], .9, delta=.01)

    def test_report_mask(self):
        a = H.select(self.y, self.m, self.x, self.day, self.keep)
        self.y[~self.keep[self.day]] += 1000
        b = H.select(self.y, self.m, self.x, self.day, self.keep)
        np.testing.assert_allclose(a[0], b[0])

    def test_folds(self):
        self.keep[35:42] = False
        self.assertRaises(ValueError, H.select, self.y, self.m, self.x, self.day, self.keep)
        self.assertRaises(ValueError, H.select, self.y, self.m, self.x, self.day[::-1], self.keep)
        self.assertIsNone(H._refit(np.eye(21), np.ones(21), np.ones(21)))

    def test_spy_sign(self):
        w = H.instruments(1.25, [.4, -.1], [1., .5])
        np.testing.assert_allclose(w, [-.9, -.4, .1])
        self.assertAlmostEqual(w @ np.array([1., 1., .5]), -1.25)

    def test_no_fake_breadth(self):
        def calc(n):
            return H.week([.03]*n, .01, [.04], [1]*n, [[.5]]*n, [[1.]]*n, [0.]*n, [.001]*n)
        r = calc(1)
        self.assertAlmostEqual(r['gross'], .02**2 - .005**2)
        self.assertAlmostEqual(r['net'], .02**2 - .004**2)
        self.assertAlmostEqual(r['net'], calc(500)['net'])

    def test_bad_rows(self):
        self.assertRaises(ValueError, H.week, [.01], .01, [.02], [1], [[1]], [[1]], [0], [-.001])
        self.assertRaises(ValueError, H.instruments, 1., [np.nan], [1.])


def universe():
    return {str(k): dict(score=k, eligible=True, beta=k/50) for k in range(1,101)}


def snapshot(rows, first=None, **edits):
    d, f, nxt = (7, 8, 14) if first is None else (14, 15, 21)
    day = '2027-01-%02d' % d
    prior = first['body']['S1'] if first else {'SPY': 0.}
    fields = dict(asof=day, cutoff=day+'T21:00:00+00:00', written=day+'T23:00:00+00:00',
                  fill='2027-01-%02dT21:00:00+00:00' % f, tag='fixture', rows=rows,
                  prior=prior, expected_ids=list(rows), official=P.targets(rows, prior, True),
                  expected_scores=100, next_asof='2027-01-%02d' % nxt, link=first)
    fields.update(edits)
    return P.freeze(**fields)


class Pair(unittest.TestCase):
    def setUp(self):
        self.rows = universe()
        self.a = snapshot(self.rows)
        self.rows['99']['score'] = 85.5
        self.b = snapshot(self.rows, self.a)
        self.ret = {s: .001 for s in list(self.rows) + ['SPY']}
        self.carry = dict(S0=0., S1=0.)

    def test_entry_exit(self):
        plain, held = self.b['body']['S0'], self.b['body']['S1']
        self.assertIn('99', held)
        self.assertNotIn('99', plain)
        self.assertAlmostEqual(sum(held.values()) - held['SPY'], 0.)
        self.assertEqual(self.a['body']['rows']['99']['score'], 99)

    def test_boundaries(self):
        w = P.targets(universe(), {'80': 1, '81': 1, '20': -1, '21': -1}, True)
        self.assertFalse({'80', '21', '90'} & w.keys())
        self.assertTrue({'81', '20', '91', '10'} <= w.keys())

    def test_tie(self):
        self.rows['10']['score'] = 11
        w = P.targets(self.rows, {}, False)
        self.assertNotIn('10', w)
        self.assertNotIn('11', w)

    def test_hedge_and_fallback(self):
        self.rows['1']['beta'] = None
        r = snapshot(self.rows)['body']
        self.assertEqual(r['beta_fallbacks'], ['1'])
        self.assertGreater(r['S0']['SPY'], P.targets(universe(), {}, False)['SPY'])

    def test_chain(self):
        require_error = self.assertRaises
        for changes in (dict(tag='x'), dict(official={'SPY': 0}), dict(expected_ids=['1']),
                        dict(written='2027-01-15T21:00:00+00:00'), dict(prior={'SPY': 0})):
            require_error(ValueError, snapshot, self.rows, self.a, **changes)
        skipped = snapshot(universe(), next_asof='2027-01-21')
        require_error(ValueError, snapshot, self.rows, skipped)

    def test_nan_and_coverage(self):
        self.rows['1']['score'] = math.inf
        self.assertRaises(ValueError, P.targets, self.rows, {}, True)
        for k in range(1, 7):
            self.rows[str(k)]['score'] = None
        self.assertRaises(ValueError, snapshot, self.rows)

    def test_leg_cost(self):
        self.carry['S1'] = .00001
        x = P.interval(self.a, self.b, self.ret, 5., self.carry)
        self.assertAlmostEqual(x['net_difference'], x['saved_turnover'] * .0005 - .00001)
        self.assertNotEqual(x['saved_turnover'], 0.)
        w = self.a['body']['S0']
        self.assertAlmostEqual(x['S0']['turnover'],
                               1 + abs(w['SPY']) + P.turnover(w, self.b['body']['S0']))

    def test_missing_leg_and_mutation(self):
        r = copy.copy(self.ret)
        del r['SPY']
        self.assertRaises(ValueError, P.interval, self.a, self.b, r, 5., self.carry)
        self.b['body']['S0']['1'] += .01
        self.assertRaises(ValueError, P.interval, self.a, self.b, self.ret, 5., self.carry)

    def test_closeout(self):
        z = P.interval(self.a, self.b, self.ret, 5., self.carry, terminal=True)
        self.assertAlmostEqual(z['S0']['turnover'], 2*(1+abs(self.a['body']['S0']['SPY'])))
        self.assertEqual(z['net_difference'], 0.)

    def test_size_limits(self):
        self.assertEqual(P.nonstock_size('index_etf', -.1, .2, .4), -.05)
        self.assertEqual(P.nonstock_size('crypto', .1, .4, .2), .1)
        self.assertRaises(ValueError, P.nonstock_size, 'stock', .1, .2, .4)

    @unittest.skipIf(CODE is None, 'optional pinned code snapshot')
    def test_pinned_function(self):
        import pandas as pd
        raw = (CODE / 'research/quant_trials/strategies.py').read_bytes()
        self.assertEqual(hashlib.sha1(b'blob %d\0' % len(raw) + raw).hexdigest(),
                         'cfce22a4234cf687d55a89fd087027378dedc510')
        # Isolate pure targets() and the constant assignment. Never import panel.
        tree = ast.parse(raw)
        tree.body = [f for f in tree.body if
                     (isinstance(f, ast.FunctionDef) and f.name == 'targets') or
                     (isinstance(f, ast.Assign) and 'GROSS_SIDE' in
                      [v.id for v in ast.walk(f) if isinstance(v, ast.Name)])]
        ns = dict(np=np, pd=pd)
        exec(compile(tree, 'pinned-targets', 'exec'), ns)
        gen = np.random.default_rng(20261215)
        prev = np.zeros(100)
        for _ in range(100):
            scores = gen.integers(-20, 20, 100)
            ok = gen.random(100) > .1
            rows = {str(k): dict(eligible=bool(ok[k]), score=int(scores[k]), beta=1.) for k in range(100)}
            for band in (False, True):
                w = P.targets(rows, dict(zip(rows, prev)), band)
                ref = ns['targets'](scores, ok, prev, 'S1' if band else 'S0', None, 5)
                np.testing.assert_allclose([w.get(k, 0) for k in rows], ref)
            prev = ref


if __name__ == '__main__':
    unittest.main()
