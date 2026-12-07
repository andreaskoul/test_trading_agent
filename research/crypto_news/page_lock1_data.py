"""Data files for the lock-1 results page, copied from the read's own records (no number is recomputed).

Inputs (repository, branch local/elegant-thompson-cqowrb):
  reports/research/crypto_news/READ_validation.json  (commit 81884cbc, written by read.py under LOCK.json)
  reports/research/crypto_news/POSTHOC_shrink.json   (commit 6ce57380, exploratory, not registered)
Each output is JSON {rows, meta}; meta carries this script's own text and the inputs' sha256.
"""
import hashlib
import json
import os
import sys

REP = "/home/user/test_trading_agent/reports/research/crypto_news"
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)
SRC = open(os.path.abspath(__file__)).read()
R = json.load(open(f"{REP}/READ_validation.json"))
P = json.load(open(f"{REP}/POSTHOC_shrink.json"))
sha = {f: hashlib.sha256(open(f"{REP}/{f}", "rb").read()).hexdigest()[:12]
       for f in ("READ_validation.json", "POSTHOC_shrink.json")}
LABEL = {"primary": "Primary (A4)", "registered": "Registered table (A4.3)", "S1_news_alone": "S1 news alone",
         "S2_eth": "S2 ETH", "S3_eth_residual": "S3 ETH residual", "S4_umap5": "S4 UMAP-5", "S4_umap20": "S4 UMAP-20",
         "S4_pca10": "S4 PCA-10", "S4c_contrast": "S4c UMAP-10 vs PCA-10", "S5_variance": "S5 log variance"}
REPL = {"A1": "A1", "A2:umap10": "A2 UMAP-10", "A2:umap5": "A2 UMAP-5", "A2:umap20": "A2 UMAP-20",
        "A2:pca10": "A2 PCA-10", "A3:loose": "A3 loose", "A3:tight": "A3 tight"}


def meta(inputs):
    return [{"label": "make_dash_data.py", "value": SRC, "type": "code", "lang": "python"},
            {"label": "Input", "value": ", ".join(f"{f} (sha256 {sha[f]}…)" for f in inputs)}]


def dump(name, rows, inputs=("READ_validation.json",)):
    json.dump({"rows": rows, "meta": meta(inputs)}, open(os.path.join(OUT, name), "w"), indent=0, allow_nan=False)
    print(name, len(rows))


def hp(x):
    return "" if x is None else ("depth %d, %d rounds" % tuple(x) if isinstance(x, list) else "α %g" % x)


def r(x, d=6):
    return None if x is None else round(float(x), d)


# headline: one row of counts, each taken from R["summary"] or R["gate"]
S = R["summary"]
sec = S["secondary"]
dump("headline.json", [{
    "primary_cells": len(R["a4"]), "primary_pass": len(S["primary_pass"]),
    "registered_cells": len(R["registered"]), "registered_pass": len(S["registered_pass"]),
    "secondary_families": S["n_secondary_families"], "secondary_tests": S["n_secondary_tests"],
    "secondary_all_conditions": sum(len(v["all_conditions"]) for v in sec.values()),
    "secondary_holm_sig": sum(v["holm_le_0.05"] for v in sec.values()),
    "secondary_bonferroni": sum(len(v["raw_p_le_bonferroni"]) for v in sec.values()),
    "bonferroni_threshold": r(S["bonferroni_threshold"], 7),
    "gate_passed": "passed" if R["gate"]["passed"] else "failed",
    "window": f"{R['window'][0]} to {R['window'][1][:10]}", "code": R["code_sha256"][:12],
    "candles": R["rows"]["15m"]["candles"]}])

dump("families.json", [{"family": LABEL[f], "key": f, "tests": v["tests"], "holm_sig": v["holm_le_0.05"],
                        "all_conditions": len(v["all_conditions"]), "bonferroni": len(v["raw_p_le_bonferroni"])}
                       for f, v in sec.items()])

cells = []
tabs = [("primary", R["a4"]), ("registered", R["registered"])] + \
       [(f, c) for f, c in R["secondary"].items() if f != "S4c_contrast"]
for fam, cs in tabs:
    for k, c in cs.items():
        H, rep, kind = k.split("|")
        cond = c["conditions"]
        pl = c.get("placebo_gain") or {}
        row = {"id": f"{fam}|{k}", "family": LABEL[fam], "key": fam, "horizon": H, "rep": REPL[rep], "model": kind,
               "cell": f"{H} {REPL[rep]} {kind}", "hp": hp(c["hp"]), "hp_bench": hp(c["hp_bench"]), "n": c["n"],
               "gain": r(c["gain"]), "stat": r(c.get("cw_t", c.get("dm_t")), 3),
               "stat_name": "DM t" if "dm_t" in c else "CW t", "p": r(c["p"], 7), "holm_p": r(c["holm_p"], 7),
               "g2022": r(c["gain_by_period"]["2022"]), "g2023": r(c["gain_by_period"]["2023"]),
               "g2024": r(c["gain_by_period"]["2024"]),
               "sign5_bp": r(c["sign_5bp"] * 1e4, 3) if "sign_5bp" in c else None,
               "sign10_bp": r(c["sign_10bp"] * 1e4, 3) if "sign_10bp" in c else None,
               "long_share": r(c.get("long_share"), 4),
               "pl52": r(pl.get("52")), "pl104": r(pl.get("104")), "pl156": r(pl.get("156")),
               "pl208": r(pl.get("208")),
               "pl_min": r(min(pl.values())) if pl else None, "pl_max": r(max(pl.values())) if pl else None,
               "c1": cond.get("1_holm"), "c2": cond.get("2_gain"), "c3": cond.get("3_periods"),
               "c4": cond.get("4_sign"), "c5": cond.get("5_placebo"),
               "failed": ", ".join(x.split("_")[0] for x, ok in cond.items() if not ok) or "none",
               "verdict": "meets all" if c["pass"] else "fails"}
        for c_ in ("gain", "g2022", "g2023", "g2024", "pl52", "pl104", "pl156", "pl208", "pl_min", "pl_max"):
            row[c_ + "_pct"] = None if row[c_] is None else round(row[c_] * 100, 4)    # R² or QLIKE gain in %
        cells.append(row)
dump("cells.json", cells)

dump("contrast.json", [{"id": k, "horizon": k.split("|")[0], "model": k.split("|")[1],
                        "r2_umap10_pct": round(c["r2_umap10"] * 100, 4), "r2_pca10_pct": round(c["r2_pca10"] * 100, 4), "dm_t": r(c["dm_t"], 3),
                        "p": r(c["p"], 5), "holm_p": r(c["holm_p"], 5), "direction": c["direction"], "n": c["n"]}
                       for k, c in R["secondary"]["S4c_contrast"].items()])

dump("posthoc.json", [{"id": k, "family": LABEL[k.split(" ")[0] if k.split(" ")[0] != "a4" else "primary"],
                       "cell": k.split(" ")[1].replace("|", " ").replace("A2:", "A2 ").replace("A3:", "A3 "),
                       "penalty": o["hp"], "penalty_bench": o["hp_bench"], "n": o["n"],
                       "gain_registered": r(o["gain_json"]), "gain_bench_alone": r(o["gain_shrink"]),
                       "gain_equal_penalty": r(o["gain_same_penalty"]), "cw_t_equal_penalty": r(o["cw_t_same_penalty"], 3),
                       "p_equal_penalty": r(o["p_same_penalty"], 5), "holm_p_registered": r(o["holm_p_json"], 5),
                       "gain_registered_pct": round(o["gain_json"] * 100, 4),
                       "gain_bench_alone_pct": round(o["gain_shrink"] * 100, 4),
                       "gain_equal_penalty_pct": round(o["gain_same_penalty"] * 100, 4)}
                      for k, o in P["cells"].items()], inputs=("POSTHOC_shrink.json",))

cov = []
for f, byH in R["family_rows"].items():
    for H, x in byH.items():
        cov.append({"id": f"{f}|{H}", "family": LABEL[f], "horizon": H, "rows": x["rows"], "candles": x["candles"],
                    "share_pct": round(100 * x["rows"] / x["candles"], 2)})
dump("coverage.json", cov)
dump("headlines.json", [{"year": y, "kept": n} for y, n in sorted(R["kept_headlines"].items())])
