# Mac runner job for the L3 forward record

`l3_mac_runner_main.patch` is one commit on top of `main` d600ac3c (2027-01-02): the runner job `l3` (Monday 00:20 UTC), the recorder with its
locked files, tests and a CHANGELOG line. It needs no key, sends no order and writes only to `research-data`.

1. The owner merges it into `main` in a safe window (CLAUDE.md rule 15).
2. On the Mac, from a checkout of `main`: `bash fund/local/install.sh`. Without this step the Mac keeps the old runner and opens an issue.
3. `~/.fund-runner/venv/bin/python ~/.fund-runner/runner.py status` must list `l3  Mon  00:20Z`.

Installed on a Monday before 23:20 UTC, the job starts within a minute. That is safe: a Monday the cloud already recorded is only copied.

Tested by running the unmodified runner against a throwaway repository with the real prices of 2026-12-28: first record, same Monday again,
`research-data` missing, bill rate missing, cloud recorded first. The Mac itself was not available, so the job has not run on macOS.
