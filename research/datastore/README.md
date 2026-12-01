# Research data store (2026-12-01)

**Why it exists.** Data were scattered: a separate `.cache` in each worktree (about 19 GB, with duplicates), the
Hugging Face model cache, and the runner's cache. The disk reached 95%. Owner, 2026-12-01: build a shared store with
Hugging Face as the home of durable data ("go").

## Tiers

| Tier | What | Where |
|---|---|---|
| **Raw inputs** | Downloads, frozen at first use (rule 4): bars, filings, news archives, holdings | Private Hub dataset `apollonas/fund-research-store`, pinned by commit |
| **Derived, expensive** | Embeddings, built panels, model predictions of spent reads | Same repo |
| **Scratch** | Anything rebuildable in minutes | Local only; delete freely |
| **Records** | `fund-data`, `research-data`, `research-news-data` (append-only audit) | Git branches, as before |
| **Live runner data** | `~/.fund-runner/cache` | Unchanged: the fund is frozen (rule 13) |

## Rules

1. **Load data through `store.get(dataset, relpath)`.** It returns a path in the shared cache (`~/.fund-data/cache`,
   or `FUND_DATA_CACHE`), downloads from the pinned revision if the file is missing, and checks its sha256 against
   the manifest. Never read another worktree's `.cache`.
2. **New raw data:** download to a scratch folder, then
   `store.py put <id> <dir> "<source>" "<licence>"`. This uploads the data, verifies every remote hash, and records
   the Hub commit, manifest hash and shard hashes in `catalog.json`. Commit `catalog.json` in the same commit as the
   study that first uses the data.
3. **A study pins data by the catalog revision.** The revision replaces per-study sha256 manifests for new studies;
   old manifests stay valid.
4. **Licences:**
   * Alpaca SIP data and CryptoCompare (CC-BY-NC) stay in the private repo. Never make it public.
   * No keys or tokens are ever stored.
5. **Local copies may be deleted** once their dataset is in the catalog and verified. The cache refills on demand.

## Checks

* **`selftest.py`** (run 2026-12-01, against the Hub) covers:
  * put, then a remote hash check;
  * get for a direct file and for a sharded file;
  * a corrupted local copy, detected and replaced;
  * a missing file, refused.
* **Upload verification:**
  * for LFS objects, the Hub's sha256 is compared with the local value;
  * for small objects, the git blob sha1 is compared.

## Layout

* Files of 5 MB or more are uploaded as they are.
* Smaller files are packed into tar shards of at most 1 GB, because the Hub handles tens of thousands of tiny files
  badly. The thesis-tree EDGAR cache alone has 56k files.
* `<id>/MANIFEST.json` maps every relative path to its sha256, size and location.

## Not yet done

* Research code still reads worktree caches by path. Each study moves to `store.get` when next touched.
* The tree-search cache stays local, because the weekly tree-forward job reads it through a symlink.
* Hub quota: the account is on the free plan. Check its private-storage limit before uploading much more.

## Migration log (2026-12-01)

* **18 caches uploaded and verified** (`catalog.json`; per-dataset results in `~/.fund-data/migrate.log`).
* **Deleted locally:** the stale `bridge-cse_019mcjbKCjkxWjxJxaR8xan9/.cache/p8` (7.8 GB, 56,368 files). Before
  deletion:
  * every remote hash matched;
  * `spotcheck.py` downloaded 21 files (including the 3 largest and members of 2 shards) byte-identical;
  * no process or job referenced the path.

  Retrieve with `get("p8", ...)`.
* **Pruned** 5.5 GB of benchmark-only public models from the Hugging Face cache (re-downloadable).
* **Not finished:** `tree` (5.9 GB). Two uploads stopped at the 2-hour background limit. The staging was removed and
  a rerun resumes. Disk went from 22 GB free to 34 GB free.
