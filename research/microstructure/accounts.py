"""Paired calendar accounting on supplied, normalized, already-costed comparisons.

These identities do not fetch, impute or certify the underlying valuations.
"""
from dataclasses import dataclass
from datetime import date
from math import expm1, fsum, isclose, isfinite, log1p

if __package__:
    from .flow import need
else:
    from flow import need


@dataclass(frozen=True)
class StockDay:
    session: date
    # All fields are SIMPLE decimal returns from the previous close.
    # Include collateral/cash on all days, including holidays between closes.
    confirmed_trading: float
    plain_trading: float
    confirmed_other_net: float
    plain_other_net: float
    spy_total: float


@dataclass(frozen=True)
class Order:
    uid: str
    session: date
    decision_usd: float
    routes: dict


def _calendar(sessions):
    x=tuple(sessions)
    need(x and all(type(d) is date for d in x) and tuple(sorted(set(x)))==x,
         "expected session list")
    return x


def _valid(*values):
    return all(type(v) in (float,int) and isfinite(v) for v in values)


def stocks(sessions, records):
    """Fixed common exposure comparison with compounding of each return series."""
    expected=_calendar(sessions)
    rows=tuple(records)
    need(all(isinstance(x,StockDay) for x in rows) and
         tuple(x.session for x in rows)==expected, "unpaired or incomplete sessions")
    daily=[]
    for r in rows:
        need(_valid(r.confirmed_trading, r.plain_trading, r.confirmed_other_net,
                    r.plain_other_net, r.spy_total),"missing return")
        a=r.confirmed_trading+r.confirmed_other_net
        b=r.plain_trading+r.plain_other_net
        need(min(a,b,r.spy_total)>-1, "ruin or valuation defect, preserve for review")
        daily.append((a,b,r.spy_total))
    series={}
    for label,seq in zip(("confirmed","plain","spy"),zip(*daily)):
        cum=peak=drawdown=0.
        for value in seq:
            cum += log1p(value)
            peak=max(peak,cum)
            drawdown=min(drawdown,expm1(cum-peak))
        series[label]=dict(total=expm1(cum),log_growth=cum,max_drawdown=drawdown)
    for k,label in enumerate(("plain","spy"),1):
        gap=series["confirmed"]["log_growth"]-series[label]["log_growth"]
        series["vs_"+label]=dict(mean_daily_bp=1e4*fsum(row[0]-row[k] for row in daily)/len(daily),
                                   relative_wealth=expm1(gap))
    return dict(n=len(rows),series=series,daily=tuple(daily))


def orders(sessions, expected, records):
    """Daily dollar numerators, common dollar denominator, intent-to-trade weights.

    expected maps each parent child ID to a tuple (session, required USD notional).
    The caller must independently verify weights and the order schedule.
    """
    dates=_calendar(sessions)
    names=("gain_bp_vs_cross","gain_bp_vs_delay_only","gain_bp_vs_always_post")
    daily={d:[0.,0.,0.,0.] for d in dates}
    ids=set()
    for r in records:
        need(isinstance(r,Order) and isinstance(r.uid,str) and r.uid and r.uid not in ids and
             r.session in daily and r.uid in expected and _valid(r.decision_usd) and
             r.decision_usd>0 and expected[r.uid]==(r.session,r.decision_usd),
             "unknown, duplicate or altered instruction")
        ids.add(r.uid)
        p=r.routes
        need(isinstance(p,dict) and all(k in p and _valid(p[k]) for k in names+(
             "delay_only_bp_vs_cross","always_post_bp_vs_cross")), "unresolved route")
        for diff,base in ((names[1],"delay_only_bp_vs_cross"),(names[2],"always_post_bp_vs_cross")):
            need(isclose(p[diff]+p[base],p[names[0]],abs_tol=1e-8), "route mismatch")
        out=daily[r.session]
        out[0]+=r.decision_usd
        for j,k in enumerate(names,1):
            out[j]+=r.decision_usd*p[k]/10000.
    need(ids and ids==set(expected), "missing orders or no eligible stream")
    total=fsum(one[0] for one in daily.values())
    cost={k:fsum(one[j] for one in daily.values()) for j,k in enumerate(names,1)}
    return dict(n=len(ids),volume_usd=total,dollars={k.removeprefix("gain_bp_vs_"):v for k,v in cost.items()},
                weighted_bp={k:1e4*v/total for k,v in cost.items()},
                daily=tuple((d.isoformat(),*values) for d,values in daily.items()))
