"""Write the cn-1h and cn-2h locks (PLAN_H1_reruns.md §3, §5, C2), in the format of cn-1's LOCK.json and LOCK2.json.

    CRYPTO_DATA=/home/user/crypto_data_hq python -I research/headline_quality/lock_h1.py cn1   # LOCK_hq.json
    CRYPTO_DATA=/home/user/crypto_data_hq python -I research/headline_quality/lock_h1.py cn2   # LOCK2_hq.json
Records: the code commit (HEAD; research/crypto_news must be clean and pushed), the code hash, the plan copy and its
sha256, the store revisions of STORE.json, the sha256 of each development choice file read by the read. cn1 adds N
and the power table from the committed POWER_H1.json (which must have passed its input checks). cn2 needs
EXPECTED_ROWS_lock2.json to hold its dry and validation rows. Refuses to overwrite an existing lock.
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research", "crypto_news_hq")
PLAN = "reports/research/crypto_news_hq/PREREG_crypto_news.md"
POWER = "reports/research/headline_quality/POWER_H1.json"
CHOICES = {"cn1": ("DEV_MODELS.json", "DEV_MODELS_A4.json", "DEV_SECONDARY.json", "DEV_STATE.json",
                   "EXPECTED_ROWS_hq.json"),                                  # C5
           "cn2": ("DEV_MODELS.json", "DEV_MODELS_A4.json", "DEV_SECONDARY.json", "DEV_STATE.json", "DEV_LOCK2.json",
                   "EXPECTED_ROWS_lock2.json")}


def sha256(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], capture_output=True, text=True)


def code_hash():
    d = os.path.join(REPO, "research", "crypto_news")
    h = hashlib.sha256()
    for f in sorted(os.listdir(d)):
        if f.endswith(".py"):
            h.update(f.encode())
            h.update(open(os.path.join(d, f), "rb").read())
    return h.hexdigest()


def main(which):
    if not os.path.exists(os.path.join(os.environ.get("CRYPTO_DATA", ""), "HQ.json")):
        raise SystemExit("refused: CRYPTO_DATA must be the clean root (HQ.json)")
    out = os.path.join(REP, "LOCK_hq.json" if which == "cn1" else "LOCK2_hq.json")
    if os.path.exists(out):
        raise SystemExit(f"refused: {out} exists")
    if git("status", "--porcelain", "--", "research/crypto_news", PLAN, POWER).stdout.strip():
        raise SystemExit("refused: uncommitted changes in the code, the plan or the power table")
    br = git("rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    if git("fetch", "-q", "origin", br).returncode != 0 or \
            git("diff", "--quiet", "FETCH_HEAD", "HEAD", "--", "research/crypto_news", PLAN, POWER).returncode != 0:
        raise SystemExit("refused: the code, the plan and the power table must be pushed")
    store = json.load(open(os.path.join(REP, "STORE.json")))["datasets"]
    L = {"lock": ("crypto_news lock 1, H1 (cn-1h): informative headlines only; primary family (A4) with the H1 "
                  "admission rule, registered table, 8 secondary families" if which == "cn1" else
                  "crypto_news lock 2, H1 (cn-2h): informative headlines only; measurement only"),
         "written": datetime.date.today().isoformat(), "end": "2024-12-31 23:59:59",
         "commit": git("rev-parse", "HEAD").stdout.strip(), "code_sha256": code_hash(),
         "plan": PLAN, "plan_sha256": sha256(os.path.join(REPO, PLAN)),
         "store": {k: v["revision"] for k, v in store.items()},
         "choices": {f: sha256(os.path.join(REP, f)) for f in CHOICES[which]}}
    hq_p = os.path.join(os.environ["CRYPTO_DATA"], "HQ.json")                 # the input switch, for the record
    L["hq"] = {"HQ.json_sha256": sha256(hq_p), "scores_sha256": json.load(open(hq_p))["scores_sha256"]}
    if which == "cn1":
        P = json.load(open(os.path.join(REPO, POWER)))
        if P["checks_failed"]:
            raise SystemExit(f"refused: POWER_H1.json input checks failed: {P['checks_failed']}")
        if len(P["cn1h"]["power"]) != 28:
            raise SystemExit("refused: the power table does not hold the 28 primary cells")
        L.update({"N": P["N"], "alpha": 0.10 / P["N"], "N_star": P["N_star"], "power_table": POWER,
                  "power_table_sha256": sha256(os.path.join(REPO, POWER)), "power": P["cn1h"]["power"]})
    else:
        er = json.load(open(os.path.join(REP, "EXPECTED_ROWS_lock2.json")))
        if not {"dry", "validation"} <= set(er):
            raise SystemExit("refused: EXPECTED_ROWS_lock2.json needs its dry and validation rows")
    json.dump(L, open(out, "w"), indent=1)
    print(json.dumps({k: v for k, v in L.items() if k != "power"}, indent=1))


if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] not in CHOICES:
        raise SystemExit("usage: lock_h1.py cn1|cn2")
    main(sys.argv[1])
