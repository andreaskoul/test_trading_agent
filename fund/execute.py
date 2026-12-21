"""Desk 10 · Execution (PROTOCOL_fund.md, Amendment 3). Alpaca paper account, no LLM.

    python fund/execute.py plan        # everything except sending orders (safe any time)
    python fund/execute.py trade       # Thursday: plan, wait for the close, send, record the fills
    python fund/execute.py reconcile   # after the close: fills, slippage, broker NAV, risk halts
    python fund/execute.py filltest buy SPY 1   # one labelled order through the same send path

The fund book (book.json, committed to `fund-data` before the Thursday deadline) is
turned into whole-share targets at the account's equity and traded at the close of the
first trading day after the as-of Wednesday, the price the performance desk scores at.
Orders go out in the last minute before the close (fund/broker.py: the paper account has
no closing auction, so market-on-close orders there only partly fill). A name that flips
side is closed first and reopened once the close leg has filled; those are logged as flips.

Pre-trade rules (all logged in execution.json):
* no valid book after the deadline, a HALT file, or a book that fails sanity checks
  (gross incl. SPY > 3, any stock > 12% of NAV) -> target flat;
* longs must be tradable, shorts shortable and easy to borrow; a dropped name's beta is
  given back to the SPY hedge so the book stays beta neutral;
* gross incl. SPY is scaled down to 1.8x equity if needed (Reg T overnight limit is 2x);
* the account must be dedicated to the fund: positions not in the book are closed.
Idempotent: client_order_id = fund-<asof>-<symbol>-<leg>, and a week with an
execution.json marked submitted is never traded again.
"""

import glob
import json
import os
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

import broker
import core
from broker import ET, api
from common import MODE, P7_START, STATE, week_dir
import halt_rules as HR

def sip_close_query(syms, day):
    """Daily-bar request for the session `day` only, ending at 16:00 New York time of that session, given in UTC.
    Alpaca reads a date-only `end` as the end of that day in New York, which is still in the future at the 20:10 New
    York (01:10 UTC) reconcile, and its plan refuses SIP data newer than 15 minutes (403 "recent SIP data"). Observed
    2026-11-24 21:34 UTC: end 2026-11-24 and 2026-11-24T23:00:00Z refused; 2026-11-24T21:05:00Z answered with the
    session's bar (t = 05:00Z, the New York midnight), equal to the yfinance close. The bar's t is the session's New
    York midnight, so any end from then on includes it; the close at 16:00 is hours in the past at the reconcile."""
    d = pd.Timestamp(day).date()
    end = (pd.Timestamp(d).tz_localize("America/New_York") + pd.Timedelta(hours=16)).tz_convert("UTC")
    return (f"/v2/stocks/bars?symbols={','.join(syms)}&timeframe=1Day&feed=sip&adjustment=raw&start={d}"
            f"&end={end.strftime('%Y-%m-%dT%H:%M:%SZ')}")


def alpaca_closes(syms, day):
    """Unadjusted SIP daily-bar closes of `day` from Alpaca, beside the yfinance close used for slippage, so a gap
    between close sources shows up in reconciliation (2026-10-31, operational). Empty on any failure."""
    out = {}
    try:
        for i in range(0, len(syms), 100):
            q = sip_close_query(syms[i:i + 100], day)
            s_, r = api("GET", q, base=broker.DATA)
            if s_ != 200:                       # 2026-11-20: a 403 here left every close_alpaca empty, silently
                print(f"reconcile: Alpaca closes unavailable (HTTP {s_}: {str(r)[:120]})")
            for k, bars in ((r or {}).get("bars") or {}).items():
                for b in bars:
                    if str(pd.Timestamp(b["t"]).tz_convert("America/New_York").date()) == str(pd.Timestamp(day).date()):
                        out[k] = float(b["c"])
    except Exception as exc:
        print(f"reconcile: Alpaca closes unavailable ({exc!r})")
    return out


def session_equity(cash, qty, closes):
    """Equity at the official close of a session: cash + signed shares x the session's close. None if any held name
    has no close (then the halt falls back to the broker's own history and says so)."""
    held = {k: v for k, v in qty.items() if v}
    if any(k not in closes for k in held):
        return None
    return float(cash) + sum(v * float(closes[k]) for k, v in held.items())


HALT_FALLBACK_HAIRCUT = 0.01   # > the largest gap seen between the 01:10 UTC live mark and the close equity (+0.92%)


def halt_fallback_equity(account_equity, haircut=HALT_FALLBACK_HAIRCUT):
    """Session equity when a close is missing: the account's live (after-hours) equity less a haircut larger than its
    worst observed overstatement of the close equity (+91.8 bp on 2026-11-18, research/exec_recon). Empirically
    conservative: below the close equity on every reconcile observed 2026-10-01..11-23; not a guarantee, since a
    future gap can exceed 1%. So a fallback also sets the valuation hold (no new exposure; fund/lifecycle_rules.py
    hold_qty). Never the stale history: that is a session old."""
    return float(account_equity) * (1 - haircut)


def halt_series(hist, session, eq_session):
    """The equity series the risk halts read: the broker's daily history [(New York date, equity)] plus the session
    just closed when the broker does not serve it yet. At the 01:10 UTC reconcile the broker's history ends at the
    session before (2026-11-21: it ended at 11-19, so the halt that tripped on 11-20 was written only after 11-23 and
    the account went flat a session late, at the 11-24 close)."""
    out = [(d, float(e)) for d, e in hist if e and e > 0]
    if eq_session is not None and session is not None and (not out or out[-1][0] < session):
        out.append((session, float(eq_session)))
    return out


def halt_resume(session, halt_path, hist_path, sessions_fn, spy_fn):
    """Protocol 12 at the reconcile after `session`'s close: end the halt by the trend re-entry (fund/halt_rules.py).
    sessions_fn(start, end) -> NYSE session dates 'YYYY-MM-DD'; spy_fn(day) -> SPY's adjusted closes to `day`.
    Returns (resume record or None, notes for problems.txt). A resume appends to the history and removes the HALT file,
    so the next session's lifecycle trade invests again; a missing trend keeps the halt, loudly."""
    if session is None or not os.path.exists(halt_path) or pd.Timestamp(session) < HR.P12:
        return None, []
    try:
        halt = json.loads(open(halt_path).read())
        sessions = sessions_fn((pd.Timestamp(halt["at"]) - pd.Timedelta(days=7)).date(), session)
        trend = HR.spy_trend(spy_fn(session), session)
    except Exception as exc:                                   # never resume on a failed check
        return None, [f"re-entry check (Protocol 12) failed at the {session} close ({exc!r}); the halt stays"]
    if trend is None:
        return None, [f"re-entry check (Protocol 12): SPY's 200-session trend at the {session} close is unavailable; "
                      "the halt stays"]
    rec = HR.reentry(halt, sessions, str(session), trend)
    n = HR.flat_sessions(HR.flatten_session(halt["at"], sessions), sessions, session)
    print(f"re-entry check (Protocol 12) at the {session} close: {n} flat sessions (need {HR.FLAT_MIN}); SPY "
          f"{trend['spy']} vs its 200-session mean {trend['ma']}: {'resume' if rec else 'halt stays'}")
    if not rec:
        return None, []
    HR.append_history(hist_path, rec)
    os.remove(halt_path)
    return rec, [f"RESUMED (Protocol 12): {n} flat sessions and SPY {trend['spy']} above its 200-session mean "
                 f"{trend['ma']} at the {session} close; the halt is lifted and the next session's trade invests again"]


def trading_sessions(start, end):
    s_, cal = api("GET", f"/v2/calendar?start={start}&end={pd.Timestamp(end).date()}")
    if s_ != 200:
        raise RuntimeError(f"calendar HTTP {s_}")
    return [c["date"] for c in cal]


def spy_closes(day):
    s_, r = api("GET", HR.spy_bars_query(day), base=broker.DATA)
    if s_ != 200:
        raise RuntimeError(f"SPY bars HTTP {s_}: {str(r)[:120]}")
    bars = ((r or {}).get("bars") or {}).get("SPY") or []
    return pd.Series([float(b["c"]) for b in bars],
                     index=[str(pd.Timestamp(b["t"]).tz_convert("America/New_York").date()) for b in bars])


mode = sys.argv[1]
assert mode in ("plan", "trade", "reconcile", "filltest"), mode
GROSS_MAX, NAME_MAX, BOOK_GROSS_MAX = 1.8, 0.12, 3.0
HALT_DD, HALT_WEEK = 0.10, 0.05
EXEC = os.path.join(STATE, MODE, "execution")
HALT = os.path.join(STATE, MODE, "HALT")
os.makedirs(EXEC, exist_ok=True)
if os.path.exists(os.path.join(EXEC, "problems.txt")):
    os.remove(os.path.join(EXEC, "problems.txt"))              # only this run's problems reach the alert

if mode == "filltest":                              # python fund/execute.py filltest buy|sell SYMBOL QTY
    side, sym, qty = sys.argv[2], sys.argv[3].upper(), int(sys.argv[4])
    assert side in ("buy", "sell") and qty > 0
    clock = broker.Clock()
    if not clock.is_open:
        raise SystemExit("filltest: the market is closed today")
    close_at = clock.next_close.timestamp()
    day = datetime.fromtimestamp(close_at, ET).date()
    o = {"symbol": sym, "leg": "test", "side": side, "qty": qty, "client_order_id": f"fund-test-{day:%Y%m%d}-{sym}-{side}"}
    print(f"pipeline test: {side} {qty} {sym} before the {datetime.fromtimestamp(close_at, ET):%H:%M} ET close", flush=True)
    broker.send([o], close_at, clock)
    tp = os.path.join(EXEC, "tests.csv")
    T = pd.read_csv(tp, dtype={"day": str}) if os.path.exists(tp) else pd.DataFrame()
    row = {"day": str(day), "symbol": sym, "side": side, "qty": qty, "status": o["status"], "filled_qty": o["filled_qty"],
           "fill": o["fill_price"], "ids": " ".join(o["ids"]), "client_order_id": o["client_order_id"],
           "close": np.nan, "slip_bp": np.nan}
    T = pd.concat([T[(T.get("client_order_id", pd.Series(dtype=str)) != o["client_order_id"])] if len(T) else T, pd.DataFrame([row])])
    T.to_csv(tp, index=False)
    print(f"pipeline test: {o['status']}, {o['filled_qty']:g}/{qty} filled at {o['fill_price']}")
    if o["status"] != "filled":
        open(os.path.join(EXEC, "problems.txt"), "w").write(f"pipeline test {day}: {o['status']} ({o['filled_qty']:g}/{qty})\n")
        sys.exit(1)
    sys.exit(0)


now_et = datetime.now(ET)
today = now_et.date()
if os.environ.get("FUND_ASOF"):
    asof = pd.Timestamp(os.environ["FUND_ASOF"])
else:
    asof = pd.Timestamp(today - timedelta(days=(today.weekday() - 2) % 7 or 7))   # latest Wednesday before today
st, cal = api("GET", f"/v2/calendar?start={(asof + pd.Timedelta(days=1)).date()}&end={(asof + pd.Timedelta(days=10)).date()}")
assert st == 200 and cal, f"calendar unavailable: {st} {cal}"
exec_day = pd.Timestamp(cal[0]["date"]).date()
close_et = datetime.combine(exec_day, datetime.strptime(cal[0]["close"], "%H:%M").time(), ET)
wd = week_dir(asof)
out_p = os.path.join(wd, "execution.json")
problems = []

# ------------------------------------------------------------------ reconcile
if mode == "reconcile":
    import yfinance as yf
    done = []
    # every order-bearing record: the weekly execution and each daily review (Amendment 5)
    recs = [(p, "execution") for p in glob.glob(os.path.join(STATE, MODE, "20*", "execution.json"))]
    recs += [(p, "review") for p in glob.glob(os.path.join(STATE, MODE, "20*", "reviews", "*.json")) if not p.endswith(".plan.json")]
    recs += [(p, "lifecycle") for p in glob.glob(os.path.join(STATE, MODE, "lifecycle", "live", "*.json")) if not p.endswith(".plan.json")]
    for p, kind in sorted(recs):
        ex = json.load(open(p))
        if ex.get("status") != "submitted" or ex.get("reconciled"):
            continue
        dstr = ex["exec_day"] if kind == "execution" else ex["day"]
        day = pd.Timestamp(dstr)
        if datetime.now(ET) < datetime.combine(day.date(), datetime.strptime(ex.get("close_et", "16:00"), "%H:%M").time(), ET) + timedelta(minutes=45):
            continue
        rows = []
        for o in ex["orders"]:
            ids = o.get("ids") or ([o["id"]] if o.get("id") else [])         # every attempt (broker.send)
            q, fpx, last = broker.fills(ids)
            rows.append({"symbol": o["symbol"], "leg": o["leg"], "side": o["side"], "qty": o["qty"],
                         "status": broker.fill_status(o["qty"], q, bool(ids)), "filled_qty": q,
                         "fill_ratio": q / o["qty"] if o["qty"] else np.nan,
                         "fill": fpx if fpx is not None else np.nan, "filled_at": last})
        F = pd.DataFrame(rows)
        if len(F):
            syms = sorted(F["symbol"].unique())
            px = yf.download([s.replace(".", "-") for s in syms], start=day, end=day + pd.Timedelta(days=1),
                             progress=False, auto_adjust=False)["Close"]
            px = px if isinstance(px, pd.DataFrame) else px.to_frame(syms[0].replace(".", "-"))
            close = px.rename(columns=lambda c: c.replace("-", ".")).iloc[-1] if len(px) else pd.Series(dtype=float)
            F["close"] = F["symbol"].map(close)
            F["slip_bp"] = np.where(F["side"] == "buy", 1, -1) * (F["fill"] / F["close"] - 1) * 1e4   # + = worse than the close
            F["close_alpaca"] = F["symbol"].map(alpaca_closes(syms, day))   # the second close source, compared only
        F.insert(0, "asof", ex["asof"]); F.insert(1, "exec_day", dstr); F.insert(2, "source", kind)
        fp = os.path.join(EXEC, "fills.csv")
        old = pd.read_csv(fp, dtype={"asof": str, "exec_day": str}) if os.path.exists(fp) else pd.DataFrame({"asof": [], "exec_day": []})
        if "source" not in old:
            old["source"] = "execution"
        keep = ~((old["asof"] == ex["asof"]) & (old["exec_day"] == dstr) & (old["source"] == kind))
        pd.concat([old[keep], F]).sort_values(["asof", "exec_day"]).to_csv(fp, index=False)
        s_, acct = api("GET", "/v2/account")
        s_, pos = api("GET", "/v2/positions")
        eq = float(acct["equity"])
        real = {p_["symbol"]: float(p_["market_value"]) / eq for p_ in (pos or [])}
        tgt = ex["target_weights"]
        track = sum(abs(real.get(k, 0) - tgt.get(k, 0)) for k in set(real) | set(tgt))
        cls = F[F["leg"] != "flatten"] if len(F) else F
        ex["reconciled"] = {"at": datetime.utcnow().isoformat(timespec="seconds"), "equity": eq,
                            "n_orders": int(len(F)), "n_filled": int((F["status"] == "filled").sum()) if len(F) else 0,
                            "n_not_filled": int((F["status"] != "filled").sum()) if len(F) else 0,
                            "median_abs_slip_bp_close": float(cls["slip_bp"].abs().median()) if len(cls) and cls["slip_bp"].notna().any() else None,
                            "tracking_gross": track}
        json.dump(ex, open(p, "w"), indent=1, default=str)
        done.append(f"{kind} {ex['asof']} {dstr}")
        if ex["reconciled"]["n_not_filled"]:
            problems.append(f"{kind} {dstr}: {ex['reconciled']['n_not_filled']} orders not filled")
        print(f"reconciled {kind} {dstr}: {ex['reconciled']}")
    # labelled pipeline tests (filltest): official close and slippage once the day has closed
    tp = os.path.join(EXEC, "tests.csv")
    if os.path.exists(tp):
        T = pd.read_csv(tp, dtype={"day": str})
        # a test day is done 45 minutes after its close (the reconcile runs at 21:10 ET on the same date)
        done_ = pd.to_datetime(T["day"]) + pd.Timedelta(hours=16, minutes=45) <= pd.Timestamp(datetime.now(ET).replace(tzinfo=None))
        todo = T["close"].isna() & T["fill"].notna() & done_
        for i in T.index[todo]:
            px = yf.download(T.at[i, "symbol"].replace(".", "-"), start=T.at[i, "day"],
                             end=pd.Timestamp(T.at[i, "day"]) + pd.Timedelta(days=1), progress=False, auto_adjust=False)["Close"]
            if len(px):
                T.at[i, "close"] = float(np.ravel(px.to_numpy())[-1])
                T.at[i, "slip_bp"] = (1 if T.at[i, "side"] == "buy" else -1) * (T.at[i, "fill"] / T.at[i, "close"] - 1) * 1e4
                print(f"pipeline test {T.at[i, 'day']} {T.at[i, 'side']} {T.at[i, 'symbol']}: {T.at[i, 'status']}, "
                      f"fill {T.at[i, 'fill']:.2f} vs close {T.at[i, 'close']:.2f} = {T.at[i, 'slip_bp']:+.1f} bp")
                if T.at[i, "status"] != "filled" or abs(T.at[i, "slip_bp"]) > 10:
                    problems.append(f"pipeline test {T.at[i, 'day']}: {T.at[i, 'status']}, slippage {T.at[i, 'slip_bp']:+.1f} bp (limit 10)")
        T.to_csv(tp, index=False)
    # cash activity (dividends paid or received, fees, interest): the part of broker P&L that
    # price returns leave out
    s_, act = api("GET", "/v2/account/activities?activity_types=DIV,DIVCGL,DIVCGS,DIVNRA,DIVROC,DIVTXEX,FEE,INT,PTC&page_size=100")
    if s_ == 200 and act:
        A = pd.DataFrame([{"date": a.get("date") or (a.get("transaction_time") or "")[:10], "type": a.get("activity_type"),
                           "symbol": a.get("symbol"), "qty": a.get("qty"), "per_share": a.get("per_share_amount"),
                           "amount": float(a.get("net_amount") or 0), "id": a.get("id")} for a in act])
        ap = os.path.join(EXEC, "activities.csv")
        old = pd.read_csv(ap, dtype=str) if os.path.exists(ap) else pd.DataFrame(columns=A.columns)
        pd.concat([old, A.astype(str)]).drop_duplicates("id").sort_values("date").to_csv(ap, index=False)
    # broker equity curve and the risk halts (drawdown from peak, one-week loss)
    s_, ph = api("GET", "/v2/account/portfolio/history?period=1A&timeframe=1D")
    if s_ == 200 and ph and ph.get("equity"):
        # New York dates: the UTC date of Alpaca's 20:00 New York stamp labelled every session one day late (to 2026-12-07)
        N = pd.DataFrame({"date": core.history_dates(ph["timestamp"]), "equity": ph["equity"]}).dropna()
        N = N[N["equity"] > 0]
        N.to_csv(os.path.join(EXEC, "nav.csv"), index=False)
        # the session just closed (calendar), valued at its official close, if the broker has not served it yet
        now_et = datetime.now(ET)
        s_c, cal = api("GET", f"/v2/calendar?start={(now_et - timedelta(days=10)).date()}&end={now_et.date()}")
        closed = [pd.Timestamp(c["date"]).date() for c in (cal or []) if s_c == 200 and datetime.combine(
            pd.Timestamp(c["date"]).date(), datetime.strptime(c["close"], "%H:%M").time(), ET) + timedelta(minutes=45) <= now_et]
        session = closed[-1] if closed else None
        hist = list(zip(core.history_dates(ph["timestamp"]), ph["equity"]))
        eq_s, src = None, "broker history"
        if session is not None and (not hist or hist[-1][0] < session):
            qty = broker.positions()
            acct = broker.account()
            eq_s = session_equity(acct["cash"], qty, alpaca_closes(sorted(k for k, v in qty.items() if v), session))
            src = "broker history + session close"
            if eq_s is None:                       # conservative: the live mark less more than its worst observed gap
                eq_s = halt_fallback_equity(acct["equity"])
                src = f"broker history + account equity less {HALT_FALLBACK_HAIRCUT:.0%} (session close unavailable)"
                problems.append(f"halt: equity at the {session} close unavailable (a held name has no SIP close); "
                                f"the halt used the account's live equity less {HALT_FALLBACK_HAIRCUT:.0%}; valuation hold set (no new exposure)")
        hold_p = os.path.join(STATE, MODE, "VALUATION_HOLD")
        if src.startswith("broker history + account equity"):      # the session could not be valued at its close
            # the hold governs submissions only. Fund orders are market/day and expire at the close, hours before this
            # reconcile, but an order placed outside the fund (or a GTC order) could still fill: list them, loudly.
            s_o, live = api("GET", "/v2/orders?status=open&limit=500")
            live = [{"symbol": x.get("symbol"), "side": x.get("side"), "qty": x.get("qty"), "tif": x.get("time_in_force"),
                     "client_order_id": x.get("client_order_id")} for x in (live if s_o == 200 and isinstance(live, list) else [])]
            open(hold_p, "w").write(json.dumps({"at": datetime.utcnow().isoformat(timespec="seconds"), "session": str(session),
                                                "reason": "a held name has no SIP close", "open_orders": live,
                                                "open_orders_status": s_o}) + "\n")
            if s_o != 200 or live:
                problems.append(f"valuation hold: {len(live)} order(s) open at the broker (HTTP {s_o}); the hold cannot stop "
                                "an accepted order from filling: review or cancel by hand")
        elif os.path.exists(hold_p) and (eq_s is not None or (hist and session is not None and hist[-1][0] >= session)):
            os.remove(hold_p)                                       # valued again at the close (or served by the broker)
        H = halt_series(hist, session, eq_s)
        # Protocol 12: the halt ends by the trend re-entry; afterwards the halts read only the sessions after it
        hist_p = os.path.join(EXEC, "halt_history.json")
        resumed, notes = halt_resume(session, HALT, hist_p, trading_sessions, spy_closes)
        problems.extend(notes)
        H = HR.halt_window(H, HR.load_history(hist_p))
        if len(H) > 1:
            e = np.array([x for _, x in H])
            dd = 1 - e[-1] / e.max()
            wk = e[-1] / e[max(0, len(e) - 6)] - 1                     # ~5 trading days
            print(f"halt series to {H[-1][0]} ({src}): NAV {e[-1]:,.0f}, drawdown from peak {dd:.1%}, last 5 sessions {wk:+.1%}")
            if (dd >= HALT_DD or wk <= -HALT_WEEK) and not os.path.exists(HALT):
                open(HALT, "w").write(json.dumps({"at": datetime.utcnow().isoformat(timespec="seconds"),
                                                  "drawdown": dd, "week": wk, "session": str(H[-1][0]),
                                                  "source": src}) + "\n")
                problems.append(f"HALT: drawdown {dd:.1%}, week {wk:+.1%}. The next execution goes flat until the trend "
                                "re-entry (Protocol 12: 5 flat sessions and SPY above its 200-session mean) or a resume by hand.")
    print("reconcile:", done or "nothing to reconcile")
    if problems:
        open(os.path.join(EXEC, "problems.txt"), "w").write("\n".join(problems) + "\n")
        raise SystemExit("; ".join(problems))
    sys.exit(0)

# ------------------------------------------------------------------ plan / trade
clock = broker.Clock()
close_at = close_et.timestamp()
lead = broker.PREPARE_AT + 30
if mode == "trade":
    if pd.Timestamp(today) >= P7_START:
        print(f"Protocol 7 from {P7_START.date()}: the account is traded by fund/lifecycle.py trade"); sys.exit(0)
    if today != exec_day:
        print(f"no execution today: the week of {asof.date()} trades on {exec_day}"); sys.exit(0)
    if os.path.exists(out_p) and json.load(open(out_p)).get("status") == "submitted":
        print(f"{asof.date()} already executed; nothing to do"); sys.exit(0)
    if clock.now() > close_at - lead:
        problems.append(f"missed the execution window (orders are prepared by {datetime.fromtimestamp(close_at - lead, ET):%H:%M:%S} ET)")
deadline_passed = datetime.now(ET) >= datetime.combine(asof.date() + timedelta(days=1), datetime.min.time(),
                                                        ZoneInfo("UTC")).astimezone(ET) + timedelta(hours=19)

# the target: the fund book, or flat
reason, book, target = None, None, {}
bp = os.path.join(wd, "book.json")
if os.path.exists(HALT):
    reason = f"HALT file present ({open(HALT).read().strip()}): flat"
elif not os.path.exists(bp):
    if mode == "trade" and not deadline_passed:
        print("no book yet and the deadline has not passed: waiting for a later run"); sys.exit(0)
    reason = "no book for this week: flat"
else:
    book = json.load(open(bp))
    if book.get("status") not in ("ok", "degraded_hold"):
        reason = f"book status {book.get('status')!r}: flat"
    else:
        w = {k: float(v) for k, v in book["books"].get("fund", {}).items()}
        stock = {k: v for k, v in w.items() if k != "SPY"}
        if sum(map(abs, w.values())) > BOOK_GROSS_MAX or (stock and max(map(abs, stock.values())) > NAME_MAX):
            reason = "book fails sanity checks (gross or single-name limit): flat"
            problems.append(reason)
        else:
            target = w
if reason:
    print(reason)

acct = broker.account()
if not acct.get("shorting_enabled") and any(v < 0 for k, v in target.items()):
    problems.append("shorting is not enabled on the account (needs >= $2,000 equity and margin): shorts dropped")

# eligibility: longs tradable, shorts shortable and easy to borrow; hand dropped beta to SPY
beta = {}
sp = os.path.join(wd, "screen.json")
if os.path.exists(sp):
    beta = {r["ticker"]: r.get("beta_hedge", r.get("beta60")) for r in json.load(open(sp))["rows"]}
dropped = {}
for sym, wt in list(target.items()):
    s_, a = api("GET", f"/v2/assets/{sym}")
    ok = s_ == 200 and a.get("tradable") and a.get("status") == "active"
    if wt < 0:
        ok = ok and a.get("shortable") and a.get("easy_to_borrow") and acct.get("shorting_enabled")
    if not ok:
        dropped[sym] = {"weight": wt, "why": (a or {}).get("message") or {k: (a or {}).get(k) for k in ("tradable", "shortable", "easy_to_borrow", "status")}}
        target.pop(sym)
        if sym == "SPY":
            problems.append("SPY not tradable: the book is unhedged")
        else:
            target["SPY"] = target.get("SPY", 0.0) + wt * float(beta.get(sym) or 1.0)
target = {k: v for k, v in target.items() if abs(v) > 1e-6}
gross = sum(map(abs, target.values()))
scale = min(1.0, GROSS_MAX / gross) if gross else 1.0
target = {k: v * scale for k, v in target.items()}


def build_orders(equity, cur, price):
    """Whole-share orders from the target weights at the given equity, holdings and prices."""
    out, issues = [], []
    for sym in sorted(set(target) | set(cur)):
        cq = int(cur.get(sym, 0))
        if sym in target and sym not in price:
            issues.append(f"{sym}: no price, not traded"); continue
        tq = int(round(target.get(sym, 0.0) * equity / price[sym])) if sym in target else 0
        if tq == cq:
            continue
        if cq and tq and np.sign(tq) != np.sign(cq):      # through zero: close first, reopen once that has filled
            out.append({"symbol": sym, "leg": "flatten", "side": "sell" if cq > 0 else "buy", "qty": abs(cq)})
            out.append({"symbol": sym, "leg": "open", "side": "buy" if tq > 0 else "sell", "qty": abs(tq)})
        else:
            out.append({"symbol": sym, "leg": "close" if tq == 0 else "rebalance", "side": "buy" if tq > cq else "sell",
                        "qty": abs(tq - cq)})
    for o in out:
        o.update(target_weight=round(target.get(o["symbol"], 0.0), 5), price_ref=price.get(o["symbol"]),
                 client_order_id=f"fund-{asof.date()}-{o['symbol']}-{o['leg']}")
    return out, issues


def show(orders, equity):
    print(f"{asof.date()} -> trades {exec_day} (close {cal[0]['close']} ET, {broker.STYLE}); equity {equity:,.0f}; "
          f"{len(target)} targets, gross {sum(map(abs, target.values())):.2f}, scale {scale:.2f}; "
          f"{len(orders)} orders ({sum(o['leg'] == 'flatten' for o in orders)} flips); dropped {list(dropped)}", flush=True)
    for o in orders:
        print(f"  {o['leg']:9s} {o['side']:4s} {o['qty']:>6d} {o['symbol']:6s} @~{o['price_ref']} (target w {o['target_weight']:+.4f})")


cur = broker.positions()
equity = float(acct["equity"])
orders, issues = build_orders(equity, cur, broker.prices(set(target) | set(cur)))
plan = {"asof": str(asof.date()), "exec_day": str(exec_day), "close_et": cal[0]["close"], "mode": mode,
        "style": broker.STYLE, "planned_at_et": now_et.isoformat(timespec="seconds"), "equity": equity, "reason": reason,
        "scale": scale, "dropped": dropped, "target_weights": {k: round(v, 5) for k, v in target.items()},
        "current_qty": cur, "orders": orders, "problems": problems + issues}
show(orders, equity)

if mode == "plan" or any(p.startswith("missed") for p in problems):
    plan["status"] = "planned" if mode == "plan" else "missed_window"
    if mode == "trade":
        json.dump(plan, open(out_p, "w"), indent=1, default=str)
    if plan["problems"]:
        print("problems:", plan["problems"])
    sys.exit(1 if mode == "trade" and plan["problems"] else 0)

# ------------------------------------------------------------------ send
plan["status"] = "waiting"
json.dump(plan, open(out_p, "w"), indent=1, default=str)
print(f"waiting until {datetime.fromtimestamp(close_at - broker.PREPARE_AT, ET):%H:%M:%S} ET to size the orders", flush=True)
clock.sleep_until(close_at - broker.PREPARE_AT)
acct = broker.account()
cur, equity = broker.positions(), float(acct["equity"])
orders, issues = build_orders(equity, cur, broker.prices(set(target) | set(cur)))
plan.update(equity=equity, current_qty=cur, orders=orders, sized_at_et=datetime.now(ET).isoformat(timespec="seconds"))
show(orders, equity)
# any open order that is not part of this plan is cancelled (the account is dedicated to the fund)
s_, open_orders = api("GET", "/v2/orders?status=open&limit=500")
mine = tuple(o["client_order_id"] for o in orders)
for x in open_orders or []:
    if not x["client_order_id"].startswith(mine):
        api("DELETE", f"/v2/orders/{x['id']}")
broker.send(orders, close_at, clock)
problems += issues + broker.problems_of(orders)
plan.update(status="submitted", orders=orders, problems=problems, submitted_at_et=datetime.now(ET).isoformat(timespec="seconds"))
json.dump(plan, open(out_p, "w"), indent=1, default=str)
n_full = sum(o["status"] == "filled" for o in orders)
print(f"{n_full}/{len(orders)} orders fully filled")
if problems:
    print("problems:", problems)
    open(os.path.join(EXEC, "problems.txt"), "w").write("\n".join(f"{asof.date()}: {p}" for p in problems) + "\n")
    sys.exit(1)
