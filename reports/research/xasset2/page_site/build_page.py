#!/usr/bin/env python3
"""Build the xa-2 results page and check it against its data before anything is written.

Input: index.src.html (the page, with value marks written as {{source.field@selector|format}}), charts.js, and the
page's data files ../page/*.json (written by research/xasset2/results2.py from the read record).

Checks, each of which stops the build:
* every value mark names a dataset (or calc), a column of it, exactly one row, and a known format;
* every table names a dataset, real columns, and a key that is unique over the rows;
* every chart names datasets that exist, and every drawing it uses is defined in charts.js;
* every drawing is stored empty or with a lone dash (the one-writer rule);
* every claim the page's sentences make (CLAIMS) holds on the data files;
* each data file is the file that was uploaded (sha256 of the upload).

Output: index.html (marks expanded), a preview with the values filled in, and the dashboard's documents (db/*.json),
which are written to the artifact with db_write_files. --selftest plants faults and confirms each is caught.
"""
import copy
import datetime as dt
import hashlib
import html
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PAGE = HERE.parent / "page"
PREVIEW = Path("/tmp/claude-0/s/961973735548/scratchpad/xa2_page_preview.txt")
NAMES = ["summary", "cells", "books", "groups", "decomp", "contrasts", "sizing", "coverage", "newscov", "universe",
         "refits", "power_new"]
# the uploads (upload_asset, 2026-12-14, files of commit 55896aa3): url and sha256 of each file as uploaded
UPLOADS = {
    "summary": ("/_blob/1c475d2332ba5c781f32d23e48f979d0", "d1c785f0661286dc60ba39e08bbce52b435992b511c88db7df284f7ac7ad7918"),
    "cells": ("/_blob/6067bb50727a22fbfca367abd0496895", "b5c2ea811fad8d8b79e459c1dd073d0f72ec04658292b974017e7aaffedb3e99"),
    "books": ("/_blob/00af38c9fe9bd5cf0fbbffffc42da421", "d9a45bb590d77aadd93fab1710c6302f147dd57b543543bacd8a855e77928642"),
    "groups": ("/_blob/653e3111c7417c5c86de0d3cd616f61a", "96c7077646cffad54755522eb9fa59b3f1183286670f74df00661a08afb658e1"),
    "decomp": ("/_blob/a9c747d2286c9f96167d5e0da2c300a3", "713bd62e33d1466fab63b2924c9f6dc9b60bce24536c5848318019b18f995889"),
    "contrasts": ("/_blob/65e9e08c0cf945d7abe6129360f65d36", "f8d96ea21086d3aaa2b4355acf598ce8181972c9a0fa5e90e9de507715031cf8"),
    "sizing": ("/_blob/758b1be055ad659252d7c969bb8f3f7d", "55577288ea23c71120042646956d19c3fc16e8e49235c96a2482967d50163dd2"),
    "coverage": ("/_blob/a9d10e451fc30cc3456dfcb4798b0b08", "b92610c57f3b0eadbb5e9c52e83ba8d1c549bcee45baf290a1e9b3d7fe3e3161"),
    "newscov": ("/_blob/94d02dfc9909b69c6ecea4585ff5633e", "f34279855a7d305e2b8e0c1873f9d7bf2cee47bce4777f52985405f1b3c43569"),
    "universe": ("/_blob/b6dc5a553431ff5db9993de30c42e431", "4cc3003ba2760e5e168a3dfc77b4a6d6a9053c6b3ccae6c0bca3f438b2e09a3b"),
    "refits": ("/_blob/b64271f8b53b406e30071da8edcba445", "7c35a41d789a805668b4300ab9e8f01996cdd4a9e9dd55c87e977a07249f3e60"),
    "power_new": ("/_blob/1f4729c493ae25fa1c0650d0d17d79c7", "803863b982fff3603cb7e7b164d9a658497a0557f2871a76ece752c157e7bc13"),
}
DATASETS = {
    "summary": ("Read summary", "Counts, the programme bar and the run facts of the locked read."),
    "cells": ("The fifteen registered cells", "Statistic, 95% interval, t, p, Holm p, power in the lock, rule and development value of each cell."),
    "books": ("Long-short books by model and horizon", "Rank IC, gross and net per period at 7 and 10 bp per side, for 8 models at 1, 4 and 24 h."),
    "groups": ("Volatility by coin group and bucket (S6)", "D-P against V0 by coin group and by market-state bucket at each horizon."),
    "decomp": ("P-vol-1 by market-state bucket", "Hours, bucket means and each bucket's share of the P-vol-1 statistic."),
    "contrasts": ("Secondary contrasts (S1–S4, S8)", "Depth, cross-coin attention, news map, archive mix and long-history contrasts."),
    "sizing": ("Volatility-targeted baskets (S5)", "The equal-weight basket sized by D-P or V0, and held unscaled."),
    "coverage": ("Forecast coverage", "Rows eligible, expected and scored by year and horizon."),
    "newscov": ("News coverage by month", "Hours covered by the news runs, with all archives and without CryptoCompare."),
    "universe": ("Monthly coin universe", "The 30 members of each month, with the tokens of PREREG note N1."),
    "refits": ("Model refits", "Rows and run time of each quarterly refit, and the networks' epochs by seed."),
    "power_new": ("Power for a new read", "Data a powered read of each proposal would need (DESIGN_RULES §3)."),
}
CALC_FIELDS = {"bookx": {"n_books", "ic_t_min", "ic_t_max", "net1_min", "net1_max", "net4_max", "t24_max"},
               "retci": {"cell", "lo_bp", "hi_bp"}}
FORMATS = {"int", "f0", "f1", "f2", "f3", "f4", "s1", "s2", "r3", "sr3", "pct0", "pct1", "pct2", "g", "text"}
DRAWINGS = {"v", "tbl", "forest", "devtest", "decomp", "books", "newscov"}
TOKEN = re.compile(r"\{\{([a-z_0-9]+)\.([A-Za-z_0-9]+)@([^|}]+)\|([a-z0-9]+)\}\}")


class BuildError(Exception):
    pass


def load():
    D, raw = {}, {}
    for n in NAMES:
        b = (PAGE / f"{n}.json").read_bytes()
        raw[n] = b
        D[n] = json.loads(b)["rows"]
    return D, raw


def calcs(D):
    """The page's dash.calc results, computed the same way as charts.js."""
    B = D["books"]
    at = lambda h: [b for b in B if b["horizon_h"] == h]
    bookx = [{"n_books": len(B), "ic_t_min": min(b["rank_ic_t"] for b in B), "ic_t_max": max(b["rank_ic_t"] for b in B),
              "net1_min": min(b["net7_bp"] for b in at(1)), "net1_max": max(b["net7_bp"] for b in at(1)),
              "net4_max": max(b["net7_bp"] for b in at(4)), "t24_max": max(b["net7_t"] for b in at(24))}]
    retci = [{"cell": c["cell"], "lo_bp": c["ci95_lo"] * 1e4, "hi_bp": c["ci95_hi"] * 1e4}
             for c in D["cells"] if re.match(r"^(P|N)-ret-", c["cell"])]
    return {"bookx": bookx, "retci": retci}


def fmt(v, code):
    """Python twin of charts.js X.fmt, for the preview (d3 prints a minus sign where this prints a hyphen)."""
    if v is None or v == "":
        return "—"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if code == "text" or not isinstance(v, (int, float)):
        return str(v)
    if code == "int":
        return f"{int(round(v)):,}"
    if code[0] == "f":
        return f"{v:.{int(code[1])}f}"
    if code[0] == "s" and code[1].isdigit():
        return f"{v:+.{int(code[1])}f}"
    if code in ("r3", "sr3"):
        if v == 0:
            return "0"
        d = 2 - int(math.floor(math.log10(abs(v))))
        s = f"{round(v, d):.{max(d, 0)}f}"
        if "." in s:
            s = s.rstrip("0").rstrip(".")
        return ("+" + s if v > 0 else s) if code == "sr3" else s
    if code.startswith("pct"):
        return f"{v * 100:.{int(code[3])}f}%"
    if code == "g":
        return format(v, ".6g")
    raise BuildError(f"unknown format {code}")


def select(rows, sel):
    if sel.isdigit():
        i = int(sel)
        if i >= len(rows):
            raise BuildError(f"row {i} is past the {len(rows)} rows")
        return rows[i]
    conds = [kv.split("=", 1) for kv in sel.split("&")]
    if any(len(c) != 2 for c in conds):
        raise BuildError(f"selector {sel!r} is not col=value pairs")
    hit = [r for r in rows if all(str(r.get(k)) == v for k, v in conds)]
    if len(hit) != 1:
        raise BuildError(f"selector {sel!r} matches {len(hit)} rows")
    return hit[0]


def enc(s):
    return s.replace("%", "%25").replace("&", "%26").replace("=", "%3D")


def expand(src, D, C):
    """Marks in place of tokens; the same text with the values, for the preview."""
    preview = []

    def one(m, for_preview):
        source, field, sel, code = m.groups()
        rows = D.get(source, C.get(source))
        if rows is None:
            raise BuildError(f"mark names no dataset or calc: {source}")
        fields = set(rows[0]) if source in D else CALC_FIELDS[source]
        if field not in fields:
            raise BuildError(f"{source} has no column {field}")
        if code not in FORMATS:
            raise BuildError(f"unknown format {code} in {m.group(0)}")
        row = select(rows, sel)
        if for_preview:
            return fmt(row[field], code)
        if sel.isdigit():
            where = f'data-row="{sel}"'
        else:
            pairs = "&".join(f"{enc(k)}={enc(v)}" for k, v in (kv.split("=", 1) for kv in sel.split("&")))
            where = f'data-where="{html.escape(pairs, quote=True)}"'
        return (f'<span class="xa-v dash-skeleton" data-draw="v" data-source="{source}" data-field="{field}" '
                f'{where} data-fmt="{code}">—</span>')

    out = TOKEN.sub(lambda m: one(m, False), src)
    text = TOKEN.sub(lambda m: one(m, True), src)
    if "{{" in out or "}}" in out:
        raise BuildError("a mark is malformed: " + out[out.find("{{"):][:80])
    preview.append(text)
    return out, preview[0]


ATTR = re.compile(r'([a-z-]+)="([^"]*)"')


def check_structure(out, js, D, C):
    # tables
    for tm in re.finditer(r"<table([^>]*)>(.*?)</table>", out, re.S):
        a = dict(ATTR.findall(tm.group(1)))
        src = a.get("data-source")
        if src not in D:
            raise BuildError(f"table names no dataset: {src}")
        cols = set(D[src][0])
        ths = [dict(ATTR.findall(t)) for t in re.findall(r"<th(?=[\s>])([^>]*)>", tm.group(2))]
        for th in ths:
            if th.get("data-field") not in cols:
                raise BuildError(f"table on {src}: no column {th.get('data-field')}")
            if th.get("data-fmt", "text") not in FORMATS:
                raise BuildError(f"table on {src}: unknown format {th.get('data-fmt')}")
        key = a.get("data-row-key", "").split(",")
        if not all(k in cols for k in key):
            raise BuildError(f"table on {src}: key {key} is not columns")
        if not all(any(th.get("data-field") == k for th in ths) for k in key):
            raise BuildError(f"table on {src}: key {key} is not shown")
        vals = [tuple(str(r[k]) for k in key) for r in D[src]]
        if len(set(vals)) != len(vals):
            raise BuildError(f"table on {src}: key {key} is not unique")
        if not re.search(r'<tbody data-draw="tbl"></tbody>', tm.group(2)):
            raise BuildError(f"table on {src}: tbody is not an empty tbl drawing")
    # drawings
    for el in re.finditer(r"<(\w+)([^>]*\bdata-draw=\"([a-z]+)\"[^>]*)>(.*?)</\1>", out, re.S):
        name, inner = el.group(3), el.group(4)
        if name not in DRAWINGS:
            raise BuildError(f"unknown drawing {name}")
        if inner not in ("", "—"):
            raise BuildError(f"drawing {name} is stored with content: {inner[:40]!r}")
        a = dict(ATTR.findall(el.group(2)))
        for s in a.get("data-source", "").split():
            if s not in D and s not in C:
                raise BuildError(f"drawing {name} names no dataset: {s}")
    for name in DRAWINGS:
        if f"dash.draw('{name}'" not in js:
            raise BuildError(f"charts.js does not define drawing {name}")
    for name in CALC_FIELDS:
        if f"dash.calc('{name}'" not in js:
            raise BuildError(f"charts.js does not declare calc {name}")
    if not out.startswith('<meta name="dash-one-writer">\n<meta name="dash-form" content="freeform">'):
        raise BuildError("the page does not open with the one-writer and form lines")


def claims(D, C):
    """Each sentence-level claim of the page, tested on the data files. Returns the failed claims."""
    S = D["summary"][0]
    cell = {r["cell"]: r for r in D["cells"]}
    B = D["books"]
    grp = {(r["horizon_h"], r["group"]): r for r in D["groups"]}
    con = {(r["comparison"], r["horizon_h"]): r for r in D["contrasts"]}
    siz = {r["basket"]: r for r in D["sizing"]}
    dec = {r["bucket"]: r for r in D["decomp"]}
    vol = [c for c in D["cells"] if c["target"] == "volatility"]
    members = set()
    for r in D["universe"]:
        members |= {x.strip() for x in r["members"].split(",")}
    refit_months = [int(r["refit"][:4]) * 12 + int(r["refit"][5:7]) for r in D["refits"]]
    P = "propose a powered read on new data"
    tests = [
        ("no cell passes, and the summary agrees",
         S["cells_passing"] == 0 and not any(c["passes"] for c in D["cells"]) and S["cells"] == len(D["cells"]) == 15),
        ("none could: no cell confirmatory, largest power below 0.5 and equal to the cells' largest",
         not any(c["confirmatory"] for c in D["cells"]) and S["largest_power"] < 0.5
         and abs(max(c["power_in_lock"] for c in D["cells"]) - S["largest_power"]) < 1e-9),
        ("the smallest Holm p is P-vol-4's", S["min_holm_cell"] == "P-vol-4"
         and min(D["cells"], key=lambda c: c["holm_p"])["cell"] == "P-vol-4"
         and abs(cell["P-vol-4"]["holm_p"] - S["min_holm"]) < 5e-5),
        ("N stays at N* less this read's fifteen", S["n_after"] == S["n_star"] - 15),
        ("the tile's N-ret-4 needs fewer years than P-vol-4",
         {r["cell"]: r for r in D["power_new"]}["N-ret-4"]["years_needed"]
         < {r["cell"]: r for r in D["power_new"]}["P-vol-4"]["years_needed"]),
        ("every model ranks coins: every rank IC positive", all(b["rank_ic"] > 0 for b in B)),
        ("every 1 h book loses at 7 bp", all(b["net7_bp"] < 0 for b in B if b["horizon_h"] == 1)),
        ("the 4 h books are near zero or below (best under 0.5 bp)",
         max(b["net7_bp"] for b in B if b["horizon_h"] == 4) < 0.5),
        ("every 24 h book is positive and none has t >= 2",
         all(b["net7_bp"] > 0 and b["net7_t"] < 2 for b in B if b["horizon_h"] == 24)),
        ("the 24 h effect is generic: ridge and gbm 24 h books positive",
         all(b["net7_bp"] > 0 for b in B if b["horizon_h"] == 24 and b["model"] in ("ridge", "gbm"))),
        ("news made the forecasts worse: N-vol ratios above 1 at every horizon",
         all(cell[f"N-vol-{h}"]["value"] > 1 for h in (1, 4, 24))),
        ("the largest t is P-vol-4's, and no t reaches the bar",
         max(D["cells"], key=lambda c: c["t"])["cell"] == "P-vol-4" and max(c["t"] for c in D["cells"]) < S["bar_z"]),
        ("development to test: the 4 h gain held (both below 1, within 0.01)",
         cell["P-vol-4"]["value"] < 1 and cell["P-vol-4"]["value_dev"] < 1
         and abs(cell["P-vol-4"]["value"] - cell["P-vol-4"]["value_dev"]) < 0.01),
        ("development to test: the 24 h gain reversed", cell["P-vol-24"]["value_dev"] < 1 < cell["P-vol-24"]["value"]),
        ("the returns fell too", cell["P-ret-24"]["value"] < cell["P-ret-24"]["value_dev"]
         and cell["P-ret-4"]["value"] < cell["P-ret-4"]["value_dev"]),
        ("P-vol-4: propose, interval above zero, not confirmatory",
         cell["P-vol-4"]["rule"] == P and cell["P-vol-4"]["ci95_lo"] > 0 and not cell["P-vol-4"]["confirmatory"]),
        ("P-vol-4: most of the gain is in 2025", cell["P-vol-4"]["y2025"] > 2 * cell["P-vol-4"]["y2026"] >= 0),
        ("P-vol-1: measurement only, the best ratio of the read",
         cell["P-vol-1"]["rule"] == "measurement only" and min(vol, key=lambda c: c["value"])["cell"] == "P-vol-1"),
        ("bucket 5: under 5% of the hours, over half of the statistic",
         dec["bucket 5"]["share_of_hours"] < 0.05 and dec["bucket 5"]["share_of_statistic"] > 0.5),
        ("the buckets partition the hours and their contributions add to P-vol-1's statistic",
         sum(r["hours"] for r in D["decomp"]) == S["hours"]
         and abs(sum(r["contribution"] for r in D["decomp"]) - cell["P-vol-1"]["statistic"]) < 1e-4),
        ("P-vol-24: measurement only and reversed", cell["P-vol-24"]["rule"] == "measurement only"
         and cell["P-vol-24"]["value"] > 1),
        ("B-vol: all measurement only", all(cell[f"B-vol-{h}"]["rule"] == "measurement only" for h in (1, 4, 24))),
        ("BTC/ETH: D-P beat V0 at 1 h and 4 h, not at 24 h",
         grp[(1, "BTC/ETH")]["ratio"] < 1 and grp[(4, "BTC/ETH")]["ratio"] < 1 and grp[(24, "BTC/ETH")]["ratio"] > 1),
        ("P-ret-4: stop, interval wholly below zero",
         cell["P-ret-4"]["rule"] == "stop" and cell["P-ret-4"]["ci95_hi"] < 0
         and {r["cell"]: r for r in C["retci"]}["P-ret-4"]["hi_bp"] < 0),
        ("P-ret-24: measurement only", cell["P-ret-24"]["rule"] == "measurement only"),
        ("B-ret: measurement only; the timing book beat the basket at 10 bp at both horizons",
         all(cell[f"B-ret-{h}"]["rule"] == "measurement only"
             and cell[f"B-ret-{h}"]["timing_net_hR_bp"] > cell[f"B-ret-{h}"]["long_net_hR_bp"] for h in (4, 24))),
        ("the basket held long lost money", siz["EW basket held long, unscaled"]["ann_return_pct"] < 0),
        ("N-vol-4: stop, interval below zero", cell["N-vol-4"]["rule"] == "stop" and cell["N-vol-4"]["ci95_hi"] < 0),
        ("N-ret-4: propose; positive at 10 bp; 7 bp interval includes zero; D-PN's own net at 10 bp negative",
         cell["N-ret-4"]["rule"] == P and cell["N-ret-4"]["diff_hR_bp"] > 0
         and cell["N-ret-4"]["t_lo"] < 0 < cell["N-ret-4"]["t_hi"] and cell["N-ret-4"]["pn_net_hR_bp"] < 0),
        ("N-ret-24: measurement only", cell["N-ret-24"]["rule"] == "measurement only"),
        ("news without CryptoCompare worse than no news at every horizon",
         all(con[("D-PN-noCC vs D-P", h)]["t"] < 0 and con[("D-PN-noCC vs D-P", h)]["ratio"] > 1 for h in (1, 4, 24))),
        ("no news coverage after 2026-05", all(r["covered_union"] == 0 and r["covered_nocc"] == 0
                                               for r in D["newscov"] if r["month"] > "2026-05")),
        ("covered hours and hours equal the monthly sums",
         sum(r["covered_union"] for r in D["newscov"]) == S["covered_hours"]
         and sum(r["hours"] for r in D["newscov"]) == S["hours"]),
        ("depth: no |t| >= 2 against gbm", all(abs(con[("D-P vs gbm", h)]["t"]) < 2 for h in (1, 4, 24))),
        ("depth: a gain over ridge at 4 h (ratio below 1, t >= 2)",
         con[("D-P vs ridge", 4)]["ratio"] < 1 and con[("D-P vs ridge", 4)]["t"] >= 2),
        ("S2 and S8: no |t| >= 2", all(abs(r["t"]) < 2 for r in D["contrasts"] if r["family"] in ("S2", "S8"))),
        ("sizing left every Sharpe ratio negative", all(r["sharpe"] < 0 for r in D["sizing"])),
        ("neither proposal can be powered in a useful time (over 10 years each)",
         all(r["years_needed"] > 10 for r in D["power_new"])),
        ("the window's coins are the distinct members of the monthly universes",
         len(members) == S["symbols_test_window"]),
        ("eight quarterly refits", len(D["refits"]) == S["refits"] == 8
         and all(b - a == 3 for a, b in zip(refit_months, refit_months[1:]))),
        ("every year and horizon scored at least 99.5% of rows expected", all(r["share"] >= 0.995 for r in D["coverage"])),
        ("every month had 30 coins", all(r["symbols"] == 30 for r in D["universe"])),
        ("the quality gate passed", S["gate"] == "passed"),
        ("the test months include PREREG note N1's tokens", any(r["n1_tokens"] != "none" for r in D["universe"])),
    ]
    return [name for name, ok in tests if not ok]


def check_uploads(raw):
    for n in NAMES:
        h = hashlib.sha256(raw[n]).hexdigest()
        if h != UPLOADS[n][1]:
            raise BuildError(f"{n}.json is not the uploaded file (sha256 {h[:12]} against {UPLOADS[n][1][:12]})")


def build(src, js, D, raw, C=None):
    C = C or calcs(D)
    check_uploads(raw)
    out, text = expand(src, D, C)
    check_structure(out, js, D, C)
    failed = claims(D, C)
    if failed:
        raise BuildError("claims that do not hold: " + "; ".join(failed))
    return out, text


def docs(out, js, commit):
    now = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    d = {"dash/meta": {"title": "xa-2 locked read: crypto cross-asset network, 2025–26", "lang": "en"},
         "files/index.html": {"text": out}, "files/charts.js": {"text": js}}
    for n in NAMES:
        title, desc = DATASETS[n]
        d[f"datasets/{n}"] = {"title": title, "description": desc,
                              "source": {"kind": "file", "url": UPLOADS[n][0], "name": f"{n}.json", "format": "json"},
                              "updated": {"at": now, "by": f"results2.py (commit {commit})"}, "fixed": True}
    return d


def selftest(src, js, D, raw):
    faults = []

    def expect(name, fn, needle):
        try:
            fn()
        except BuildError as e:
            ok = needle in str(e)
            faults.append((name, ok, str(e)[:110]))
            return
        faults.append((name, False, "not caught"))

    def with_data(mut):
        D2 = copy.deepcopy(D)
        mut(D2)
        return lambda: build(src, js, D2, raw)

    expect("token: wrong column", lambda: build(src.replace("{{summary.cells_passing@0|int}}",
                                                            "{{summary.cells_pass@0|int}}", 1), js, D, raw),
           "has no column cells_pass")
    expect("token: selector matches no row", lambda: build(src.replace("cell=P-vol-4|f2}}", "cell=P-vol-5|f2}}", 1),
                                                           js, D, raw), "matches 0 rows")
    expect("token: unknown dataset", lambda: build(src.replace("{{bookx.", "{{bookz.", 1), js, D, raw),
           "names no dataset or calc: bookz")
    expect("table: wrong column", lambda: build(src.replace('data-field="net7_se_bp"', 'data-field="net7_sd_bp"', 1),
                                                js, D, raw), "no column net7_sd_bp")
    expect("table: key not unique", lambda: build(src.replace('data-row-key="model,horizon_h"', 'data-row-key="model"', 1),
                                                  js, D, raw), "is not unique")
    expect("drawing stored with content", lambda: build(src.replace('data-source="decomp" style="min-height: 250px"></div>',
                                                                    'data-source="decomp" style="min-height: 250px">x</div>', 1),
                                                        js, D, raw), "stored with content")
    expect("chart names a missing dataset", lambda: build(src.replace('data-source="cells summary"', 'data-source="cells summ"', 1),
                                                          js, D, raw), "names no dataset: summ")
    expect("drawing missing from charts.js", lambda: build(src, js.replace("dash.draw('newscov'", "dash.draw('newscov2'"), D, raw),
           "does not define drawing newscov")

    def m1(d):
        d["books"][[i for i, b in enumerate(d["books"]) if b["horizon_h"] == 24][3]]["net7_bp"] = -0.5
    expect("data: a 24 h book loses", with_data(m1), "every 24 h book is positive")

    def m2(d):
        d["summary"][0]["cells_passing"] = 1
    expect("data: a cell passes", with_data(m2), "no cell passes")

    def m3(d):
        d["newscov"][-4]["covered_union"] = 24
    expect("data: news coverage after 2026-05", with_data(m3), "no news coverage after 2026-05")

    def m4(d):
        next(c for c in d["cells"] if c["cell"] == "P-vol-24")["value_dev"] = 1.01
    expect("data: the 24 h gain did not reverse", with_data(m4), "the 24 h gain reversed")

    def m5(d):
        next(c for c in d["cells"] if c["cell"] == "N-ret-4")["pn_net_hR_bp"] = 0.4
    expect("data: the news book makes money at 10 bp", with_data(m5), "D-PN's own net at 10 bp negative")

    def m6(d):
        next(r for r in d["decomp"] if r["bucket"] == "bucket 5")["share_of_statistic"] = 0.4
    expect("data: bucket 5 carries less than half", with_data(m6), "bucket 5")

    expect("upload: a data file differs from the upload",
           lambda: build(src, js, D, dict(raw, sizing=raw["sizing"] + b" ")), "is not the uploaded file")

    for name, ok, msg in faults:
        print(f"{name:42s} -> {'caught' if ok else 'MISSED'}: {msg}")
    missed = [n for n, ok, _ in faults if not ok]
    if missed:
        print(f"selftest: {len(missed)} of {len(faults)} planted faults missed")
        sys.exit(1)
    build(src, js, D, raw)
    print(f"selftest: clean page builds; {len(faults)} of {len(faults)} planted faults caught")


def main():
    src = (HERE / "index.src.html").read_text(encoding="utf-8")
    js = (HERE / "charts.js").read_text(encoding="utf-8")
    D, raw = load()
    if "--selftest" in sys.argv:
        selftest(src, js, D, raw)
        return
    commit = sys.argv[sys.argv.index("--commit") + 1] if "--commit" in sys.argv else "unknown"
    try:
        out, text = build(src, js, D, raw)
    except BuildError as e:
        print("BUILD FAILED:", e)
        sys.exit(1)
    (HERE / "index.html").write_text(out, encoding="utf-8")
    PREVIEW.write_text(re.sub(r"\n{3,}", "\n\n", re.sub(r"<[^>]+>", "", re.sub(r"<style>.*?</style>", "", text, flags=re.S))),
                       encoding="utf-8")
    dbdir = HERE / "db"
    dbdir.mkdir(exist_ok=True)
    for path, doc in docs(out, js, commit).items():
        (dbdir / (path.replace("/", "__") + ".json")).write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    n_marks = len(TOKEN.findall(src))
    print(f"built index.html: {n_marks} value marks, {out.count('<table')} tables, "
          f"{len(set(re.findall(r'data-draw=\"([a-z]+)\"', out)))} drawing names; {len(claims(D, calcs(D)))} failed claims; "
          f"{len(list(dbdir.glob('*.json')))} documents in db/; sizes index {len(out.encode())} B, charts {len(js.encode())} B")


if __name__ == "__main__":
    main()
