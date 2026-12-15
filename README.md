# News-driven long-short fund

A weekly long-short book on S&P 500 stocks, decided by a funnel of LLM and quant desks
from each company's news narratives, hedged to zero market beta with SPY, traded in the
Thursday closing auction on an Alpaca paper account and reviewed daily against new news.
Every rule is pre-registered before results exist, and a pre-registered gate decides whether
it may ever trade real money.

* **How it works:** [`fund/README.md`](fund/README.md): schedule, desks, risk controls,
  evaluation, storage, testing.
* **Protocol:** [`reports/research/PROTOCOL_fund.md`](reports/research/PROTOCOL_fund.md)
  (Protocol 6 and its amendments); operational changes in [`fund/CHANGELOG.md`](fund/CHANGELOG.md).
* **Design evidence:** [`reports/Multi agent AI trading desk design.md`](reports/Multi%20agent%20AI%20trading%20desk%20design.md)
  and its notes in `research_notes/`.
* **Live monitor:** https://andreaskoul.github.io/test_trading_agent/
* **Records:** the `fund-data` branch (decisions, prompts, orders, fills, reviews,
  performance, Excel ledger).

## Layout

```
fund/                  desks, execution, ledger, website (fund/site/: models under assessment, paper account, ledger)
.github/workflows/     fund_weekly · fund_execute · fund_review · fund_archive · fund_pages · fund_llm_check
artefacts/llm/         frozen ridge specs (benchmark and FX desk)
data/raw/stocks/       S&P 500 membership fallback files
reports/               protocol and evidence review
research_notes/        notes behind the evidence review
```

The earlier projects (the DL+RL gold agent, research protocols 1–5 and their reports)
live on the `legacy-gold-agent` branch.

## Research handoff · 15 December 2026

[Testing status, offline reproduction and next checks](reports/research/edge_lab/STATUS.md) cover the crypto lab, the xa-2 eligibility audit and the M-1 pre-lock review. No fund protocol change.

The [second testing handoff](reports/research/edge_lab/STATUS.md) records the later D1/D5 decisions, the [opening breakout and order execution prototypes](research/microstructure/DESIGN.md) and a [seven-project GitHub audit](reports/research/edge_lab/MICROSTRUCTURE.md). Both checks run offline.

[Current data readiness and cost review](reports/research/edge_lab/DATA_COSTS.md) · BTC/ETH feed coverage first, opening breakout on hold, passive routing deferred. [Testing handoff](reports/research/edge_lab/STATUS.md) includes the offline checks.

**Latest research queue · 15 December 2026.** [Power review and handoff](reports/research/edge_lab/STATUS.md#current-research-queue) supersedes the earlier crypto-first priority. [P11 operational check](reports/research/edge_lab/P11_RECHECK_20261215.md) · [AMF hedge draft](reports/research/edge_lab/AMF_DRAFT.md) · [paired MASTER design](reports/research/edge_lab/PAIRED.md). Research only. No live change or new admission.

**Mac action before AMF development** · [Preserve and verify the ETF files](reports/research/edge_lab/AMF_RECOVERY.md) before removing any worktree.

[Latest Mac handoff](reports/research/edge_lab/STATUS.md#latest-mac-handoff) · Original 266 ETF files verified locally. [Check the resumed acquisition and private restore](reports/research/edge_lab/AMF_NEXT.md) before 2016–19 development. P11 reviewed, MASTER cost accounting only. No live change.

[AMF stock identity handoff](reports/research/edge_lab/AMF_IDENTITY.md) · Verify existing ILMN and SKYD before the stock download. Resolve ticker reuse and the short-history baseline before 2016–19 development. [Testing status](reports/research/edge_lab/STATUS.md#stock-identity-review).
