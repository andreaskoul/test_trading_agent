"""Historical ticker -> CIK candidates from Wikidata (CIK P5531; ticker as qualifier P249 on stock exchange P414, or
as a direct P249). Candidates only: each is validated against the stock's own returns before use."""
import json, sys, time, urllib.parse, urllib.request
tick = json.load(open(sys.argv[1]))
UA = {"User-Agent": "research-client/1.0 (volatility study; no contact)", "Accept": "application/sparql-results+json"}
out = {}
for i in range(0, len(tick), 40):
    chunk = tick[i:i + 40]
    vals = " ".join(f'"{t}"' for t in chunk)
    q = f"""SELECT ?tic ?item ?itemLabel ?cik ?exLabel WHERE {{
      VALUES ?tic {{ {vals} }}
      {{ ?item p:P414 ?st . ?st pq:P249 ?tic . OPTIONAL {{ ?st ps:P414 ?ex }} }} UNION {{ ?item wdt:P249 ?tic }}
      ?item wdt:P5531 ?cik .
      SERVICE wikibase:label {{ bd:serviceParam wikibase:language "en". }} }}"""
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": q, "format": "json"})
    for k in range(3):
        try:
            r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90))
            break
        except Exception as e:
            time.sleep(5 * (k + 1)); r = None
    for b in (r or {}).get("results", {}).get("bindings", []):
        t = b["tic"]["value"]
        out.setdefault(t, []).append({"cik": int(b["cik"]["value"]), "label": b["itemLabel"]["value"],
                                      "exchange": b.get("exLabel", {}).get("value")})
    time.sleep(1)
json.dump(out, open(sys.argv[2], "w"), indent=0, sort_keys=True)
print(f"{len(tick)} tickers queried; {len(out)} with a candidate CIK; "
      f"{sum(1 for v in out.values() if len({x['cik'] for x in v}) > 1)} ambiguous")
