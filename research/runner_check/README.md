# External heartbeat check · review draft · 15 December 2026

**Inactive on the research branch.** No issue has been posted. [The proposed workflow](runner_heartbeat.yml) lives outside `.github/workflows`. Review it as a separate operational change. Keep trading, data collection, FileVault, login policy and the research branch out of the production merge.

[The Mac publisher](https://github.com/andreaskoul/test_trading_agent/blob/182f7a0c90e40de3619d87aebf25bf0d9fb1fac5/fund/local/runner.py) writes `runner-heartbeat:heartbeat.json` every five minutes and publishes even when job execution is disabled. Read its typed UTC `at` and boolean `enabled` fields. The branch is force-updated with an amended commit, so the original author date can be stale. The last fund-data commit is also a poor clock for a machine that may be healthy on a non-trading day.

## Behavior

* A GitHub-hosted job checks at minutes 03, 13, 23, 33, 43 and 53 UTC. It retries an unhealthy reading after ten seconds. An age of at least 20 minutes, a disabled runner, an unreadable or malformed heartbeat, or a clock more than two minutes ahead warrants attention. The usual first check is 20–30 minutes after the last signal. Detection can be later because [scheduled Actions may queue or be dropped](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows#schedule). Public repositories can also have schedules disabled after inactivity.
* Scheduled default-branch runs may open one generic issue at a time and close it after a newer healthy heartbeat. Both operations are limited to the expected repository. Recovery requires the exact marker, title and bot identity. The issue is public. Do not include hosts, local paths, account data, branch payloads, job logs or personal information. The monitor only sees the heartbeat and issue list. A stale signal could mean connectivity or publishing failure. It cannot prove the Mac lost power.
* The [GitHub-hosted CLI](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-github-cli) uses only the built-in token with contents read and issues write. No repository checkout, user token, broker access, dispatch, retry of a fund job or order path. Manual dispatch previews the heartbeat without issue writes. GitHub/API failures that prevent issue handling must fail visibly in Actions.
* A healthy heartbeat does not establish that a due job started. The [sanitized fixture](heartbeat_fields.json) demonstrates the old SPX start for a later slot. Continue the separate [slot and log checks](../power_review/slots.py). A heartbeat recovery never backfills a missed decision.
* With FileVault enabled and automatic login off, the [per-user LaunchAgent](https://github.com/andreaskoul/test_trading_agent/blob/182f7a0c90e40de3619d87aebf25bf0d9fb1fac5/fund/local/install.sh) may still require an unlock and login after power returns. Preserve encryption. A UPS can bridge short interruptions. Neither a UPS nor an outside check restores missed forecasts.

## Review and activation

1. Run `python3 -I -B research/runner_check/test_runner_check.py` from this research branch. The tests execute the proposed monitor only with a simulated API. They include a real timestamp fixture with the machine identity removed.
2. On a clean operations branch based on current main, stage only the template at `.github/workflows/runner_heartbeat.yml` and the changelog addition below. Do not merge the research branch. A separate owner review and merge are required to activate the schedule. The current branch has zero active workflow changes.
3. Preview manually after deployment. Confirm the repository permits the built-in token to create issues. Verify the owner's GitHub issue subscription and delivery on a device independent of the Mac. Use a separately authorized notification drill before relying on delivery. A manual preview does not exercise posting or delivery. Confirm scheduled run history. The monitor depends on GitHub itself.

Suggested `fund/CHANGELOG.md` entry for the deployment date

> **External runner heartbeat monitoring.** A scheduled GitHub job checks the existing heartbeat, reports an unavailable or disabled runner in one issue and closes its own issue on recovery. It cannot change a decision. It does not invoke trading, rerun jobs, write fund records or change the Mac scheduler.
