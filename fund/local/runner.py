#!/usr/bin/env python3
"""Local scheduler for the fund: runs every scheduled operation on this Mac instead of
GitHub Actions + cron-job.org. Standard library only.

    runner.py tick                      launchd calls this every minute; starts the jobs that are due
    runner.py run <job> [options]       run one job now (archive | weekly | trade | reconcile | execute | lifecycle)
    runner.py enable | disable          switch the schedule on or off (manual `run` always works)
    runner.py status                    schedule, last start of each job, secrets present

Each run mirrors its workflow in .github/workflows/: a fresh clone of origin/main, fund state
restored from `fund-data`, the same steps and conditions, the same commits to `fund-data`, a
GitHub issue on failure, and the GitHub Pages deploy (fund_pages.yml) started after every run
that can change the trade record. Jobs in one concurrency group never overlap (file locks).

Home: ~/.fund-runner (secrets.env, venv, state, caches, work dirs); logs: ~/Library/Logs/fund.
"""
import argparse
import calendar
import datetime as dt
import fcntl
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

HOME = os.path.expanduser("~/.fund-runner")
LOGS = os.path.expanduser("~/Library/Logs/fund")
SECRETS = os.path.join(HOME, "secrets.env")
VENV_BIN = os.path.join(HOME, "venv", "bin")
STATE = os.path.join(HOME, "state.json")
ENABLED = os.path.join(HOME, "enabled")
REPO = "https://github.com/andreaskoul/test_trading_agent"
GH_REPO = "andreaskoul/test_trading_agent"

# The schedule (UTC), as in fund/README.md. late = how long after its slot a job may still start
# (the Mac was asleep or off); the desks refuse their own out-of-window runs on top of this.
# Each script is idempotent, so trade runs Thu and Fri (a Friday run trades only after a Thursday holiday).
P7_DAY, P7_ASOF = os.environ.get("FUND_P7_START") or "2026-10-15", "2026-10-14"   # first P7 session / its as-of (report labels)
SCHEDULE = {
    "archive":   {"days": "0123456", "at": "21:20", "late": 180},
    "weekly":    {"days": "2",       "at": "22:15", "late": 1140},   # still decidable before Thu 19:00
    "reconcile": {"days": "12345",   "at": "01:10", "late": 720},
    "report":    {"days": "0123456", "at": "05:50", "late": 600},   # iMessage: after reconcile, archive and the weekly run
    # Protocol 7 (from 2026-10-15): the lifecycle book decides live and trades the account every session;
    # the job waits for the news checks (T-20 min) and the decision (T-3 min). Before the start date it does nothing.
    "lifecycle": {"days": "01234",   "at": "16:15", "late": 180},
    # the page with live marks: every 30 min over the US session in either season (13:30-20:00 UTC in summer time,
    # 14:30-21:00 in winter); the job itself skips while the market is closed, except once just after the close
    "prices":    {"days": "01234",   "at": "13:45", "until": "21:15", "every": 30, "late": 25},
    # one-off pipeline tests of the pre-close send: 1 SPY bought Monday, sold Tuesday (labelled fund-test-...)
    # (moved from Mon/Tue: the 10-05 run crashed in the drift check before sending anything)
    # Thesis Tree R5 (research only, PREREG_thesis_tree.md): forward predictions for the day's reports, from news to
    # 22:00 UTC of the previous session; committed to `research-data` and hash-logged in an issue before the 8-Ks arrive
    "r5":        {"days": "01234",   "at": "02:30", "late": 300},
    # Research shadow books from the quant trials (PROTOCOL_fund.md "Research shadow books"; never traded): the
    # Wednesday as-of books after the Wednesday archive; records on `research-data`, one file per week, never re-run
    "qshadow":   {"days": "3",       "at": "03:30", "late": 600},
    # Forward S&P 500 paper books (PREREG_quant_transformers.md Amendment 4; never traded): Friday, after Thursday's
    # close is in the price feed; records on `research-data` (fund_state/live/research/spx), one file per Thursday
    "spx":       {"days": "4",       "at": "03:45", "late": 600},
    # the running week of those books, marked after each US close (display only: page.json; records never change)
    "spxmark":   {"days": "01234",   "at": "21:45", "late": 300},
    # Trade post-mortem (research/postmortem/PREREG.md; never traded): Saturday after Friday's reconcile, a snapshot of
    # what the registered management rules would have done on the forward lots; records on `research-data`
    "postmortem": {"days": "5",      "at": "03:00", "late": 600},
    # Crypto lab L3 forward record (reports/research/crypto_lab/PREREG_L3_FORWARD.md; no capital, no orders): the weekly
    # BTC/ETH positions at Monday 00:00 UTC; the recorder itself refuses any other day, so a start until 23:20 is enough
    "l3":        {"days": "0",       "at": "00:20", "late": 1380},
}
# weekday(): Mon=0 ... Sun=6
NEEDS = {
    "archive": ["FINNHUB_API_KEY", "HF_TOKEN"],
    "weekly": ["OPENROUTER_API_KEY", "FINNHUB_API_KEY", "HF_TOKEN", "ALPACA_API_KEY", "ALPACA_SECRET_KEY", "SEC_USER_AGENT"],
    "trade": ["ALPACA_API_KEY", "ALPACA_SECRET_KEY"],                     # manual only since 2026-11 (no-op under P7)
    "reconcile": ["ALPACA_API_KEY", "ALPACA_SECRET_KEY", "OPENROUTER_API_KEY", "FINNHUB_API_KEY"],   # + 7B shadow control
    "report": ["ALPACA_API_KEY", "ALPACA_SECRET_KEY", "IMESSAGE_TO"],
    "prices": ["ALPACA_API_KEY", "ALPACA_SECRET_KEY"],
    "lifecycle": ["ALPACA_API_KEY", "ALPACA_SECRET_KEY", "OPENROUTER_API_KEY", "FINNHUB_API_KEY", "HF_TOKEN"],
    "r5": ["ALPACA_API_KEY", "ALPACA_SECRET_KEY", "OPENROUTER_API_KEY", "FINNHUB_API_KEY", "SEC_USER_AGENT"],
    "qshadow": ["OPENROUTER_API_KEY", "HF_TOKEN"],
    "spx": ["ALPACA_API_KEY", "ALPACA_SECRET_KEY"],                      # 30-minute bars for the beta records
    "spxmark": [],
    "postmortem": ["OPENROUTER_API_KEY"],                                # novelty labels of new news increases
    "l3": [],                                                            # public data only
}
GROUP = {"archive": "archive", "weekly": "weekly", "execute": "execute", "filltest": "filltest",
         "lifecycle": "execute", "prices": "prices", "r5": "r5", "qshadow": "r5", "spx": "r5", "spxmark": "r5",
         "postmortem": "r5", "l3": "r5"}   # research-data pushes in turn
# minutes, as the workflows; trade and review wait for the last minute before the close
TIMEOUT = {"archive": 350, "weekly": 340, "execute": 330, "filltest": 330, "lifecycle": 330, "prices": 20, "r5": 240, "spx": 240, "spxmark": 60}
PAGES_AFTER = {"weekly", "execute", "filltest", "lifecycle"}         # the prices job deploys only when it refreshed                               # fund_pages.yml's workflow_run list


def now_utc():
    return dt.datetime.now(dt.timezone.utc)


def log(msg):
    print(f"[{now_utc():%Y-%m-%d %H:%M:%SZ}] {msg}", flush=True)


def load_secrets():
    env = {}
    if os.path.exists(SECRETS):
        for line in open(SECRETS):
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.removeprefix("export ").split("=", 1)
                v = re.split(r"\s+#", v, maxsplit=1)[0].strip().strip('"').strip("'")     # drop a trailing comment
                if v:
                    env[k.strip()] = v
    return env


def read_state():
    try:
        return json.load(open(STATE))
    except (OSError, ValueError):
        return {}


def write_state(s):
    tmp = STATE + ".tmp"
    json.dump(s, open(tmp, "w"), indent=1)
    os.replace(tmp, STATE)


def last_slot(job, now):
    """The latest scheduled time of `job` at or before `now`."""
    sc = SCHEDULE[job]
    h, m = map(int, sc["at"].split(":"))
    for back in range(8):
        d = (now - dt.timedelta(days=back)).date()
        if (str(d) in sc["dates"]) if "dates" in sc else (str(d.weekday()) in sc["days"]):
            slot = dt.datetime(d.year, d.month, d.day, h, m, tzinfo=dt.timezone.utc)
            if "every" in sc:                       # a repeating slot: the latest one at or before now
                uh, um = map(int, sc["until"].split(":"))
                end = dt.datetime(d.year, d.month, d.day, uh, um, tzinfo=dt.timezone.utc)
                while slot + dt.timedelta(minutes=sc["every"]) <= min(now, end):
                    slot += dt.timedelta(minutes=sc["every"])
            if slot <= now:
                return slot
    return None


# ------------------------------------------------------------------ heartbeat
def heartbeat(now):
    """Every 5 minutes: force-push heartbeat.json to the orphan branch `runner-heartbeat`. The cloud
    backstop reads it and stands down while this Mac runs the schedule (2026-10-07: it started a second
    daily review because the local one writes its record only after the pre-close send)."""
    if now.minute % 5:
        return
    d = os.path.join(HOME, "cache", "heartbeat")
    git = lambda *a: subprocess.run(["git", "-C", d, *a], capture_output=True, text=True, timeout=60)
    try:
        if not os.path.isdir(os.path.join(d, ".git")):
            os.makedirs(d, exist_ok=True)
            git("init", "-q"); git("remote", "add", "origin", REPO); git("checkout", "-q", "--orphan", "heartbeat")
        json.dump({"at": now.isoformat(timespec="seconds"), "host": os.uname().nodename,
                   "enabled": os.path.exists(ENABLED),
                   # for the website's operations panel: is the installed runner main's, and how did each job end?
                   "runner_sha256": hashlib.sha256(open(os.path.abspath(__file__), "rb").read()).hexdigest(),
                   "jobs": job_status(now)},
                  open(os.path.join(d, "heartbeat.json"), "w"), indent=1)
        git("add", "heartbeat.json")
        has = git("rev-parse", "-q", "--verify", "HEAD").returncode == 0
        git("-c", "user.name=fund-runner", "-c", "user.email=fund-bot@users.noreply.github.com", "commit", "-q",
            *(["--amend"] if has else []), "-m", "local runner heartbeat")
        r = git("push", "-q", "-f", "origin", "HEAD:refs/heads/runner-heartbeat")
        if r.returncode:
            log(f"heartbeat push failed: {r.stderr.strip()[:200]}")
    except Exception as exc:
        log(f"heartbeat failed: {exc!r}")


def log_status(job, path, now):
    """What a job's log says: ok, nothing to do, failed, running, or no result (no end line within its time budget)."""
    with open(path, "rb") as f:                         # the verdict lines are at the end; logs reach ~1 MB
        f.seek(max(0, os.path.getsize(path) - 262144))
        text = f.read().decode(errors="replace")
    name = "execute" if job in ("trade", "reconcile") else "filltest" if job.startswith("filltest") else job
    if f"{name}: FAILED" in text:
        return "failed"
    if f"{name}: ok" in text or (job == "report" and "report sent" in text):
        quiet = any(x in text for x in ("no execution today", "not a review day", "nothing to do", "already done", "already executed"))
        return "nothing to do" if quiet else "ok"
    budget = TIMEOUT.get(GROUP.get(name, name), 360) + 15
    age = (now - dt.datetime.fromtimestamp(os.path.getmtime(path), dt.timezone.utc)).total_seconds() / 60
    return "running" if age < budget else "no result"


def job_status(now):
    """Each scheduled job: its schedule, latest slot, latest log and what that log says (heartbeat.json, display only)."""
    names = os.listdir(LOGS) if os.path.isdir(LOGS) else []
    out = {}
    for job, sc in SCHEDULE.items():
        slot = last_slot(job, now)
        e = {"days": sc.get("days"), "at": sc["at"], "late_min": sc["late"], "slot": slot.isoformat(timespec="minutes") if slot else None,
             **({"every": sc["every"], "until": sc["until"]} if "every" in sc else {})}
        logs = sorted(f for f in names if re.fullmatch(rf"{re.escape(job)}-\d{{8}}-\d{{4}}\.log", f))
        if logs:
            started = dt.datetime.strptime(logs[-1][len(job) + 1:-4], "%Y%m%d-%H%M").replace(tzinfo=dt.timezone.utc)
            e["started"] = started.isoformat(timespec="minutes")
            try:
                e["status"] = log_status(job, os.path.join(LOGS, logs[-1]), now)
            except OSError:
                e["status"] = "unreadable"
        out[job] = e
    return out


# ------------------------------------------------------------------ tick (launchd, every minute)
def tick(args):
    os.makedirs(LOGS, exist_ok=True)
    now = now_utc()
    state = read_state()
    if args.init:                                   # mark every past slot as handled: nothing fires retroactively
        write_state({j: (last_slot(j, now) or now).isoformat() for j in SCHEDULE}); log("schedule state initialised"); return
    heartbeat(now)
    if not os.path.exists(ENABLED):
        return
    secrets = load_secrets()
    changed = False
    for job in SCHEDULE:
        slot = last_slot(job, now)
        if slot is None or state.get(job, "") >= slot.isoformat():
            continue
        state[job] = slot.isoformat(); changed = True          # one attempt per slot, whatever happens next
        late = (now - slot).total_seconds() / 60
        if late > SCHEDULE[job]["late"]:
            log(f"{job}: slot {slot:%a %H:%M}Z missed by {late:.0f} min (Mac asleep or off); skipped"); continue
        missing = [k for k in NEEDS[job] if k not in secrets]
        if missing:
            log(f"{job}: not started, missing in {SECRETS}: {', '.join(missing)}"); continue
        lf = open(os.path.join(LOGS, f"{job}-{now:%Y%m%d-%H%M}.log"), "a")
        cmd = ["report", "--send"] if job == "report" else \
            ["run", "filltest", "--test", *SCHEDULE[job]["args"]] if job.startswith("filltest") else ["run", job]
        subprocess.Popen([sys.executable, os.path.abspath(__file__), *cmd], stdout=lf, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, start_new_session=True, env={**os.environ, "RUNNER_LOG": lf.name})
        log(f"{job}: started for slot {slot:%a %H:%M}Z ({late:.0f} min after it); log {lf.name}")
    if changed:
        write_state(state)


# ------------------------------------------------------------------ run one job
class Job:
    def __init__(self, name, env, work):
        self.name, self.env, self.work, self.failed = name, env, work, False
        self.deadline = time.time() + TIMEOUT[GROUP[name]] * 60

    def step(self, title, cmd, when="success", allow_fail=False, timeout_min=None):
        """GitHub step semantics: when = success (no earlier failure) | always | failure."""
        if (when == "success" and self.failed) or (when == "failure" and not self.failed):
            return None
        left = self.deadline - time.time()
        t = min(left, timeout_min * 60) if timeout_min else left
        log(f"── {title}")
        if t <= 0:
            log("   job time budget spent"); self.failed = True; return 1
        try:
            rc = subprocess.run(["bash", "-c", "set -eo pipefail\n" + cmd], cwd=self.work, env=self.env, timeout=t).returncode
        except subprocess.TimeoutExpired:
            log(f"   timed out after {t / 60:.0f} min"); rc = 124
        if rc:
            log(f"   exit {rc}{' (continue on error)' if allow_fail else ''}")
            if not allow_fail:
                self.failed = True
        return rc


RESTORE = """git fetch -q origin +refs/heads/fund-data:refs/remotes/origin/fund-data 2>/dev/null || exit 0
for p in {paths}; do git checkout origin/fund-data -- "$p" 2>/dev/null || echo "fund-data has no $p yet"; done"""

# For jobs that trade (2026-12-16): a failed fetch is retried, then fails the step; the checkout must succeed; and the
# restored state must hold a weekly book and the lifecycle book (fund/state_check.py). RESTORE's silent `exit 0` let
# the 12-16 lifecycle run sleep 4.5 hours on an empty state, crash at the news checks and publish an empty dashboard.
RESTORE_REQUIRED = """ok=""
for attempt in 1 2 3; do
  if git fetch -q origin +refs/heads/fund-data:refs/remotes/origin/fund-data; then ok=1; break; fi
  echo "fund-data fetch failed (attempt $attempt)"; sleep "${{RESTORE_RETRY_SLEEP:-15}}"
done
if [ -z "$ok" ]; then echo "fund-data fetch failed 3 times: fund state not restored"; exit 1; fi
for p in {paths}; do git checkout origin/fund-data -- "$p"; done
python fund/state_check.py fund_state/live"""

COMMIT_EXEC = """git config user.name 'fund-bot'; git config user.email 'fund-bot@users.noreply.github.com'
FD="$RUNNER_TMP/fd"; pushed=""
for attempt in 1 2 3; do
  git fetch -q origin +refs/heads/fund-data:refs/remotes/origin/fund-data
  rm -rf "$FD" && git worktree prune && git worktree add -q --detach "$FD" origin/fund-data
  {copy}
  for f in fund_state/live/20*/reviews/*.json fund_state/live/20*/reviews/context/*.json; do [ -f "$f" ] && mkdir -p "$FD/$(dirname "$f")" && cp "$f" "$FD/$f"; done
  [ -d fund_state/live/lifecycle ] && mkdir -p "$FD/fund_state/live/lifecycle" && cp -a fund_state/live/lifecycle/. "$FD/fund_state/live/lifecycle/"
  [ -d fund_state/live/ledger ] && mkdir -p "$FD/fund_state/live/ledger" && cp -a fund_state/live/ledger/. "$FD/fund_state/live/ledger/"
  cd "$FD" && git add -A fund_state/live
  if git diff --cached --quiet; then cd - >/dev/null; pushed=1; break; fi
  git commit -q -m "{msg} $(date -u +%Y-%m-%dT%H:%MZ)"
  if git push -q origin HEAD:fund-data; then cd - >/dev/null; pushed=1; break; fi
  cd - >/dev/null; sleep 5
done
if [ -z "$pushed" ]; then echo "fund-data push rejected 3 times: records not saved"; exit 1; fi"""

COPY_EXEC = """mkdir -p "$FD/fund_state/live/execution"
  [ -d fund_state/live/execution ] && cp -a fund_state/live/execution/. "$FD/fund_state/live/execution/"
  for f in fund_state/live/20*/execution.json; do [ -f "$f" ] && mkdir -p "$FD/$(dirname "$f")" && cp "$f" "$FD/$f"; done
  if [ -f fund_state/live/HALT ]; then cp fund_state/live/HALT "$FD/fund_state/live/HALT"; else rm -f "$FD/fund_state/live/HALT"; fi"""


def issue(j, title, body_cmd):
    j.step("Alert (GitHub issue)", f'gh issue create -R {GH_REPO} --title "{title} $(date -u +%F)" '
                                    f'--body "$({body_cmd})\n\n(local runner on $(hostname -s); log {j.env["RUN_LOG"]}) @andreaskoul"',
           when="failure")


def job_archive(j, a):
    minutes = a.minutes or "40"
    j.env["ARCHIVE_MINUTES"] = minutes
    j.step("News archive", "python fund/archive.py")
    if minutes != "330":
        j.step("Context archive (Amendment 6; options from 2026-10-08)", "python fund/context_archive.py", when="always", allow_fail=True, timeout_min=40)
    if not j.failed:
        backlog = "0"
        for line in open(j.env["GITHUB_OUTPUT"]):
            if line.startswith("backlog="):
                backlog = line.strip().split("=", 1)[1]
        if backlog != "0":
            n = now_utc()
            if n.weekday() == 2 and n.hour >= 12:          # the weekly desks need Finnhub from 22:15 UTC
                log(f"backlog {backlog} days: left for the daily runs")
            else:
                log(f"backlog {backlog} days: continuing the backfill in a new run")
                lf = open(os.path.join(LOGS, f"archive-backfill-{n:%Y%m%d-%H%M}.log"), "a")
                subprocess.Popen([sys.executable, os.path.abspath(__file__), "run", "archive", "--minutes", "330"],
                                 stdout=lf, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True,
                                 env={**os.environ, "RUNNER_LOG": lf.name})
    issue(j, "Fund: news archive failed", "echo 'Local run failed; see the log on the Mac.'")


def job_weekly(j, a):
    dry = a.dry_run
    j.env["FUND_DRYRUN"] = "1" if dry else "0"
    if not dry:                                     # a week is decided once
        rc = j.step("Guard: is this week already decided?", """
git fetch -q origin +refs/heads/fund-data:refs/remotes/origin/fund-data 2>/dev/null || exit 0
a=$(cd fund && python -c "from common import asof_from_env; print(asof_from_env().date())")
if git show "origin/fund-data:fund_state/live/$a/book.json" 2>/dev/null | grep -Eq '"status": "(ok|degraded_hold)"'; then
  echo "week $a already decided: nothing to do"; exit 78
fi""")
        if rc == 78:
            j.failed = False; return "skip"
    j.step("Restore fund state", RESTORE.format(paths="fund_state fund_research"))
    j.step("Embedding cache (persistent)", f'mkdir -p fund_research/data "{HOME}/cache/emb" && rm -rf fund_research/data/cache && '
                                          f'ln -s "{HOME}/cache/emb" fund_research/data/cache')
    if not dry:
        j.step("Refuse a live run past its deadline", """cd fund && python -c "
from common import asof_from_env, deadline_ok
a = asof_from_env()
raise SystemExit(0 if deadline_ok(a) else f'live run for {a.date()} is past its Thursday 19:00 UTC deadline: nothing to decide.')" """)
    j.step("Desk 1 · screen", "python fund/screen.py")
    # Protocol 10: the hedge's B1 never blocks the desk; anything but "ok" opens an issue (the hedge falls back)
    j.step("Protocol 10 · B1 hedge beta (issue when not ok)", f"""w=$(cd fund && python -c "from common import asof_from_env, week_dir; print(week_dir(asof_from_env()))")
[ -f "$w/screen.json" ] || exit 0
s=$(python -c "import json,sys;print(json.load(open(sys.argv[1])).get('beta_b1_status','missing'))" "$w/screen.json"); echo "B1: $s"
[ "$s" = "ok" ] || gh issue create -R {GH_REPO} --title "Fund: Protocol 10 B1 hedge beta not ok $(date -u +%F)" --body "$s. The SPY hedge falls back to the lot beta for names without B1. @andreaskoul"
""", when="always", allow_fail=True)
    j.step("Desk 2 · ideation", "python fund/ideate.py")
    j.step("Pull embedding cache from Hugging Face", "python fund/emb_store.py pull")
    j.step("Desk 3 · research", "python fund/research.py")
    j.step("Push embedding cache to Hugging Face", "python fund/emb_store.py push", when="always")
    j.step("Save news archive and story state", 'bash fund/commit_state.sh "research data" research', when="always")
    j.step("Desk 4 · analysts", "python fund/analysts.py")
    j.step("Desk 5 · red team", "python fund/redteam.py")
    j.step("Desk 6 · PM + risk", "python fund/pm_risk.py")
    if not dry:
        j.step("Commit decisions (before the Thursday close)", 'bash fund/commit_state.sh "fund decisions"')
    # shadow stage (never traded): the champion's files must leave it byte-identical
    has_book = 'w=$(cd fund && python -c "from common import asof_from_env, week_dir; print(week_dir(asof_from_env()))")\n' \
               '[ -f "$w/book.json" ] || exit 0\n'
    champ = "screen ideation analysts redteam book"
    j.step("Champion files: hash before the shadow stage",
           has_book + f'(cd "$w" && for f in {champ}; do [ -f $f.json ] && shasum -a 256 $f.json; done) > "$RUNNER_TMP/champion.sha"',
           when="always", allow_fail=True)
    for cmd, title in (("python fund/shadow.py", "Model canary"),
                       ("python fund/lifecycle.py desk", "Lifecycle desk: events, horizons, kill conditions (Amendment 7)")):
        j.step(title, has_book + cmd, when="always", allow_fail=True)
    j.step("Champion files: unchanged by the shadow stage",
           has_book + '[ -s "$RUNNER_TMP/champion.sha" ] || exit 0\n(cd "$w" && shasum -a 256 -c "$RUNNER_TMP/champion.sha")',
           when="always")
    # Protocol 11 (shadow only): next earnings reports and report-day multiples in <week>/p11_screen.json; a separate
    # process that never blocks the desks; anything but "ok" opens an issue (the live width and size are unchanged)
    j.step("Protocol 11 (shadow) · weekly screen", has_book + "python fund/p11.py screen", when="always", allow_fail=True,
           timeout_min=30)                    # capped: a slow EDGAR/Alpaca run must not spend the weekly job's budget
    j.step("Protocol 11 (shadow) · screen status (issue when not ok)", has_book + f"""s=$(python fund/p11.py status screen); echo "P11 screen: $s"
[ "$s" = "ok" ] || gh issue create -R {GH_REPO} --title "Fund: Protocol 11 shadow screen not ok $(date -u +%F)" --body "$s. Shadow only: live widths and sizes are unchanged; the week's entries are recorded as typed defects. @andreaskoul"
""", when="always", allow_fail=True)
    j.step("Desk 9 · performance", "python fund/score.py", when="always")
    j.step("Position ledger (Excel)", "python fund/ledger.py", when="always", allow_fail=True)
    if not dry:
        j.step("Commit memo and performance", 'bash fund/commit_state.sh "fund memo + performance"', when="always")
        j.step("Gate verdict (issue when it is not CONTINUE)", f"""f=fund_state/live/performance/gate.json
[ -f "$f" ] || exit 0
v=$(python -c "import json;print(json.load(open('$f'))['verdict'])"); echo "gate: $v"
[ "$v" = CONTINUE ] || gh issue create -R {GH_REPO} --title "Fund gate: $v ($(date -u +%F))" --body "$(cat fund_state/live/performance/gate.md) @andreaskoul" """,
               when="always")
    else:
        out = os.path.join(HOME, "dryruns", now_utc().strftime("%Y%m%d-%H%M"))
        j.step("Keep the dry-run results", f'[ -d fund_state/dryrun ] && mkdir -p "{out}" && cp -a fund_state/dryrun/. "{out}/" && echo "dry run kept in {out}"',
               when="always")
    issue(j, "Fund: weekly desks failed", "echo 'Local run failed; see the log on the Mac.'")


def job_execute(j, a):
    mode = a.mode
    j.step("Restore fund state", RESTORE.format(paths="fund_state"))
    if a.resume:
        j.step("Resume after a risk stop", 'rm -f fund_state/live/HALT && echo "HALT removed by hand (local runner)"')
    j.step(f"Execute ({mode})", f"python fund/execute.py {mode}")
    if mode == "reconcile":
        j.step("C10 lifecycle book: news checks and rebuild (Amendment 7)", "python fund/lifecycle.py daily", when="always")
        j.step("C10 degenerate replay vs the weekly book (mechanical gate)", "python fund/lifecycle.py replay", when="always")
        # Protocol 7B's shadow control (Protocol 7 + Amendments 8/9, never traded): decided at each close after the
        # live rebuild; its records go to fund-data with the rest (lifecycle/control/); a failed gate fails the job
        # after the commit step below has saved the records
        j.step("Protocol 7B shadow control (P7 + A8/A9)", "python fund/lifecycle.py control", when="always")
        # Protocol 11 (shadow only): shadow widths of the new entries and the report-window audit, in lifecycle/p11/
        # (committed below with the lifecycle records); never fails the job; anything but "ok" opens an issue
        j.step("Protocol 11 (shadow) · entries and audit", "python fund/p11.py nightly", when="always", allow_fail=True,
               timeout_min=15)                # capped: must not delay the reconcile commit
        j.step("Protocol 11 (shadow) · nightly status (issue when not ok)", f"""s=$(python fund/p11.py status nightly); echo "P11 nightly: $s"
[ "$s" = "ok" ] || gh issue create -R {GH_REPO} --title "Fund: Protocol 11 shadow nightly not ok $(date -u +%F)" --body "$s. Shadow only: live widths and sizes are unchanged. @andreaskoul"
""", when="always", allow_fail=True)
        # measurement and reporting only (2026-10-31): late-served news, and what followed each decision
        j.step("News audit: articles served after the live check (measurement only)", "python fund/news_audit.py",
               when="always", allow_fail=True)
        j.step("Decision ledger: what followed each decision (reporting only)", "python fund/attribution.py",
               when="always", allow_fail=True)
    if mode != "plan":
        j.step("Position ledger (Excel)", "python fund/ledger.py", when="always", allow_fail=True)
    if mode != "plan" or a.resume:
        j.step("Commit execution records", COMMIT_EXEC.format(copy=COPY_EXEC, msg=f"execution {mode}"), when="always")
    issue(j, f"Fund execution: {mode} problem",
          f'echo "Execution {mode} needs attention."; [ -f fund_state/live/execution/problems.txt ] && cat fund_state/live/execution/problems.txt || true')


def job_lifecycle(j, a):
    plan = a.mode == "plan"
    restored = j.step("Restore fund state (required)", RESTORE_REQUIRED.format(paths="fund_state")) == 0
    j.step(f"Protocol 7 lifecycle trade{' (plan: no orders)' if plan else ''}",
           f"python fund/lifecycle.py trade{' --plan' if plan else ''}")
    if not plan and restored:            # without the restored state the ledger would publish an empty dashboard
        j.step("Position ledger (Excel)", "python fund/ledger.py", when="always", allow_fail=True)
        j.step("Commit lifecycle records", COMMIT_EXEC.format(copy=COPY_EXEC, msg="lifecycle trade"), when="always")
    issue(j, "Fund: lifecycle trade problem",
          'echo "The Protocol 7 trade needs attention."; cat fund_state/live/execution/problems.txt 2>/dev/null || true; '
          'python fund/state_check.py fund_state/live >/dev/null 2>&1 || echo "Fund state was not restored: nothing was '
          'decided or sent. Re-run before the news checks (20 min before the close): python fund/local/runner.py run lifecycle"')


def job_prices(j, a):
    rc = j.step("Market open, or just closed?",
                'python -c "import sys; sys.path.insert(0, \'fund\'); import broker; sys.exit(0 if broker.open_or_just_closed() else 78)"')
    if rc == 78:
        j.failed = False; log("market closed: no refresh"); return "skip"
    j.step("Restore fund state", RESTORE.format(paths="fund_state"))
    j.step("Position ledger with live marks", "LEDGER_MARKS=live python fund/ledger.py")
    j.step("Commit the refreshed page data", """git config user.name 'fund-bot'; git config user.email 'fund-bot@users.noreply.github.com'
FD="$RUNNER_TMP/fd"; pushed=""
for attempt in 1 2 3; do
  git fetch -q origin +refs/heads/fund-data:refs/remotes/origin/fund-data
  rm -rf "$FD" && git worktree prune && git worktree add -q --detach "$FD" origin/fund-data
  mkdir -p "$FD/fund_state/live/ledger" && cp -a fund_state/live/ledger/. "$FD/fund_state/live/ledger/"
  cd "$FD" && git add -A fund_state/live/ledger
  if git diff --cached --quiet; then cd - >/dev/null; pushed=1; break; fi
  git commit -q -m "page refresh $(date -u +%Y-%m-%dT%H:%MZ)"
  if git push -q origin HEAD:fund-data; then cd - >/dev/null; pushed=1; break; fi
  cd - >/dev/null; sleep 5
done
if [ -z "$pushed" ]; then echo "fund-data push rejected 3 times: records not saved"; exit 1; fi""")
    j.step("GitHub Pages: rebuild the dashboard (fund_pages.yml)", f"gh workflow run fund_pages.yml -R {GH_REPO} --ref main",
           allow_fail=True)


R5_DATA, R5_LOG_ISSUE = "research-data", "87"
R5_RESTORE = f"""git fetch -q origin +refs/heads/{R5_DATA}:refs/remotes/origin/{R5_DATA} 2>/dev/null || {{ echo "{R5_DATA} has no records yet"; exit 0; }}
git checkout origin/{R5_DATA} -- fund_state/live/research 2>/dev/null || echo 'no records on {R5_DATA} yet'"""
# Commit the records to the orphan branch `research-data` (created on first use), then post the batch hashes to the
# timestamp-log issue: GitHub's server time on the push and the comment is the evidence that each prediction predates
# its report (PREREG_thesis_tree.md, R5).
R5_COMMIT = f"""[ -d fund_state/live/research ] || {{ echo "no records to commit"; exit 0; }}
git config user.name 'fund-bot'; git config user.email 'fund-bot@users.noreply.github.com'
FD="$RUNNER_TMP/rd"; pushed=""
for attempt in 1 2 3; do
  rm -rf "$FD" && git worktree prune
  if git fetch -q origin +refs/heads/{R5_DATA}:refs/remotes/origin/{R5_DATA} 2>/dev/null; then
    git worktree add -q --detach "$FD" origin/{R5_DATA}
  else
    git worktree add -q --detach "$FD"
    (cd "$FD" && git checkout -q --orphan {R5_DATA}-init && git rm -rq --cached . && find . -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {{}} +)
  fi
  mkdir -p "$FD/fund_state/live/research" && cp -a fund_state/live/research/. "$FD/fund_state/live/research/"
  cd "$FD" && git add -A fund_state/live/research
  if git diff --cached --quiet; then cd - >/dev/null; pushed=1; break; fi
  git commit -q -m "r5 forward predictions $(date -u +%Y-%m-%dT%H:%MZ)"
  if git push -q origin HEAD:refs/heads/{R5_DATA}; then
    sha=$(git rev-parse HEAD)
    body=$(git show --name-only --format= HEAD | grep -E 'r5/[0-9-]+[.]json$' | while read f; do
      python3 -c 'import json, sys; d = json.load(open(sys.argv[1])); print(sys.argv[1].rsplit("/", 1)[1], len(d["records"]), "records, batch sha256", d["batch_sha256"])' "$f"; done)
    gh issue comment {R5_LOG_ISSUE} -R {GH_REPO} --body "R5 records pushed to {R5_DATA} at $(date -u +%Y-%m-%dT%H:%M:%SZ), commit $sha
$body" || echo "timestamp comment failed (the push stands)"
    cd - >/dev/null; pushed=1; break
  fi
  cd - >/dev/null; sleep 5
done
if [ -z "$pushed" ]; then echo "{R5_DATA} push rejected 3 times: records not saved"; exit 1; fi"""


def job_r5(j, a):
    j.step("Restore research records", R5_RESTORE)
    j.step("R5 forward predictions (Thesis Tree, research only)", "python fund/r5.py" + (f" --date {a.date}" if a.date else ""))
    j.step("Commit to research-data and log the batch hashes", R5_COMMIT, when="always")
    issue(j, "Fund research: R5 forward predictions problem", 'echo "The R5 run needs attention; predictions after a report never count."')


QS_COMMIT = R5_COMMIT.split("    sha=$(git rev-parse HEAD)")[0].replace(
    'git commit -q -m "r5 forward predictions', 'git commit -q -m "qshadow research books') + """    cd - >/dev/null; pushed=1; break
  fi
  cd - >/dev/null; sleep 5
done
if [ -z "$pushed" ]; then echo "research-data push rejected 3 times: records not saved"; exit 1; fi"""


def job_qshadow(j, a):
    j.step("Restore research records", R5_RESTORE)
    j.step("Research shadow books (quant trials; never traded)", "python fund/qshadow.py weekly"
           + (f" --asof {a.date}" if a.date else ""))
    j.step("Commit to research-data", QS_COMMIT, when="always")
    j.step("GitHub Pages: rebuild (research books on the shadow page)", f"gh workflow run fund_pages.yml -R {GH_REPO} --ref main",
           allow_fail=True)
    issue(j, "Fund research: qshadow books problem", 'echo "The research shadow books run needs attention (never traded)."')


VR = os.path.join(HOME, "venv-research", "bin", "python")
SPX_ENV = (f'cd research/quant_trials && SPX_CACHE="{HOME}/cache/spx" SPX_MODELS="{HOME}/cache/spx_models" '
           'SPX_REC="$PWD/../../fund_state/live/research/spx" PYTHONPATH=. ')
REGIME_ENV = 'REGIME_REC="$PWD/../../fund_state/live/research/regime" '
BETA_ENV = 'BETA_REC="$PWD/../../fund_state/live/research/beta" '
SPX_COMMIT = QS_COMMIT.replace('git commit -q -m "qshadow research books', 'git commit -q -m "spx forward books')


def job_spx(j, a):
    j.step("Restore research records", R5_RESTORE)
    j.step("S&P 500 prices to the last close", f"mkdir -p {HOME}/cache/spx && {SPX_ENV}{VR} spx_live.py download")
    j.step("Forward S&P 500 books (Amendment 4; never traded)",
           f"{SPX_ENV}{VR} spx_forward.py weekly" + (f" --asof {a.date}" if a.date else ""))
    j.step("Ledger: realised weeks and ICs, frozen at first computation", f"{SPX_ENV}{VR} spx_forward.py ledger")
    # momentum panic-switch paper books (research/regime/PREREG.md Amendment 6; never traded): after the S&P books,
    # whose record of the same Thursday they read
    j.step("Momentum panic-switch books (research; never traded)",
           f"{SPX_ENV}{REGIME_ENV}{VR} ../regime/forward.py weekly" + (f" --asof {a.date}" if a.date else ""))
    j.step("Ledger: panic-switch books", f"{SPX_ENV}{REGIME_ENV}{VR} ../regime/forward.py ledger")
    # forward beta records (research/riskfield/PREREG.md Amendment 5; never traded): after the S&P books, whose record
    # of the same Thursday they read; run even if an earlier research step failed (independent records)
    j.step("Beta records: fund's vs intraday beta (research; never traded)",
           f"{SPX_ENV}{BETA_ENV}{VR} ../riskfield/forward.py weekly" + (f" --asof {a.date}" if a.date else ""), when="always")
    j.step("Ledger: beta records scored after 21 sessions", f"{SPX_ENV}{BETA_ENV}{VR} ../riskfield/forward.py ledger", when="always")
    j.step("Commit to research-data", SPX_COMMIT, when="always")
    j.step("GitHub Pages: rebuild (S&P forward books on the shadow page)", f"gh workflow run fund_pages.yml -R {GH_REPO} --ref main",
           allow_fail=True)
    issue(j, "Fund research: forward S&P books problem", 'echo "The forward S&P 500 paper books run needs attention (never traded)."')


SPX_MARK_COMMIT = QS_COMMIT.replace('git commit -q -m "qshadow research books', 'git commit -q -m "spx running week marks')


def job_spxmark(j, a):
    j.step("Restore research records", R5_RESTORE)
    j.step("S&P 500 prices to the last close", f"mkdir -p {HOME}/cache/spx && {SPX_ENV}{VR} spx_live.py download")
    # the ledger books a week as soon as its closing Friday is in the data (frozen at first computation), then marks
    # the unbooked week; before 2026-11-06 only the Friday 03:45 job booked, a week late, and the page showed a gap
    j.step("Ledger: book weeks whose last close is in; mark the running week (page)", f"{SPX_ENV}{VR} spx_forward.py ledger")
    j.step("Commit to research-data", SPX_MARK_COMMIT, when="always")
    j.step("GitHub Pages: rebuild (S&P running week on the shadow page)", f"gh workflow run fund_pages.yml -R {GH_REPO} --ref main",
           allow_fail=True)
    issue(j, "Fund research: S&P running-week marks problem", 'echo "The daily marks of the forward S&P books need attention (display only)."')


def job_filltest(j, a):
    side, sym, qty = a.test
    j.step("Restore fund state", RESTORE.format(paths="fund_state"))
    j.step(f"Pipeline test: {side} {qty} {sym} before the close", f"python fund/execute.py filltest {side} {sym} {qty}")
    j.step("Position ledger (Excel)", "python fund/ledger.py", when="always", allow_fail=True)
    j.step("Commit execution records", COMMIT_EXEC.format(copy=COPY_EXEC, msg=f"pipeline test {side} {sym}"), when="always")
    issue(j, f"Fund: pipeline test ({side} {sym}) problem",
          'echo "The pre-close send test needs attention."; cat fund_state/live/execution/problems.txt 2>/dev/null || true')


PM_COMMIT = QS_COMMIT.replace('git commit -q -m "qshadow research books', 'git commit -q -m "postmortem snapshot')


def job_postmortem(j, a):
    j.step("Restore research records", R5_RESTORE)
    j.step("Fetch the fund records", "git fetch -q origin +refs/heads/fund-data:refs/remotes/origin/fund-data")
    j.step("Trade post-mortem: ledger, issues, rules, novelty labels, forward snapshot (research only; never traded)",
           "python research/postmortem/run.py --weekly")
    j.step("Commit to research-data", PM_COMMIT, when="always")
    issue(j, "Fund research: post-mortem snapshot problem",
          'echo "The weekly post-mortem snapshot needs attention (research only; the fund is not affected)."')


L3_DIR = "fund_state/live/research/l3"
# Strict, unlike R5_RESTORE: without the earlier records the recorder would start a second chain of records
L3_RESTORE = f"""ok=""
for attempt in 1 2 3; do
  if git fetch -q origin +refs/heads/{R5_DATA}:refs/remotes/origin/{R5_DATA}; then ok=1; break; fi
  echo "{R5_DATA} fetch failed (attempt $attempt)"; sleep "${{RESTORE_RETRY_SLEEP:-15}}"
done
if [ -z "$ok" ]; then echo "{R5_DATA} fetch failed 3 times: nothing is recorded"; exit 1; fi
if [ -n "$(git ls-tree origin/{R5_DATA} -- {L3_DIR})" ]; then git checkout origin/{R5_DATA} -- {L3_DIR}; else echo "no L3 records yet"; fi"""
L3_COMMIT = QS_COMMIT.replace('git commit -q -m "qshadow research books', 'git commit -q -m "l3 forward record')
# the cloud session's copy: read first, so that a Monday recorded there is not recorded twice
L3_CLOUD = "local/elegant-thompson-cqowrb:reports/research/crypto_lab/l3_forward"


def job_l3(j, a):
    j.step("Restore the L3 records", L3_RESTORE)
    j.step("L3 forward record: BTC and ETH positions, no capital (research only)",
           f"python research/crypto_lab/l3_forward.py --record --folder {L3_DIR} --also {L3_CLOUD}")
    j.step("Commit to research-data", L3_COMMIT, when="always")
    issue(j, "Fund research: L3 forward record problem",
          'echo "The Monday BTC/ETH record needs attention (research only, no capital). A Monday not recorded by 24:00 UTC stays missed."')


JOBS = {"archive": job_archive, "weekly": job_weekly, "execute": job_execute, "filltest": job_filltest,
        "lifecycle": job_lifecycle, "prices": job_prices, "r5": job_r5, "qshadow": job_qshadow, "spx": job_spx,
        "spxmark": job_spxmark, "postmortem": job_postmortem, "l3": job_l3}


def clone_main(work, env, waits=(30, 60, 120)):
    """Clone origin/main into `work`, retrying: on 2026-12-22 the network was not up yet when the Mac booted, and a slot
    gets one attempt, so one failed clone lost the day's archive."""
    for wait in (*waits, None):
        if not subprocess.run(["git", "clone", "-q", "--depth", "1", "--branch", "main", REPO, work], env=env).returncode:
            return True
        shutil.rmtree(work, ignore_errors=True)
        if wait is not None:
            log(f"clone failed; retrying in {wait} s"); time.sleep(wait)
    return False


def run(args):
    name = args.job
    if name in ("trade", "reconcile"):              # scheduled names for the execution modes
        args.mode, name = name, "execute"
    elif name == "execute" and not args.mode:
        args.mode = "plan"
    elif name == "lifecycle" and not args.mode:
        args.mode = "trade"
    group = GROUP[name]
    os.makedirs(os.path.join(HOME, "locks"), exist_ok=True)
    lock = open(os.path.join(HOME, "locks", group), "w")
    log(f"{name} {args.mode or ''}: waiting for the '{group}' lock")
    fcntl.flock(lock, fcntl.LOCK_EX)                # like `concurrency: cancel-in-progress: false`

    stamp = now_utc().strftime("%Y%m%d-%H%M%S")
    work = os.path.join(HOME, "work", f"{name}-{stamp}")
    env = {k: v for k, v in os.environ.items() if not k.startswith("FUND_")}
    env.update(load_secrets())
    env.update({"PATH": f"{VENV_BIN}:/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin",
                "VIRTUAL_ENV": os.path.dirname(VENV_BIN), "PYTHONUNBUFFERED": "1", "GIT_TERMINAL_PROMPT": "0",
                "FUND_ASOF": args.asof or "", "RUNNER_TMP": os.path.join(work, ".tmp"),
                "GITHUB_OUTPUT": os.path.join(work, ".tmp", "github_output"),
                "RUN_LOG": os.environ.get("RUNNER_LOG", "terminal")})
    env.pop("PYTHONHOME", None)
    log(f"{name} {args.mode or ''}: cloning main into {work}")
    if not clone_main(work, env):
        log("clone failed")
        to = load_secrets().get("IMESSAGE_TO")
        if to:
            r = imessage(to, f"⚠ Fund {name} {args.mode or ''} did not start at {now_utc():%H:%M}Z: GitHub unreachable")
            log("alert texted" if r.returncode == 0 else f"alert NOT texted: {r.stderr.strip()}")
        sys.exit(1)
    os.makedirs(env["RUNNER_TMP"], exist_ok=True); open(env["GITHUB_OUTPUT"], "w").close()
    # the dashboard repo clone survives between runs (ideation fetches it every run)
    os.makedirs(os.path.join(HOME, "cache", "site"), exist_ok=True)
    os.symlink(os.path.join(HOME, "cache", "site"), os.path.join(work, ".cache"))
    log(f"code: main @ {subprocess.run(['git', '-C', work, 'rev-parse', '--short', 'HEAD'], capture_output=True, text=True).stdout.strip()}")

    j = Job(name, env, work)
    started = time.time()
    awake = subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])    # no idle sleep while the job runs
    drift(j)
    res = JOBS[name](j, args)
    if name in PAGES_AFTER and res != "skip" and not args.no_pages:
        j.step("GitHub Pages: rebuild the dashboard (fund_pages.yml)",
               f"gh workflow run fund_pages.yml -R {GH_REPO} --ref main", when="always", allow_fail=True)
    awake.terminate()
    log(f"{name}: {'FAILED' if j.failed else 'ok'} in {(time.time() - started) / 60:.1f} min")
    to = load_secrets().get("IMESSAGE_TO")
    if j.failed and to:                             # failures reach the phone at once, not only as a GitHub issue
        pf = os.path.join(work, "fund_state", "live", "execution", "problems.txt")
        detail = open(pf).read().strip()[:600] if os.path.exists(pf) else "see the log on the Mac"
        r = imessage(to, f"⚠ Fund {name} {args.mode or ''} FAILED at {now_utc():%H:%M}Z\n{detail}\nlog: {env['RUN_LOG']}")
        log("alert texted" if r.returncode == 0 else f"alert NOT texted: {r.stderr.strip()}")
    subprocess.run(["git", "-C", work, "worktree", "prune"])
    shutil.rmtree(work, ignore_errors=True)
    prune()
    sys.exit(1 if j.failed else 0)


# The fund scripts each local job knows (runs or deliberately leaves to GitHub). A workflow on main that calls
# one not listed here means the workflow changed and this runner needs the same change.
KNOWN = {"archive": {"archive", "context_archive"},
         "weekly": {"common", "screen", "ideate", "emb_store", "research", "commit_state", "analysts", "redteam", "pm_risk",
                    "shadow", "lifecycle", "score", "ledger"},
         "execute": {"execute", "ledger", "broker", "lifecycle", "news_audit", "attribution"},
         "lifecycle": {"lifecycle", "ledger", "broker"}}
WORKFLOW = {"archive": "fund_archive.yml", "weekly": "fund_weekly.yml", "execute": "fund_execute.yml",
            "lifecycle": "fund_lifecycle.yml"}


def stale_runner(j):
    """The installed runner (~/.fund-runner/runner.py) must equal fund/local/runner.py on main. On 2026-10-30 it was
    found three days old: the Protocol 7B shadow control step, merged on 10-27, had never run. One issue per new
    version of main's runner; the job itself still runs."""
    try:
        mine, main_ = open(os.path.abspath(__file__)).read(), open(os.path.join(j.work, "fund", "local", "runner.py")).read()
    except OSError:
        return
    if mine == main_:
        return
    h = hashlib.sha256(main_.encode()).hexdigest()[:12]
    mark = os.path.join(HOME, "stale-runner")
    log(f"WARNING: the installed runner differs from main's fund/local/runner.py ({h}): run bash fund/local/install.sh")
    if not os.path.exists(mark) or open(mark).read() != h:
        open(mark, "w").write(h)
        subprocess.run(["gh", "issue", "create", "-R", GH_REPO, "--title", f"Fund local runner is out of date (main {h})",
                        "--body", "~/.fund-runner/runner.py differs from fund/local/runner.py on main, so jobs run the old "
                                  "steps. Re-run `bash fund/local/install.sh` from a checkout of main. @andreaskoul"], env=j.env)


def drift(j):
    stale_runner(j)
    if j.name not in WORKFLOW:                      # local-only jobs (filltest) have no workflow to compare
        return
    try:
        y = open(os.path.join(j.work, ".github", "workflows", WORKFLOW[j.name])).read()
    except OSError:
        return
    new = sorted(set(re.findall(r"fund/([a-z_0-9]+)\.(?:py|sh)", y)) - KNOWN[j.name])
    mark = os.path.join(HOME, f"drift-{j.name}")
    if new and (not os.path.exists(mark) or open(mark).read() != ",".join(new)):
        open(mark, "w").write(",".join(new))
        log(f"WARNING: {WORKFLOW[j.name]} calls {', '.join(new)}, which the local runner does not run: update fund/local/runner.py")
        subprocess.run(["gh", "issue", "create", "-R", GH_REPO, "--title", f"Fund local runner: {WORKFLOW[j.name]} changed ({', '.join(new)})",
                        "--body", "The workflow on main calls scripts the local runner does not run. Port the change to "
                                  "fund/local/runner.py and re-run fund/local/install.sh. @andreaskoul"], env=j.env)
    elif new:
        log(f"WARNING: {WORKFLOW[j.name]} calls {', '.join(new)}, which the local runner does not run (issue already open)")


def prune():
    cut = time.time() - 60 * 86400
    for d in (LOGS, os.path.join(HOME, "work")):
        for f in os.listdir(d) if os.path.isdir(d) else []:
            p = os.path.join(d, f)
            if os.path.getmtime(p) < cut:
                shutil.rmtree(p, ignore_errors=True) if os.path.isdir(p) else os.remove(p)


# ------------------------------------------------------------------ daily report (iMessage)
def alpaca(secrets, path):
    import urllib.request
    req = urllib.request.Request("https://paper-api.alpaca.markets" + path, headers={
        "APCA-API-KEY-ID": secrets["ALPACA_API_KEY"], "APCA-API-SECRET-KEY": secrets["ALPACA_SECRET_KEY"]})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())


def job_outcomes(now):
    """Each scheduled job whose slot fell in the last 24 h: ok, FAILED, still running, nothing to do, or did not run."""
    out = []
    since = dt.datetime.fromtimestamp(os.path.getmtime(ENABLED), dt.timezone.utc) if os.path.exists(ENABLED) else now
    for job in SCHEDULE:
        if job in ("report", "prices"):          # the page refresh runs every 30 min; not a job to report
            continue
        slot = last_slot(job, now)
        if not slot or now - slot > dt.timedelta(hours=24) or slot < since:     # slots before the switch to local
            continue
        logs = sorted(f for f in os.listdir(LOGS) if f.startswith(f"{job}-2") and f[len(job) + 1:len(job) + 14] >= f"{slot:%Y%m%d-%H%M}")
        if not logs:
            out.append(f"✗ {job}: did not run (Mac asleep or off?)"); continue
        text = open(os.path.join(LOGS, logs[0]), errors="replace").read()
        name = "execute" if job in ("trade", "reconcile") else "filltest" if job.startswith("filltest") else job
        if f"{name}: FAILED" in text:
            out.append(f"✗ {job}: FAILED (issue opened)")
        elif f"{name}: ok" in text:
            quiet = any(x in text for x in ("no execution today", "not a review day", "nothing to do", "already done", "already executed"))
            out.append(f"✓ {job}{': nothing to do today' if quiet else ''}")
        else:
            out.append(f"… {job}: still running")
    return out


def build_report(secrets):
    now = now_utc()
    L = [f"Fund · {now:%a %d %b}"]
    try:
        a = alpaca(secrets, "/v2/account")
        eq, last = float(a["equity"]), float(a["last_equity"])
        L.append(f"NAV ${eq:,.0f} · last session {eq - last:+,.0f} ({(eq / last - 1) * 100:+.2f}%) · since start {(eq / 100000 - 1) * 100:+.2f}%")
        pos = alpaca(secrets, "/v2/positions")
        longs = sum(float(p["market_value"]) for p in pos if float(p["qty"]) > 0)
        shorts = -sum(float(p["market_value"]) for p in pos if float(p["qty"]) < 0)
        L.append(f"{len(pos)} positions · long ${longs:,.0f} · short ${shorts:,.0f}")
        movers = sorted(pos, key=lambda p: float(p["unrealized_pl"]))
        if movers:
            fmt = lambda p: f"{p['symbol']} {float(p['unrealized_pl']):+,.0f}"
            L.append(f"Since entry: best {', '.join(fmt(p) for p in movers[::-1][:3])}")
            L.append(f"Since entry: worst {', '.join(fmt(p) for p in movers[:3])}")
        since = (now - dt.timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%SZ")
        fills = [o for o in alpaca(secrets, f"/v2/orders?status=closed&after={since}&limit=500") if o.get("filled_at")]
        if fills:
            L.append(f"Trades (24 h): {len(fills)} filled · " + ", ".join(f"{o['side'][0].upper()} {o['symbol']}" for o in fills[:8])
                     + (" …" if len(fills) > 8 else ""))
    except Exception as e:                                      # the report still goes out
        L.append(f"Alpaca unavailable: {type(e).__name__}")
    # the record on fund-data
    repo = os.path.join(HOME, "cache", "record")
    if not os.path.isdir(repo):
        subprocess.run(["git", "clone", "-q", "--filter=blob:none", "--no-checkout", "--single-branch", "-b", "fund-data", REPO, repo])
    subprocess.run(["git", "-C", repo, "fetch", "-q", "origin", "+fund-data:refs/remotes/origin/fund-data"])
    show = lambda path: subprocess.run(["git", "-C", repo, "show", f"origin/fund-data:fund_state/live/{path}"],
                                       capture_output=True, text=True).stdout
    weeks = sorted(x for x in subprocess.run(["git", "-C", repo, "ls-tree", "--name-only", "origin/fund-data", "fund_state/live/"],
                                            capture_output=True, text=True).stdout.split() if os.path.basename(x)[:2] == "20")
    if weeks:
        w = os.path.basename(weeks[-1])
        try:
            st = json.loads(show(f"{w}/book.json")).get("status", "?")
        except ValueError:
            st = "no book"
        try:
            ex = json.loads(show(f"{w}/execution.json")).get("status", "not traded")
        except ValueError:
            ex = "not traded yet"
        p7 = w >= P7_ASOF                                    # from Protocol 7 the weekly book is the shadow c0_weekly
        L.append(f"Week {w}: book {st}, " + ("weekly book scored as shadow c0_weekly; the lifecycle book trades" if p7 else f"execution {ex}"))
        recent = (now - dt.timedelta(hours=30)).date().isoformat()
        try:
            exj = json.loads(show(f"{w}/execution.json"))
            if exj.get("exec_day", "") >= recent and exj.get("orders"):
                full = sum(o.get("status") == "filled" for o in exj["orders"])
                L.append(f"Trade {exj['exec_day']}: {full}/{len(exj['orders'])} orders fully filled")
        except ValueError:
            pass
        revs = subprocess.run(["git", "-C", repo, "ls-tree", "--name-only", "origin/fund-data", f"fund_state/live/{w}/reviews/"],
                              capture_output=True, text=True).stdout.split()
        if revs:
            try:
                r = json.loads(show(f"{w}/reviews/{os.path.basename(revs[-1])}"))
                acts = [f"{t} {d.get('final')}" for t, d in r.get("decisions", {}).items() if d.get("final") not in (None, "hold")]
                L.append(f"Review {os.path.basename(revs[-1])[:-5]}: {r.get('status')}{' · ' + ', '.join(acts) if acts else ', all held'}")
            except ValueError:
                pass
    import csv, io
    for t in csv.DictReader(io.StringIO(show("execution/tests.csv"))):
        if t["day"] >= (now - dt.timedelta(hours=30)).date().isoformat():
            slip = f", {float(t['slip_bp']):+.1f} bp vs close" if t.get("slip_bp") else ""
            L.append(f"Pipeline test {t['day']}: {t['side']} {t['qty']} {t['symbol']} {t['status']}{slip}")
    for f in sorted(subprocess.run(["git", "-C", repo, "ls-tree", "--name-only", "origin/fund-data", "fund_state/live/lifecycle/live/"],
                                   capture_output=True, text=True).stdout.split())[-1:]:
        if not f.endswith(".plan.json"):
            try:
                lt = json.loads(show(f"lifecycle/live/{os.path.basename(f)}"))
                if lt["day"] >= (now - dt.timedelta(hours=30)).date().isoformat():
                    acts = [f"{e['ticker']} {e['action']}" for e in lt.get("actions", []) if e["action"] not in ("hedge",)]
                    full = sum(o.get("status") == "filled" for o in lt.get("orders", []))
                    L.append(f"P7 trade {lt['day']}: {full}/{len(lt.get('orders', []))} orders filled"
                             + (f"; {', '.join(acts[:8])}" if acts else "; no exits or entries"))
            except ValueError:
                pass
    try:
        lc = json.loads(show("lifecycle/state.json"))
        if lc.get("rows"):
            last = lc["rows"][-1]
            ev = [e for e in lc.get("events", []) if e["day"] == last["date"] and e["action"] not in ("entry", "hedge")]
            L.append(f"{'Lifecycle book (the fund, model NAV)' if now.date().isoformat() >= P7_DAY else 'C10 lifecycle (shadow)'}: NAV ${last['nav']:,.0f}, {len(lc.get('lots', []))} lots"
                     + (f"; {last['date']}: " + ", ".join(f"{e['ticker']} {e['action']}" for e in ev) if ev else ""))
    except ValueError:
        pass
    try:
        g = json.loads(show("performance/gate.json").replace("NaN", "null"))
        L.append(f"Gate: {g['verdict']} ({g.get('n', 0)} scored weeks)")
    except (ValueError, KeyError):
        pass
    if show("HALT"):
        L.append("⚠ RISK HALT active: flat until the trend re-entry (5 flat sessions, SPY above its 200-day mean) or a resume by hand")
    L.append("Jobs (24 h): " + ("; ".join(job_outcomes(now)) or "none scheduled"))
    try:
        n = len(json.loads(subprocess.run(["gh", "issue", "list", "-R", GH_REPO, "--state", "open", "--json", "number"],
                                          capture_output=True, text=True, timeout=60).stdout or "[]"))
        if n:
            L.append(f"Open GitHub issues: {n}")
    except Exception:
        pass
    L.append("https://andreaskoul.github.io/test_trading_agent/")
    return "\n".join(L)


def imessage(to, text):
    script = """on run argv
  tell application "Messages"
    set svc to 1st account whose service type = iMessage
    send (item 2 of argv) to participant (item 1 of argv) of svc
  end tell
end run"""
    return subprocess.run(["osascript", "-e", script, to, text], capture_output=True, text=True)


def report(args):
    secrets = load_secrets()
    text = build_report(secrets)
    print(text)
    if args.send:
        to = secrets.get("IMESSAGE_TO")
        if not to:
            raise SystemExit(f"IMESSAGE_TO is not set in {SECRETS}")
        r = imessage(to, text)
        log("report sent" if r.returncode == 0 else f"report NOT sent: {r.stderr.strip()}")
        sys.exit(r.returncode)


def status(_):
    now, state, secrets = now_utc(), read_state(), load_secrets()
    print(f"schedule {'ENABLED' if os.path.exists(ENABLED) else 'DISABLED (runner.py enable)'}; now {now:%a %Y-%m-%d %H:%M}Z")
    for job, sc in SCHEDULE.items():
        days = ",".join(sc["dates"]) if "dates" in sc else ",".join(calendar.day_abbr[int(d)] for d in sc["days"])
        miss = [k for k in NEEDS[job] if k not in secrets]
        print(f"  {job:<10} {days:<28} {sc['at']}Z  last slot handled {state.get(job, '-')[:16]}"
              f"{'  MISSING ' + ','.join(miss) if miss else ''}")
    opt = [k for k in ("POLYGON_API_KEY", "FRED_API_KEY", "SEC_USER_AGENT") if k not in secrets]
    if opt:
        print(f"  optional secrets not set: {', '.join(opt)}")


def raise_file_limit():
    """launchd starts jobs with 256 open files. The screen's parallel price download (~500 tickers, each
    opening yfinance's cache database) needs far more: on 2026-10-07 it lost 201 of 500 names to
    'unable to open database file'. GitHub runners allow 65536; so does every job started here."""
    import resource
    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    for want in (65536, 24576, 10240):
        try:
            resource.setrlimit(resource.RLIMIT_NOFILE, (want if hard == resource.RLIM_INFINITY else min(want, hard), hard))
            return
        except (ValueError, OSError):
            continue


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("tick"); t.add_argument("--init", action="store_true"); t.set_defaults(f=tick)
    r = sub.add_parser("run")
    r.add_argument("job", choices=["archive", "weekly", "trade", "reconcile", "execute", "filltest", "lifecycle", "prices", "r5", "qshadow", "spx", "spxmark", "postmortem", "l3"])
    r.add_argument("--test", nargs=3, metavar=("SIDE", "SYMBOL", "QTY"), help="filltest: e.g. buy SPY 1")
    r.add_argument("--mode", choices=["plan", "trade", "reconcile"], help="execute: plan|trade|reconcile")
    r.add_argument("--asof", help="as-of Wednesday YYYY-MM-DD (weekly, execute)")
    r.add_argument("--dry-run", action="store_true", help="weekly: real calls, no deadline, nothing committed")
    r.add_argument("--resume", action="store_true", help="execute: remove the HALT file after a risk stop")
    r.add_argument("--minutes", help="archive: Finnhub budget (default 40; backfill 330)")
    r.add_argument("--date", help="r5: report date YYYY-MM-DD (default: today, UTC)")
    r.add_argument("--no-pages", action="store_true", help="do not start the GitHub Pages deploy afterwards")
    r.set_defaults(f=run)
    sub.add_parser("enable").set_defaults(f=lambda _: (open(ENABLED, "w").close(), print("schedule enabled")))
    sub.add_parser("disable").set_defaults(f=lambda _: (os.path.exists(ENABLED) and os.remove(ENABLED), print("schedule disabled")))
    sub.add_parser("status").set_defaults(f=status)
    rp = sub.add_parser("report", help="the daily summary; --send texts it by iMessage to IMESSAGE_TO")
    rp.add_argument("--send", action="store_true"); rp.set_defaults(f=report)
    a = p.parse_args()
    os.makedirs(HOME, exist_ok=True)
    raise_file_limit()                              # inherited by every job and desk this process starts
    try:
        a.f(a)
    except SystemExit:
        raise
    except BaseException as exc:                    # a crash in the runner itself still reaches the phone
        import traceback
        traceback.print_exc()
        to = load_secrets().get("IMESSAGE_TO")
        if a.cmd in ("run", "report") and to:
            what = f"{a.cmd} {getattr(a, 'job', '')}".strip()
            imessage(to, f"⚠ Fund runner CRASHED ({what}) at {now_utc():%H:%M}Z: {type(exc).__name__}: {exc}"[:600])
        raise


if __name__ == "__main__":
    main()
