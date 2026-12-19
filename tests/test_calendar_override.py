from datetime import datetime, timezone
import json
import sqlite3

from tests.test_cloud_bilibili_authorization import cloud, login
from tests.test_identity import write
from game_assistant.sources.public_content import _times

ROOT = '/api/admin/calendar-override'
GAME = 'wuthering_waves'


def test_version_bound_range_preserves_opening():
    row = _times('2026/12/16 12:00 - 下次版本更新维护前', 2026)
    assert row['end_precision'] == 'version_end' and not row['end_at']
    assert row['start_at'].startswith('2026-12-16T12:00')
    assert _times('版本更新后 - 本版本结束前', 2026)['end_precision'] == 'version_end'


def test_cloud_override_lifecycle(cloud, monkeypatch):
    client, identity, admin, settings, _ = cloud
    monkeypatch.setenv('GAME_MANAGE_ICS_SECRET','a'*64)
    from pathlib import Path
    def seed(**extra):
        row = dict(name='联动活动', start_at='2026-12-16T12:00:00+08:00', version='3.8',
                   end_text='下次维护前', **extra)
        with sqlite3.connect(Path(settings.cloud_data_root)/'snapshots.db') as db:
            db.execute('INSERT OR REPLACE INTO snapshots VALUES (?,?,?,?)',
                       (GAME,'events',json.dumps([row]),datetime.now(timezone.utc).isoformat()))
    def event():
        return client.get('/api/public/games/'+GAME+'/events').json()['payload'][0]
    seed()
    login(client)
    data = dict(game=GAME,event_key=event()['event_key'],end_at='2026-12-20T12:00:00+08:00')
    path = client.get('/api/calendar/subscription').json()['path']
    assert '联动活动' not in client.get(path).text
    for bad in ['2026-12-15T12:00:00+08:00','2026-12-17','xxx','2027-12-21T00:00:00+08:00']:
        assert write(client,ROOT,{**data,'end_at':bad}).status_code == 422
    assert write(client,ROOT,data).status_code == 200
    assert event()['end_precision'] == 'manual'
    assert '管理员' in client.get(path).text
    assert write(client,ROOT,{**data,'end_at':None}).status_code == 200
    assert not event().get('end_at')
    assert write(client,ROOT,data).status_code == 200
    seed(end_at='2026-12-22T04:00:00+08:00',end_precision='minute')
    assert event()['end_precision'] == 'minute'
    assert write(client,ROOT,data).status_code == 409
    client.cookies.clear()
    assert client.post(ROOT,json=data).status_code in (401,403)
    invite = identity.create_invite(admin)
    assert write(client,'/api/identity/register',{'username':'reader','password':'Reader-password-123','invite':invite}).status_code==200
    assert write(client,ROOT,data).status_code == 403


def test_estimated_feed_upgrades_in_place():
    from types import SimpleNamespace
    from game_assistant.calendar_feed import build_feed
    row = dict(name='活动',start_date='2026-11-25',end_at='2027-01-07T04:00:00+08:00',
               end_estimated=True, end_precision='estimated')
    source = SimpleNamespace(sources=['endfield'],read=lambda *_:SimpleNamespace(payload=[row]))
    tentative = build_feed(source,'all').decode()
    assert '2027-01-07 04:00 北京时间' in tentative.replace('\r\n ', '')
    assert 'STATUS:TENTATIVE' in tentative and '预计' in tentative
    row.update(end_estimated=False,end_precision='minute',end_at='2027-01-08T04:00:00+08:00')
    confirmed = build_feed(source,'all').decode()
    assert '预计' not in confirmed and 'TENTATIVE' not in confirmed
    assert tentative.split('UID:')[1].splitlines()[0] == confirmed.split('UID:')[1].splitlines()[0]
