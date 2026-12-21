"""Mac post-download checks. Local mode has no network. Remote mode is read-only."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import tarfile
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preserve_etfs as R
from preserve_etfs import check

FIRST = '389ccb885858322ffb481d894c7cd22daa8afc35f841b9a6c5ec6b012a5f1474'
REPO = 'apollonas/fund-research-store'


def validate_seed(seed):
    check(seed.name == FIRST, 'wrong recovery snapshot')
    info = R.verify(seed)
    check(not info['defects'] and info['shortlist_sha256'] == R.PIN
          and info['found'] == 266 and len(info['missing']) == 491
          and info['total_bytes'] == 85919860, 'recovery does not match the owner receipt')
    return info


def reconcile(seed, result, manifest):
    expected = set(seed['files']) | {s+'.parquet' for s in seed['missing']}
    check(len(expected) == R.COUNT and result['shortlist_sha256'] == R.PIN, 'selection')
    actual = result['files']
    changed = [p for p,v in seed['files'].items() if actual.get(p) != v]
    expected_hashes = {'etf15/'+k: v['sha256'] for k,v in actual.items()}
    files = manifest['files']
    bars = {k:v for k,v in files.items() if k.startswith('etf15/')}
    missing = expected - actual.keys()
    cov = manifest.get('coverage') or {}
    reasons = []
    if changed:
        reasons.append('recovered file changed or missing')
    if missing or actual.keys() - expected or result['defects'] or result['missing']:
        reasons.append('incomplete or unexpected files')
    if bars != expected_hashes or files.get('etf_selected.json') != R.PIN:
        reasons.append('manifest hash map differs from disk')
    if manifest['selected']['n'] != R.COUNT or manifest.get('bars15_failed') != []:
        reasons.append('selection or failure register')
    if cov.get('selected') != R.COUNT or cov.get('bars15_have') != len(actual):
        reasons.append('coverage absent or inconsistent')
    return dict(found=len(actual), missing=len(missing), changed_seed=len(changed),
                new_verified=len((actual.keys() & expected) - seed['files'].keys()),
                blockers=reasons, power_authorized=False)


def finish(root, seed):
    initial = validate_seed(seed)
    amf = root / '.cache/amf'
    check(not any((amf / 'etf15').glob('*.part')), 'unfinished downloads, leave staging intact')
    path, info = R.preserve(amf, seed.parent)
    print('Snapshot', path, flush=True)
    m = json.loads((root / 'research/amf/AMF_MANIFEST.json').read_bytes())
    report = reconcile(initial, info, m)
    print(json.dumps(report,indent=2))
    if report['blockers']:
        raise SystemExit(2)


def stream_digest(f):
    n, h = 0, hashlib.sha256()
    for block in iter(lambda: f.read(1024*1024), b''):
        n += len(block)
        h.update(block)
    return dict(size=n, sha256=h.hexdigest())


def remote_check(ds, entry, local, download):
    """Compare every local byte digest with a pinned fresh manifest and all remote objects."""
    check(bool(local) and len(local) == entry['n_files'] and
          sum(r['size'] for r in local.values()) == entry['bytes'], 'catalog counts')
    mp = download('MANIFEST.json')
    check(R.digest(mp)['sha256'] == entry['manifest_sha256'], 'manifest hash')
    man = json.loads(mp.read_bytes())
    check(man['dataset'] == ds and set(man['files']) == set(local), 'wrong manifest files')
    groups = defaultdict(set)
    for name, info in man['files'].items():
        check(local[name] == dict(size=info['size'],sha256=info['sha256']), 'manifest metadata')
        key = info['where']
        check(key == 'files/'+name or re.fullmatch(r'shards/\d{4}\.tar', key), 'unexpected layout')
        groups[key].add(name)
    check(set(entry['shards']) == {k for k in groups if k.startswith('shards/')}, 'shards')
    verified = set()
    for key, names in sorted(groups.items()):
        p = download(key)
        if key.startswith('files/'):
            check(len(names)==1 and R.digest(p) == local[key[6:]], 'direct file')
            verified.add(key[6:])
        else:
            check(R.digest(p)['sha256'] == entry['shards'][key], 'shard SHA256')
            with tarfile.open(p, mode='r:') as tar:
                for obj in tar:
                    check(obj.isfile() and obj.name in names and obj.name not in verified
                          and obj.size == local[obj.name]['size'], 'invalid member')
                    with tar.extractfile(obj) as f:
                        check(stream_digest(f) == local[obj.name], 'shard member hash')
                    verified.add(obj.name)
    check(verified == set(local), 'incomplete readback')
    return dict(revision=entry['revision'], objects_including_manifest=len(groups)+1,
                restored_files=len(verified), verified_bytes=entry['bytes'])


def readback(snapshot, catalog, ds, seed):
    check(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', ds), 'invalid dataset ID')
    base = validate_seed(seed)
    info = R.verify(snapshot)
    check(not info['defects'] and info['shortlist_sha256'] == R.PIN and
          all(info['files'].get(p)==v for p,v in base['files'].items()), 'seed mismatch')
    local = {'etf15/'+p:v for p,v in info['files'].items()}
    for p in ('receipt.json','missing.txt','etf_selected.json'):
        local[p] = R.digest(snapshot/p)
    spec = json.loads(catalog.read_bytes())
    check(spec['repo']==REPO and ds in spec['datasets'], 'wrong catalog')
    entry = spec['datasets'][ds]
    rev = entry['revision']
    check(re.fullmatch(r'[0-9a-f]{40}', rev), 'pin an immutable revision')
    from huggingface_hub import HfApi, hf_hub_download
    api = HfApi(token=True)
    meta = api.dataset_info(REPO, revision=rev)
    check(meta.private is True and meta.sha==rev, 'expected private pinned dataset')
    with tempfile.TemporaryDirectory(prefix='amf-restore-') as tmp:
        def download(key):
            return Path(hf_hub_download(repo_id=REPO, repo_type='dataset',
                        filename=ds+'/'+key, revision=rev, token=True, local_dir=tmp,
                        cache_dir=tmp, force_download=True))
        result = remote_check(ds, entry, local, download)
    print(json.dumps(dict(**result, snapshot=snapshot.name, bars=info['found'],
                          missing=len(info['missing']), power_authorized=False),indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--seed', type=Path, default=R.TARGET/FIRST)
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--finish', type=Path, help='idle download checkout after coverage command')
    g.add_argument('--readback', type=Path, help='snapshot used as private store dataset root')
    p.add_argument('--catalog', type=Path)
    p.add_argument('--dataset')
    a = p.parse_args()
    if a.finish:
        finish(a.finish, a.seed)
    elif a.dataset and a.catalog:
        readback(a.readback, a.catalog, a.dataset, a.seed)
    else:
        p.error('supply --catalog and --dataset with --readback')
