# AMF · after the current download

15 December 2026. **[266 preserved, 491 originally absent](AMF_RECOVERY.md#mac-recovery-receipt).** Mac receipt supplied by the owner. The download is handled by the Mac session. The research branch supplies local checks and a read-only restore verifier. This session did not access the Mac disk, start a second download, upload data, or open any market outcome.

## 1. Check the idle staging checkout

Keep STAGE pointing to the separate download checkout of [the volforecast code](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/amf/amf_data.py). EDGE is a detached copy of this research branch. The current runner checkout can stay on its own branch. The coverage step reads bar counts and updates the staging manifest only. Run after the downloader has finished, with no concurrent writer.

```sh
PY="$HOME/.fund-runner/venv-vol/bin/python"
"$PY" -I -B "$STAGE/research/amf/amf_data.py" coverage
"$PY" -I -B "$EDGE/research/power_review/amf_check.py" --finish "$STAGE"
```

[The downloader](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/amf/amf_data.py) skips a file by existence alone. A reduction returning `no_rows` is counted as done and is absent from the exception list. The checker verifies the exact original seed and its pinned shortlist, writes a new content-addressed snapshot without altering that seed, and checks every hash against the staging manifest. Expect 757 total, 491 new, zero missing, zero changed seed files, zero exceptions and consistent coverage. A successful process exit by itself cannot establish this. Preserve the local missing list and flag defects. Never coerce unavailable history to zero. A complete acquisition still needs a historical eligibility audit.

## 2. Verify a separate copy before cleanup or development

Use the [private data store](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/datastore/README.md) under existing authorization. Keep the receipt and bars private. For this verifier use a new dataset ID and the **whole immutable snapshot directory** as the source root, including the three metadata files (`receipt.json`, `etf_selected.json`, `missing.txt`). A full snapshot contains 760 files. The initial snapshot alone contains 269 and can be verified separately. If a partial copy is stored first it leaves acquisition incomplete. Never reuse an earlier dataset ID for a different snapshot.

The Mac session can use the repo's redacting wrapper with the following exported paths after verifying the destination is the existing private repo. Do not mix in any unrelated files. The write command is for the private-store operator. Omit it if a snapshot is already stored. Its own immediate verification must succeed. Use the store's Python with the Hub client installed.

```sh
# STAGE and EDGE are the absolute checkout roots. SNAP is the path printed by the audit.
# DS is a new ID, e.g. amf-etf15- plus the first 16 hex digits of the snapshot.
export PY STAGE EDGE SNAP DS
python3 ~/.claude/hooks/with_secrets.py '"$PY" -I -B "$STAGE/research/datastore/store.py" put "$DS" "$SNAP" "AMF ETF 15-minute bars" "Alpaca SIP: private"'
python3 ~/.claude/hooks/with_secrets.py '"$PY" -I -B "$EDGE/research/power_review/amf_check.py" --readback "$SNAP" --catalog "$STAGE/research/datastore/catalog.json" --dataset "$DS"'
```

[store.py](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/datastore/store.py) removes its temporary upload stage after verification. A separate later `verify` iterates local staged objects and can therefore examine zero files. The new [readback](../../../research/power_review/amf_check.py) requires a private immutable revision, downloads a fresh manifest, direct files and tar shards into temporary storage, verifies every member without extracting paths and rejects any missing, extra, duplicate or corrupt member. It checks every seed file again. Save the verified catalog revision, manifest hash, snapshot hash, positive file and byte counts together. No automatic cleanup. Only the Mac can establish successful remote readback. The offline checks exercise tar and direct-object verification with artificial inputs.

## 3. Development inventory · metadata already checked

[Machine results](stocks_20261215.json) from [stock_inventory.py](../../../research/power_review/stock_inventory.py), [membership](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/data/raw/stocks/sp500_membership.csv), [coverage](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/volforecast/COVERAGE.json), [manifest](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/volforecast/DATA_MANIFEST.json) and [catalog](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/datastore/catalog.json) at `c409464c`. Reproduce with `python3 -I -B research/power_review/stock_inventory.py CLEAN_VOL_ROOT`, pointing at an unchanged snapshot of that commit.

* **Stock inputs exist in the inventory.** The private volforecast revision is `6a033f0836631464cf9e4c66281a46083a2fbad7`. Of 758 stock files in its full history, all 611 distinct 2016–19 membership tickers have a matching filename. Only 606 file date spans overlap at least one same-symbol membership interval. This is a deliberately weak necessary check. Verify permanent identifiers and as-of mappings before relying on AABA, SNDK, STI, TE and WYND. No silent dropping or substitution of a later issuer. Validate remaining symbol-days too.
* [The bar reducer](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/volforecast/data.py) writes stock 15-minute log returns q01…q26 and five-minute SPY r01…r78. The first regular slot includes open-to-first-close. Use the same convention for stocks, SPY and ETFs, with complete groups of three SPY slots. Where the draft specifies adjacent closes, exclude the opening return symmetrically. After a missing slot the next stored return may span more than one interval. Reject the incomplete stock-session under the draft. Handle short sessions from the exchange calendar, excluding extended trading. A positive `n_bars` count does not establish completeness. Maintain H0's [native B1 construction](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/riskfield/forward.py) separately.
* [The old report-calendar audit](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/volforecast/features.py) flagged **127 of 2,107 member-years** in 2016–19, with 45, 35, 29 and 18 by year. Its annual completeness flag uses future information relative to a within-year decision. Use it as a quality warning only. Reconstruct as-of report masks (−1 through +2), marking unknown coverage explicitly. Never copy a year-end exclusion into earlier decisions.
* The 757 names came from a full-calendar-year screen. On the full dated ETF list, enumerate 63-session rolling liquidity and listing eligibility **before** limiting to available IDs. Resolve eligible omissions or report a conditional sample. Freeze session and cost inputs. Prove these controls for development before estimating the effect.

## 4. Estimate power without a confirmation read

After verified private recovery and the data checks, use only complete 2016–19 weeks with both endpoints by 2019-12-31. The [unsigned design](AMF_DRAFT.md) still requires an end-to-end universe, graph, calendar and cost implementation. No empirical weekly loss panel is committed. Generate that panel on the Mac first. Leave 2020–26 closed.

Use a single weekly row across matched stocks for each cost scenario. Report scheduled, retained and fallback counts. Use the actual number of complete planned evaluation intervals. On the development weekly live-cost loss differences, [from_dev](../../../research/power_review/power.py) gives half the sample mean, sample SD, the dependence adjustment, forecast SE, 50% and 80% detectable effects, and normal power. Check [joint_screen](../../../research/power_review/planning.py) on live, 5 bp and gross columns resampled together. Reconcile results with the pooled condition and applicability limits. The illustrative 350-week normal thresholds alone cannot establish feasibility. Commit estimates before a signed lock. Below 0.5 the study becomes measurement only under rule 6. No new cell has been spent.

## Mac interpreter correction

15 December 2026

**This supersedes the shared PY assumption in sections 1–2.** The Mac operator reports that the runner's volatility Python lacks the Hub client. The seed check and Mac copy of the four power-review suites at `05f7bab0` succeeded (54 collected, one optional pinned-code check skipped). Acquisition was still in progress at the last report. No completion or remote verification is implied.

* Keep the running download on `$HOME/.fund-runner/venv-vol/bin/python`. Use that interpreter for coverage and the subsequent local `--finish`. Never rerun acquisition concurrently.
* For private upload and fresh readback use the **main checkout's** `.venv/bin/python`. The two commands in section 2 refer to `$PY`. Rebind and export PY immediately before those commands in that shell, after the local step. STAGE remains the separate download checkout. EDGE remains the research copy. Use the existing redacting wrapper.

```sh
# REPO_ROOT is the absolute main checkout path on the Mac.
export PY="$REPO_ROOT/.venv/bin/python"
"$PY" -I -B -c 'from huggingface_hub import HfApi, hf_hub_download'
```

Record the private revision, manifest digest, snapshot digest and verified file and byte counts together. A local pass alone leaves the development gate closed.

## Stock inputs after the ETF restore

15 December 2026 · [Identity review and Mac commands](AMF_IDENTITY.md#mac-handoff) supersede the proposed seven-file queue. Use a new EDGE checkout containing the audit. Keep the acquisition and private readback sequence above. The last reported 341 of 757 ETF files at 13:27 UTC was a progress count.

* Check ILMN and SKYD against the pinned archive before any repeat request. BE, P, VYLR, TWLO and OKTA are absent by filename. Verify local holdings of data and permitted scope first. Resolve the 252-session B1 input and the separate native 30-minute feed before planning warm-up downloads.
* The five development gaps remain missing. Hold historical BBT separately. SATS needs EchoStar Class A in March–June 2026. Inspect ECHO as a candidate. The later SATS file cannot cover those dates. [Review cases](../../../research/amf_identity/priority.csv) describe 25 intervals. An unlisted interval has no default mapping.
* Preserve the Oct 1–5 overlap and the Oct 6 PSKY → SKYD transition. The effective-date overlay has no publication-time clock. VYLR is structurally too young for B1 through the cutoff. The [proposed symmetric eligibility rule](AMF_IDENTITY.md#baseline-constraint-before-estimating-power) remains unsigned. Do not silently drop such members or substitute a zero difference.

No development losses, evaluation read or confirmation decision. Return the ETF verification receipt, stock file and security exceptions, and evidence for the baseline inputs before estimating power.
