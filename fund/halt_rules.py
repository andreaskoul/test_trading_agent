"""Protocol 12 (owner, 2026-11-29; PROTOCOL_fund.md): the risk halt ends by the trend re-entry. Pure functions,
contract-tested in fund/tests/test_halt_reentry.py; fund/execute.py reconcile calls them after each close.

The rule, from the pre-registered century study (research/halt/PREREG.md, read once 2026-11-29: "supported"):
* the account went flat at the close of the flatten session, the first session whose 16:00 New York close comes after
  the HALT record's `at` time;
* at the close of a later session t, once at least FLAT_MIN sessions have closed flat after the flatten session, and
  SPY's adjusted close at t is above the mean of its last 200 closes (the core's own signal, core.trend_state), the
  halt ends: a record is appended to execution/halt_history.json and the HALT file is removed, so the lifecycle trade
  of the next session invests again (core + book / 3, Protocol 9);
* the drawdown and the 5-session loss are measured from then on over the sessions after the resume decision, so the old
  peak cannot re-trip the halt at once.
The halt itself (10% drawdown, 5% week, account equity) is unchanged. A missing trend (no close, under 200 closes)
keeps the halt. Removing the file by hand still works as before.
"""
import json
import os

import numpy as np
import pandas as pd

import core

P12 = pd.Timestamp(os.environ.get("FUND_P12") or "2026-11-30")    # from the reconcile of this session on
FLAT_MIN = 5
NY = "America/New_York"
RULE = "protocol 12: trend re-entry"


def _close(s):
    return (pd.Timestamp(s).tz_localize(NY) + pd.Timedelta(hours=16)).tz_convert("UTC")


def flatten_session(halt_at_utc, sessions):
    """The session at whose close the account went flat: the first one closing after the halt was written."""
    at = pd.Timestamp(halt_at_utc)
    at = at.tz_localize("UTC") if at.tzinfo is None else at.tz_convert("UTC")
    return next((s for s in sorted(sessions) if _close(s) > at), None)


def flat_sessions(flatten, sessions, session):
    """Sessions closed flat after the flatten session, up to and including `session`."""
    if flatten is None:
        return 0
    return sum(1 for s in sessions if flatten < s <= str(session))


def spy_trend(closes, session):
    """core.trend_state at `session` on SPY's adjusted closes (a Series indexed by 'YYYY-MM-DD'); None if the
    session's own close is missing or there are fewer than core.TREND_WIN closes."""
    S = [str(pd.Timestamp(d).date()) for d in closes.index]
    k = str(pd.Timestamp(session).date())
    if k not in S:
        return None
    i = S.index(k)
    return core.trend_state(np.asarray(closes, float)[: i + 1], S[: i + 1], i)


def reentry(halt, sessions, session, trend):
    """The resume record if the halt ends at the close of `session`, else None."""
    f = flatten_session(halt.get("at"), sessions)
    n = flat_sessions(f, sessions, session)
    if trend is None or not trend.get("up") or n < FLAT_MIN:
        return None
    return {"rule": RULE, "halt": halt, "flatten_session": f, "flat_sessions": n, "resume_decided": str(session),
            "trend": trend}


def halt_window(H, history):
    """The halt series [(date, equity)] the halts read: after the latest resume decision, if any."""
    if not history:
        return list(H)
    since = max(r["resume_decided"] for r in history)
    return [(d, e) for d, e in H if str(d) > since]


def load_history(path):
    return json.load(open(path)) if os.path.exists(path) else []


def append_history(path, rec):
    h = load_history(path)
    h.append(rec)
    json.dump(h, open(path, "w"), indent=1)
    return h


def spy_bars_query(day, days=420):
    """SPY's adjusted daily SIP bars over `days` calendar days to the session `day`, ending at its 16:00 New York close
    in UTC (a date-only end is refused at the 01:10 UTC reconcile: see execute.sip_close_query)."""
    d = pd.Timestamp(day).date()
    start = (pd.Timestamp(d) - pd.Timedelta(days=days)).date()
    return (f"/v2/stocks/bars?symbols=SPY&timeframe=1Day&feed=sip&adjustment=all&limit=10000&start={start}"
            f"&end={_close(d).strftime('%Y-%m-%dT%H:%M:%SZ')}")
