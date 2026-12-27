"""The S&P 500 member list for the archive jobs and, from the as-of 2026-12-30, the weekly screen (`screen_members`).

On 2026-12-21 the upstream file began to answer HTTP 404 and the news archive stopped before its first query. The
list only says which symbols to ask about, so an older list loses a few recent members while no list loses the day.
The source is returned and printed, so a run on the copy is never silent.

The screen takes the newest list dated on or before its as-of: upstream, REFRESHED or BUNDLED. An upstream file that
returns with an older list therefore cannot undo a refresh. The archives cover the upstream list (if it answers) plus
both checked-in lists: the lifecycle desk reads headlines from the archive only, and a name that has left the index can
still be held or be in a recorded week."""
import csv
import io
import os
import urllib.request

URL = ("https://raw.githubusercontent.com/fja05680/sp500/master/"
       "S%26P%20500%20Historical%20Components%20%26%20Changes%20(Updated).csv")
BUNDLED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                       "data/raw/stocks/sp500_membership.csv")
REFRESHED = os.path.join(os.path.dirname(BUNDLED), "sp500_archive_members.csv")   # see .SOURCE
ADDED_SECTORS = os.path.join(os.path.dirname(BUNDLED), "sp500_added_sectors.csv")    # names missing from sp500_current.csv
SCREEN_FROM = "2026-12-30"                       # first weekly as-of that screens the refreshed list (owner, 2026-12-27)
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


def _read(path):
    with open(path, "rb") as f:
        return f.read()


def latest_members(fetch=fetch):
    """(tickers to archive, source). A defective checked-in copy raises: there is no third choice."""
    (new_day, new), (old_day, old) = parse(_read(REFRESHED)), parse(_read(BUNDLED))
    try:
        day, names = parse(fetch())
        names = sorted(set(names) | set(new) | set(old))
        source = f"upstream {day} + checked-in lists {new_day} and {old_day}, {len(names)} names"
    except Exception as exc:                     # noqa: BLE001 (any upstream failure means the copy)
        names = sorted(set(new) | set(old))
        source = f"checked-in copy {new_day} + older list {old_day}, {len(names)} names (upstream: {exc!r})"
        print(f"WARNING: S&P 500 member list: {source}", flush=True)
    return names, source


def flag_new_names(man, universe, window):
    """Names the archive has not covered before are marked missing on every complete day of `window` (ISO dates), so the
    ordinary backfill fetches them. Without this the days stay complete and the research desk reads a few days of news
    for a new member as if it were the full window. Changes `man` in place; returns the new names."""
    known = man.get("names") or parse(_read(BUNDLED))[1]        # manifests before 2026-12-27 covered the August list
    new = sorted(set(universe) - set(known))
    if new:
        for d in window:
            m = man["days"].get(d)
            if m and (m.get("complete") or m.get("missing")):   # a day never done is fetched for every name anyway
                man["days"][d] = {"complete": False, "missing": sorted(set(m.get("missing") or []) | set(new))}
    man["names"] = sorted(set(known) | set(universe))
    return new


def screen_members(asof, fetch=fetch):
    """(tickers, source) for the weekly screen: the newest member list dated on or before `asof` (YYYY-MM-DD).
    Before SCREEN_FROM the refreshed list is not used, so a recorded week is reproduced on the list it was decided on."""
    asof = str(asof)[:10]
    lists = [("checked-in", _read(BUNDLED))]
    if asof >= SCREEN_FROM:
        lists.append(("refreshed", _read(REFRESHED)))
    note = ""
    try:
        raw = fetch()
        parse(raw)
        lists.append(("upstream", raw))
    except Exception as exc:                     # noqa: BLE001 (any upstream failure means the checked-in lists)
        note = f" (upstream: {exc!r})"
    best = None
    for label, raw in lists:
        rows = [r for r in csv.DictReader(io.StringIO(raw.decode("utf-8"))) if r["date"] <= asof]
        if rows:
            r = max(rows, key=lambda x: x["date"])
            if best is None or r["date"] >= best[1]:      # a tie goes to the later entry: upstream last
                best = (label, r["date"], sorted(set(r["tickers"].split(","))))
    if best is None or not SIZE[0] <= len(best[2]) <= SIZE[1]:
        raise ValueError(f"no usable S&P 500 member list on or before {asof}")
    return best[2], f"{best[0]} {best[1]}{note}"
