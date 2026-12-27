"""The S&P 500 member list for the archive jobs: the upstream file, else the copy checked into this repository.

On 2026-12-21 the upstream file began to answer HTTP 404 and the news archive stopped before its first query. The
list only says which symbols to ask about, so an older list loses a few recent members while no list loses the day.
The source is returned and printed, so a run on the copy is never silent.

The fallback is the refreshed list (REFRESHED) plus every name of the screen desk's checked-in list (BUNDLED). The
screen can still pick a name that has left the index, and the lifecycle desk reads headlines from the archive only."""
import csv
import io
import os
import urllib.request

URL = ("https://raw.githubusercontent.com/fja05680/sp500/master/"
       "S%26P%20500%20Historical%20Components%20%26%20Changes%20(Updated).csv")
BUNDLED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "data/raw/stocks/sp500_membership.csv")
REFRESHED = os.path.join(os.path.dirname(BUNDLED), "sp500_archive_members.csv")   # archive jobs only; see .SOURCE
SIZE = (480, 520)                                # S&P 500 share classes: outside this the file is not the list


def parse(raw):
    """(date, sorted tickers) of the last row. Raises ValueError when the content is not a member list."""
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    if not rows or not rows[-1].get("date") or not rows[-1].get("tickers"):
        raise ValueError("no date/tickers columns")
    names = sorted(set(rows[-1]["tickers"].split(",")))
    if not SIZE[0] <= len(names) <= SIZE[1]:
        raise ValueError(f"{len(names)} tickers, expected {SIZE[0]}-{SIZE[1]}")
    return rows[-1]["date"], names


def fetch():
    with urllib.request.urlopen(URL, timeout=60) as r:
        return r.read()


def latest_members(fetch=fetch):
    """(tickers, source). A defective checked-in copy raises: there is no third choice."""
    try:
        day, names = parse(fetch())
        source = f"upstream {day}"
    except Exception as exc:                     # noqa: BLE001 (any upstream failure means the copy)
        with open(REFRESHED, "rb") as f:
            day, new = parse(f.read())
        with open(BUNDLED, "rb") as f:
            old_day, old = parse(f.read())
        names = sorted(set(new) | set(old))
        source = f"checked-in copy {day} + screen list {old_day}, {len(names)} names (upstream: {exc!r})"
        print(f"WARNING: S&P 500 member list: {source}", flush=True)
    return names, source
