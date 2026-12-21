# cn-2h dry run: content inspection (CLAUDE.md rule 11; PLAN_H1 §6, C6)

Second dry run, `READ2_dry.json`: development window, 2021 scored, training from 2020; code 3bd7eabac13f, after C6.
Quality gate passed. The first dry run failed on the union-stream rows and is kept as `dry/READ2_dry_1_before_C6.*`.

**Counts against what was expected (2021).**

* Kept informative headlines per variant, against `HQ.json` (from hq-1's `APPLY.json`):

  | variant | kept | expected | share |
  |---|---:|---:|---:|
  | L30, L15, W30 | 10,153 | 10,150 | 100.0% |
  | L60 | 10,153 | 10,150 | 100.0% |
  | noCC | 8,165 | 8,243 | 99.1% |
  | CV | 6,070 | 6,105 | 99.4% |

  * The 80% bar is far below all of these.
  * The L variants keep the same count, as in cn-2 (34,560 / 34,560 / 34,559). L sets the state's memory, not which
    headlines are kept.
* Scored rows at 1 h equal `EXPECTED_ROWS_lock2.json` exactly in every family. The other horizons are in the JSON.

  | family | scored | rows at t | scored share of the rows at t |
  |---|---:|---:|---:|
  | L15, L60, W30 | 33,816 | 34,618 | 97.7% |
  | noCC | 23,754 | 34,564 | 68.7% |
  | CV | 13,076 | 34,034 | 38.4% |
  | MPvsM | 34,389 | 34,389 | 100% |
  | MPplus | 33,531 | 34,333 | 97.7% |

  * L15, L60 and W30 have identical rows, as in cn-2 (34,674 each). The row rule depends on where features are
    defined, which those variants share.
  * CV, the CryptoVision-only subset, keeps 38% of its rows at t, against 58% in cn-2. Its informative stream is
    thin in 2020, where most of its placebo images fall. Every CV estimate is noisier than cn-2's for this reason.

**Informative BTC/ETH-tagged headlines of 2021 in the subsets' archives**, drawn with seed 20261210 in a one-off
command. They are listed by archive and tag, not by the read's own sets.

| time (UTC) | archive | title |
|---|---|---|
| 2021-03-25 14:35 | cryptovision | Staked Introduces Eth 2.0 Trust for Accredited Investors |
| 2021-05-05 23:01 | cryptovision | Revolut's UK Users Can Finally Withdraw Their Bitcoin to Personal Wallets |
| 2021-07-30 10:40 | cryptovision | Cathie Wood’s ARK Invest Snaps Up $45M in Robinhood Stock |
| 2021-08-12 04:07 | cryptovision | Samsung Plans to Test Mobile Phone Functionality With South Korea's CBDC Pilot |
| 2021-11-09 03:30 | cryptovision | Telos raises $8M funding before EVM launch to avoid token sales |
| 2021-11-17 21:00 | cryptovision | Fidelity clears regulatory hurdle to become Canada’s first institutional Bitcoin custodian |
| 2021-01-11 15:00 | cryptovision | Aragon Acquires Voting Project Vocdoni to Flesh Out Decentralized Governance Stack |
| 2021-04-05 07:21 | cryptovision | Cross-chain DEX to be deployed on two layer-two solutions on Polkadot |
| 2021-09-14 12:00 | cryptovision | Blockchain.com Hires Washington Insider as Head of US Public Policy |
| 2021-10-20 11:30 | cryptovision | Ethereum’s ‘Difficulty Bomb’ Timing Hints at an Early Summer Merge |
| 2021-12-03 12:24 | cryptovision | Solidus AI Tech launches eco-friendly cryptocurrency |
| 2021-12-15 20:42 | cryptovision | Andreessen Horowitz's First Female General Partner Katie Haun Leaving to Start Crypto Fund |

* All twelve are events: products, funding, custody, hires, an acquisition, a protocol timeline. None is a price
  report.
* Several concern other projects (Telos, Aragon, Solidus) and carry a BTC or ETH tag from the archive. That tagging is
  unchanged from cn-2.
* In this draw, cryptopanic gives 647 of 7,161 tagged rows in the noCC archives, and none was drawn.

**Not opened:** the feature rows. The dry run does not save them.

**Development figures seen.** The MPplus summary line printed with the gate: 3 of 28 cells at Holm p ≤ 0.05 in 2021,
the same line as the first dry run. cn-2h is measurement only, so this sets nothing.
