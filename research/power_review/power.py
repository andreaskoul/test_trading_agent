"""Prospective diagnostics. CLI reads at most an ETF *inventory*, never a return file."""
import json
import math
import re
import sys
from pathlib import Path
from statistics import NormalDist, fmean

GAUSS = NormalDist()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def zbar(n=98):
    require(type(n) is int and n >= 1, 'positive inclusive N')
    return GAUSS.inv_cdf(1 - 0.1 / n)


def mde(periods, target=.8, n=98):
    """Minimum excess over the hurdle in long-run SD units per period."""
    require(math.isfinite(periods) and periods > 0 and .5 <= target < 1, 'horizon or power')
    return (zbar(n) + GAUSS.inv_cdf(target)) / math.sqrt(periods)


def design(delta, sigma, D, periods, hurdle=0., n=98):
    """Rule 3 normal screen. delta is already haircutted. Same units throughout."""
    require(all(math.isfinite(x) for x in (delta, sigma, D, periods, hurdle))
            and min(sigma, D, periods) > 0, 'bad planning inputs')
    se = sigma * math.sqrt(D / periods)
    return dict(delta=delta, sigma=sigma, D=D, periods=periods, hurdle=hurdle,
                N=n, se=se, mde50=hurdle + zbar(n) * se,
                mde80=hurdle + mde(1, .8, n) * se, halfwidth95=GAUSS.inv_cdf(.975) * se,
                normal_power=GAUSS.cdf((delta - hurdle) / se - zbar(n)))


def from_dev(weekly, periods, n=98):
    """Only for authorized dev weekly net loss differences. No cells from confirmation."""
    x = list(weekly)
    k = len(x)
    require(k >= 52 and all(math.isfinite(v) for v in x), 'need complete weekly history')
    mu = fmean(x)
    u = [v - mu for v in x]
    g = [sum(a*b for a, b in zip(u, u[j:])) / k for j in range(14)]
    require(g[0] > 0, 'constant series')
    # Bartlett, conservative floor and lag sensitivity. No cross-section multiplier.
    D = max([1.] + [1 + 2 * sum((1-j/(lag+1)) * g[j] / g[0]
                                for j in range(1, lag+1)) for lag in (4, 13)])
    return design(mu / 2, math.sqrt(g[0] * k / (k-1)), D, periods, n=n)


def inventory(obj):
    """Diagnostic, not certification. Counts alone cannot prove PIT membership."""
    f = obj['files']
    count = obj['selected']['n']
    require(type(count) is int and count > 0 and isinstance(f, dict), 'inventory')
    require(all(re.fullmatch('[a-f0-9]{64}', sha) for sha in f.values()), 'SHA256')
    hashes = sum(bool(re.fullmatch(r'etf15/[^/]+\.parquet', path)) for path in f)
    c = obj.get('coverage') or {}
    issues = []
    if hashes != count:
        issues.append('hash count differs from acquisition shortlist')
    if 'bars15_failed' not in obj or obj['bars15_failed']:
        issues.append('absent or nonempty failure register')
    if c.get('selected') != count or c.get('bars15_have') != count:
        issues.append('missing or incomplete coverage')
    return dict(shortlist=count, etf15_hashes=hashes, inventory_warnings=issues,
                still_required='as-of eligible IDs, session masks, timestamps and hash verification')


def report():
    c = mde(1)
    return dict(N=98, alpha=.1/98, z=zbar(),
                independent_years80={str(s): (c/s)**2 for s in (.5, .75, 1., 1.5)},
                weekly_standardized_mde={str(k): [mde(k, .5), mde(k)] for k in (13,26,46,52,350)},
                max_annual_tracking_error_bp_for_1bp_per_week_26w=52/(mde(26)*math.sqrt(52)),
                paired_26w_required_annual_bp_if_TE100bp=mde(26)*math.sqrt(52)*100,
                m1_old_inputs_only=design(.43848060, 1, 1, 611/12),
                m1_years80=(c/.43848060)**2)


if __name__ == '__main__':
    out = report()
    if len(sys.argv) > 1:
        require(len(sys.argv) == 2 and Path(sys.argv[1]).name == 'AMF_MANIFEST.json', 'manifest only')
        out['manifest'] = inventory(json.loads(Path(sys.argv[1]).read_bytes()))
    print(json.dumps(out, indent=2))
