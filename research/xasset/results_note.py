"""xa-1 results note: writes reports/research/xasset/RESULTS_xa1.md and the result cell of xa-1's DATA_USE.md row.

    python -I research/xasset/results_note.py

Every number is formatted from a named field of READ_validation.json (or, for power, of LOCK.json); the prose states
outcomes that are first asserted against those fields, so the note cannot disagree with the record silently (it
stops instead). The run-history paragraph describes the logs kept on the data disk.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
REP = os.path.join(REPO, "reports", "research", "xasset")
LEDGER = os.path.join(REPO, "reports", "research", "DATA_USE.md")


def bp(x):
    return f"{x * 1e4:+.2f} bp"


def main():
    r = json.load(open(os.path.join(REP, "READ_validation.json")))
    L = json.load(open(os.path.join(REP, "LOCK.json")))
    d, pr, sec, pw = r["decisions"], r["primary"], r["secondary"], L["power"]
    passing = [c for c, v in d.items() if v["passes"]]
    rule = {c: v["precision_rule"] for c, v in d.items()}
    facts = {
        "gate passed": r["gate"]["passed"],
        "code is the lock's": r["code_sha256"] == L["code_sha256"],
        "D-vol-1 alone passes": passing == ["D-vol-1"],
        "confirmatory cells are D-vol-1 and B-vol-24": sorted(c for c, v in d.items() if v["confirmatory"])
        == ["B-vol-24", "D-vol-1"],
        "B-vol-24 fails its ratio condition": d["B-vol-24"]["conditions"]["ratio<=0.99"] is False,
        "D-vol-1 positive in every year": all(v > 0 for v in pr["D-vol-1"]["years"].values()),
        "precision rules as written": [rule[c] for c in ("D-vol-4", "D-vol-24", "B-vol-1", "B-vol-4")]
        == ["propose a powered read on new data"] * 4
        and [rule[c] for c in ("D-ret-4", "D-ret-24", "B-ret-4", "B-ret-24")] == ["measurement only"] * 4,
        "R-gbm beats D at 1 h": sec["vol-1 D vs gbm"]["mean"] < 0,
        "R-gbm at least matches D at 4 h": sec["vol-4 D vs gbm"]["mean"] <= 0,
        "D beats R-lin at every horizon": all(sec[f"vol-{h} D vs ridge"]["mean"] > 0 for h in (1, 4, 24)),
        "B-vol-1 and B-vol-4 gain under 1% with intervals above 0": all(
            pr[c]["ratio"] > 0.99 and d[c]["ci95"][0] > 0 for c in ("B-vol-1", "B-vol-4")),
        "D-ret-24's interval includes 0": d["D-ret-24"]["ci95"][0] < 0 < d["D-ret-24"]["ci95"][1],
        "30 symbols in every read month": set(r["universe_sizes"].values()) == {30},
        "D beats R-gbm at 24 h": sec["vol-24 D vs gbm"]["mean"] > 0,
        "news never helps D": all(sec[f"vol-{h} D vs DnoNews"]["mean"] < 0 for h in (1, 4, 24))
        and all(sec[f"book-{h} D minus DnoNews (hL)"]["mean"] < 0 for h in (4, 24)),
        "cross-coin inputs help at 1 h and 4 h": all(sec[f"vol-{h} D vs DnoX"]["mean"] > 0 for h in (1, 4)),
        "sizing by D or V0 does not beat unscaled": all(
            sec[f"S4 vol-target {m}"]["scaled"]["sharpe"] < sec[f"S4 vol-target {m}"]["unscaled"]["sharpe"]
            and sec[f"S4 vol-target {m}"]["scaled"]["ann_return"] < sec[f"S4 vol-target {m}"]["unscaled"]["ann_return"]
            for m in ("D", "V0")),
        "1 h books lose after costs": all(sec[f"S1/S6 {m}-ret-1"]["book"]["hL"]["mean_net"] < 0
                                          for m in ("D", "ridge", "gbm", "DnoNews", "DnoX")),
    }
    bad = [k for k, v in facts.items() if not v]
    if bad:
        raise SystemExit(f"the record does not support the note's prose: {bad}")

    def cell(c):
        x = d[c]
        return (f"statistic {x['stat']:.5f} (t {x['stat'] / x['se']:.2f}, one-sided p {x['p']:.3g}, Holm p "
                f"{x['holm_p']:.3g}); 95% interval [{x['ci95'][0]:.5f}, {x['ci95'][1]:.5f}]")

    def yrs(c, scale=1.0, fmt="{:+.5f}"):
        return ", ".join(f"{y} {fmt.format(v * scale)}" for y, v in pr[c]["years"].items())

    def vs(k):
        x = sec[k]
        return f"{x['mean']:+.5f} (t {x['t']:.2f}; ratio {x['ratio']:.4f})"

    s4d, s4v = sec["S4 vol-target D"], sec["S4 vol-target V0"]
    r24, r4 = pr["D-ret-24"], pr["D-ret-4"]
    out = [
        "# xa-1 results: the locked 2022–24 read",
        "",
        f"Read by `research/xasset/read.py validation` under `LOCK.json` (code {r['code_sha256'][:12]}); the read "
        "committed its own records (`READ_validation.json`, `READ_validation.md`). The tables are "
        "`TABLES_validation.md` (`results.py`). This note is written by `results_note.py`: every number is formatted "
        "from a named field of the read record (power from `LOCK.json`), and the prose is checked against those fields "
        f"before it is written. Quality gate: **{'passed' if r['gate']['passed'] else 'FAILED'}**.",
        "",
        "## Run history",
        "",
        "* The container restarted during the read. The first attempt fitted refits 1–9 (2022-01-01 – 2024-01-01) and "
        "stopped at the start of refit 10 (2024-04-01); its log is kept on the data disk "
        "(`xasset/read_validation_attempt1_container_restart.log`).",
        "* The read was started again with the same locked code. It loaded those nine refits from its cache (keyed by "
        f"the code's sha256, `read_validation_{r['code_sha256'][:12]}`) and fitted refits 10–12. No refit was fitted "
        "twice, and nothing was chosen between the attempts.",
        f"* The record's run time, {r['seconds']:,} s, is the second attempt's only.",
        "",
        "## Decisions (PREREG §7.2–7.3; Holm over the ten; bar p ≤ "
        f"{d['D-vol-1']['bar']:.6f})",
        "",
        "**One cell passes: D-vol-1.** The deep cross-asset network forecasts the next hour's volatility better than "
        "V0, the HAR benchmark.",
        f"* D-vol-1 (confirmatory; power {pw['D-vol-1']['power']:.2f} in the lock): {cell('D-vol-1')}. QLIKE ratio "
        f"{pr['D-vol-1']['ratio']:.4f} against V0. By year: {yrs('D-vol-1')}.",
        f"* B-vol-24 (confirmatory; power {pw['B-vol-24']['power']:.2f}) does not pass: {cell('B-vol-24')}; ratio "
        f"{pr['B-vol-24']['ratio']:.4f}, above the 0.99 condition.",
        "",
        "The other eight cells are precision estimates; they cannot pass, and xa-1 §7.3 and A2 item 11 assign each a "
        "rule:",
        "",
        "| cell | statistic, 95% interval | rule |",
        "|---|---|---|",
    ]
    for c in ("D-vol-4", "D-vol-24", "B-vol-1", "B-vol-4", "D-ret-4", "D-ret-24", "B-ret-4", "B-ret-24"):
        x = d[c]
        out.append(f"| {c} | {x['stat']:.3g} [{x['ci95'][0]:.3g}, {x['ci95'][1]:.3g}] | {x['precision_rule']} |")
    out += [
        "",
        f"* D-vol-4 and D-vol-24 have QLIKE ratios {pr['D-vol-4']['ratio']:.4f} and {pr['D-vol-24']['ratio']:.4f}. "
        f"B-vol-1 and B-vol-4 have ratios {pr['B-vol-1']['ratio']:.4f} and {pr['B-vol-4']['ratio']:.4f}: their "
        "intervals exclude 0, but the gains are below 1%.",
        f"* D-ret-24 (E1 at 24 h): rank IC {r24['ic']['mean']:.4f}; net {bp(r24['book']['hL']['mean_net'])} per "
        f"period at 7 bp (gross {bp(r24['book']['hL']['mean_gross'])}, turnover "
        f"{r24['book']['hL']['turnover']:.2f}), {bp(r24['book']['hR']['mean_net'])} at 10 bp. By year at 7 bp: "
        + ", ".join(f"{y} {bp(v)}" for y, v in r24["years_hL"].items()) + ". Its interval includes 0.",
        f"* D-ret-4: rank IC {r4['ic']['mean']:.4f}; net {bp(r4['book']['hL']['mean_net'])} per period at 7 bp, "
        f"{bp(r4['book']['hR']['mean_net'])} at 10 bp.",
        "",
        "## Secondary families (measurement only)",
        "",
        "QLIKE statistic of the first model against the second (positive: the first is better); `TABLES_validation.md` "
        "has every family with Holm p.",
        "",
        f"* **Depth (S1).** D against R-gbm (gradient-boosted trees): 1 h {vs('vol-1 D vs gbm')}; 4 h "
        f"{vs('vol-4 D vs gbm')}; 24 h {vs('vol-24 D vs gbm')}. Trees match or beat the network at 1 h and 4 h. "
        f"D beats R-lin at every horizon (1 h {vs('vol-1 D vs ridge')}).",
        f"* **News (S2).** D against D-noNews: 1 h {vs('vol-1 D vs DnoNews')}; 4 h {vs('vol-4 D vs DnoNews')}; "
        f"24 h {vs('vol-24 D vs DnoNews')}. The E1 book with news minus without: 4 h "
        f"{bp(sec['book-4 D minus DnoNews (hL)']['mean'])}, 24 h {bp(sec['book-24 D minus DnoNews (hL)']['mean'])} per "
        "period. The news inputs did not help anywhere.",
        f"* **Cross-coin attention (S3).** D against D-noX: 1 h {vs('vol-1 D vs DnoX')}; 4 h {vs('vol-4 D vs DnoX')}; "
        f"24 h {vs('vol-24 D vs DnoX')}. The volatility gain over V0 comes partly from reading the other coins.",
        f"* **Does the better forecast pay? (S4).** An EW basket held long, sized to a 60% volatility target: with D's "
        f"forecast Sharpe {s4d['scaled']['sharpe']:.2f} ({s4d['scaled']['ann_return']:+.1%} a year); with V0's "
        f"{s4v['scaled']['sharpe']:.2f}; unscaled {s4d['unscaled']['sharpe']:.2f} "
        f"({s4d['unscaled']['ann_return']:+.1%}). Sizing by either forecast earned less than not sizing.",
        f"* **The 1 h book (S6).** Net at 7 bp: D {bp(sec['S1/S6 D-ret-1']['book']['hL']['mean_net'])}, R-gbm "
        f"{bp(sec['S1/S6 gbm-ret-1']['book']['hL']['mean_net'])} per period, although D's rank IC is "
        f"{sec['S1/S6 D-ret-1']['ic']['mean']:.4f}: costs exceed the edge at 1 h.",
        f"* **Coin groups (S7).** Net {bp(sec['S7 coin groups']['hL']['mean_net'])} per period at 7 bp, "
        f"{bp(sec['S7 coin groups']['hR']['mean_net'])} at 10 bp.",
        "",
        "## What this read shows and does not show",
        "",
        "* It shows a better 1-hour volatility forecast for the 30 Binance coins with the highest median daily quote "
        "volume each month (point in time) in 2022–24, at the "
        "programme's bar, in every year. A volatility forecast is a risk tool, not profit; S4 shows it did not pay "
        "as sizing of a long basket.",
        "* It shows no return edge. No return cell was powered for confirmation; the 24 h book's interval includes 0, "
        "and its 2023–24 nets are small.",
        "* xa-1's news inputs were per-coin headline counts and a market PCA-16 of the informative headlines' "
        "embeddings (`news.py`). They were not the programme's established representations (A2-umap10 per coin, "
        "A3-loose). S2 reads those counts only. xa-2 uses the established representations.",
        "* 2022–24 is now read: by cn-1, cn-2, nb-1, cn-1h and cn-2h for BTC/ETH, and by xa-1 for the altcoin panel. "
        "A further test needs new data; xa-2's test window is 2025-01-01 – 2026-11-30.",
    ]
    open(os.path.join(REP, "RESULTS_xa1.md"), "w").write("\n".join(out) + "\n")
    res = (f"gate passed; `xasset/READ_validation.md`, `RESULTS_xa1.md`: **D-vol-1 passes** (1 h volatility, QLIKE "
           f"ratio {pr['D-vol-1']['ratio']:.4f} against V0, t {d['D-vol-1']['stat'] / d['D-vol-1']['se']:.2f}, Holm p "
           f"{d['D-vol-1']['holm_p']:.3g}, positive in 2022, 2023 and 2024); B-vol-24 (confirmatory) fails (p "
           f"{d['B-vol-24']['p']:.3g}); no return edge (D-ret-24 net {bp(r24['book']['hL']['mean_net'])} at 7 bp, "
           f"interval includes 0); news inputs (counts and PCA-16, not A2/A3) did not help D; vol targeting with D "
           f"did not beat unscaled (S4). Resumed after a container restart from 9 cached refits (same locked code)")
    s = open(LEDGER).read()
    rows = [ln for ln in s.splitlines() if ln.startswith("| xa-1 |")]
    if len(rows) != 1:
        raise SystemExit(f"ledger: {len(rows)} xa-1 rows")
    if rows[0].endswith("| pending |"):
        s = s.replace(rows[0], rows[0][: -len("| pending |")] + f"| {res} |")
        open(LEDGER, "w").write(s)
    elif not rows[0].endswith(f"| {res} |"):
        raise SystemExit("ledger: the xa-1 result cell holds other text; not overwritten (append-only)")
    print("wrote RESULTS_xa1.md and the ledger row; facts checked:", len(facts))


if __name__ == "__main__":
    sys.exit(main())
