from fastapi.testclient import TestClient

from game_assistant.cloud_app import create_cloud_app
from game_assistant.identity.models import Principal
from tests.test_account_queries import cloud_settings
from tests.test_checkin_service import Fake, ENABLED
from tests.test_identity import write


def test_website_checkin_boundary(tmp_path):
    app = create_cloud_app(cloud_settings(tmp_path, cloud_checkin_projects={'nte.game': 0}),
                           start_scheduler=False)
    identity = app.state.identity
    admin = identity.bootstrap_admin('admin', 'Admin-password-123')
    path = '/api/checkin'
    with TestClient(app, base_url='https://cloud.example') as client:
        assert client.get(path + '/settings').status_code == 401
        user = write(client, '/api/identity/register', dict(username='alice',
            password='Password-alice-123', invite=identity.create_invite(admin))).json()['user_id']

        async def seed():
            app.state.checkin.platform = Fake()
            return app.state.accounts.save_verified(Principal(user, False), 'tajiduo',
                {'center_uid': 'synthetic-center', 'role_id': '77', 'access_token': 'private-token'})

        row = client.portal.call(seed)
        assert app.state.scheduler.checkin is app.state.checkin
        for action in ('settings', 'run'):
            assert client.post(path + '/' + action, json={}).status_code == 403
            assert write(client, path + '/' + action, {'user_id': admin.user_id}).status_code == 400
        revision = client.get(path + '/settings').json()['revision']
        response = write(client, path + '/settings', {**ENABLED, 'confirm': False, 'if_revision': revision})
        assert response.status_code == 400 and response.json()['detail'] == 'confirmation_required'
        updated = write(client, path + '/settings', dict(ENABLED, if_revision=revision)).json()
        assert updated['enabled'] and updated['revision'] != revision
        settings = client.get(path + '/settings')
        revision = updated['revision']
        assert revision == settings.json()['revision']
        assert 'synthetic-center' not in settings.text and 'private-token' not in settings.text
        assert settings.json()['accounts'][0]['account_id'] == row['account_id']
        receipt = write(client, path + '/run', {'games': ['nte'], 'kind': 'game', 'if_revision': revision}).json()
        assert receipt['items'][0]['status'] == 'signed'
        repeated = write(client, path + '/run', {'if_revision': revision}).json()['items']
        assert repeated == [dict(receipt['items'][0], status='already', rewards=[])]
        assert client.get(path + '/history?days=30').json() == receipt
        assert client.get(path + '/history?days=31').status_code == 422
        client.cookies.clear()
        write(client, '/api/identity/login', dict(username='admin', password='Admin-password-123'))
        assert client.get(path + '/history').json()['items'] == []
        assert write(client, path + '/settings', {'excluded_roles': [row['role_id']]}).status_code == 400
        admin_revision = client.get(path + '/settings').json()['revision']
        assert write(client, path + '/run', {'if_revision': admin_revision}).json()['items'] == []


def test_website_rejects_stale_qq_scope_before_confirmation_or_run(tmp_path):
    app = create_cloud_app(cloud_settings(tmp_path, cloud_checkin_projects={'nte.game': 0, 'nte.community': 0}),
                           start_scheduler=False)
    admin = app.state.identity.bootstrap_admin('admin', 'Admin-password-123')
    settings, run = '/api/checkin/settings', '/api/checkin/run'
    with TestClient(app, base_url='https://cloud.example') as client:
        write(client, '/api/identity/login', dict(username='admin', password='Admin-password-123'))
        service = app.state.checkin
        service.platform = Fake()

        async def qq_change():
            service.configure(admin, {'games': {'nte': {'community': True}}})

        async def seed():
            app.state.accounts.save_verified(admin, 'tajiduo', {'center_uid': 'test', 'role_id': '77'})

        client.portal.call(seed)
        before = write(client, settings, {'games': ENABLED['games']}).json()
        old = before['revision']
        assert isinstance(old, str) and old
        client.portal.call(qq_change)
        current = client.get(settings).json()
        assert old != current['revision']
        for extra in ({}, {'if_revision': old}, {'if_revision': None}, {'if_revision': 1},
                      {'if_revision': []}, {'if_revision': ''}, {'if_revision': 'invalid'}):
            for url, changes in ((settings, {'enabled': True, 'confirm': True}),
                                 (settings, {'confirm': True}), (settings, {'enabled': True}), (run, {})):
                response = write(client, url, {**changes, **extra})
                assert response.status_code == 400 and response.json() == {'detail': 'confirmation_required'}
        assert not service.platform.probes and not service.platform.writes
        assert client.get(settings).json() == current
        response = write(client, settings, {'slot': 'night', 'if_revision': old})
        assert response.status_code == 400 and response.json()['detail'] == 'confirmation_required'
        enabled = write(client, settings, {'enabled': True, 'confirm': True,
                                           'if_revision': current['revision']}).json()
        assert enabled['enabled'] and all(enabled['confirmed']['nte'].values())
        assert write(client, run, {'if_revision': enabled['revision']}).status_code == 200
        assert len(service.platform.writes) == 2
        narrowed = write(client, settings, {'games': {'nte': {'community': False}}}).json()
        assert not narrowed['games']['nte']['community']
        reopen = write(client, settings, {'games': {'nte': {'community': True}}})
        assert reopen.status_code == 400 and reopen.json()['detail'] == 'confirmation_required'
        assert not write(client, settings, {'enabled': False}).json()['enabled']
        assert write(client, settings, {'enabled': True}).status_code == 400
