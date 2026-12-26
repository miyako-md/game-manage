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
        response = write(client, path + '/settings', {**ENABLED, 'confirm': False})
        assert response.status_code == 400 and response.json()['detail'] == 'confirmation_required'
        assert write(client, path + '/settings', ENABLED).json()['enabled']
        settings = client.get(path + '/settings')
        assert 'synthetic-center' not in settings.text and 'private-token' not in settings.text
        assert settings.json()['accounts'][0]['account_id'] == row['account_id']
        receipt = write(client, path + '/run', {'games': ['nte'], 'kind': 'game'}).json()
        assert receipt['items'][0]['status'] == 'signed'
        repeated = write(client, path + '/run', {}).json()['items']
        assert repeated == [dict(receipt['items'][0], status='already', rewards=[])]
        assert client.get(path + '/history?days=30').json() == receipt
        assert client.get(path + '/history?days=31').status_code == 422
        client.cookies.clear()
        write(client, '/api/identity/login', dict(username='admin', password='Admin-password-123'))
        assert client.get(path + '/history').json()['items'] == []
        assert write(client, path + '/settings', {'excluded_roles': [row['role_id']]}).status_code == 400
        assert write(client, path + '/run', {}).json()['items'] == []
