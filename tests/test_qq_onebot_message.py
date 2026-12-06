"""POST /internal/qq/message: the raw-text entry used by the OneBot bot plugin."""
import pytest
from fastapi.testclient import TestClient

from game_assistant.cloud_app import create_cloud_app
from game_assistant.config import Settings
from game_assistant.qq.bindings import QqBindingError
from game_assistant.qq.commands import command_matched, parse_command
from game_assistant.qq.replies import BINDING_ERRORS, BINDING_SUCCESS, GROUP_POLICY_ERRORS
from tests.test_account_queries import cloud_settings
from tests.test_identity import write

APP = 'onebot:10000'
AUTH = {'Authorization':'Bearer fixture-service-secret'}
IDENTITY = {'app_id':APP,'scene':'group','group_openid':'20000','sender_openid':'30000'}


def body(content, message_id='m1', **extra):
    return {'identity':IDENTITY,'message_id':message_id,'content':content,**extra}


def peer_client(app, peer='127.0.0.1'):
    client = TestClient(app, base_url='https://cloud.example')
    original = client._transport.app
    async def wrapped(scope, receive, send):
        scope['client'] = (peer, 1234)
        await original(scope, receive, send)
    client._transport.app = wrapped
    return client


@pytest.fixture
def plain_app(tmp_path):
    settings = Settings(cloud_db_path=str(tmp_path/'cloud.db'), cloud_allowed_origins=['https://cloud.example'],
                        qq_app_id=APP, qq_service_token='fixture-service-secret')
    return create_cloud_app(settings, start_scheduler=False)


def test_service_token_loopback_and_app_id_are_required(plain_app):
    client = peer_client(plain_app)
    assert client.post('/internal/qq/message', json=body('帮助')).status_code == 401
    assert client.post('/internal/qq/message', json=body('帮助'), headers={'Authorization':'Bearer wrong'}).status_code == 401
    remote = peer_client(plain_app, '192.0.2.1')
    assert remote.post('/internal/qq/message', json=body('帮助'), headers={**AUTH,'X-Forwarded-For':'127.0.0.1'}).status_code == 401
    wrong = {**body('帮助'), 'identity':{**IDENTITY,'app_id':'onebot:99999'}}
    assert client.post('/internal/qq/message', json=wrong, headers=AUTH).status_code == 400
    assert client.post('/internal/qq/message', json={**body('帮助'),'user_id':'x'}, headers=AUTH).status_code == 422
    assert client.post('/internal/qq/message', json=body('帮'*513), headers=AUTH).status_code == 422
    ok = client.post('/internal/qq/message', json=body('帮助'), headers=AUTH)
    assert ok.status_code == 200 and ok.json()['matched'] is True and '帮助' in ok.json()['text']


@pytest.mark.parametrize('content,matched', [
    ('帮助', True), ('/help', True), ('?', True), ('鸣潮 帮助', True), ('帮助 2', True),
    ('鸣潮 活动', True), ('终末地 近期活动', True), ('我的总览', True), ('绑定 abcd1234', True), ('看板', True),
    ('', False), ('订阅动态 12345', False), ('/bili_login', False), ('今天吃什么', False), ('鸣潮 帮助 abc', False),
])
def test_matched_only_for_recognized_commands(content, matched):
    assert command_matched(content, parse_command(content)) is matched


def test_unrecognized_text_answers_help_with_matched_false(plain_app):
    client = peer_client(plain_app)
    response = client.post('/internal/qq/message', json=body('/订阅动态 12345'), headers=AUTH).json()
    assert response['matched'] is False and '帮助' in response['text']


@pytest.fixture
def cloud(tmp_path):
    app = create_cloud_app(cloud_settings(tmp_path, qq_app_id=APP, qq_service_token='fixture-service-secret'), start_scheduler=False)
    app.state.identity.bootstrap_admin('admin', 'Admin-password-123')
    with TestClient(app, base_url='https://cloud.example', client=('127.0.0.1', 1234)) as client:
        write(client, '/api/identity/login', dict(username='admin', password='Admin-password-123'))
        yield app, client


def test_binding_success_and_error_texts_come_from_the_cloud(cloud):
    app, client = cloud
    code = write(client, '/api/qq/link-codes').json()['code']
    linked = client.post('/internal/qq/message', json=body('绑定 '+code), headers=AUTH)
    assert linked.status_code == 200 and linked.json() == {'text':BINDING_SUCCESS,'matched':True}
    assert client.get('/api/qq/link-attempts').json()['links'][0]['identity'] == IDENTITY
    # Same message again is a replay of the same link; another message reuses a spent code.
    assert client.post('/internal/qq/message', json=body('绑定 '+code), headers=AUTH).json()['text'] == BINDING_SUCCESS
    assert client.post('/internal/qq/message', json=body('绑定 '+code, 'm2'), headers=AUTH).json()['text'] == BINDING_ERRORS['qq_link_code_used']
    unknown = client.post('/internal/qq/message', json=body('绑定 unknown-code', 'm3'), headers=AUTH).json()
    assert unknown == {'text':BINDING_ERRORS['qq_link_code_invalid'],'matched':True}


@pytest.mark.parametrize('code', sorted(BINDING_ERRORS))
def test_every_binding_error_code_has_its_text(cloud, monkeypatch, code):
    app, client = cloud
    def refuse(*args):raise QqBindingError(code, 409)
    monkeypatch.setattr(app.state.qq_bindings, 'redeem_link_code', refuse)
    assert client.post('/internal/qq/message', json=body('绑定 abcd1234'), headers=AUTH).json() == {'text':BINDING_ERRORS[code],'matched':True}


def test_unknown_binding_error_stays_a_plain_http_error(cloud, monkeypatch):
    app, client = cloud
    def refuse(*args):raise QqBindingError('qq_message_id_required')
    monkeypatch.setattr(app.state.qq_bindings, 'redeem_link_code', refuse)
    response = client.post('/internal/qq/message', json=body('绑定 abcd1234'), headers=AUTH)
    assert response.status_code == 400 and response.json() == {'detail':'qq_message_id_required'}


def test_group_policy_refusals_become_fixed_texts_and_queries_are_forwarded(cloud):
    app, client = cloud
    write(client, '/api/admin/qq/groups/20000/settings', dict(allowed_games=['nte'], image_preference=False, requests_per_minute=2), 'put')
    calls = []
    async def reply(identity, command, game, **options):
        calls.append((identity.sender_openid, command, game, options))
        return {'text':'reply','image':'aW1n','page':1,'total_pages':1}
    app.state.qq_query.query_reply = reply
    send = lambda content:client.post('/internal/qq/message', json=body(content, image_requested=True, render_budget_seconds=8), headers=AUTH).json()
    assert send('鸣潮 活动') == {'text':GROUP_POLICY_ERRORS['group_game_disabled'],'matched':True}
    assert send('活动') == {'text':GROUP_POLICY_ERRORS['group_select_allowed_game'],'matched':True}
    assert send('异环 角色 某人 2') == {'text':'reply','image':'aW1n','page':1,'total_pages':1,'matched':True}
    assert calls == [('30000','roles','nte',dict(image_requested=False,budget_seconds=8,role_name='某人',page=2,retired=None))]
    assert send('异环 活动')['matched'] is True
    assert send('异环 活动') == {'text':GROUP_POLICY_ERRORS['group_rate_limited'],'matched':True}
    # Help and unrecognized text never spend the group's query budget.
    assert send('订阅动态 1')['matched'] is False
