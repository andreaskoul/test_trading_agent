"""Parse a wikitext revision of 'List of S&P 500 companies': the CIK by its header column (typed field), never by
'last numeric cell' (which picks the Founded year)."""
import re

TICK = re.compile(r"\{\{\s*(?:NyseSymbol|NasdaqSymbol|nyse|nasdaq|BZX link|Cboe)\s*\|\s*([A-Za-z.\-]+)\s*\}\}|"
                  r"quote/X[A-Z]{3}:([A-Za-z.\-]+)|nasdaq\.com/(?:market-activity/stocks|symbol)/([a-z.\-]+)", re.I)


def parse(txt):
    """{ticker: (cik, security)} from the first table whose header has a CIK column; {} if none."""
    out = {}
    for tbl in txt.split("{|")[1:]:
        hdr = re.search(r"\n!(.+?)\n\|-", tbl, re.S)
        if not hdr:
            continue
        heads = [h.strip() for h in re.split(r"!!|\n!", hdr.group(1))]
        ci = next((i for i, h in enumerate(heads) if "CIK" in h), None)
        si = next((i for i, h in enumerate(heads) if "Security" in h or "Company" in h), 1)
        if ci is None:
            continue
        for row in tbl.split("|-")[1:]:
            cells = [c.strip() for c in re.split(r"\n\|\||\n\||\|\|", row) if c.strip()]
            if len(cells) <= ci:
                continue
            m = TICK.search(cells[0])
            digits = re.sub(r"[^\d]", "", cells[ci])
            if not m or not digits:
                continue
            t = next(g for g in m.groups() if g).upper()
            name = re.sub(r"\[\[(?:[^|\]]*\|)?([^\]]+)\]\]", r"\1", cells[si]) if si < len(cells) else ""
            out[t] = (int(digits), name)
        if out:
            return out
    return out
