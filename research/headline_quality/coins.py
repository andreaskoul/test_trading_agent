"""H1 §1: informative headlines identified for every coin (counts; tests nothing).

    CRYPTO_DATA=/home/user/crypto_data CRYPTO_READ_LOCK=reports/research/news_buckets/LOCK.json \
        python -I research/headline_quality/coins.py

Kept 2020-2024 headlines (the hq-1 population). A title's coins are the union of the typed coin tags of every archive
row carrying it (news_load `coins`); CryptoCompare's categories mix topics with tickers, so a tag counts as a coin only if it
appears in a coin-only field of another archive. Writes reports/research/headline_quality/COINS.json and COINS.md: BTC, ETH and
the 90 altcoins with Binance 1-minute data, and every other ticker with >= 100 tagged headlines, per year: tagged
and informative. Coverage: every kept headline has an hq-1 flag (input_defect otherwise).
"""
import json
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import apply as HQA  # noqa: E402
import sample as SM  # noqa: E402
import news_load as NL  # noqa: E402  (on the path through sample)

REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research", "headline_quality")
YEARS = (2020, 2021, 2022, 2023, 2024)


def main():
    if NL.HQ:
        sys.exit("run from the original root")
    pop = SM.population()
    sc = HQA.scores().set_index("key")["informative"]
    pop["informative"] = pop["key"].map(sc)
    if pop["informative"].isna().any():
        sys.exit(f"input_defect: {int(pop['informative'].isna().sum())} kept headlines without a flag")
    raw = NL.load_all()[["key", "archive", "coins"]]
    vocab = frozenset().union(*raw.loc[raw["archive"] != "cryptocompare", "coins"])   # coin-only fields
    tags = raw[raw["key"].isin(set(pop["key"]))].groupby("key")["coins"].agg(lambda s: frozenset().union(*s))
    pop["coins"] = pop["key"].map(tags).map(lambda c: c if isinstance(c, frozenset) else frozenset())
    pop["year"] = pop["avail"].dt.year
    ex = pop[["key", "year", "informative", "coins"]].explode("coins").dropna(subset=["coins"])
    alts = json.load(open(os.path.join(REPO, "reports", "research", "news_buckets", "ALTS_CHECK.json")))["symbols"]
    universe = ["BTC", "ETH"] + sorted(v["code"] for v in alts.values())
    tot = ex.groupby("coins").size()
    topics = sorted(set(tot[tot >= 100].index) - set(universe) - vocab)               # CryptoCompare topics
    others = sorted(set(tot[tot >= 100].index) - set(universe) - set(topics))
    out = {"population": int(len(pop)), "informative": int(pop["informative"].sum()),
           "untagged": int((pop["coins"].map(len) == 0).sum()),
           "untagged_informative": int(((pop["coins"].map(len) == 0) & pop["informative"]).sum()),
           "excluded_topic_tags": topics, "coins": {}}
    for c in universe + others:
        e = ex[ex["coins"] == c]
        out["coins"][c] = {"binance_1m": c in universe, "tagged": int(len(e)), "informative": int(e["informative"].sum()),
                           "by_year": {int(y): [int((e["year"] == y).sum()), int(e.loc[e["year"] == y, "informative"].sum())]
                                       for y in YEARS}}
    json.dump(out, open(os.path.join(REP, "COINS.json"), "w"), indent=1)
    L = ["# Informative headlines for every coin (H1 §1)", "",
         "Written by `research/headline_quality/coins.py`. Kept headlines 2020–2024; coins from the archives' typed "
         "coin fields (union over a title's rows); informative = the frozen hq-1 flag. Counts only: nothing is tested.",
         "", f"Kept headlines {out['population']:,}; informative {out['informative']:,}; with no coin tag "
         f"{out['untagged']:,} (informative {out['untagged_informative']:,}). A headline tagged with several coins "
         "counts once for each. A tag counts as a coin only if it appears in a coin-only field (CryptoPanic "
         "currencies, KateLabs coins, CryptoVision coin type); CryptoCompare topic categories are excluded: "
         + ", ".join(topics) + ".", "",
         "| coin | Binance 1m | tagged | informative | share | " + " | ".join(f"{y} (tagged / inf.)" for y in YEARS)
         + " |", "|---|---|---:|---:|---:|" + "---:|" * len(YEARS)]
    rows = sorted(out["coins"].items(), key=lambda kv: -kv[1]["tagged"])
    for c, v in rows:
        sh = f"{v['informative'] / v['tagged']:.0%}" if v["tagged"] else "–"
        L.append(f"| {c} | {'yes' if v['binance_1m'] else 'no'} | {v['tagged']:,} | {v['informative']:,} | {sh} | "
                 + " | ".join(f"{a:,} / {b:,}" for a, b in v["by_year"].values()) + " |")
    open(os.path.join(REP, "COINS.md"), "w").write("\n".join(L) + "\n")
    print(f"{len(rows)} coins; population {out['population']}, informative {out['informative']}")


if __name__ == "__main__":
    main()
