"""Fictional ticks for exercising timing, price and inventory accounting."""
from dataclasses import replace
if __package__:
    from .flow import Event, SECOND, Tape, child, required_fill
    from .opening import Snapshot, day, freeze, replay
else:
    from flow import Event, SECOND, Tape, child, required_fill
    from opening import Snapshot, day, freeze, replay

OPEN = SECOND
CUT = OPEN+301*SECOND
HIT = CUT+2*SECOND
FLAT = HIT+800_000
ORDER = 2*SECOND
NAV = 100_000


def event(t, bid, bq=100, aq=100, *, trade=0, lots=0, sign=0, delay=0, spread=1):
    return Event(0, t, t+delay, bid, bid+spread, bq, aq, trade, lots, sign)


def stream(rows, end, symbol="TOY"):
    return Tape(symbol, .01, tuple(replace(e, seq=i) for i,e in enumerate(rows)), end, end)


def snapshot(symbol="TOY", **changes):
    row = Snapshot(symbol, .01, CUT, OPEN-1, (100,)*14, (2_000_000,)*14,
                   (10_000,)*14, 10000, 10010, 9990, 10008, 20000, True, True, 0.)
    return replace(row, **changes)


def plan(**changes):
    return freeze([snapshot(**changes)], ["TOY"], OPEN, NAV, 1.)[0]


def breakout(agree=True, gap=False, trigger=True, symbol="TOY"):
    events = [event(CUT,10005),event(HIT-1_100_000,10009),
              event(HIT-100_000,10009,200,100) if agree else event(HIT-100_000,10009,100,200),
              event(HIT,10011,trade=10011 if trigger else 10010,lots=10,sign=1),
              event(HIT+20_000,10012)]
    if gap:
        events.extend([event(HIT+60_000,10002),event(HIT+80_000,9990)])
    events.append(event(FLAT,10030))
    return stream(events, FLAT+100_000, symbol)


def routing(lots=0, good_queue=True, shift=3, print_time=100_000):
    rows = [event(ORDER-1_100_000,10000),
            event(ORDER-100_000,10000,10,100) if good_queue else event(ORDER-100_000,10000,110,100)]
    if lots:
        rows.append(event(ORDER+print_time,10000,10,100,trade=10000,lots=lots,sign=-1))
    rows.append(event(ORDER+300_000,10000+shift))
    return stream(rows, ORDER+400_000)


def demo():
    def attempt(**kwargs):
        return [r.__dict__ for r in replay(plan(),breakout(**kwargs),FLAT)]
    return dict(label="Fictional tests only. Stock PnL in USD, routing savings in bp of decision notional.",
                assigned_shares=plan().qty, allowed=attempt(), refused_winner=attempt(agree=False),
                allowed_gap=attempt(gap=True),
                routes={str(n):child(routing(n),ORDER,1,5) for n in (0,12,15)},
                break_even_fill_fraction_4_saved_3_lost=required_fill(4,3))
