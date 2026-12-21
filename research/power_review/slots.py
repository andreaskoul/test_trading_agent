"""Only timestamp/status metadata for three runner jobs. Never read local log bodies."""
import argparse
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

JOBS = dict(lifecycle='20261210', reconcile='20261211', spx='20261211')


def utc(raw):
    dt = datetime.fromisoformat(raw)
    if dt.utcoffset() != timedelta(0):
        raise ValueError('UTC timestamp required')
    return dt


def freshness(record):
    at = utc(record['at'])
    out = {}
    for job in JOBS:
        item = record['jobs'][job]
        slot = utc(item['slot'])
        start = utc(item['started']) if item.get('started') else None
        late = item['late_min']
        if type(late) is not int or late < 0 or slot > at or (start and start > at):
            raise ValueError('invalid slot metadata')
        if start is None or start < slot:
            flag = 'pending' if at <= slot + timedelta(minutes=late) else 'no_current_start'
        elif start > slot + timedelta(minutes=late):
            flag = 'outside_window'
        elif item.get('status') != 'ok':
            flag = 'review_status'
        else:
            flag = 'matched_start'
        out[job] = dict(slot=item['slot'], last_start=item.get('started'), flag=flag)
    return out


def receipts(folder):
    if not folder.is_dir():
        raise ValueError('missing log directory')
    return {job: sorted(p.name for p in folder.iterdir() if p.is_file()
                        and re.fullmatch(job + '-' + day + r'-\d{4}\.log', p.name))
            for job, day in JOBS.items()}


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    g = p.add_mutually_exclusive_group(required=True)
    g.add_argument('--heartbeat', type=Path)
    g.add_argument('--logs', type=Path)
    args = p.parse_args()
    if args.heartbeat:
        result = freshness(json.loads(args.heartbeat.read_bytes()))
        flag = any(x['flag'] != 'matched_start' for x in result.values())
    else:
        result = receipts(args.logs)
        flag = any(len(x) != 1 for x in result.values())
    print(json.dumps(result, indent=2))
    raise SystemExit(1 if flag else 0)
