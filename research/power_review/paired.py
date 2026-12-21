"""Prospective paired MASTER H5 snapshots, offline only. No broker or persistence."""
import hashlib
import json
import math
from datetime import date, datetime, timedelta
from itertools import groupby

SPY = 'SPY'


def require(ok, label):
    if not ok:
        raise ValueError(label)


def finite(v):
    return type(v) in (float, int) and math.isfinite(v)


def digest(record):
    raw = json.dumps(record, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return hashlib.sha256(raw.encode()).hexdigest()


def turnover(a, b):
    return math.fsum(abs(a.get(k, 0.)-b.get(k, 0.)) for k in a.keys() | b.keys())


def targets(rows, previous, band):
    """Rows are keyed by stable ID, with typed eligible, score and beta fields."""
    require(isinstance(band, bool) and SPY not in rows and
            all(isinstance(s, str) and s for s in rows), 'IDs')
    names = []
    for s, row in rows.items():
        require(type(row['eligible']) is bool and (row['score'] is None or finite(row['score']))
                and (row['beta'] is None or finite(row['beta'])), 'typed inputs')
        if row['eligible'] and row['score'] is not None:
            names.append(s)
    require(len(names) >= 30, 'coverage too low to score a pair')
    score = lambda k: rows[k]['score']
    names.sort(key=lambda k: (score(k), k))
    longs, shorts = [], []
    seen = 0
    for _, group in groupby(names, key=score):
        tied = list(group)
        pct = (seen + (len(tied)+1)/2) / len(names)
        for k in tied:
            old = previous.get(k, 0.)
            if pct > .9 or (band and old > 0 and pct > .8):
                longs.append(k)
            elif pct <= .1 or (band and old < 0 and pct <= .2):
                shorts.append(k)
        seen += len(tied)
    w = {k: .5/len(longs) for k in longs}
    w.update({k: -.5/len(shorts) for k in shorts})
    w[SPY] = -math.fsum(v * (1. if rows[k]['beta'] is None else rows[k]['beta'])
                        for k, v in w.items())
    return w


def utc(s):
    t = datetime.fromisoformat(s)
    require(t.utcoffset() == timedelta(0), 'UTC clock required')
    return t


def freeze(asof, cutoff, written, fill, tag, rows, prior, expected_ids, official,
           expected_scores, next_asof, link=None):
    """In memory only. Compare full-precision weights before returning the sidecar.

    prior is the preceding official S1 base book including its SPY hedge.
    link is the preceding paired snapshot (None on common initialization).
    """
    day = date.fromisoformat(asof)
    require(day.weekday() == 3 and utc(cutoff).date() == day and
            utc(cutoff) <= utc(written) < utc(fill) and utc(fill).date() > day, 'clock')
    require(isinstance(tag, str) and tag and len(rows) == len(expected_ids)
            and set(rows) == set(expected_ids), 'tag or universe')
    nxt = date.fromisoformat(next_asof)
    require(nxt.weekday() == 3 and nxt > utc(fill).date(), 'next scheduled decision')
    require(type(expected_scores) is int and 30 <= expected_scores <= len(rows)
            and sum(r['eligible'] and r['score'] is not None for r in rows.values())
            >= .95 * expected_scores, 'insufficient predictions')
    for w in (prior, official):
        require(SPY in w and all(finite(v) for v in w.values()), 'benchmark book')
    if link is not None:
        require(digest(link['body']) == link['sha256'] and
                link['body']['tag'] == tag and link['body']['next_asof'] == asof
                and utc(link['body']['fill']) < utc(cutoff)
                and turnover(prior, link['body']['S1']) < 1e-10, 'broken chain')
    plain = targets(rows, {}, False)
    incumbent = targets(rows, prior, True)
    require(turnover(incumbent, official) < 1e-10, 'different from official S1')
    body = dict(asof=asof, cutoff=cutoff, written=written, fill=fill, tag=tag, rows=rows,
                S0=plain, S1=incumbent, expected_scores=expected_scores, next_asof=next_asof,
                parent=link['sha256'] if link else None,
                initial=prior if not link else None,
                beta_fallbacks=sorted(k for k in rows if rows[k]['beta'] is None
                                      and (k in plain or k in incumbent)))
    raw = json.loads(json.dumps(body, allow_nan=False))
    return {'body': raw, 'sha256': digest(raw)}


def interval(start, end, returns, side_bp, carry, terminal=False):
    """Target-to-target cost convention. Net decimal return per unit NAV.

    returns must cover every held leg from start fill to end fill. carry is
    an explicit signed cost for each strategy (borrow, financing, idle cash).
    A terminal interval liquidates at the ending close instead of rebalancing.
    """
    for rec in (start, end):
        require(rec['sha256'] == digest(rec['body']), 'modified record')
    a, b = start['body'], end['body']
    require(b['parent'] == start['sha256'] and utc(a['fill']) < utc(b['fill'])
            and a['next_asof'] == b['asof'] and a['tag'] == b['tag'] and type(terminal) is bool, 'unpaired period')
    require(finite(side_bp) and side_bp >= 0 and set(carry) == {'S0','S1'}
            and all(finite(v) for v in carry.values()), 'costs')
    out = {}
    for key in ('S0', 'S1'):
        w = a[key]
        require(all(k in returns and finite(returns[k]) and returns[k] >= -1
                    for k in w if w[k]), 'missing or invalid leg')
        gross = math.fsum(v * returns[k] for k, v in w.items() if v)
        dw = turnover(w, {} if terminal else b[key])
        if a['initial'] is not None:
            dw += turnover(a['initial'], w)
        trading = dw * side_bp / 10000
        out[key] = dict(gross=gross, turnover=dw, trading=trading, carry=carry[key],
                        net=gross-trading-carry[key])
    out['saved_turnover'] = out['S0']['turnover'] - out['S1']['turnover']
    out['net_difference'] = out['S1']['net'] - out['S0']['net']
    return out


def nonstock_size(kind, weight, reference_vol, forecast_vol):
    """Dormant paired risk diagnostic for a pre-existing, independent nonstock leg."""
    require(kind in ('index_etf', 'index_future', 'crypto') and all(
        finite(x) for x in (weight, reference_vol, forecast_vol))
        and min(reference_vol, forecast_vol) > 0, 'unavailable or ineligible')
    return weight * min(1., reference_vol / forecast_vol)
