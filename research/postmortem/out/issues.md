# Post-mortem of closed lifecycle trades

Closed lots: 69; losing (hedged residual, net of 5 bp a side): 45, $-8,513; winners $3,088.

## Failure layers (losing trades touched; a trade can sit in several)

| layer | losers | $ in those losers |
|---|---:|---:|
| SIGNAL | 36 | -7,826 |
| SIZING | 9 | -5,050 |
| EXIT | 15 | -3,449 |
| RISK | 30 | -5,126 |

## Issues

Share = how often the issue appears among losers vs winners. For ex-ante issues, `flag - clear` is the mean net $ per closed trade with the issue minus without, over all closed trades, and p is a permutation p within entry cohorts. Attributed $ = the P&L of the part of the trade the issue explains (added notional after a bad increase, loss after the late kill point, the gap session).

| code | layer | issue | ex ante | losers | winners | $ in losers with it | attributed $ | flag − clear $/trade | p |
|---|---|---|:-:|---:|---:|---:|---:|---:|---:|
| S1 | SIGNAL | market disagreed before entry | yes | 20 | 11 | -5,743 |  | -72 (n=31) | 0.289 |
| S2 | SIGNAL | chased: move already made | yes | 4 | 3 | -584 |  | +39 (n=7) | 0.777 |
| S3 | SIGNAL | soft or unclassified thesis | yes | 18 | 16 | -1,572 |  | +207 (n=34) | 0.000 |
| S4 | SIGNAL | read-through from another firm | yes | 1 | 0 | -70 |  | +9 (n=1) | 1.000 |
| S5 | SIGNAL | thesis intact, price failed | no | 8 | 0 | -2,108 |  |  |  |
| Z1 | SIZING | added on recycled or other-firm news | yes | 5 | 3 | -3,340 | -800 | -266 (n=8) | 0.015 |
| Z2 | SIZING | added into a loss | yes | 6 | 2 | -3,414 | -369 | -358 (n=8) | 0.003 |
| E1 | EXIT | kill came late | no | 1 | 0 | -1,105 | -181 |  |  |
| E2 | EXIT | gave back a gain | no | 1 | 0 | -151 |  |  |  |
| E3 | EXIT | cut before a reversal | no | 11 | 0 | -2,136 |  |  |  |
| E4 | EXIT | dead money | no | 4 | 3 | -304 |  |  |  |
| K1 | RISK | single-session gap | no | 3 | 0 | -732 | -677 |  |  |
| K2 | RISK | crowded theme | yes | 23 | 7 | -4,043 |  | -51 (n=30) | 0.461 |
| K3 | RISK | market-shock sessions | no | 7 | 0 | -951 |  |  |  |

## Where in the life the money went (side x residual per lot-session)

| era | session of the lot | lot-sessions | mean bp | t | $ |
|---|---|---:|---:|---:|---:|
| 7B | 1 | 38 | +10.1 | +0.23 | 297 |
| 7B | 2-3 | 75 | +3.8 | +0.11 | 2 |
| 7B | 4-5 | 58 | +29.4 | +0.73 | 539 |
| 7B | 6-15 | 125 | -21.0 | -1.06 | -1,060 |
| 7B | 16+ | 25 | -13.3 | -0.32 | -524 |
| pre-7B | 1 | 46 | +23.7 | +0.85 | 271 |
| pre-7B | 2-3 | 86 | -14.0 | -0.59 | 511 |
| pre-7B | 4-5 | 54 | -102.9 | -2.58 | -2,152 |
| pre-7B | 6-15 | 71 | -58.2 | -1.61 | -2,699 |
| pre-7B | 16+ | 5 | -8.7 | -0.12 | -11 |

Sessions are not independent across lots (one market), so these t are optimistic.

## What the daily news check said, and the next session

| verdict that day | n | next session, mean bp | t |
|---|---:|---:|---:|
| hold | 380 | -30.8 | -2.39 |
| increase | 87 | -6.8 | -0.19 |
| no check | 16 | +29.0 | +0.88 |
| reduce | 16 | -3.8 | -0.05 |

## What the news increases acted on (hand labels, increase_labels.json)

Added notional's residual until the lot's next resize. The labeller saw the outcomes (a known bias).

| news behind the increase | n | added notional $ | mean bp |
|---|---:|---:|---:|
| irrelevant | 3 | 148 | +186 |
| novel | 10 | -91 | -74 |
| other_firm | 3 | -47 | -84 |
| recycled | 12 | -919 | -276 |

Mechanical detector Z1 vs the labels: finds 10 of 18 non-novel increases, false alarms on 2 of 10 novel ones.

## Detector definitions

* **S1** market disagreed before entry: side x residual move from the signal close to the entry close <= -0.5 sigma sqrt(k).
* **S2** chased: move already made: side x residual move from the signal close to the entry close >= +1.5 sigma sqrt(k).
* **S3** soft or unclassified thesis: desk event type not earnings / guidance / capital return.
* **S4** read-through from another firm: desk cross_firm label.
* **S5** thesis intact, price failed: no kill condition flagged while held, yet the residual ended <= -1 sigma sqrt(sessions).
* **Z1** added on recycled or other-firm news: an increase whose quoted news repeats the entry thesis (>= 2 shared numbers or word overlap >= 0.25) or does not name the company.
* **Z2** added into a loss: an increase while the lot's R < 0.
* **E1** kill came late: news exit or reduction after R had already reached -1 W.
* **E2** gave back a gain: MFE >= 0.75 W, closed at a net loss.
* **E3** cut before a reversal: losing exit, then >= +1 sigma sqrt(5) in the lot's favour in 5 sessions.
* **E4** dead money: >= 10 sessions, |residual| < 0.5 sigma sqrt(sessions).
* **K1** single-session gap: worst session <= -3 sigma and >= 40% of the trade's gross loss.
* **K2** crowded theme: >= 3 lots on the same side in the same sector entered in the same cohort.
* **K3** market-shock sessions: >= 50% of the residual loss on sessions with |SPY| >= 1.5%.

## Losing trades

| lot | era | exit | net $ | issues |
|---|---|---|---:|---|
| 2026-10-21|SMCI (Preliminary Q1 FY27 revenue outlook raised to $18.5-19.5B with record ) | pre-7B | capacity | -1,123 | S1 Z1 Z2 |
| 2026-10-21|ROL (Q3 2026 earnings miss with revenue and EPS below expectations, sales u) | pre-7B | news_exit | -1,105 | S1 Z1 E1 |
| 2026-10-07|MRVL (Investor day raises FY28 revenue to $20B and FY31 target to $70-90B, s) | pre-7B | horizon | -588 | S1 Z2 K2 |
| 2026-10-07|NKE (Nike Q1 revenue miss and FY27 guidance cut triggered analyst downgrade) | pre-7B | horizon | -582 | S1 Z1 Z2 K2 |
| 2026-10-07|HPE (HPE raises FY27 networking guidance and lands $1.2B Vultr AMD Helios A) | pre-7B | capacity | -568 | S5 Z2 K2 |
| 2026-10-07|AMD (Lisa Su pledges substantial 2027 AI chip supply ramp and tens of billi) | pre-7B | flip_close | -511 | S1 S5 Z2 E3 K2 |
| 2026-11-11|TTWO (GTA VI launch on Nov 19 with record pre-orders) | 7B | horizon | -369 | S1 S5 Z1 E3 K3 |
| 2026-10-28|GOOGL (Alphabet Q3 revenue miss with slowing Search growth overshadowing stro) | 7B | capacity | -279 | S2 |
| 2026-10-21|BA (FAA certifies Boeing 737 MAX 10, clearing deliveries of 1,555 ordered ) | pre-7B | stop | -278 | S1 S3 E3 K1 K2 |
| 2026-10-21|CMG (Q3 earnings on Oct 28 expected flat EPS amid margin and traffic pressu) | pre-7B | horizon | -261 | S3 K1 |
| 2026-10-28|AVGO (Broadcom secures $63B financing for Anthropic chips) | 7B | capacity | -236 | S1 S5 E3 K2 K3 |
| 2026-10-14|KHC (Jefferies cuts KHC price target on worsening US retail demand and $700) | pre-7B | capacity | -193 | S1 S3 E3 K1 |
| 2026-10-21|LRCX (LRCX Q1 earnings beat but Q2 guidance only matched, outlook disappoint) | pre-7B | capacity | -183 | S2 E3 K2 |
| 2026-10-14|DAL (Delta's Q3 earnings miss and 2026 guidance cut on 62% fuel cost surge) | pre-7B | capacity | -162 | S1 Z1 |
| 2026-10-28|MSFT (Microsoft Q1 FY27 earnings beat with Azure growth accelerating) | 7B | capacity | -151 | E2 E4 K2 |
| 2026-10-28|BRO (Brown & Brown Q3 2026 earnings miss with 1.2% organic growth and margi) | 7B | horizon | -148 | S1 S5 |
| 2026-10-28|MRNA (Leaked Phase 3 melanoma vaccine data met expectations, triggering sell) | 7B | horizon | -147 | K2 |
| 2026-10-28|BA (Q3 2026 earnings miss with negative guidance on 737 Max ramp and 2027 ) | 7B | flip_close | -144 | S1 K3 |
| 2026-11-18|LLY (Lilly’s $1.5B Calytrix acquisition and up to $5.9B Stipple Bio cancer ) | 7B | horizon | -114 | S5 K2 |
| 2026-10-21|AVGO (CEO Hock Tan's 'casino' warning on AI spending overhangs AVGO) | pre-7B | horizon | -104 | S3 K2 |
| 2026-10-14|TSLA (Q3 earnings on Oct 20 with expected profit decline and margin pressure) | pre-7B | horizon | -100 | S3 S5 |
| 2026-11-04|EL (Q1 earnings beat with FY27 guidance raise and FY30 ambition at Capital) | 7B | capacity | -95 | E3 E4 |
| 2026-10-07|NVDA (SpaceX seeks $40B to buy Nvidia AI chips) | pre-7B | horizon | -91 | S1 S3 K2 |
| 2026-10-28|CDNS (Q3 beat-and-raise with record backlog and raised 2026 outlook) | 7B | horizon | -86 | K2 K3 |
| 2026-10-21|MMM (3M expands AWS data center deal with $6B purchases and warrant) | pre-7B | horizon | -79 | S3 E3 K2 |
| 2026-10-07|META (Ofcom opens UK probe into Instagram Instants; New Mexico $40B child-sa) | pre-7B | capacity | -75 | S3 E3 |
| 2026-11-04|LLY (Novo's Q3 Wegovy pill blowout and raised 2026 outlook) | 7B | flip_close | -70 | S4 K3 |
| 2026-10-21|AMD (AI chip stock selloff resumes as AI investment worries and rebound fiz) | pre-7B | news_exit | -70 | S2 S3 K2 |
| 2026-10-28|LH (Labcorp Q3 2026 EPS and sales beat with raised FY2026 guidance) | 7B | horizon | -63 | E3 |
| 2026-10-07|BRK.B (Texas AG civil investigative demands into Fruit of the Loom over toxic) | pre-7B | capacity | -61 | S1 S3 S5 |
| 2026-10-21|WMT (Walmart launches $120 Walmart+ and Sam's Club Plus membership bundle) | pre-7B | horizon | -53 | S2 S3 E3 |
| 2026-11-04|FOXA (Fox FQ1 FY2027 record beat on World Cup and political ad surge plus Tu) | 7B | horizon | -48 |  |
| 2026-11-04|META (Meta's $15bn bond sale and S&P's negative credit outlook amid AI-capex) | 7B | capacity | -47 | S1 E4 |
| 2026-10-14|MSFT (Microsoft Maia 300 AI chip rollout for multi-GW Azure deployment from ) | pre-7B | horizon | -43 | S3 Z2 K2 |
| 2026-10-07|AVGO (Broadcom's $42B Anthropic TPU lease and $60B AI customer financing pla) | pre-7B | horizon | -41 | S1 S3 K2 |
| 2026-10-07|LULU (Michael Burry sold LULU for tax-loss harvesting, swapped to Deckers) | pre-7B | horizon | -38 | S3 K2 |
| 2026-11-04|IDXX (Q3 EPS/sales beat and FY26 guidance raise drove a 20% one-day stock su) | 7B | capacity | -35 | K3 |
| 2026-10-21|MSFT (Microsoft Q1 FY2027 earnings on Oct 28; short positioned into binary e) | pre-7B | news_exit | -31 | S3 K2 |
| 2026-10-14|STT (Q3 2026 revenue miss with net inflows collapsing to $7B and fee-growth) | pre-7B | capacity | -31 | K2 |
| 2026-10-14|JPM (JPMorgan Q3 2026 earnings miss revenue and EPS, shares dip; Dimon warn) | pre-7B | capacity | -29 | K2 |
| 2026-10-07|MCD (McDonald's sued over AI pricing tool in antitrust class action) | pre-7B | horizon | -27 | S1 S3 K2 |
| 2026-10-21|META (Q3 earnings beat expectations and Muse AI traction) | pre-7B | news_exit | -17 | S1 |
| 2026-10-14|BAC ($1.2B Treasury AML fine plus Q3 earnings miss on trading and IB weakne) | pre-7B | capacity | -15 | S3 K2 |
| 2026-11-18|INTC (Shareholder class-action alleging Intel hid PC weakness before its $23) | 7B | capacity | -11 | S1 S3 K3 |
| 2026-11-04|ZBRA (Zebra Q3 2026 earnings beat overshadowed by 2027 memory-cost margin wa) | 7B | capacity | -9 | S1 E4 |
