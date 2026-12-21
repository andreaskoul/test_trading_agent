# Preserve the Mac ETF cache first · 15 December 2026

**Pending on the Mac. Do not remove the volforecast worktree.** The owner reports 266 files (~82 MB) on that disk. The Linux review environment has no mount of it. The expected shortfall of 491 assumes every observed file belongs to the pinned shortlist. No actual ticker is declared missing until the comparison runs.

## Run on the Mac from the main checkout root

This uses a temporary script and leaves the active branch unchanged. It does not import the fund, touch the broker, download data, upload the files or decode market rows. The retrieval uses a digest for the exact reviewed script.

```sh
(
  set -eu
  git fetch --no-tags origin research/edge-lab-20261215
  folder="$(mktemp -d)"
  git show FETCH_HEAD:research/power_review/preserve_etfs.py > "$folder/preserve_etfs.py"
  (cd "$folder" && echo '2f53952c492f0a1b91e00e481843ecba2a40b925885d9da358843a92658806e9  preserve_etfs.py' | shasum -a 256 -c -)
  python3 -I -B "$folder/preserve_etfs.py"
)
```

If already in a detached copy of this research branch, use the following with the actual Mac repo root substituted for ROOT.

```sh
python3 -I -B research/power_review/preserve_etfs.py --amf "ROOT/.claude/worktrees/volforecast/.cache/amf"
```

## What must be preserved

* The script copies every completed regular `etf15/*.parquet` to a new snapshot beneath `~/.fund-data/recovery/amf-20261201`. It excludes unfinished `.part` files, checks the file envelope and SHA-256 before, during and after copying, and repeats the directory scan. Each new digest gets a different snapshot. Existing files are never silently replaced.
* The [pinned manifest](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/amf/AMF_MANIFEST.json) declares 757 symbols and the digest of `etf_selected.json`. If that index agrees, the snapshot contains its byte copy, a per-file size and SHA-256 record in `receipt.json` and the actual sorted missing IDs in `missing.txt`. A missing or changed index still allows byte rescue. The symbol deficit remains unknown in that case.
* Exit 0 means the copy was verified, even if the acquisition itself is incomplete. Exit 2 flags defects in a preserved snapshot. Other failures require review and a clean rerun. Keep the worktree in every case. The printed snapshot path can be checked independently with `python3 -I -B research/power_review/preserve_etfs.py --verify "SNAPSHOT"` from the research branch.
* Keep all raw bars and local receipts private. This recovery copy protects against deleting a worktree. It shares the Mac disk. Follow the [private store procedure](https://github.com/andreaskoul/test_trading_agent/blob/c409464c3b79c22c35857252a0e4d71f5634e150/research/datastore/README.md) for a separately verified durable copy before considering cleanup. No publication or catalog replacement is performed here. The recovery location is separate from the managed download cache.
* Return only the snapshot digest, total verified count, missing count and exceptions to the testing log. The acquisition shortlist was computed over full years. Reconcile the point-in-time development universe separately before relying on 2016–19 coverage.

`python3 -I -B research/power_review/test_preserve.py` runs nine offline tests on invented byte containers, including 266 of 757, index loss, source mutation, corruption, conflicts and repeatability. They establish copy behavior only.

## Mac recovery receipt

**Initial preservation completed on the Mac. This supersedes the pending flag above.** The owner ran the pinned command and an independent `--verify`, both exit 0. The source remains intact. No unfinished files or exceptions were reported for this snapshot. No raw file or symbol list was sent to this branch.

| Field | Mac receipt |
|---|---|
| Snapshot | `389ccb885858322ffb481d894c7cd22daa8afc35f841b9a6c5ec6b012a5f1474` |
| Bytes in 266 bar files | 85,919,860 |
| Shortlist | Pinned hash matched, 757 IDs |
| Missing at preservation | 491 IDs in local `missing.txt` |
| Independent disk copy | Pending private-store verification |

The approved remaining download was reported started in a separate seeded checkout. Its completion is unknown here. **Do not launch a second downloader.** Keep both sources and the recovery snapshot. The [next checks](AMF_NEXT.md) take over after the existing process finishes.
