"""Offline checks for the D6 handoff. No market data or trading job is run."""
import argparse
import csv
import hashlib
import io
import json
import math
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import basis as b


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def close(x, y):
    if isinstance(x, (int, float)) and type(x) is not bool and type(y) in (float, int):
        return math.isclose(x, y, rel_tol=1e-10, abs_tol=1e-12)
    if type(x) is not type(y):
        return False
    if isinstance(x, dict):
        return x.keys() == y.keys() and all(close(x[k], y[k]) for k in x)
    if isinstance(x, list):
        return len(x) == len(y) and all(close(a, b) for a, b in zip(x, y))
    return x == y


def demo(cost):
    # Fictional observations only. BTC converges after settlement, ETH needs an unwind.
    t = 60000
    t1 = t + 9 * b.HOUR
    def quote(sym, kind, when, bid, ask, qty=100):
        return b.Quote(sym + 'USDT', kind, when, bid, ask, qty, qty)
    def enter(sym, depth):
        spot = quote(sym, 'spot', t, 99.99, 100)
        perp = quote(sym, 'perp', t, 101, 101.01)
        plan = b.decide(t, spot, perp, budget=2500, common_step=1)
        check(plan and plan.qty == 24, 'size')
        return b.execute(plan, quote(sym, 'perp', t+250, 101, 101.01),
                         quote(sym, 'spot', t+500, 99.99, 100, depth),
                         quote(sym, 'perp', t+750, 101.19, 101.20), costs=cost)
    x, y = enter('BTC', 100), enter('ETH', 1)
    check(x.status == 'opened' and y.status == 'emergency_unwind', 'opening states')
    check(b.isolated_surplus(x.position, 130, 2500, 0, x.fees, 100) > 0, 'short reserve')
    when = 8*b.HOUR
    cash = b.funding(x.position, t1, [b.Settlement('BTCUSDT', when, -.0001, 103.)], [when])
    p = b.decide(t1, quote('BTC', 'spot', t1, 103, 103.01),
                 quote('BTC', 'perp', t1, 102.99, 103), x.position)
    z = b.execute(p, quote('BTC', 'perp', t1+250, 102.99, 103),
                  quote('BTC', 'spot', t1+500, 103, 103.01), position=x.position, costs=cost)
    check(z.status == 'closed' and z.position is None and y.position is None, 'leftover inventory')
    hurdle = b.cash_hurdle(10000., 9, .0425)
    net = x.cash_pnl() + y.cash_pnl() + z.cash_pnl() + cash - hurdle
    spot_fee = (cost.spot_bp + cost.extra_bp)*.0001
    perp_fee = (cost.perp_bp + cost.extra_bp)*.0001
    independent = 24*(1-.2-.0001*103 - 203*spot_fee - 406.2*perp_fee) - 425*9/8760
    check(close(net, independent), 'separate fill accounting')
    return dict(convergence=z.paired_move, failed_hedge=y.paired_move, funding=cash,
                fees=x.fees+y.fees+z.fees, cash_charge=hurdle, synthetic_net_quote_units=net)


def run(script, *args):
    return subprocess.check_output([sys.executable, '-I', '-B', str(HERE/script), *args], text=True)


def checks(archive):
    for line in (HERE/'SHA256SUMS').read_text().splitlines():
        h, name = line.split('  ')
        check(Path(name).name == name and hashlib.sha256((HERE/name).read_bytes()).hexdigest() == h,
              'file changed: '+name)
    subprocess.run([sys.executable, '-I', '-B', str(HERE/'test_lab.py')], check=True)
    for script, out in (('bounds', 'summary'), ('capacity','capacity'), ('exposure','exposure'),
                        ('financing','financing'), ('reference','reference')):
        check(close(json.loads(run(script+'.py')), json.loads((HERE/(out+'.json')).read_text())),
              'summary mismatch: '+script)
    def rows(s):
        def number(z):
            try:
                return float(z)
            except ValueError:
                return z
        return [[number(v) for v in row] for row in csv.reader(io.StringIO(s))]
    check(close(rows(run('bounds.py','--csv')), rows((HERE/'fee_bounds.csv').read_text())), 'CSV mismatch')
    a, d = demo(b.BASE), demo(b.STRESS)
    check(a['fees'] < d['fees'] and a['synthetic_net_quote_units'] > d['synthetic_net_quote_units'], 'stress')
    if archive:
        check(close(json.loads(run('reproduce.py', str(ROOT))),
                    json.loads((HERE/'synthetic_audit.json').read_text())), 'synthetic archive comparison')
    print(json.dumps(dict(status='synthetic only', archive_check=archive, base=a, stress=d), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check-archive', action='store_true', help='Requires numpy, pandas and the pinned xa files')
    checks(parser.parse_args().check_archive)
