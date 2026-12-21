"""Coverage probe: do Alpaca's options endpoints return historical QUOTES? Prints status codes, field names, counts
and time spans only. Never prints a price, size or any outcome."""
import json
import sys
from urllib.parse import quote

sys.path.insert(0, "/Users/apollogodofthesun/.fund-data/staging/amf-bars15")
from fund import broker  # noqa: E402


def shape(body, key):
    obj = (body or {}).get(key)
    if isinstance(obj, dict):  # keyed by symbol
        out = {}
        for sym, rows in obj.items():
            rows = rows if isinstance(rows, list) else [rows]
            ts = [r.get("t") for r in rows if isinstance(r, dict) and r.get("t")]
            fields = sorted(rows[0].keys()) if rows and isinstance(rows[0], dict) else []
            out[sym] = {"n": len(rows), "first": min(ts) if ts else None, "last": max(ts) if ts else None,
                        "fields": fields}
        return out
    return None


def call(label, path, base, key):
    s, b = broker.api("GET", path, base=base)
    info = {"status": s}
    if s == 200:
        info["shape"] = shape(b, key)
        info["next_page"] = bool((b or {}).get("next_page_token"))
    else:
        info["message"] = str(b)[:160]
    print(label, json.dumps(info, default=str))


cases = {
    # recent: Oracle report 2026-12-14 (after close); weekly expiring 2026-12-18
    "recent": ("ORCL", "2026-12-12", "2026-12-15", "2026-12-18"),
    # old: Apple report 2024-05-02 (after close); weekly expiring 2024-05-03
    "old": ("AAPL", "2024-05-01", "2024-05-03", "2024-05-03"),
}
for label, (und, d0, d1, exp) in cases.items():
    s, b = broker.api("GET", f"/v2/options/contracts?underlying_symbols={und}&expiration_date={exp}"
                            f"&status=inactive&limit=100", base=broker.BASE)
    rows = (b or {}).get("option_contracts") or []
    if s == 200 and not rows:
        s, b = broker.api("GET", f"/v2/options/contracts?underlying_symbols={und}&expiration_date={exp}&limit=100",
                          base=broker.BASE)
        rows = (b or {}).get("option_contracts") or []
    print(label, "contracts", s, len(rows))
    if not rows:
        continue
    sym = sorted(rows, key=lambda r: float(r.get("open_interest") or 0))[-1]["symbol"]  # one liquid contract
    print(label, "probe contract chosen by open interest (symbol withheld from prices only):", sym)
    q = f"symbols={quote(sym)}&start={d0}T13:30:00Z&end={d1}T21:00:00Z&limit=1000"
    call(label + " quotes(v1beta1)", f"/v1beta1/options/quotes?{q}", broker.DATA, "quotes")
    call(label + " trades(v1beta1)", f"/v1beta1/options/trades?{q}", broker.DATA, "trades")
    call(label + " bars 1Min(v1beta1)", f"/v1beta1/options/bars?{q}&timeframe=1Min", broker.DATA, "bars")
