from types import SimpleNamespace
from datetime import datetime, timezone
from tests.test_cloud_bilibili_authorization import cloud, login
from tests.test_identity import write
from game_assistant.dashboard_status import backup_status, queue_status
from game_assistant.calendar_feed import build_feed


def test_calendar_exports_only_public_fields_and_handles_day_end():
    events = [
        {'name': '冬季,测试\nEND:VCALENDAR', 'start_date':'2026-12-19','end_date':'2027-01-03','user_id':'PRIVATE'},
        {'name':'限定活动', 'start_at':'2026-12-20T08:00:00+08:00','end_at':'2026-12-20T10:00:00+08:00'},
        {'name':'时间未知'}]
    public = SimpleNamespace(sources=['nte'], read=lambda game,cap: SimpleNamespace(payload=events))
    data = build_feed(public,'nte').decode()
    assert 'DTEND;VALUE=DATE:20270104' in data and 'DTSTART:20261220T000000Z' in data
    assert 'PRIVATE' not in data and '未知' not in data and data.count('\r\nEND:VCALENDAR') == 1
    assert data.count('BEGIN:VEVENT') == 2 and '冬季\\,测试' in data
    assert all(len(line.encode()) <= 75 for line in data.split('\r\n'))


def test_monitor_flags_delayed_and_failed_jobs():
    now = datetime(2026,12,19,12,tzinfo=timezone.utc)
    props = 'Result=success\nExecMainExitTimestamp=Sat 2026-12-19 03:00:00 UTC\nExecMainStatus=0\n'
    assert backup_status(props,now)['state']=='ok'
    assert backup_status(props.replace('success','exit-code'),now)['state']=='warning'
    assert backup_status(props.replace('12-19','12-17'),now)['state']=='warning'
    assert backup_status('',now)['state']=='unknown'
    assert queue_status(1,now.timestamp()-901,now,now)['state']=='warning'
    assert queue_status(0,None,now,now)['state']=='ok'


def test_read_boundaries_and_token_scope(cloud,monkeypatch):
    client,identity,admin,*_=cloud
    monkeypatch.setenv('GAME_MANAGE_ICS_SECRET','a'*64)
    for path in ['/api/admin/dashboard-status','/api/calendar/subscription']:
        assert client.get(path).status_code==401
    assert client.get('/api/calendar.ics?game=nte').status_code==403
    invite=identity.create_invite(admin)
    assert write(client,'/api/identity/register',{'username':'reader','password':'Reader-password-123','invite':invite}).status_code==200
    assert client.get('/api/admin/dashboard-status').status_code==403
    path=client.get('/api/calendar/subscription?game=nte').json()['path']
    assert client.get(path.replace('game=nte','game=all')).status_code==403
    client.cookies.clear()
    assert client.get(path).status_code==200
    login(client)
    response=client.get('/api/admin/dashboard-status')
    assert response.status_code==200
    assert set(response.json())=={'backup','queue','games'}
    monkeypatch.delenv('GAME_MANAGE_ICS_SECRET')
    assert client.get(path).status_code==403
    assert client.get('/api/calendar/subscription').status_code==503
