"""One pre-specified intraday signal and its paired control. Synthetic research only."""
from dataclasses import dataclass
from math import ceil, floor, isfinite
if __package__:
    from .flow import SECOND, agrees, cross_price, need
else:
    from flow import SECOND, agrees, cross_price, need

SLOTS = 20


@dataclass(frozen=True)
class Snapshot:
    symbol: str
    tick: float                    # USD per tick
    available: int                 # latest receipt time among the inputs
    history_through: int           # previous-session cutoff, strictly before open
    prior_ranges: tuple            # 14 previous true ranges, in today's ticks
    prior_volumes: tuple           # 14 previous full-session volumes
    prior_first5: tuple            # volumes in same five minutes, prior 14 sessions
    op: int                        # first five-minute OHLC in integer ticks
    high: int
    low: int
    close: int
    volume: int
    eligible: bool                 # as of the cutoff, including corporate actions
    can_short: bool                # point-in-time borrow availability
    short_cost_bp: float           # total for this intraday borrow, in bp of entry


@dataclass(frozen=True)
class Plan:
    symbol: str
    tick: float
    side: int
    trigger: int
    stop_dist: int
    limit: int
    qty: int
    available: int
    relative_volume: float
    short_cost_bp: float


def freeze(rows, expected, session_open, nav, gross_budget):
    """Top-20 candidates at 09:35:01 ET. No position uses the final number of fills."""
    need(isfinite(nav) and nav > 0 and isfinite(gross_budget) and
         0 <= gross_budget <= 1, "standalone unlevered budget")
    need(type(session_open) is int and session_open > 0, "timestamp")
    cutoff = session_open + 301*SECOND
    rows, expected = list(rows), tuple(expected)
    need(all(isinstance(x, Snapshot) for x in rows), "input schema")
    names = [x.symbol for x in rows]
    need(len(names) == len(set(names)) == len(expected) and set(names) == set(expected)
         and all(isinstance(s, str) and s for s in names) and names, "universe coverage")
    choices = []
    for r in rows:
        need(type(r.history_through) is int and 0 <= r.history_through < session_open and
             type(r.available) is int and session_open + 300*SECOND <= r.available <= cutoff,
             "late or misdated as-of data")
        for history in (r.prior_ranges, r.prior_volumes, r.prior_first5):
            need(type(history) is tuple and len(history) == 14 and
                 all(type(v) is int and v >= 0 for v in history), "bad lookback")
        need(all(a <= v for a, v in zip(r.prior_first5, r.prior_volumes)), "volume units")
        need(type(r.tick) in (int,float) and isfinite(r.tick) and r.tick > 0
             and type(r.volume) is int and r.volume >= 0
             and all(type(v) is int for v in (r.op,r.high,r.low,r.close))
             and 0 < r.low <= min(r.op,r.close) <= max(r.op,r.close) <= r.high, "opening bar")
        need(type(r.eligible) is type(r.can_short) is bool and
             isfinite(r.short_cost_bp) and r.short_cost_bp >= 0, "eligibility or fees")
        if not r.eligible or r.op == r.close or (r.close < r.op and not r.can_short):
            continue
        need(sum(r.prior_first5) > 0, "undefined relative volume")
        rv = r.volume * 14 / sum(r.prior_first5)
        atr = sum(r.prior_ranges)/14
        if r.op*r.tick <= 5 or sum(r.prior_volumes) < 14_000_000 or atr*r.tick <= .5 or rv < 1:
            continue
        choices.append((-rv, r.symbol, r, atr))
    plans = []
    slot = nav*gross_budget/SLOTS
    for neg_rv, _, r, atr in sorted(choices)[:SLOTS]:
        direction = 1 if r.close > r.op else -1
        trigger = r.high+1 if direction == 1 else r.low-1
        d = ceil(atr/10)
        need(trigger > d, "invalid price scale")
        limit = trigger + direction*d
        qty = floor(min(slot / ((trigger+d)*r.tick), .01*slot/(d*r.tick)))
        if qty:
            plans.append(Plan(r.symbol, r.tick, direction, trigger, d, limit, qty,
                              cutoff, -neg_rv, r.short_cost_bp if direction < 0 else 0))
    return tuple(plans)


@dataclass(frozen=True)
class Result:
    state: str
    entry_at: int = 0
    exit_at: int = 0
    entry: int = 0
    exit: int = 0
    net: float = 0.
    fees: float = 0.
    price_pnl: float = 0.


def replay(plan, tape, flatten, *, latency=25_000, cost_bp=2., per_share=.0035):
    """Return (plain breakout, confirmed breakout) for a single frozen intention.

    Baseline triggers on an eligible print. Confirmation uses state at the
    preceding microsecond. The first attempt consumes the slot in both arms.
    """
    need(isinstance(plan, Plan) and (plan.symbol, plan.tick) == (tape.symbol, tape.tick),
         "wrong symbol or units")
    need(all(type(x) is int for x in (plan.side,plan.trigger,plan.stop_dist,plan.limit,
         plan.qty,plan.available)) and plan.side in (-1,1) and plan.trigger > plan.stop_dist > 0
         and plan.limit == plan.trigger + plan.side*plan.stop_dist and plan.qty > 0
         and isfinite(plan.short_cost_bp) and plan.short_cost_bp >= 0, "invalid intention")
    need(type(flatten) is int and type(latency) is int and 0 < latency < SECOND and
         flatten > plan.available + 2*latency and flatten+latency <= tape.through_exchange
         and flatten <= tape.through_seen, "clock coverage or horizon")
    need(all(isfinite(v) and v >= 0 for v in (cost_bp,per_share)), "cost units")
    s = plan.side
    tape.at(plan.available)
    for event in tape.after(plan.available, flatten-2*latency):
        if event.trade and s*(event.trade-plan.trigger) >= 0:
            when = event.seen
            break
    else:
        return Result("no_break"), Result("no_break")
    confirm = agrees(tape, when-1, s)
    entry_t = when + latency
    book = tape.at(entry_t, venue=True, age=SECOND)
    px = book.ask if s == 1 else book.bid
    displayed = book.ask_qty if s == 1 else book.bid_qty
    if s*(px-plan.limit) > 0 or displayed < plan.qty:
        return Result("fok_missed"), Result("fok_missed" if confirm else "flow_veto")
    # A better short price can exceed the reservation even with a sell limit.
    # Do not silently drop profitable fills or declare the book feasible.
    need(px <= plan.trigger+plan.stop_dist, "entry exceeds gross reservation")
    # Assume fill report received after one further latency. Act immediately
    # on the quote then available, including any intervening adverse gap.
    filled_seen = entry_t + latency
    stop = px - s*plan.stop_dist
    def breached(e):
        return s*((e.bid if s == 1 else e.ask)-stop) <= 0
    if breached(tape.at(filled_seen)):
        exit_signal = filled_seen
        stopped = True
    else:
        hit = next((e.seen for e in tape.after(filled_seen,flatten) if breached(e)), None)
        stopped = hit is not None
        exit_signal = hit if stopped else flatten
    exit_t = exit_signal + latency
    end = cross_price(tape.at(exit_t, venue=True), -s, plan.qty)
    fees = plan.qty*(2*per_share + plan.tick*((px+end)*cost_bp+px*plan.short_cost_bp)/10000)
    price = s*plan.qty*plan.tick*(end-px)
    r = Result("stop" if stopped else "time", entry_t, exit_t, px, end,
               price-fees, fees, price)
    return r, r if confirm else Result("flow_veto")


def day(rows, expected, tapes, session_open, flatten, nav, gross_budget, **kwargs):
    plans = freeze(rows, expected, session_open, nav, gross_budget)
    need(all(p.symbol in tapes for p in plans), "selected symbol missing, cannot re-rank")
    events = {p.symbol: replay(p, tapes[p.symbol], flatten, **kwargs) for p in plans}
    cash = [sum(pair[k].net for pair in events.values()) for k in (0,1)]
    return dict(control=cash[0]/nav, confirmed=cash[1]/nav,
                difference=(cash[1]-cash[0])/nav, events=events)
