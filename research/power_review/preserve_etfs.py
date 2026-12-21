"""Copy the endangered AMF ETF cache without decoding a single market row.

Run at the Mac repo root, or set --amf to the source .cache/amf directory.
Requires only Python 3.9+. A receipt proves byte preservation, never data readiness.
"""
import argparse
import hashlib
import json
import os
import re
import stat
import tempfile
from pathlib import Path

# research/amf/AMF_MANIFEST.json @ c409464c3b79c22c35857252a0e4d71f5634e150
PIN = '4138166d3b736d241b03fa195d239e5a37359f6fa8a698fd6d6a213517840328'
COUNT = 757
DEFAULT = Path('.claude/worktrees/volforecast/.cache/amf')
TARGET = Path.home() / '.fund-data' / 'recovery' / 'amf-20261201'


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def open_regular(p):
    check(stat.S_ISREG(p.lstat().st_mode), 'non-regular input: ' + p.name)
    return os.fdopen(os.open(p, os.O_RDONLY | os.O_NOFOLLOW), 'rb')


def digest(p, out=None):
    h = hashlib.sha256()
    size = 0
    with open_regular(p) as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b''):
            if out is not None:
                out.write(chunk)
            h.update(chunk)
            size += len(chunk)
    return {'size': size, 'sha256': h.hexdigest()}


def sealed(p):
    # Container sanity only. Does not authenticate symbol, coverage or contents.
    with open_regular(p) as f:
        if f.seek(0, 2) < 12:
            return False
        f.seek(-4, 2)
        end = f.read(4)
        f.seek(0)
        return end == f.read(4) == b'PAR1'


def put(p, src=None, expected=None, raw=None):
    """Write a private temporary file, fsync, publish without replacement, read back."""
    check(not p.parent.is_symlink() and not p.is_symlink(), 'refusing symlink')
    if raw is not None:
        expected = {'size': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
    if not p.exists():
        fd, tmp = tempfile.mkstemp(dir=p.parent)
        try:
            with os.fdopen(fd, 'wb') as f:
                if raw is not None:
                    f.write(raw)
                else:
                    check(digest(src, f) == expected, 'source changed during copy')
                f.flush()
                os.fsync(f.fileno())
            try:
                os.link(tmp, p)
            except FileExistsError:
                pass  # concurrent publish must still match below
        finally:
            os.unlink(tmp)
    check(src is None or not os.path.samefile(src, p), 'copy aliases source')
    check(digest(p) == expected, 'destination conflict or corruption: ' + p.name)


def enc(x):
    return (json.dumps(x, sort_keys=True, indent=2) + '\n').encode()


def selection(src):
    with open_regular(src) as f:
        b = f.read()
    check(hashlib.sha256(b).hexdigest() == PIN, 'shortlist hash mismatch')
    ids = json.loads(b)
    check(type(ids) is list and len(ids) == COUNT and len(set(ids)) == COUNT and
          all(isinstance(s, str) and re.fullmatch(r'[A-Za-z0-9._-]+', s) for s in ids),
          'invalid selection')
    return ids, b


def scan(amf):
    folder = amf / 'etf15'
    check(folder.is_dir() and not folder.is_symlink(), 'missing or linked etf15 directory')
    files = {}
    defects = []
    for p in sorted(folder.iterdir()):
        if not p.name.endswith('.parquet'):
            continue
        check(not p.is_symlink() and p.is_file(), 'unsafe source: ' + p.name)
        files[p.name] = digest(p)
        if not sealed(p):
            defects.append('invalid envelope: ' + p.name)
    check(files, 'no completed parquet files')
    check(len(set(n.casefold() for n in files)) == len(files), 'case collision')
    try:
        ids, raw = selection(amf / 'etf_selected.json')
    except (OSError, ValueError, TypeError):
        # Still save the bytes when the index is missing. Never guess missing names.
        ids, raw = None, None
        defects.append('absent or invalid pinned shortlist')
    names = {p[:-8] for p in files}
    missing = sorted(set(ids) - names) if ids else None
    if ids:
        defects.extend('unexpected: ' + s for s in sorted(names - set(ids)))
    return dict(version=1, files=files, shortlist_sha256=PIN if ids else None,
                expected=COUNT, found=len(files), missing=missing, defects=defects,
                purpose='preservation only', total_bytes=sum(f['size'] for f in files.values())), raw


def verify(snapshot):
    check(not snapshot.is_symlink(), 'linked snapshot')
    info, _ = scan(snapshot)
    check(hashlib.sha256(enc(info)).hexdigest() == snapshot.name, 'snapshot digest mismatch')
    with open_regular(snapshot / 'receipt.json') as f:
        check(f.read() == enc(info), 'manifest differs')
    if info['missing'] is not None:
        with open_regular(snapshot / 'missing.txt') as f:
            check(f.read() == missing_text(info), 'missing list differs')
    return info


def missing_text(info):
    return ''.join(k + '\n' for k in info['missing']).encode()


def preserve(amf, target):
    check(not target.is_symlink() and not amf.is_symlink(), 'linked source or recovery root')
    amf, target = amf.resolve(strict=True), target.resolve()
    check(target != amf and amf not in target.parents and target not in amf.parents and
          '.claude' not in target.parts, 'recovery must be outside the source worktree')
    info, raw = scan(amf)
    # A content-addressed directory makes the process restartable and preserves older snapshots.
    snapshot = target / hashlib.sha256(enc(info)).hexdigest()
    bars = snapshot / 'etf15'
    for folder in (target, snapshot, bars):
        check(not folder.is_symlink(), 'linked directory')
        folder.mkdir(parents=True, mode=0o700, exist_ok=True)
    for name, metadata in info['files'].items():
        put(bars / name, amf / 'etf15' / name, metadata)
    if raw is not None:
        put(snapshot / 'etf_selected.json', raw=raw)
        put(snapshot / 'missing.txt', raw=missing_text(info))
    check(scan(amf)[0] == info, 'input changed during recovery, rerun with source idle')
    check(scan(snapshot)[0] == info, 'source and copy differ')
    put(snapshot / 'receipt.json', raw=enc(info))
    return snapshot, verify(snapshot)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--amf', type=Path, default=DEFAULT)
    parser.add_argument('--target', type=Path, default=TARGET)
    parser.add_argument('--verify', type=Path, help='recheck a snapshot without the original disk')
    args = parser.parse_args()
    if args.verify:
        root, info = args.verify, verify(args.verify)
    else:
        root, info = preserve(args.amf, args.target)
        if any((args.amf / 'etf15').glob('*.part')):
            print('Excluded unfinished .part files. Keep the worktree.')
    print(json.dumps(dict(snapshot=str(root), copied_and_verified=info['found'],
                          missing=len(info['missing']) if info['missing'] is not None else None,
                          defects=info['defects'], total_bytes=info['total_bytes'],
                          data_ready=False), indent=2))
    if info['defects']:
        raise SystemExit(2)


if __name__ == '__main__':
    main()
