"""Website opt-in to private OneBot pull, without connecting to a real bot."""
from datetime import timedelta

import pytest

from game_assistant.identity.models import Principal
from tests.test_draw_deadlines import NOW, plan
from tests.test_identity import write
from tests.test_qq_onebot_message import AUTH, body, cloud  # noqa: F401

BASE = '/internal/qq/draw-private'
RULE = dict(enabled=True, hours=24, quiet_start='23:00', quiet_end='07:00')


def setup_plan(cloud, provider='tajiduo', goals=(('甲', 24),)):
    app, client = cloud
    app.state.reminders.clock = lambda: NOW
    with app.state.identity.store.connect() as db:
        user = db.execute("SELECT user_id FROM users WHERE username='admin'").fetchone()[0]
    account = client.portal.call(app.state.accounts.save_verified, Principal(user, True), provider,
                                 dict(user_id='fixture', center_uid='fixture', uid='fixture', role_id='fixture-role',
                                      server_id='official', access_token='fixture', token='fixture'))
    root = f"/api/accounts/{account['account_id']}/roles/{account['role_id']}"
    path = root + '/draw-plan'
    assert write(client, path, dict(client.get(path).json(), plan=plan(*goals)), 'put').status_code == 200
    code = write(client, '/api/qq/link-codes').json()['code']
    assert client.post('/internal/qq/message', json=body('绑定 '+code), headers=AUTH).status_code == 200
    return root


def pull(client):
    result = client.post(BASE+'/claim', headers=AUTH)
    assert result.status_code == 200, result.text
    return result.json()['notice']


def ack(client, notice, status='sent'):
    return client.post(BASE+'/'+notice['id']+'/ack', json={'status': status}, headers=AUTH).status_code


@pytest.mark.parametrize('provider,game', [('kuro','鸣潮'), ('tajiduo','异环'), ('hypergryph','终末地')])
def test_private_only_current_bound_user(cloud, provider, game):
    app, client = cloud
    root = setup_plan(cloud, provider)
    path = root + '/reminders/qq-draw'
    assert pull(client) is None
    assert write(client, path, RULE, 'put').status_code == 200
    assert client.post(BASE+'/claim').status_code == 401
    notice = pull(client)
    assert set(notice) == {'user_id', 'id', 'text', 'expires_at'}
    assert notice['user_id'] == '30000' and game in notice['text']
    assert '甲' in notice['text'] and '10-15 16:00' in notice['text']
    assert notice['expires_at'] == NOW.timestamp()+60
    assert pull(client) is None
    assert ack(client, notice) == ack(client, notice) == 200
    assert ack(client, notice, 'failed') == 404
    assert write(client, path, dict(RULE, enabled=False), 'put').status_code == 200
    assert write(client, path, dict(RULE, hours=48), 'put').status_code == 200
    assert pull(client) is None
    assert client.get(root+'/reminders/inbox').json()['messages'] == []
    assert client.get('/internal/qq/notices/pending', headers=AUTH).json()['notices'] == []


def test_quiet_window_deadline_and_no_stale_delivery(cloud):
    app, client = cloud
    root = setup_plan(cloud, goals=(('过期', 10), ('仍有效', 24)))
    path = root + '/reminders/qq-draw'
    assert write(client, path, dict(RULE, hours=9), 'put').status_code == 200
    assert pull(client) is None
    for hours in (7, 9, 14):
        app.state.reminders.clock = lambda: NOW + timedelta(hours=hours)
        assert pull(client) is None
    app.state.reminders.clock = lambda: NOW + timedelta(hours=15)
    notice = pull(client)
    assert '仍有效' in notice['text']
    assert ack(client, notice, 'unknown') == 200
    app.state.reminders.clock = lambda: NOW + timedelta(hours=16)
    assert pull(client) is None


def test_retry_only_explicit_rejection_and_bounded(cloud):
    app, client = cloud
    path = setup_plan(cloud) + '/reminders/qq-draw'
    assert write(client, path, dict(RULE, quiet_start='16:00', quiet_end='16:00'), 'put').status_code == 200
    last = None
    for i in range(3):
        app.state.reminders.clock = lambda: NOW + timedelta(minutes=5*i)
        notice = pull(client)
        if last:
            assert ack(client, last) == 404
        assert ack(client, notice, 'failed') == 200
        assert pull(client) is None
        last = notice
    app.state.reminders.clock = lambda: NOW + timedelta(hours=1)
    assert pull(client) is None


def test_no_ack_survives_restart_and_quiet_start_limits_inflight(cloud):
    from game_assistant.qq.draw_private import PrivateDrawDelivery
    from game_assistant.scoped_reminders import ReminderStore
    from copy import copy

    app, client = cloud
    root = setup_plan(cloud)
    path = root + '/reminders/qq-draw'
    assert write(client, path, dict(RULE, quiet_start='16:01'), 'put').status_code == 200
    app.state.reminders.clock = lambda: NOW + timedelta(seconds=45)
    notice = pull(client)
    assert notice['expires_at'] == NOW.timestamp()+60
    service = copy(app.state.reminders)
    service.clock = lambda: NOW + timedelta(hours=16)
    filename = service.store.db.execute('PRAGMA database_list').fetchone()[2]
    service.store = ReminderStore(filename)
    try:
        restarted = PrivateDrawDelivery(service, app.state.qq_draw_rules)
        assert client.portal.call(restarted.claim) is None
        assert service.store.db.execute('SELECT status FROM qq_draw_delivery').fetchone()[0] == 'claimed'
    finally:
        service.store.close()
