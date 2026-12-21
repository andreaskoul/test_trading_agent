"""Alpaca status of the 14 M-1 ETFs (PREREG_M1 section 13, item 4). Read once; the record is frozen at first use.

    # on the owner's machine, through the redacting wrapper (CLAUDE.md rule 16); nothing else in that command:
    python3 ~/.claude/hooks/with_secrets.py 'python3 -I research/multiasset/alpaca_m1.py --check'
    # in a cloud session whose environment holds an Alpaca network secret for paper-api.alpaca.markets (Basic auth):
    python3 -I research/multiasset/alpaca_m1.py --check --proxy-auth

For each ETF: GET /v2/assets/{symbol} on the paper API. The rule (memo D2, PREREG section 13 item 4):
  * both directions  - active, tradable, shortable and borrow_status "easy_to_borrow";
  * long-flat        - active and tradable, but not shortable or not easy to borrow;
  * defect           - inactive, not tradable, a wrong or missing typed field, or no answer. The book cannot hold
                       such an ETF; the owner decides (a new amendment). Nothing is guessed (CLAUDE.md rule 1).

The record (ALPACA_M1.json) holds every asset object as returned (they carry no secret), the time of the read and
the verdicts. It is written first, committed and pushed, and only then does the script exit 1 if any ETF is a
defect (CLAUDE.md rule 9). A second --check refuses to overwrite it: borrow status changes from day to day, and the
lock uses the first read (rule 4).
"""
import argparse
import base64
import json
import os
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import data_m1  # noqa: E402

BASE = "https://paper-api.alpaca.markets"
OUT = ROOT / "reports" / "research" / "multiasset" / "ALPACA_M1.json"
ETFS = list(data_m1.ETFS)                       # the 14 registered ETFs, in the registered order
REQUIRED = ("symbol", "class", "status", "tradable", "shortable")


class Defect(Exception):
    pass


def headers(proxy_auth):
    """Key headers from the environment (set by the redacting wrapper), or, with proxy_auth, a placeholder Basic
    header that the session's network proxy replaces with the saved secret. The key is never printed."""
    if proxy_auth:
        return {"Authorization": "Basic " + base64.b64encode(b"placeholder:placeholder").decode()}
    k, s = os.environ.get("ALPACA_API_KEY"), os.environ.get("ALPACA_SECRET_KEY")
    if not (k and s):
        raise SystemExit("ALPACA_API_KEY / ALPACA_SECRET_KEY not set: run through the redacting wrapper, or use "
                         "--proxy-auth where the environment holds the key")
    return {"APCA-API-KEY-ID": k, "APCA-API-SECRET-KEY": s}


def fetch(symbol, hdrs, opener=urllib.request.urlopen):
    """Returns (http status, raw bytes). A transport failure is retried once (CLAUDE.md rule 7)."""
    req = urllib.request.Request(f"{BASE}/v2/assets/{symbol}", headers=hdrs)
    last = None
    for _ in range(2):
        try:
            with opener(req, timeout=30) as r:
                return r.status, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.read()
        except Exception as e:  # noqa: BLE001 - transport; one retry, then a typed defect
            last = f"{type(e).__name__}: {e}"
    return None, last.encode()


def classify(symbol, status, raw):
    """Content contract on one answer, then the verdict. Returns (asset or None, verdict, reason)."""
    if status != 200:
        return None, "defect", f"HTTP {status}: {raw[:200].decode(errors='replace')}"
    if raw.lstrip()[:1] != b"{":
        return None, "defect", "HTML or other non-JSON text, not an asset object"
    try:
        a = json.loads(raw)
    except ValueError:
        return None, "defect", "not valid JSON"
    missing = [k for k in REQUIRED if k not in a]
    if missing:
        return a, "defect", f"typed field(s) missing: {missing}"
    if a["symbol"] != symbol:
        return a, "defect", f"answer is for {a['symbol']!r}, not {symbol!r}"
    if a["class"] != "us_equity":
        return a, "defect", f"class {a['class']!r}, expected 'us_equity'"
    if not isinstance(a["tradable"], bool) or not isinstance(a["shortable"], bool):
        return a, "defect", "tradable / shortable not booleans"
    if a["status"] != "active" or not a["tradable"]:
        return a, "defect", f"status {a['status']!r}, tradable {a['tradable']}: the book cannot hold it"
    if not a["shortable"]:
        return a, "long_flat", "not shortable"
    borrow = a.get("borrow_status")
    if borrow not in ("easy_to_borrow", "hard_to_borrow"):
        return a, "defect", f"borrow_status {borrow!r}: missing or not one of the documented values"
    if borrow != "easy_to_borrow":
        return a, "long_flat", "shortable but hard to borrow"
    return a, "both", "active, tradable, shortable, easy to borrow"


def check(proxy_auth=False, opener=urllib.request.urlopen, out=OUT, commit=True):
    if out.exists():
        raise SystemExit(f"{out.name} exists: the status is frozen at first use. A new read needs a dated amendment.")
    hdrs = headers(proxy_auth)
    rec = {"retrieved_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "base": BASE,
           "auth": "proxy (network secret)" if proxy_auth else "environment (redacting wrapper)",
           "expected": ETFS, "etfs": {}}
    for sym in ETFS:
        st, raw = fetch(sym, hdrs, opener)
        a, verdict, why = classify(sym, st, raw)
        rec["etfs"][sym] = {"verdict": verdict, "why": why, "http": st, "asset": a}
    got = [s for s in ETFS if rec["etfs"][s]["http"] == 200]
    rec["coverage"] = f"{len(got)}/{len(ETFS)}"
    rec["long_flat"] = [s for s in ETFS if rec["etfs"][s]["verdict"] == "long_flat"]
    rec["defects"] = [s for s in ETFS if rec["etfs"][s]["verdict"] == "defect"]
    rec["status"] = "ok" if not rec["defects"] else "defect"     # every ETF without an answer is a defect
    out.write_text(json.dumps(rec, indent=1) + "\n")                           # saved first
    if commit:
        import read_m1
        read_m1.commit_push([out], "M-1: Alpaca status of the 14 ETFs (alpaca_m1.py --check)")
    print(json.dumps({k: rec[k] for k in ("status", "coverage", "long_flat", "defects")}, indent=1))
    if rec["status"] != "ok":
        sys.exit(1)
    return rec


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", required=True)
    ap.add_argument("--proxy-auth", action="store_true")
    a = ap.parse_args()
    check(proxy_auth=a.proxy_auth)
