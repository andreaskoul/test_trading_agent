"""Research data store: private Hugging Face dataset as the system of record, one shared local cache.

Layout on the Hub (repo REPO, type dataset):
    <id>/files/<relpath>          files >= DIRECT_MIN bytes, uploaded as-is
    <id>/shards/<n>.tar           small files packed into tar shards (<= SHARD_MAX bytes each)
    <id>/MANIFEST.json            every file: relpath -> sha256, size, where (file or shard)
Catalog in git: research/datastore/catalog.json -> per dataset: source, licence, studies, revision (Hub commit),
manifest sha256, shard sha256s.

    PY=~/.fund-runner/venv-nlp/bin/python
    python3 ~/.claude/hooks/with_secrets.py '$PY -I research/datastore/store.py put <id> <dir> "<source>" "<licence>"'
    python3 ~/.claude/hooks/with_secrets.py '$PY -I research/datastore/store.py verify <id>'
    python3 ~/.claude/hooks/with_secrets.py '$PY -I research/datastore/store.py get <id> <relpath>'
In code:  from store import get; p = get("volforecast", "daily/alpaca/AAPL.parquet")
"""
import hashlib
import json
import os
import shutil
import sys
import tarfile
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = "apollonas/fund-research-store"
CACHE = os.path.expanduser(os.environ.get("FUND_DATA_CACHE", "~/.fund-data/cache"))
STAGE = os.path.expanduser("~/.fund-data/staging")
CATALOG = os.path.join(HERE, "catalog.json")
DIRECT_MIN = 5 * 1024 * 1024
SHARD_MAX = 1024 ** 3
SKIP = {".DS_Store"}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def catalog():
    return json.load(open(CATALOG)) if os.path.exists(CATALOG) else {"repo": REPO, "datasets": {}}


def save_catalog(c):
    json.dump(c, open(CATALOG, "w"), indent=1, sort_keys=True)


def _api():
    from huggingface_hub import HfApi
    tok = os.environ.get("HF_TOKEN")
    if not tok:
        raise SystemExit("HF_TOKEN is needed for writes (run through the redacting wrapper)")
    return HfApi(token=tok)


def plan(src):
    """Walk src; return (direct [(rel, abs, size)], shards [[(rel, abs, size)], ...])."""
    direct, small = [], []
    for d, _, fs in os.walk(src):
        for f in sorted(fs):
            if f in SKIP or f.endswith(".part"):
                continue
            a = os.path.join(d, f)
            if os.path.islink(a):
                continue
            rel = os.path.relpath(a, src)
            s = os.path.getsize(a)
            (direct if s >= DIRECT_MIN else small).append((rel, a, s))
    shards, cur, tot = [], [], 0
    for item in sorted(small):
        if cur and tot + item[2] > SHARD_MAX:
            shards.append(cur)
            cur, tot = [], 0
        cur.append(item)
        tot += item[2]
    if cur:
        shards.append(cur)
    return sorted(direct), shards


def _upload(api, stage, ds, max_files=50, max_bytes=2 * 1024 ** 3):
    """Commit the staged files in batches (<= 50 files or 2 GB each); the manifest goes last, so a dataset whose
    manifest is on the Hub is complete. Re-running re-sends only what is missing (content-addressed storage)."""
    files = []
    for d, _, fs in os.walk(os.path.join(stage, ds)):
        for f in fs:
            rp = os.path.relpath(os.path.join(d, f), stage)
            if not rp.endswith("MANIFEST.json"):
                files.append((rp, os.path.getsize(os.path.join(d, f))))
    batches, cur, tot = [], [], 0
    for rp, s in sorted(files):
        if cur and (len(cur) >= max_files or tot + s > max_bytes):
            batches.append(cur)
            cur, tot = [], 0
        cur.append(rp)
        tot += s
    if cur:
        batches.append(cur)
    for i, b in enumerate(batches):
        api.upload_folder(repo_id=REPO, folder_path=stage, repo_type="dataset", allow_patterns=b,
                          commit_message=f"{ds}: batch {i + 1}/{len(batches)}")
        print(f"  {ds}: uploaded batch {i + 1}/{len(batches)}", flush=True)
    ci = api.upload_folder(repo_id=REPO, folder_path=stage, repo_type="dataset",
                           allow_patterns=[f"{ds}/MANIFEST.json"], commit_message=f"{ds}: manifest")
    return ci.oid


def put(ds, src, source, licence, studies=""):
    src = os.path.abspath(src)
    direct, shards = plan(src)
    stage = os.path.join(STAGE, ds)
    shutil.rmtree(stage, ignore_errors=True)
    os.makedirs(os.path.join(stage, ds, "files"), exist_ok=True)
    os.makedirs(os.path.join(stage, ds, "shards"), exist_ok=True)
    man = {"dataset": ds, "source_dir": src, "files": {}}
    for rel, a, s in direct:
        dst = os.path.join(stage, ds, "files", rel)
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        os.link(a, dst)                                                   # hard link: no extra disk
        man["files"][rel] = {"sha256": sha256(a), "size": s, "where": f"files/{rel}"}
    shard_sha = {}
    for n, items in enumerate(shards):
        name = f"shards/{n:04d}.tar"
        tp = os.path.join(stage, ds, name)
        with tarfile.open(tp, "w") as t:
            for rel, a, s in items:
                t.add(a, arcname=rel)
                man["files"][rel] = {"sha256": sha256(a), "size": s, "where": name}
        shard_sha[name] = sha256(tp)
    mp = os.path.join(stage, ds, "MANIFEST.json")
    json.dump(man, open(mp, "w"), indent=0, sort_keys=True)
    api = _api()
    api.create_repo(REPO, repo_type="dataset", private=True, exist_ok=True)
    rev = _upload(api, stage, ds)
    c = catalog()
    c["datasets"][ds] = {"source": source, "licence": licence, "studies": studies, "revision": rev,
                         "manifest_sha256": sha256(mp), "shards": shard_sha, "n_files": len(man["files"]),
                         "bytes": int(sum(v["size"] for v in man["files"].values())),
                         "added_utc": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    save_catalog(c)
    print(f"{ds}: {len(man['files'])} files ({len(direct)} direct, {len(shards)} shards), "
          f"{c['datasets'][ds]['bytes'] / 1e9:.2f} GB -> {REPO}@{rev[:10]}", flush=True)
    return stage


def _git_blob_sha1(p):
    h = hashlib.sha1()
    h.update(f"blob {os.path.getsize(p)}\0".encode())
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def verify(ds, stage=None):
    """Remote hashes against local: LFS sha256 for large objects, git blob sha1 otherwise. Returns list of mismatches."""
    from huggingface_hub import HfApi
    api = HfApi(token=os.environ.get("HF_TOKEN"))
    stage = stage or os.path.join(STAGE, ds)
    rev = catalog()["datasets"][ds]["revision"]
    remote = {e.path: e for e in api.list_repo_tree(REPO, path_in_repo=ds, recursive=True, expand=True,
                                                    repo_type="dataset", revision=rev) if hasattr(e, "size")}
    bad, n = [], 0
    for d, _, fs in os.walk(os.path.join(stage, ds)):
        for f in fs:
            a = os.path.join(d, f)
            rp = os.path.relpath(a, stage)
            e = remote.get(rp)
            if e is None:
                bad.append((rp, "missing remotely"))
                continue
            n += 1
            if getattr(e, "lfs", None):
                if e.lfs.sha256 != sha256(a):
                    bad.append((rp, "sha256 differs"))
            elif e.blob_id != _git_blob_sha1(a):
                bad.append((rp, "blob sha1 differs"))
    print(f"verify {ds}: {n} remote objects checked, {len(bad)} mismatches", flush=True)
    return bad


def _manifest(ds):
    from huggingface_hub import hf_hub_download
    c = catalog()["datasets"][ds]
    p = hf_hub_download(REPO, f"{ds}/MANIFEST.json", repo_type="dataset", revision=c["revision"],
                        local_dir=os.path.join(CACHE, "_hub"))
    if sha256(p) != c["manifest_sha256"]:
        raise SystemExit(f"{ds}: manifest sha256 differs from the catalog")
    return json.load(open(p))


def get(ds, rel):
    """Local path of <ds>/<rel> in the shared cache, fetched from the pinned Hub revision if absent; sha256-checked."""
    from huggingface_hub import hf_hub_download
    out = os.path.join(CACHE, ds, rel)
    m = _manifest(ds)["files"].get(rel)
    if m is None:
        raise KeyError(f"{ds}/{rel} is not in the manifest")
    if os.path.exists(out) and sha256(out) == m["sha256"]:
        return out
    rev = catalog()["datasets"][ds]["revision"]
    os.makedirs(os.path.dirname(out), exist_ok=True)
    if m["where"].startswith("files/"):
        p = hf_hub_download(REPO, f"{ds}/{m['where']}", repo_type="dataset", revision=rev,
                            local_dir=os.path.join(CACHE, "_hub"))
        shutil.copyfile(p, out + ".part")
    else:
        p = hf_hub_download(REPO, f"{ds}/{m['where']}", repo_type="dataset", revision=rev,
                            local_dir=os.path.join(CACHE, "_hub"))
        with tarfile.open(p) as t:
            src = t.extractfile(rel)
            with open(out + ".part", "wb") as f:
                shutil.copyfileobj(src, f)
    os.replace(out + ".part", out)
    if sha256(out) != m["sha256"]:
        os.remove(out)
        raise SystemExit(f"{ds}/{rel}: sha256 after download differs from the manifest")
    return out


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "put":
        st = put(a[1], a[2], a[3], a[4], a[5] if len(a) > 5 else "")
        bad = verify(a[1], st)
        if bad:
            raise SystemExit(f"verification failed: {bad[:5]}")
        shutil.rmtree(st)                                                 # staging (hard links + shards) removed
        print(f"{a[1]}: verified and staging removed")
    elif a[0] == "verify":
        print(verify(a[1]))
    elif a[0] == "get":
        print(get(a[1], a[2]))
