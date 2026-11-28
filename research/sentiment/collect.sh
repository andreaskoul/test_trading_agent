#!/bin/bash
# Crypto headline collector, one run (research/sentiment/collector.py). launchd runs it 4 times a day.
#
#   collect.sh [--no-push] [--no-alert]
#   --no-push    write into the data worktree, commit nothing (dry runs)
#   --no-alert   log the alert instead of opening an issue and texting
#
# Code runs from a dedicated, pinned worktree (JOB_WT); records go to the `research-news-data` branch through its own
# worktree (DATA_WT). Records are written and pushed BEFORE a failed gate alerts (CLAUDE.md rules 9 and 10).
set -u
REPO_HOME="${REPO_HOME:-/Users/apollogodofthesun/test_trading_agent}"
JOB_WT="${JOB_WT:-$REPO_HOME/.claude/worktrees/news-collector-job}"
DATA_WT="${DATA_WT:-$REPO_HOME/.claude/worktrees/news-data}"
BRANCH="${BRANCH:-research-news-data}"
PY="${PY:-$HOME/.fund-runner/venv-vol/bin/python}"
WRAP="${WRAP:-$HOME/.claude/hooks/with_secrets.py}"
STATE_DIR="${STATE_DIR:-$HOME/.fund-runner/news-collector}"
LOGS="${LOGS:-$HOME/Library/Logs/fund/news-collector}"
MIN_FREE_GB="${MIN_FREE_GB:-1}"
PUSH=1; ALERT=1
for a in "$@"; do case "$a" in --no-push) PUSH=0 ;; --no-alert) ALERT=0 ;; *) echo "unknown flag $a"; exit 2 ;; esac; done
mkdir -p "$LOGS" "$STATE_DIR"
stamp="$(date -u +%Y%m%dT%H%M%SZ)"
LOG="$LOGS/run-$stamp.log"
STEP="start"

say() { echo "[$(date -u +%FT%TZ)] $*" | tee -a "$LOG"; }

fail() {                                               # alert, then exit 1 (records were saved first)
  say "FAILED at step: $STEP ($1)"
  body="$LOGS/alert-$stamp.txt"
  { echo "Crypto news collector failed at step: $STEP"; echo "reason: $1"; echo "log: $LOG"; echo
    echo "last log lines:"; tail -n 25 "$LOG"; } > "$body"
  if [ "$ALERT" = 1 ]; then
    (cd "$JOB_WT" && "$PY" research/sentiment/alert.py issue --body-file "$body") >> "$LOG" 2>&1 \
      || say "alert: GitHub issue NOT opened"
    (cd "$JOB_WT" && python3 "$WRAP" "$PY research/sentiment/alert.py text --body-file '$body'") >> "$LOG" 2>&1 \
      || say "alert: iMessage NOT sent"
  else
    say "alert (not sent, --no-alert): $(head -2 "$body" | tr '\n' ' ')"
  fi
  exit 1
}

mkdir "$STATE_DIR/lock" 2>/dev/null || { echo "another run holds $STATE_DIR/lock" | tee -a "$LOG"; exit 1; }
trap 'rmdir "$STATE_DIR/lock" 2>/dev/null' EXIT
say "crypto news collector: code $JOB_WT, records $DATA_WT ($BRANCH), push $PUSH, alert $ALERT"

# ---- step 0: preflight
STEP="0 preflight"
[ -x "$PY" ] || fail "python $PY missing"
"$PY" -I -c "import pandas, pyarrow" >> "$LOG" 2>&1 || fail "pandas/pyarrow missing in $PY"
[ -f "$JOB_WT/research/sentiment/collector.py" ] || fail "job worktree $JOB_WT lacks the collector"
[ -d "$DATA_WT/.git" ] || [ -f "$DATA_WT/.git" ] || fail "data worktree $DATA_WT missing"
[ "$(git -C "$DATA_WT" rev-parse --abbrev-ref HEAD)" = "$BRANCH" ] || fail "data worktree is not on $BRANCH"
free_gb=$(df -g "$DATA_WT" | awk 'NR==2 {print $4}')
[ "${free_gb:-0}" -ge "$MIN_FREE_GB" ] || fail "only ${free_gb} GB free"
if [ "$PUSH" = 1 ]; then
  git -C "$DATA_WT" fetch -q origin "$BRANCH" >> "$LOG" 2>&1 || fail "fetch of $BRANCH failed"
  ahead=$(git -C "$DATA_WT" rev-list --count "origin/$BRANCH..HEAD")
  [ "$ahead" = 0 ] || fail "data worktree has $ahead unpushed commit(s): an earlier push failed; push them by hand first"
  git -C "$DATA_WT" merge -q --ff-only "origin/$BRANCH" >> "$LOG" 2>&1 || fail "cannot fast-forward $BRANCH"
fi

# ---- step 1: one collection run (writes the records; exit 2 = quality gate failed AFTER writing)
STEP="1 collect"
say "+ collector.py $DATA_WT"
(cd "$JOB_WT" && "$PY" -I research/sentiment/collector.py "$DATA_WT") >> "$LOG" 2>&1
rc=$?
[ "$rc" = 0 ] || [ "$rc" = 2 ] || fail "collector exited $rc (no gate verdict)"
say "collector exit $rc ($( [ "$rc" = 0 ] && echo 'gate passed' || echo 'gate FAILED; records written'))"

# ---- step 2: commit and push the records; the push loop fails loudly
STEP="2 push"
if [ "$PUSH" = 1 ]; then
  git -C "$DATA_WT" add crypto >> "$LOG" 2>&1 || fail "git add failed"
  if git -C "$DATA_WT" diff --cached --quiet; then
    say "no new records to commit"
  else
    git -C "$DATA_WT" commit -q -m "crypto headlines $stamp (collector exit $rc)" >> "$LOG" 2>&1 || fail "commit failed"
    pushed=""
    for i in 1 2 3 4; do
      if git -C "$DATA_WT" push -q origin "HEAD:refs/heads/$BRANCH" >> "$LOG" 2>&1; then pushed=1; break; fi
      say "push attempt $i rejected; rebasing on origin/$BRANCH"
      sleep $((2 ** i))
      git -C "$DATA_WT" fetch -q origin "$BRANCH" >> "$LOG" 2>&1
      git -C "$DATA_WT" rebase -q "origin/$BRANCH" >> "$LOG" 2>&1 || { git -C "$DATA_WT" rebase --abort; fail "rebase failed"; }
    done
    if [ -z "$pushed" ]; then fail "$BRANCH push rejected 4 times: records committed locally, not pushed"; fi
    say "pushed $(git -C "$DATA_WT" rev-parse --short HEAD) to $BRANCH"
  fi
else
  say "commit and push skipped (--no-push)"
fi

# ---- step 3: the gate verdict alerts only now, after the records are safe
STEP="3 gate"
[ "$rc" = 0 ] || fail "quality gate failed (see the manifest line of this run)"
say "done"
