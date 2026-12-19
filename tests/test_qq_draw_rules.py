"""Private QQ consent must stay with one owner, grant generation and link."""
import pytest
from fastapi.testclient import TestClient

from game_assistant.cloud_app import create_cloud_app
from game_assistant.qq.models import QqIdentity
from tests.test_account_queries import cloud_settings
from tests.test_identity import write


APP = 'onebot:10000'
RULE = dict(enabled=True, hours=168, quiet_start='09:00', quiet_end='09:00')


@pytest.fixture
def cloud(tmp_path):
    settings = cloud_settings(tmp_path, qq_app_id=APP, qq_service_token='service-secret')
    app = create_cloud_app(settings, start_scheduler=False)
    owner = app.state.identity.bootstrap_admin('admin', 'Admin-password-123')
    with TestClient(app, base_url='https://cloud.example') as client:
        write(client, '/api/identity/login', dict(username='admin', password='Admin-password-123'))
        accounts = app.state.accounts
        row = client.portal.call(accounts.save_verified, owner, 'tajiduo',
                                 dict(center_uid='subject', role_id='r', nickname='本人角色'))
        path = f"/api/accounts/{row['account_id']}/roles/{row['role_id']}/reminders/qq-draw"

        def bind(sender='30000', group='20000'):
            bindings = app.state.qq_bindings
            code = bindings.create_link_code(owner)['code']
            return bindings.redeem_link_code(QqIdentity(APP, 'group', group, sender), code, code)['link_id']

        yield app.state, owner, client, path, bind


def test_private_consent_and_strict_settings(cloud):
    state, _, client, path, bind = cloud
    assert client.get(path).json() == dict(enabled=False, hours=24, quiet_start='23:00',
                                           quiet_end='07:00', bound=False)
    assert write(client, path, RULE, 'put').status_code == 409
    bind()
    for patch in (dict(hours=0), dict(hours=169), dict(hours=True), dict(enabled=1),
                  dict(quiet_start='24:00'), dict(quiet_end='01:60'), dict(user_id='30000'), dict(bound=True)):
        assert write(client, path, {**RULE, **patch}, 'put').status_code == 422
    assert write(client, path, RULE, 'put').json() == dict(RULE, bound=True)
    assert client.get(path).json() == dict(RULE, bound=True)
    [(scope, rule, sender)] = client.portal.call(lambda: list(state.qq_draw_rules.active()))
    assert sender == '30000' and rule.model_dump() == RULE
    assert scope.role_id in path
    assert not client.get(path.rsplit('/', 1)[0]).json()['rule']['draw_deadline_hours']
    assert write(client, path, dict(RULE, enabled=False), 'put').status_code == 200
    assert not client.portal.call(lambda: list(state.qq_draw_rules.active()))


def test_pin_and_ambiguity(cloud):
    state, owner, client, path, bind = cloud
    link = bind()
    assert write(client, path, RULE, 'put').status_code == 200
    bind(group='22000')
    assert len(client.portal.call(lambda: list(state.qq_draw_rules.active()))) == 1
    state.qq_bindings.unlink(owner, link)
    bind()
    assert not client.portal.call(lambda: list(state.qq_draw_rules.active()))
    assert not client.get(path).json()['enabled']
    assert write(client, path, RULE, 'put').status_code == 200
    bind(sender='31000')
    assert not client.portal.call(lambda: list(state.qq_draw_rules.active()))
    assert not client.get(path).json()['bound']
    assert write(client, path, RULE, 'put').status_code == 409
    assert write(client, path, dict(RULE, enabled=False), 'put').status_code == 200


def test_revoked_grant_stays_off_after_reauthorization(cloud):
    state, owner, client, path, bind = cloud
    bind()
    assert write(client, path, RULE, 'put').status_code == 200
    write(client, path.split('/roles/')[0] + '/authorization', method='delete')
    assert not client.portal.call(lambda: list(state.qq_draw_rules.active()))
    assert write(client, path, RULE, 'put').status_code == 404
    client.portal.call(state.accounts.save_verified, owner, 'tajiduo',
                       dict(center_uid='subject', role_id='r', nickname='本人角色'))
    assert not client.get(path).json()['enabled']
    assert not client.portal.call(lambda: list(state.qq_draw_rules.active()))


def test_disabled_user_and_invalid_sender(cloud):
    state, owner, client, path, bind = cloud
    link = bind(sender='not-a-number')
    assert write(client, path, RULE, 'put').status_code == 409
    state.qq_bindings.unlink(owner, link)
    bind()
    assert write(client, path, RULE, 'put').status_code == 200
    with state.identity.store.connect(write=True) as db:
        db.execute("UPDATE users SET disabled_at='2026-01-01' WHERE user_id=?", (owner.user_id,))
    assert not client.portal.call(lambda: list(state.qq_draw_rules.active()))
