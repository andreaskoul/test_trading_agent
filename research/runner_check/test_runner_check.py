"""Only an isolated copy of the proposed workflow and a fake GitHub API. Stdlib."""
import json
from pathlib import Path
import textwrap
import types
import unittest
from unittest.mock import patch
from datetime import timedelta

HERE = Path(__file__).resolve().parent
sample = json.loads((HERE/'heartbeat_fields.json').read_bytes())
body = (HERE / 'runner_heartbeat.yml').read_text()
header, python = body.split('        run: |\n')
W = types.ModuleType('monitor')
exec(compile(textwrap.dedent(python),'runner_heartbeat.yml','exec'),W.__dict__)
t = W.stamp(sample['at'])


def beat(age, enabled=True):
    return {'at':(t-timedelta(minutes=age)).isoformat(),'enabled':enabled}


def issue(**overrides):
    record = dict(number=11,title=W.TITLE,user={'login':W.BOT},body=W.BODY,
                  created_at=beat(31)['at'])
    record.update(overrides)
    return record


class Fake:
    def __init__(self,*payload,items=None):
        self.payload=list(payload)
        self.items=items or []
        self.calls=[]
        self.writes=[]

    def __call__(self,method,path,data=None):
        self.calls.append((method,path))
        if path==W.SOURCE:
            v=self.payload.pop(0)
            if isinstance(v,Exception):
                raise v
            return v
        if method=='GET':
            page=int(path.split('page=')[-1])
            return self.items[(page-1)*100:page*100]
        self.writes.append((method,path,data))
        if method=='POST':
            return {'number':12}
        if method=='PATCH':
            return {'state':'closed'}
        raise AssertionError(method)


def run(fake,publish=True):
    with patch.object(W.subprocess,'run',side_effect=AssertionError('network prohibited')):
        return W.check(fake,t,publish,lambda _:None)


class Monitor(unittest.TestCase):
    def test_permissions_and_manual_guard(self):
        for clause in ('contents: read','issues: write','cancel-in-progress: false',
                       'refs/heads/main','workflow_dispatch:','ubuntu-latest'):
            self.assertIn(clause,header)
        for word in ('contents: write','pull_request_target','secrets.', 'checkout@'):
            self.assertNotIn(word,body)
        self.assertIn('== "schedule"',python)

    def test_published_sample(self):
        self.assertLess(sample['spx_latest_start'],sample['spx_slot'])
        self.assertEqual(run(Fake(sample)),('healthy','unchanged'))

    def test_age(self):
        self.assertEqual(W.state(beat(19.999),t)[0],'healthy')
        self.assertEqual(W.state(beat(20),t)[0],'stale')
        self.assertEqual(W.state(beat(-3),t)[0],'clock')

    def test_enabled(self):
        self.assertEqual(W.state(beat(0,False),t)[0],'disabled')
        for bad in (None, {}, [], beat(0,1), beat(1,'false'), {'at':'wrong','enabled':True},
                    {'at':'2026-12-11T00:00:00','enabled':True}):
            self.assertEqual(W.state(bad,t)[0],'invalid')

    def test_manual(self):
        f=Fake(beat(21),beat(22))
        self.assertEqual(run(f,False),('stale','preview'))
        self.assertEqual(f.calls,[('GET',W.SOURCE)]*2)

    def test_recovers_on_retry(self):
        f=Fake(RuntimeError(),beat(0))
        self.assertEqual(run(f),('healthy','unchanged'))
        self.assertFalse(f.writes)

    def test_missing(self):
        f=Fake(ValueError(),RuntimeError())
        self.assertEqual(run(f),('unavailable','opened'))
        self.assertEqual(len(f.writes),1)

    def test_no_private_payload(self):
        payload=dict(beat(30),host='private-machine',jobs={'account':'private-value'})
        f=Fake(payload,payload)
        self.assertEqual(run(f),('stale','opened'))
        self.assertNotIn('private-machine',str(f.writes))
        self.assertNotIn('private-value',str(f.writes))

    def test_dedup_second_page(self):
        f=Fake(beat(40),beat(40),items=[issue(number=k,title='other') for k in range(100)]+[issue()])
        self.assertEqual(run(f),('stale','unchanged'))
        self.assertFalse(f.writes)

    def test_ignore_unrelated(self):
        other=[issue(user={'login':'human'}),issue(body='similar'),issue(pull_request={})]
        f=Fake(beat(0),items=other)
        self.assertEqual(run(f),('healthy','unchanged'))
        self.assertFalse(f.writes)

    def test_recovery(self):
        f=Fake(beat(0),items=[issue()])
        self.assertEqual(run(f),('healthy','closed'))
        self.assertEqual(f.writes,[('PATCH','issues/11',{'state':'closed'})])

    def test_later_heartbeat_required(self):
        f=Fake(beat(15),items=[issue(created_at=beat(2)['at'])])
        self.assertEqual(run(f),('healthy','unchanged'))
        self.assertFalse(f.writes)

    def test_issue_listing_error_does_not_duplicate(self):
        def blocked(method,path,data=None):
            if path==W.SOURCE:
                return beat(35)
            self.assertEqual(method,'GET')
            raise RuntimeError('unreadable issues')
        with self.assertRaises(RuntimeError):
            run(blocked)


if __name__=='__main__':
    unittest.main()
