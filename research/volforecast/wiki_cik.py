"""Re-parse the 22 recorded revisions of 'List of S&P 500 companies' with the header-based parser."""
import json, sys, time, urllib.error, urllib.parse, urllib.request
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import wiki_parse as W
UA = {"User-Agent": "research-client/1.0 (volatility study)"}
src, dst = sys.argv[1], sys.argv[2]
revs = json.load(open(src))["revisions"]
by, log = {}, []
for revid, ts, _ in revs:
    txt = None
    for k in range(6):
        time.sleep(5)
        try:
            u = "https://en.wikipedia.org/w/api.php?" + urllib.parse.urlencode(
                {"action": "parse", "oldid": revid, "prop": "wikitext", "format": "json"})
            txt = json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60))["parse"]["wikitext"]["*"]
            break
        except urllib.error.HTTPError as e:
            time.sleep(60 if e.code == 429 else 5)
        except Exception:
            time.sleep(5)
    d = W.parse(txt) if txt else {}
    for t, (c, n) in d.items():
        by.setdefault(t, {}).setdefault(str(c), set()).add(n)
    log.append((revid, ts, len(d)))
    json.dump({"by_ticker": {t: {c: sorted(ns) for c, ns in v.items()} for t, v in by.items()}, "revisions": log},
              open(dst, "w"), indent=0)
print(f"{len(log)} revisions; rows per revision {[x[2] for x in log]}; {len(by)} tickers")
