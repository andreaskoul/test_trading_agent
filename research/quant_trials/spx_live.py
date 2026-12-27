"""Live S&P 500 data for the forward research books (PREREG_quant_transformers.md Amendment 3). Never traded.

    python spx_live.py download            # prices of every name ever in the index since 2009, plus today's members
    python spx_live.py train PART          # live model on all data to now (owner, 2026-10-24), saved by tag
"""

import os
import sys

import numpy as np
import pandas as pd

import panel as P
import sp500_test as T
import sp500_transformers as X

LIVE_PX = os.path.join(os.environ.get("SPX_CACHE", P.CACHE), "sp500_close_live.parquet")
_SECTORS = X.sectors
_BUILD = T.build                                               # the research build, before any patching
CURRENT = os.path.join(P.ROOT, "data", "raw", "stocks", "sp500_current.csv")


REFRESHED = os.path.join(P.ROOT, "data", "raw", "stocks", "sp500_archive_members.csv")     # dated rows; see .SOURCE
ADDED_SECTORS = os.path.join(P.ROOT, "data", "raw", "stocks", "sp500_added_sectors.csv")
REFRESH_FROM = pd.Timestamp("2026-12-28")                      # first session after the last week recorded on the old list


def live_membership():
    """Member sets by the date they take effect: the point-in-time file, the list of 2026-08-18 after its last row, and
    each refreshed list from its own date, but never before REFRESH_FROM: recorded weeks keep the list they used."""
    m = pd.read_csv(os.path.join(P.ROOT, "data", "raw", "stocks", "sp500_membership.csv"), parse_dates=["date"])
    out = m.set_index("date")["tickers"].map(lambda x: set(x.split(","))).to_dict()
    out[m.date.max() + pd.Timedelta(days=1)] = set(pd.read_csv(CURRENT)["Symbol"].astype(str))
    new = pd.read_csv(REFRESHED, parse_dates=["date"]).sort_values("date")
    for day, tickers in zip(new.date, new.tickers):
        names = set(tickers.split(","))
        if not 480 <= len(names) <= 520:
            raise ValueError(f"{REFRESHED}: {len(names)} tickers on {day.date()}, expected 480-520")
        out[max(day, REFRESH_FROM)] = names
    return pd.Series(out).sort_index()


def current_members(asof=None):
    """The member list in force at `asof` (default: now)."""
    s = live_membership()
    return s[s.index <= pd.Timestamp(asof or pd.Timestamp.now().normalize())].iloc[-1]


def sectors(d):
    """sp500_transformers.sectors plus the names added since its file was made."""
    out = _SECTORS(d).astype(object)
    new = pd.read_csv(ADDED_SECTORS).set_index("Symbol")["GICS Sector"]
    for i, n in enumerate(d["names"]):
        if out[i] == "unknown" and n in new.index:
            out[i] = new[n]
    return out.astype(str)


def download(end=None):
    import yfinance as yf
    end = pd.Timestamp(end) if end is not None else pd.Timestamp.now().normalize()
    mem = live_membership()
    names = sorted(set().union(*mem[mem.index >= T.START].values))
    ymap = {t: t.replace(".", "-") for t in names}
    frames = []
    for k in range(0, len(names), 100):
        chunk = [ymap[t] for t in names[k: k + 100]]
        frames.append(yf.download(chunk + (["SPY"] if k == 0 else []), start=str(T.START.date()),
                                  end=str((end + pd.Timedelta(days=1)).date()), auto_adjust=True, progress=False,
                                  threads=True)["Close"])
    px = pd.concat(frames, axis=1)
    px = px.loc[:, ~px.columns.duplicated()].rename(columns={v: k for k, v in ymap.items()})
    px.index = pd.to_datetime(px.index).tz_localize(None).normalize()
    px = px[px.index <= end]
    missing = sorted(t for t in current_members() if t not in px or px[t].iloc[-5:].isna().all())
    px.to_parquet(LIVE_PX)
    print(f"prices to {px.index.max().date()}: {px.notna().any().sum()} names; current members without recent "
          f"prices: {len(missing)} {missing[:10]}")
    return missing


def build():
    """sp500_test.build() on the live prices: data to the last close; eligibility is live_membership()."""
    px = pd.read_parquet(LIVE_PX)
    end = pd.to_datetime(px.index).max()
    T.PX, T.END = LIVE_PX, end
    T.membership = live_membership
    return _BUILD()


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "download":
        download()
    elif cmd == "train":
        X.sectors = sectors
        X.T.build = build                                      # all data to the last close (owner, 2026-10-24)
        end = pd.read_parquet(LIVE_PX).index.max()
        X.train_final(sys.argv[2], year=end.year + 1, tag=f"live_{end.date()}")
