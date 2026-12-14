"""Book backtester for the multi-asset read M-1 (action plan, action 10).

The engine turns target weights into a daily book return, with execution lag, per-asset costs, a no-trade band,
financing and borrow fees. It holds no strategy: the signals, the volatility target and the instrument list belong
to the pre-registration (action 13) and the owner's decisions (D1-D7). Nothing here has been run on long-history
market data with a trend or carry signal.

Conventions
-----------
* ``returns``: DataFrame, dates x assets, daily simple returns. ``returns.loc[t]`` is close t-1 to close t.
* ``kinds``: per asset, ``"funded"`` (an ETF or an index level: its return includes the cash the position ties
  up) or ``"excess"`` (a futures return over bills: the position ties up no cash).
* ``rf``: Series, the daily bill return on every date of ``returns``.
* ``target``: DataFrame of target weights (fractions of NAV), indexed by **signal date**. The row for t may use data
  up to the close of t and nothing later. NaN means "no target yet".
* ``lag``: sessions from the signal close to the fill close. 0 fills at the signal close (market-on-close, as the
  exposure study did); 1 fills at the next session's close.
* ``rebalance``: the signal dates that trade: "daily", "weekly" (last session of each week), "monthly" (last
  session of each month), or a boolean Series on the dates.
* ``band``: per asset, a no-trade band in weight. At a fill an asset trades to its target only if it is more than
  ``band`` away from it.
* ``cost``: per asset, the one-way cost per unit of NAV traded (half-spread, fees and slippage).
* ``periods_per_year``: 252 for daily rows (the default), 12 for monthly rows. Annual rates (borrow spread, borrow
  fees) are divided by it, and ``ewma_vol`` annualises with it.
* Financing, per period:
  * cash = 1 - sum of funded long weights. Positive cash earns rf; negative cash pays rf + ``borrow_spread``.
  * proceeds of funded shorts earn ``rebate`` x rf (0 by default: a retail account earns nothing on them);
  * every short pays its asset's ``borrow_fee`` a year on its absolute weight.
* Weights drift with returns between fills; a fill trades from the drifted weights.
* An ETF's own fee is inside its adjusted prices. A proxy series has no fee: the data step subtracts the ETF's fee
  from the proxy before it reaches this engine.

Every input is checked first (``InputDefect``): a defect stops the run, never a guess.
"""
from dataclasses import dataclass

import numpy as np
import pandas as pd

DAYS = 252


class InputDefect(Exception):
    pass


# ------------------------------------------------------------------------------------------------------ input checks
def _per_asset(name, value, assets):
    if isinstance(value, (int, float)):
        raise InputDefect(f"{name}: give a value per asset, not one number for all")
    missing = [a for a in assets if a not in value]
    if missing:
        raise InputDefect(f"{name}: no value for {missing}")
    out = np.array([float(value[a]) for a in assets])
    if not np.all(np.isfinite(out)) or np.any(out < 0):
        raise InputDefect(f"{name}: values must be finite and not negative")
    return out


def check_inputs(returns, rf, target, kinds):
    if not isinstance(returns.index, pd.DatetimeIndex) or not returns.index.is_monotonic_increasing:
        raise InputDefect("returns: the index must be increasing dates")
    if returns.index.has_duplicates:
        raise InputDefect("returns: duplicate dates")
    if not target.index.equals(returns.index):
        raise InputDefect("target: must have exactly the dates of returns (signal dates)")
    extra = [c for c in target.columns if c not in returns.columns]
    if extra or list(target.columns) != list(returns.columns):
        raise InputDefect(f"target: columns must equal the returns columns (extra {extra})")
    bad_kind = {a: kinds.get(a) for a in returns.columns if kinds.get(a) not in ("funded", "excess")}
    if bad_kind:
        raise InputDefect(f"kinds: each asset must be 'funded' or 'excess': {bad_kind}")
    rfa = rf.reindex(returns.index)
    if rfa.isna().any():
        raise InputDefect(f"rf: missing on {int(rfa.isna().sum())} dates, first {rfa.index[rfa.isna()][0].date()}")
    vals = returns.to_numpy(dtype=float)
    finite = vals[np.isfinite(vals)]
    if np.any(finite <= -1):
        raise InputDefect("returns: a return of -100% or worse")
    if np.isinf(vals).any():
        raise InputDefect("returns: infinite value")
    t = target.to_numpy(dtype=float)
    if np.isinf(t).any():
        raise InputDefect("target: infinite value")
    return rfa.to_numpy(dtype=float)


def rebalance_dates(index, rule):
    if isinstance(rule, pd.Series):
        if not rule.index.equals(index):
            raise InputDefect("rebalance: a Series must have the dates of returns")
        return rule.to_numpy(dtype=bool)
    if rule == "daily":
        return np.ones(len(index), dtype=bool)
    if rule == "weekly":
        key = index.to_period("W")
    elif rule == "monthly":
        key = index.to_period("M")
    else:
        raise InputDefect(f"rebalance: unknown rule {rule!r}")
    last = np.r_[key[1:] != key[:-1], True]
    # the last row is a period end only if the period is complete; the final, possibly partial, period does not trade
    last[-1] = False
    return last


# ------------------------------------------------------------------------------------------------------------ engine
@dataclass
class Book:
    daily: pd.DataFrame        # ret, ret_before_cost, cost, financing, borrow, gross, net, turnover, cash
    holdings: pd.DataFrame     # weights after the fill at each close


def run(returns, rf, target, kinds, cost, band, lag=1, rebalance="daily", borrow_spread=0.01, borrow_fee=None,
        rebate=0.0, max_gross=None, periods_per_year=DAYS):
    """Simulate the book. Returns a Book. See the module docstring for every convention."""
    assets = list(returns.columns)
    rfa = check_inputs(returns, rf, target, kinds)
    if not isinstance(lag, int) or lag < 0:
        raise InputDefect("lag must be a whole number of sessions, 0 or more")
    if periods_per_year not in (DAYS, 52, 12):
        raise InputDefect("periods_per_year must be 252, 52 or 12")
    ppy = float(periods_per_year)
    c = _per_asset("cost", cost, assets)
    b = _per_asset("band", band, assets)
    fee = _per_asset("borrow_fee", borrow_fee if borrow_fee is not None else {a: 0.0 for a in assets}, assets)
    funded = np.array([kinds[a] == "funded" for a in assets])
    R = returns.to_numpy(dtype=float)
    T = target.to_numpy(dtype=float)
    reb = rebalance_dates(returns.index, rebalance)
    n, k = R.shape

    h = np.zeros(k)                       # weights held from the previous close
    started = False
    out = np.full((n, 9), np.nan)
    hold = np.full((n, k), np.nan)
    for t in range(n):
        if started:
            r = R[t]
            live = h != 0
            if np.isnan(r[live]).any():
                miss = [assets[i] for i in np.where(live & np.isnan(r))[0]]
                raise InputDefect(f"returns: missing on {returns.index[t].date()} for held assets {miss}")
            r = np.where(np.isnan(r), 0.0, r)
            cash = 1.0 - np.sum(np.maximum(h, 0.0) * funded)
            short_funded = np.sum(np.maximum(-h, 0.0) * funded)
            fin = cash * rfa[t] if cash >= 0 else cash * (rfa[t] + borrow_spread / ppy)
            fin += short_funded * rebate * rfa[t]
            borrow = np.sum(np.maximum(-h, 0.0) * fee) / ppy
            pnl = float(np.sum(h * r))
            gross_ret = pnl + fin - borrow
            # drift: each position grows with its own return, NAV with the book's
            h = h * (1.0 + r) / (1.0 + gross_ret)
        else:
            gross_ret = fin = borrow = 0.0
            cash = 1.0
        s = t - lag
        traded = 0.0
        cst = 0.0
        if s >= 0 and reb[s] and not np.isnan(T[s]).all():
            if np.isnan(T[s]).any():
                miss = [assets[i] for i in np.where(np.isnan(T[s]))[0]]
                raise InputDefect(f"target: partly missing on {returns.index[s].date()} for {miss}")
            goal = T[s].copy()
            g = np.sum(np.abs(goal))
            if max_gross is not None and g > max_gross:
                goal *= max_gross / g
            move = np.abs(goal - h) > b
            new = np.where(move, goal, h)
            dlt = np.abs(new - h)
            traded = float(np.sum(dlt))
            cst = float(np.sum(c * dlt))
            h = new
            started = True
        if started:
            out[t] = [gross_ret - cst, gross_ret, cst, fin, borrow, np.sum(np.abs(h)), np.sum(h), traded,
                      1.0 - np.sum(np.maximum(h, 0.0) * funded)]
            hold[t] = h
    cols = ["ret", "ret_before_cost", "cost", "financing", "borrow", "gross", "net", "turnover", "cash"]
    daily = pd.DataFrame(out, index=returns.index, columns=cols).dropna(how="all")
    return Book(daily=daily, holdings=pd.DataFrame(hold, index=returns.index, columns=assets).loc[daily.index])


# --------------------------------------------------------------------------------------------- past-data estimators
def ewma_vol(returns, com=60, min_periods=60, periods_per_year=DAYS):
    """Annualised volatility at each close from squared returns up to and including that close (EWMA, centre of
    mass ``com`` periods, mean taken as zero). Uses no later data."""
    return np.sqrt((returns ** 2).ewm(com=com, min_periods=min_periods).mean() * periods_per_year)


def held_contract_returns(px, held):
    """Futures returns from the contract held over each day.

    ``px``: DataFrame, dates x contract ids, settlement prices (NaN when a contract does not trade).
    ``held``: Series, dates -> the contract held from that close to the next. The return on t is the change of the
    contract held at the close of t-1, so a roll never splices two contracts' prices. A held contract without a
    price on either day is an input defect (a missed roll)."""
    if not held.index.equals(px.index):
        raise InputDefect("held: must have the dates of px")
    out = pd.Series(np.nan, index=px.index)
    for i in range(1, len(px)):
        cid = held.iloc[i - 1]
        if pd.isna(cid):
            continue
        if cid not in px.columns:
            raise InputDefect(f"held: unknown contract {cid!r}")
        p0, p1 = px[cid].iloc[i - 1], px[cid].iloc[i]
        if not (np.isfinite(p0) and np.isfinite(p1)) or p0 <= 0:
            raise InputDefect(f"missed roll: {cid} has no price on {px.index[i - 1].date()} or {px.index[i].date()}")
        out.iloc[i] = p1 / p0 - 1
    return out


# -------------------------------------------------------------------------------------------------------- statistics
def summary(ret, rf, periods_per_year=DAYS):
    """Statistics of a book return against bills, on the dates of ``ret``."""
    rfa = rf.reindex(ret.index)
    ex = ret - rfa
    wealth = (1 + ret).cumprod()
    yrs = len(ret) / periods_per_year
    return dict(cagr=float(wealth.iloc[-1] ** (1 / yrs) - 1), vol=float(ret.std() * periods_per_year ** .5),
                sharpe=float(ex.mean() / ex.std() * periods_per_year ** .5), maxdd=float((wealth / wealth.cummax() - 1).min()),
                years=round(yrs, 1), sessions=len(ret))
