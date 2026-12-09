"""The H1 power table and the actual N (PLAN_H1_reruns.md §5, Clarification C2).

    python -I research/headline_quality/power_h1.py
Reads the two committed development records of the clean root:
  * reports/research/crypto_news_hq/READ_dry.json: the 28 A4 cells' power at N* = 147 (`h1_admission`), written by
    read.py's dry run. Its quality gate must have passed and its code hash must be the code at HEAD.
  * reports/research/news_buckets_hq/DEV_POOLED.json: the 24 primary cells' power (C arm, the four S algorithms ×
    three windows × {return, volatility}), run with N = 147. Its gate must have passed.
N = 95 + (cn-1h cells with P >= 0.5) + (nb-1h cells with P >= 0.5). Writes reports/research/headline_quality/
POWER_H1.json and .md, from which both locks take N. Exits non-zero, after writing, if an input check fails.
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research")
N_BEFORE, N_STAR = 95, 147


def sha256(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def code_hash():
    d = os.path.join(REPO, "research", "crypto_news")
    h = hashlib.sha256()
    for f in sorted(os.listdir(d)):
        if f.endswith(".py"):
            h.update(f.encode())
            h.update(open(os.path.join(d, f), "rb").read())
    return h.hexdigest()


def nb_power(pooled, algs):
    power = {}
    for c in pooled["cells"]:
        if c["arm"] == "C" and c["alg"] in algs:
            for t in "RV":
                power[f"{c['alg']}|{c['H']}|{t}"] = float(c[t]["P"]) if c["K"] else 0.0
    return power


def main():
    fails = []
    dry_p = os.path.join(REP, "crypto_news_hq", "READ_dry.json")
    pooled_p = os.path.join(REP, "news_buckets_hq", "DEV_POOLED.json")
    dry, pooled = json.load(open(dry_p)), json.load(open(pooled_p))
    if dry.get("mode") != "dry" or not dry["gate"]["passed"]:
        fails.append(f"cn-1h dry run: gate {dry['gate']}")
    if dry["code_sha256"] != code_hash():
        fails.append("cn-1h dry run was not made by the code at HEAD")
    ad = dry.get("h1_admission")
    if not ad or ad["N_star"] != N_STAR or len(ad["power"]) != 28:
        fails.append("cn-1h dry run has no 28-cell H1 power table at N* = 147")
    if pooled["N"] != N_STAR:
        fails.append(f"nb-1h development pass: N {pooled['N']}, not {N_STAR}")
    nb_stopped = bool(pooled["gate_failures"])        # C3: a failed development gate stops nb-1h; it spends nothing
    sys.path.insert(0, os.path.join(REPO, "research", "news_buckets"))
    import bk                                                                 # the study's own list of algorithms
    algs = tuple(bk.ALGS)
    cn = {k: float(v) for k, v in (ad or {}).get("power", {}).items()}
    nb = nb_power(pooled, algs)
    if len(nb) != 24:
        fails.append(f"nb-1h: {len(nb)} primary power entries, expected 24")
    cn_spent = sorted(k for k, v in cn.items() if v >= 0.5)
    nb_spent = [] if nb_stopped else sorted(k for k, v in nb.items() if v >= 0.5)
    N = N_BEFORE + len(cn_spent) + len(nb_spent)
    doc = {"plan": "reports/research/headline_quality/PLAN_H1_reruns.md (§5, C2)", "N_before": N_BEFORE,
           "N_star": N_STAR, "N": N, "alpha": 0.10 / N,
           "inputs": {"READ_dry.json": sha256(dry_p), "DEV_POOLED.json": sha256(pooled_p)},
           "cn1h": {"power": cn, "spent": cn_spent}, "nb1h": {"power": nb, "spent": nb_spent,
                                                       "status": ("stopped at its development gate (C3): not locked, "
                                                                  "not read" if nb_stopped else "admitted to the lock"),
                                                       "gate_failures": pooled["gate_failures"]},
           "checks_failed": fails}
    out = os.path.join(REP, "headline_quality", "POWER_H1")
    json.dump(doc, open(out + ".json", "w"), indent=1)
    L = ["# H1 power table and N (PLAN_H1_reruns.md §5, C2)", "",
         f"Power at N\\* = {N_STAR} (z = Φ⁻¹(1 − 0.10/{N_STAR})). A cell with P ≥ 0.5 is spent. "
         f"N = {N_BEFORE} + {len(cn_spent)} (cn-1h) + {len(nb_spent)} (nb-1h) = **{N}**; α = 0.10/N = {0.10 / N:.6f}.",
         "", "Inputs (sha256): " + ", ".join(f"`{k}` {v[:12]}" for k, v in doc["inputs"].items()) + ".", "",
         f"Input checks: {'passed' if not fails else 'FAILED: ' + '; '.join(fails)}", "",
         "## cn-1h primary (A4, 28 cells; from the dry run, development window, 2021 scored)", "",
         "| cell | P | spent |", "|---|---:|---|"]
    L += [f"| {k} | {v:.3f} | {'yes' if v >= 0.5 else 'no'} |" for k, v in cn.items()]
    L += ["", "## nb-1h primary (C arm, 24 cells; from DEV_POOLED.json, BTC record months)", "",
          f"Status: {doc['nb1h']['status']}." + (" Its P values are a record; none is spent." if nb_stopped else ""), "",
          "| cell (algorithm, window, R return / V volatility) | P | spent |", "|---|---:|---|"]
    L += [f"| {k} | {v:.3f} | {'yes' if k in nb_spent else 'no'} |" for k, v in nb.items()]
    L += ["", "Cells with P < 0.5 are precision estimates or measurement only (DESIGN_RULES rule 6) and leave N "
          "unchanged."]
    open(out + ".md", "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
