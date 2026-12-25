"""POST /internal/qq/message: the raw-text entry used by the OneBot bot plugin."""
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from game_assistant.cloud_app import create_cloud_app
from game_assistant.config import Settings
from game_assistant.qq import tips
from game_assistant.qq.cards import card_to_text
from game_assistant.qq.bindings import QqBindingError
from game_assistant.qq.commands import command_matched, parse_command
from game_assistant.qq.replies import BINDING_ERRORS, GROUP_POLICY_ERRORS, binding_notice
from tests.test_account_queries import cloud_settings
from tests.test_identity import write

APP = 'onebot:10000'
AUTH = {'Authorization':'Bearer fixture-service-secret'}
IDENTITY = {'app_id':APP,'scene':'group','group_openid':'20000','sender_openid':'30000'}


def body(content, message_id='m1', **extra):
    return {'identity':IDENTITY,'message_id':message_id,'content':content,**extra}


def shown(code=None):
    """The notice of a service that does not send the address of the site."""
    return card_to_text(tips.without_address(binding_notice(code)))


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
    assert ok.status_code == 200 and ok.json()['matched'] is True and '[鸣潮] 角色' in ok.json()['text']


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
    assert response['matched'] is False and '[鸣潮] 角色' in response['text']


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
    assert linked.status_code == 200 and linked.json() == {'text':shown(),'matched':True}
    assert client.get('/api/qq/link-attempts').json()['links'][0]['identity'] == IDENTITY
    # Same message again is a replay of the same link; another message reuses a spent code.
    assert client.post('/internal/qq/message', json=body('绑定 '+code), headers=AUTH).json()['text'] == shown()
    assert client.post('/internal/qq/message', json=body('绑定 '+code, 'm2'), headers=AUTH).json()['text'] == shown('qq_link_code_used')
    unknown = client.post('/internal/qq/message', json=body('绑定 unknown-code', 'm3'), headers=AUTH).json()
    assert unknown == {'text':shown('qq_link_code_invalid'),'matched':True}


@pytest.mark.parametrize('code', sorted(BINDING_ERRORS))
def test_every_binding_error_code_has_its_text(cloud, monkeypatch, code):
    app, client = cloud
    def refuse(*args):raise QqBindingError(code, 409)
    monkeypatch.setattr(app.state.qq_bindings, 'redeem_link_code', refuse)
    assert client.post('/internal/qq/message', json=body('绑定 abcd1234'), headers=AUTH).json() == {'text':shown(code),'matched':True}


def test_unknown_binding_error_stays_a_plain_http_error(cloud, monkeypatch):
    app, client = cloud
    def refuse(*args):raise QqBindingError('qq_message_id_required')
    monkeypatch.setattr(app.state.qq_bindings, 'redeem_link_code', refuse)
    response = client.post('/internal/qq/message', json=body('绑定 abcd1234'), headers=AUTH)
    assert response.status_code == 400 and response.json() == {'detail':'qq_message_id_required'}


def stop_the_minute(app):
    """The group limit counts per clock minute: a test that crosses into the next one would start again at zero."""
    app.state.qq_group_settings.clock = lambda: datetime(2026, 12, 24, 12, 30, tzinfo=timezone.utc)


def test_group_policy_refusals_become_fixed_texts_and_queries_are_forwarded(cloud):
    app, client = cloud
    stop_the_minute(app)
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
    assert send('订阅动态 1')['matched'] is False and send('异环 你好')['matched'] is False


def test_group_policy_covers_the_new_words_and_strangers_cannot_wake_the_bot(cloud):
    app, client = cloud
    stop_the_minute(app)
    write(client, '/api/admin/qq/groups/20000/settings', dict(allowed_games=['nte'], image_preference=False, requests_per_minute=3), 'put')
    send = lambda content:client.post('/internal/qq/message', json=body(content), headers=AUTH).json()
    # Nobody is bound here: a word that is no published character gets no answer and costs nothing.
    for _ in range(5):
        assert send('异环 你好')['matched'] is False and send('鸣潮 你好 攻略')['matched'] is False
    for word in ('鸣潮 公告', '鸣潮 今汐', '鸣潮 今汐 攻略', '鸣潮 试抽 60', '鸣潮今汐'):
        assert send(word) == {'text':GROUP_POLICY_ERRORS['group_game_disabled'],'matched':True}
    for word in ('账号', '我的', '公告'):
        assert send(word) == {'text':GROUP_POLICY_ERRORS['group_select_allowed_game'],'matched':True}
    assert '还没有绑定' in send('异环 娜娜莉')['text'] and '还没有绑定' in send('异环 成就')['text'] and send('异环 日历')['matched']
    assert send('异环 配队') == {'text':GROUP_POLICY_ERRORS['group_rate_limited'],'matched':True}


def test_draw_plan_needs_current_group_binding_and_game_access(cloud):
    app, client = cloud
    def send(content, sender=IDENTITY):
        payload = {**body(content), 'identity': sender}
        return client.post('/internal/qq/message', json=payload, headers=AUTH).json()

    assert '还没有绑定' in send('异环规划')['text']
    code = write(client, '/api/qq/link-codes').json()['code']
    assert send('绑定 '+code)['text'] == shown()
    assert '还没有绑定' in send('异环规划', {**IDENTITY, 'sender_openid':'30001'})['text']
    assert '还没有绑定' in send('异环规划', {**IDENTITY, 'group_openid':'20001'})['text']
    write(client, '/api/admin/qq/groups/20000/settings',
          dict(allowed_games=['nte'], image_preference=False, requests_per_minute=10), 'put')
    assert send('鸣潮规划')['text'] == GROUP_POLICY_ERRORS['group_game_disabled']
    assert '还没有授权' in send('异环规划')['text']


@pytest.mark.parametrize('provider,command', [('kuro','鸣潮规划'), ('tajiduo','异环规划'), ('hypergryph','终末地规划')])
def test_onebot_reads_saved_website_plan_without_collecting(cloud, provider, command):
    import time
    from game_assistant.identity.models import Principal
    app, client = cloud
    with app.state.identity.store.connect() as db:
        user = db.execute("SELECT user_id FROM users WHERE username='admin'").fetchone()[0]
    account = client.portal.call(app.state.accounts.save_verified, Principal(user,True), provider,
                                 dict(user_id='fixture', center_uid='fixture', uid='fixture', role_id='fixture-role',
                                      server_id='official', access_token='fixture', token='fixture'))
    path = f"/api/accounts/{account['account_id']}/roles/{account['role_id']}/draw-plan"
    now = int(time.time()*1000)
    price = 500 if provider == 'hypergryph' else 160
    plan = dict(balances=dict(currency=price*10, limited=2, standard=0, weapon=0), calibratedAt=now, useMoon=False,
                targets=[dict(name='合成目标', pool='limited', pulls=20, deadline=now+7200000)],
                income=[dict(resource='currency',amount=price*3,at=now+3600000)])
    assert write(client, path, dict(client.get(path).json(), plan=plan), 'put').status_code == 200
    code = write(client, '/api/qq/link-codes').json()['code']
    assert client.post('/internal/qq/message', json=body('绑定 '+code), headers=AUTH).json()['text'] == shown()
    reply = client.post('/internal/qq/message', json=body(command,'m2'), headers=AUTH).json()
    assert reply['matched'] and '合成目标' in reply['text']
    assert '计划抽：20 次' in reply['text'] and '到时够抽：15 次' in reply['text'] and '截止' in reply['text']
    original = client.get(path).json()
    actions = [(' 保底 常驻', '没有抽卡记录' if provider == 'hypergryph' else '还没有'), (' 概率 武器 80', '80 抽：100%'),
               (' 模拟 30抽', '随机模拟'), (' 决策', '必定抽到要')]
    for num, (suffix, expected) in enumerate(actions, start=3):
        payload = body(command.removesuffix('规划')+suffix, f'm{num}')
        result = client.post('/internal/qq/message', json=payload, headers=AUTH).json()
        assert result['matched'] and expected in result['text']
    assert client.get(path).json() == original
