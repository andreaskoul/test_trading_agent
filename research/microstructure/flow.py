"""Event-time research primitives. No venue, I/O or market-data connector.

One instrument, normalized integer ticks and lots, microseconds on synchronized
clocks. Input is a complete, validated in-order stream with book snapshots after
each event. Synthetic fixtures exercise only the research logic. See DESIGN.md.
"""
from bisect import bisect_right
from dataclasses import dataclass
from math import isfinite

SECOND = 1_000_000


class Defect(ValueError):
    """Stop the whole comparison, never remove a failed day or assume a fill."""


def need(test, message):
    if not test:
        raise Defect(message)


@dataclass(frozen=True)
class Event:
    seq: int
    exchange: int
    seen: int
    bid: int
    ask: int
    bid_qty: int
    ask_qty: int
    trade: int = 0        # eligible regular last-sale print, zero on a quote
    lots: int = 0
    aggressor: int = 0    # +1 buyer, -1 seller for FIFO evidence, 0 unknown


@dataclass(frozen=True)
class Tape:
    symbol: str
    tick: float
    events: tuple
    # Feed coverage watermarks from an independent sequence/heartbeat check.
    through_exchange: int
    through_seen: int

    def __post_init__(self):
        need(isinstance(self.symbol, str) and self.symbol and type(self.tick) in (float,int)
             and isfinite(self.tick) and self.tick > 0, "instrument")
        need(isinstance(self.events, tuple) and self.events, "immutable tape")
        need(type(self.through_seen) is type(self.through_exchange) is int, "clock units")
        old = None
        for e in self.events:
            need(isinstance(e, Event) and all(type(v) is int for v in vars(e).values()), "tick schema")
            need(e.seq >= 0 and 0 <= e.exchange <= e.seen and 0 < e.bid < e.ask and
                 min(e.ask_qty, e.bid_qty) > 0, "book or clock defect")
            need((e.trade == e.lots == e.aggressor == 0) or
                 (min(e.trade, e.lots) > 0 and e.aggressor in (-1, 0, 1)), "print fields")
            if old:
                need(e.seq == old.seq + 1 and e.exchange >= old.exchange and e.seen >= old.seen,
                     "feed discontinuity or reordering")
            old = e
        need(self.through_exchange >= old.exchange and self.through_seen >= old.seen and
             self.through_seen >= self.through_exchange, "invalid coverage watermarks")
        object.__setattr__(self, "_local", tuple(e.seen for e in self.events))
        object.__setattr__(self, "_venue", tuple(e.exchange for e in self.events))

    def at(self, t, *, venue=False, age=SECOND):
        need(type(t) is int and 0 <= t <= (self.through_exchange if venue else self.through_seen),
             "clock not covered")
        times = self._venue if venue else self._local
        i = bisect_right(times, t) - 1
        need(i >= 0 and t-times[i] <= age, "missing or stale book")
        return self.events[i]

    def after(self, start, end, *, venue=False):
        need(start <= end <= (self.through_exchange if venue else self.through_seen),
             "incomplete interval")
        ts = self._venue if venue else self._local
        for i in range(bisect_right(ts, start), bisect_right(ts, end)):
            yield self.events[i]


def increment(a, b):
    """Cont, Kukanov, Stoikov best-level OFI, allowing both queues to change."""
    return ((b.bid >= a.bid)*b.bid_qty - (b.bid <= a.bid)*a.bid_qty -
            (b.ask <= a.ask)*b.ask_qty + (b.ask >= a.ask)*a.ask_qty)


def pressure(tape, decision):
    """Order-flow imbalance during (decision-1s, decision] and final queue imbalance."""
    old = tape.at(decision - SECOND)
    now = tape.at(decision)
    net = 0
    for e in tape.after(decision - SECOND, decision):
        net += increment(old, e)
        old = e
    return net, (now.bid_qty - now.ask_qty)/(now.bid_qty + now.ask_qty)


def agrees(tape, decision, side):
    need(type(side) is int and side in (-1, 1), "side")
    flow, queue = pressure(tape, decision)
    return side*flow > 0 and side*queue > 0


def cross_price(e, side, qty):
    need(type(side) is int and side in (-1, 1) and type(qty) is int and qty > 0, "quantity or side")
    need(qty <= (e.ask_qty if side == 1 else e.bid_qty), "unresolved depth")
    return e.ask if side == 1 else e.bid


def _cost(direction, px, q, fee_bp):
    # Signed quote-currency outflow. A sell is negative, either side pays a positive fee.
    return (direction + fee_bp/10000) * px * q


def child(tape, decision, side, qty, *, maker_bp=2., taker_bp=5., latency=25_000,
          wait=250_000, ack=25_000):
    """One already-required order. Compare routes along the SAME single-venue tape.

    The conditional policy posts at the last bid (buy) or ask (sell) only when
    flow and queue both oppose urgency. All routes finish the same units.
    The resting order must initially join the displayed touch. A moved touch
    rejects the post in this model and leads to a delayed aggressive fallback.
    """
    need(type(side) is int and side in (-1, 1) and type(decision) is int, "intent")
    need(all(type(i) is int and i > 0 for i in (latency, ack, wait)) and latency + ack < wait and
         all(isfinite(x) and abs(x) < 1000 for x in (maker_bp, taker_bp)), "routing assumptions")
    gate = agrees(tape, decision, -side)
    decision_book = tape.at(decision)
    limit = decision_book.bid if side == 1 else decision_book.ask
    arrival = decision + latency
    arrived = tape.at(arrival, venue=True)
    reference = cross_price(arrived, side, qty)
    immediate = _cost(side, reference, qty, taker_bp)
    cancel_at = decision + wait + latency
    fallback_at = cancel_at + ack + latency
    final = tape.at(fallback_at, venue=True)
    wait_control = _cost(side, cross_price(final, side, qty), qty, taker_bp)
    joined = limit == (arrived.bid if side == 1 else arrived.ask)
    ahead = arrived.bid_qty if side == 1 else arrived.ask_qty
    filled = 0
    if joined:
        # Count only eligible contra-side prints. No credit for cancellations.
        # The cancel is processed after all market events with its timestamp.
        for e in tape.after(arrival, cancel_at, venue=True):
            if e.trade:
                need(e.aggressor != 0, "FIFO needs signed prints")
                if e.aggressor == -side and side*(e.trade-limit) <= 0:
                    if e.trade != limit:   # strictly traded through a resting price
                        filled = qty
                    else:
                        used = min(ahead, e.lots)
                        ahead -= used
                        filled += min(qty-filled, e.lots-used)
            if filled == qty:
                break
            need((e.ask > limit if side == 1 else e.bid < limit), "cross without execution evidence")
    maker = _cost(side, limit, filled, maker_bp)
    rest = qty-filled
    posted = maker + (_cost(side, cross_price(final, side, rest), rest, taker_bp) if rest else 0)
    conditional = posted if gate else immediate
    delayed = wait_control if gate else immediate
    # Normalize by contemporaneous decision mid, not the realized execution.
    k = 10000 / (qty * (decision_book.bid+decision_book.ask)/2)
    return dict(gate=gate, posted_at_touch=gate and joined, passive_lots=filled if gate else 0,
                fallback_lots=rest if gate else 0, immediate_lots=0 if gate else qty,
                always_post_passive_lots=filled,
                gain_bp_vs_cross=(immediate-conditional)*k,
                gain_bp_vs_delay_only=(delayed-conditional)*k,
                gain_bp_vs_always_post=(posted-conditional)*k,
                always_post_bp_vs_cross=(immediate-posted)*k,
                delay_only_bp_vs_cross=(immediate-delayed)*k,
                always_delay_bp_vs_cross=(immediate-wait_control)*k)


def required_fill(saving, miss_cost, hurdle=0.):
    """Necessary average fill fraction under a two-outcome, homogeneous cost scenario."""
    need(all(isfinite(x) and x >= 0 for x in (saving, miss_cost, hurdle))
         and saving+miss_cost > 0, "costs must be nonnegative")
    return (miss_cost+hurdle)/(saving+miss_cost)
