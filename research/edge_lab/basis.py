"""Event-level research primitives. No broker, network or market-data CLI.
A proposal for a separate, one-direction laboratory study. All dates in UTC milliseconds.
The main use here is synthetic verification. See DRAFT.md for missing production controls.
"""
from dataclasses import dataclass
from math import isfinite, floor
from typing import Optional

HOUR=3_600_000
YEAR=365*24*HOUR
BP=1e-4
LIMIT=168*HOUR
DELAY=250
STALE=1000
SKEW=250
class Defect(ValueError):
    pass

def require(cond,reason):
    if not cond:
        raise Defect(reason)

def positive(*values):
    return all(isfinite(x) and x>0 for x in values)

@dataclass(frozen=True)
class Quote:
    symbol:str
    leg:str
    seen:int
    bid:float
    ask:float
    bid_qty:float
    ask_qty:float
    def validate(self,t,symbol,leg):
        require(self.symbol==symbol and symbol in ('BTCUSDT','ETHUSDT') and self.leg==leg,'wrong instrument')
        require(isinstance(t,int) and isinstance(self.seen,int) and 0<=t-self.seen<=STALE,'future or stale quote')
        require(positive(self.bid,self.ask,self.bid_qty,self.ask_qty) and self.bid<self.ask,'invalid book')

@dataclass(frozen=True)
class Plan:
    symbol:str
    side:str
    when:int
    qty:float
    reason:str

@dataclass(frozen=True)
class Position:
    symbol:str
    opened:int
    units:float
    spot:float
    perp:float

@dataclass(frozen=True)
class Cost:
    spot_bp:float
    perp_bp:float
    extra_bp:float
    def __post_init__(self):
        require(all(isfinite(v) and 0<=v<100 for v in (self.spot_bp,self.perp_bp,self.extra_bp)),'cost units')
    def leg_cost(self,price,qty,leg):
        require(leg in ('spot','perp') and positive(price,qty),'fill fields')
        return price*qty*BP*(self.extra_bp+(self.spot_bp if leg=='spot' else self.perp_bp))

BASE=Cost(10,5,0)
STRESS=Cost(10,10,2)
@dataclass(frozen=True)
class Outcome:
    status:str
    position:Optional[Position]
    paired_move:float
    fees:float
    def cash_pnl(self):  # realized paired price component less current execution fees, excluding funding
        return self.paired_move-self.fees

def check_pair(t,s,p):
    s.validate(t,p.symbol,'spot')
    p.validate(t,s.symbol,'perp')
    require(abs(s.seen-p.seen)<=SKEW,'unsynchronized quote')

def decide(t,s,p,position=None,*,budget=2500.,common_step=0.001,cash_apr=.0425):
    """Only decision-time inputs. Budget is the per-leg allocation per asset.
    Entry requires the quoted premium to pay stress round-trip fees under unchanged
    prices, plus 7 days' simple cash carry on two funded legs. Funding is not forecast.
    """
    require(t%HOUR==60000,'decision must be at HH:01:00')
    check_pair(t,s,p)
    require(positive(budget,common_step) and isfinite(cash_apr) and 0<=cash_apr<1,'budget or rate')
    if position is not None:
        require(position.symbol==p.symbol and position.opened<t and positive(position.units,position.perp,position.spot),'position')
        expiry=t-position.opened>=LIMIT
        if expiry or p.ask<=s.bid:
            return Plan(p.symbol,'close',t,position.units,'timeout' if expiry else 'convergence')
        return None
    qty=floor(budget/max(p.bid,s.ask)/common_step)*common_step
    if qty<=0 or min(p.bid_qty,s.ask_qty)<qty:
        return None
    friction=2*(STRESS.leg_cost(p.bid,qty,'perp')+STRESS.leg_cost(s.ask,qty,'spot'))
    opportunity=2*budget*cash_apr*LIMIT/YEAR
    if qty*(p.bid-s.ask) <= friction+opportunity:
        return None
    return Plan(p.symbol,'open',t,qty,'premium')

def execute(plan,perp_after,spot_after,unwind_after=None,*,position=None,costs=BASE):
    """Three separate FOK proxies, priced from the last local quote at each latency.
    Only prices observable by the order's arrival can enter. No hindsight re-ranking.
    Failure to close or unwind is an unresolved exposure, never a zero-P&L round trip.
    """
    t,sym,q=plan.when,plan.symbol,plan.qty
    require(positive(q) and plan.side in ('open','close'),'bad plan')
    require((plan.side=='open')==(position is None),'unexpected position state')
    perp_after.validate(t+DELAY,sym,'perp')
    require(perp_after.seen>=t,'missing price update for perp execution')
    if position is None:
        if perp_after.bid_qty<q:
            return Outcome('first_unfilled',None,0.,0.)
        px=perp_after.bid
        fee=costs.leg_cost(px,q,'perp')
        spot_after.validate(t+2*DELAY,sym,'spot')
        require(spot_after.seen>=t+DELAY,'missing spot update after first order')
        if spot_after.ask_qty<q:
            require(unwind_after is not None,'missing emergency price')
            unwind_after.validate(t+3*DELAY,sym,'perp')
            require(unwind_after.seen>=t+2*DELAY and unwind_after.ask_qty>=q,'cannot unwind, unresolved short')
            return Outcome('emergency_unwind',None,q*(px-unwind_after.ask),
                           fee+costs.leg_cost(unwind_after.ask,q,'perp'))
        pos=Position(sym,t,q,spot_after.ask,px)
        return Outcome('opened',pos,0.,fee+costs.leg_cost(pos.spot,q,'spot'))
    require(position.symbol==sym and position.units==q and position.opened<t,'close mismatch')
    require(perp_after.ask_qty>=q,'insufficient depth to close short')
    spot_after.validate(t+2*DELAY,sym,'spot')
    require(spot_after.seen>=t+DELAY and spot_after.bid_qty>=q,'unresolved spot on close')
    gross=q*((position.perp-position.spot)-(perp_after.ask-spot_after.bid))
    fee=costs.leg_cost(perp_after.ask,q,'perp')+costs.leg_cost(spot_after.bid,q,'spot')
    return Outcome('closed',None,gross,fee)

@dataclass(frozen=True)
class Settlement:
    symbol:str
    paid_ms:int
    rate:float
    mark:float

def funding(position,closed_ms,events,expected_times):
    """Short linear perpetual. Expected times in [open,close] from an independent calendar.
    Exchange times are kept, not rounded into price bars. Never use an estimated rate.
    """
    require(closed_ms>position.opened,'time order')
    exp=tuple(expected_times)
    require(exp==tuple(sorted(set(exp))) and all(position.opened<t<closed_ms for t in exp),'bad funding schedule')
    require(len(events)==len(exp),'missing or duplicated settlement')
    total=0.
    for target,e in zip(exp,events):
        require(e.symbol==position.symbol and isinstance(e.paid_ms,int),'funding symbol or units')
        require(abs(e.paid_ms-target)<=15000 and position.opened+16000<e.paid_ms<closed_ms-16000,'ambiguous funding boundary')
        require(positive(e.mark) and isfinite(e.rate) and abs(e.rate)<1,'invalid funding')
        total+=position.units*e.mark*e.rate
    return total

def isolated_surplus(position,mark,reserve,funding_to_date,fees_to_date,maintenance_and_close):
    """Quoted in USDT. The cash spot gain is deliberately unavailable to the short.
    Caller supplies the venue-specific maintenance plus liquidation/close reserve.
    """
    require(positive(mark,reserve,maintenance_and_close) and isfinite(funding_to_date) and
            isfinite(fees_to_date) and fees_to_date>=0,'margin inputs')
    left=reserve+position.units*(position.perp-mark)+funding_to_date-fees_to_date-maintenance_and_close
    require(left>0,'short margin breached, cannot assume convergence')
    return left

def risk_budget_ok(position,gross_other,nav):
    require(positive(nav) and isfinite(gross_other) and gross_other>=0,'budget')
    return gross_other+position.units*(position.spot+position.perp)/nav<=1.9+1e-12

def cash_hurdle(committed,hours,annual_simple_rate):
    require(positive(committed,hours) and 0<=annual_simple_rate<1,'cash baseline')
    return committed*hours*annual_simple_rate/8760

def frozen_targets(scores,eligible,old_longs=(),old_shorts=()):
    """Causal alternative to E1 selection: no label, future coverage or realized return input.
    Input order is the preregistered tie-break. An absent forecast on the eligible set is a defect.
    A subsequent halt is a valuation event, not an instruction to re-rank the initial universe.
    """
    names=list(eligible)
    require(len(names)==len(set(names)) and all(k in scores and isfinite(scores[k]) for k in names),'eligible coverage')
    if len(names)<5:
        return {}
    order=sorted(names,key=lambda k:-scores[k])
    q=len(names)//5
    L=set(order[:q])|{k for i,k in enumerate(order) if i<len(order)/2 and k in old_longs}
    S=set(order[-q:])|{k for i,k in enumerate(order) if i>=len(order)/2 and k in old_shorts}
    return {k:(1/len(L) if k in L else -1/len(S)) for k in order if k in L or k in S}

def e2_targets(closes,model,scale=1/3,cap=1.9):
    """Synthetic design check for the owner proposal. Input stops at last available close.
    At most one net SPY position. No estimated cash or leverage inference from market value.
    """
    require(len(closes)>=200 and positive(*closes[-200:]),'warmup')
    require(0<=scale<=1 and cap>=1 and cap<=1.9 and all(isfinite(w) for w in model.values()),'gross inputs')
    base={'SPY':.7,'SSO':.3 if closes[-1]>sum(closes[-200:])/200 else 0.}
    def book(x):
        return {k:base.get(k,0)+x*model.get(k,0) for k in sorted(set(base)|set(model))}
    lo,hi=0.,scale
    for _ in range(60):
        m=(lo+hi)/2
        if sum(abs(v) for v in book(m).values())<=cap:
            lo=m
        else:
            hi=m
    return book(lo),lo
