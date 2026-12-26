"""Exercise the actual cloud ingress and v5 ledger with a synthetic check-in service."""
import asyncio
from copy import deepcopy
from itertools import count
import re
import time
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from game_assistant.cloud_app import create_cloud_app
from game_assistant.group_settings import GroupSettings
from game_assistant.qq.commands import GAME_NAMES, parse_command
from game_assistant.qq.models import QqIdentity
from tests.test_account_queries import cloud_settings
from tests.test_qq_onebot_message import APP, AUTH, IDENTITY, body

BASE = '/internal/qq/checkin-private'
DAY = '2026-12-26'


def item(game='nte', status='signed', day=DAY):
    return dict(day=day, game=game, kind='game', account_id='private-account', role_id='private-role',
                status=status, rewards=['星石×10'], executed_at=day+'T08:00:00+08:00')


class Checkin:
    def __init__(self, owner, link):
        self.owner, self.link = owner, link
        self.calls, self.edits, self.queue = [], [], []
        self.items = [item(), item(status='already'), item('endfield', 'verify')]
        choices = {game: dict(game=False, community=False) for game in GAME_NAMES}
        caps = {g: {k: dict(writable=g == 'nte', refresh_minute=0) for k in choices[g]} for g in choices}
        self.prefs = dict(enabled=False, games=choices, confirmed=deepcopy(choices), capabilities=caps,
                          slot='morning', notify='errors', excluded_roles=[], excluded_accounts=[],
                          accounts=[dict(account_id='private-account', game='nte', channel='test', server='test',
                                         roles=[dict(role_id='private-role', display_name='private-name')])])

    def settings(self, principal):
        assert principal.user_id == self.owner.user_id
        return deepcopy(self.prefs)

    def configure(self, principal, changes, *, link_id):
        assert link_id == self.link
        self.edits.append(changes)
        for g, opts in changes.get('games', {}).items():
            self.prefs['games'][g].update(opts)
        if 'enabled' in changes:
            self.prefs['enabled'] = changes['enabled']
        if changes.get('confirm'):
            self.prefs['confirmed'] = deepcopy(self.prefs['games'])
        return self.settings(principal)

    def history(self, principal, *, days=30):
        assert principal.user_id == self.owner.user_id
        return dict(today=DAY, items=[x for x in self.items if days == 30 or x['day'] == DAY])

    async def run(self, principal, *, games=None, kind=None, link_id=None):
        assert link_id == self.link
        assert principal.user_id == self.owner.user_id
        self.calls.append((games, kind))
        return dict(today=DAY, items=self.items)

    def notifications(self):
        return deepcopy(self.queue)


@pytest.fixture
def qq(tmp_path):
    settings = cloud_settings(tmp_path, qq_app_id=APP, qq_service_token='fixture-service-secret')
    app = create_cloud_app(settings, start_scheduler=False)
    state = app.state
    owner = state.identity.bootstrap_admin('admin', 'Admin-password-123')
    ids = count()

    def bind(identity=IDENTITY):
        code = state.qq_bindings.create_link_code(owner)['code']
        return state.qq_bindings.redeem_link_code(QqIdentity(**identity), code, code)['link_id']

    with TestClient(app, base_url='https://cloud.example', client=('127.0.0.1', 1234)) as client:
        svc = state.checkin = Checkin(owner, bind())

        def send(text, identity=IDENTITY, **options):
            payload = body(text, str(next(ids)), **options)
            response = client.post('/internal/qq/message', json={**payload, 'identity': identity}, headers=AUTH)
            assert response.status_code == 200
            return response.json()

        yield SimpleNamespace(state=state, svc=svc, send=send, bind=bind, client=client,
                              claim=lambda: client.post(BASE+'/claim', headers=AUTH).json()['notice'])


def test_manual(qq):
    for name, game in [('鸣潮', 'wuthering_waves'), ('异环', 'nte'), ('终末地', 'endfield')]:
        for verb, kind in [('签到', None), ('游戏签到', 'game'), ('社区签到', 'community')]:
            assert qq.send(name+' '+verb)['matched']
            assert qq.svc.calls[-1] == ((game,), kind)
    assert not qq.svc.edits
    for bad in ('签到 123456', '异环 签到 张三', '代签', '自动签到 开启 小明', '签到 <@12345>'):
        assert parse_command(bad).command == 'help'
    assert '签到' in qq.send('帮助')['text']


def test_manual_platform_day(qq):
    qq.state.qq_group_settings.save(APP, '20000', GroupSettings(allowed_games=['nte']))
    yesterday = '2026-12-25'
    qq.svc.items = [dict(item(day=yesterday), executed_at=DAY+'T01:00:00+08:00'),
                    dict(item(status='already'), kind='community'), item('endfield', 'verify', yesterday)]
    text = qq.send('签到')['text']
    assert all(x in text for x in ('平台签到日', yesterday, DAY, '本次签到成功', '社区', '已签'))
    assert all(x not in text for x in ('终末地', '验证', '星石', 'private', '库街区'))
    game = qq.send('异环 游戏签到')['text']
    assert yesterday in game and '社区' not in game and '暂无签到记录' not in game
    assert '本次签到成功' not in qq.send('签到状态')['text']
    assert yesterday in qq.send('签到记录')['text']


def test_manual_empty_and_read_only(qq):
    qq.svc.items = []
    community = qq.send('鸣潮 社区签到')['text']
    assert '库街区' in community and '手动领取' in community and '暂无签到记录' not in community
    assert '未开放' in qq.send('终末地 签到')['text']
    qq.svc.prefs['excluded_roles'] = ['private-role']
    text = qq.send('异环 游戏签到')['text']
    assert '排除' in text and 'private' not in text and '暂无签到记录' not in text
    qq.svc.items = [dict(item('wuthering_waves', 'unavailable'), kind='community')]
    assert '库街区' in qq.send('鸣潮 社区签到')['text']
    qq.svc.items = [item('endfield', 'unavailable')]
    assert '开放情况' in qq.send('终末地 签到')['text']


def test_large_history_page_never_runs(qq, monkeypatch):
    reads = []
    monkeypatch.setattr(qq.svc, 'history', lambda *args, **kwargs: reads.append(kwargs))
    for page in ('99', '100', '9' * 480):
        reply = qq.send('签到记录 ' + page)
        assert reply['matched'] and '页码' in reply['text']
    assert not reads and not qq.svc.calls and not qq.svc.edits


def test_restricted_group(qq):
    qq.state.qq_group_settings.save(APP, '20000', GroupSettings(allowed_games=['nte']))
    for cmd in ('签到', '签到记录', '签到状态'):
        text = qq.send(cmd)['text']
        assert '异环' in text and '本次' in text and '已签' in text
        assert all(x not in text for x in ('终末地', '星石', 'private', '鸣潮'))
    assert qq.svc.calls == [(('nte',), None)]
    qq.send('终末地 签到')
    qq.send('终末地 自动签到 开启')
    qq.send('自动签到 开启')
    assert not qq.svc.edits and len(qq.svc.calls) == 1
    qq.send('异环 游戏签到 开启')
    assert qq.svc.prefs['games']['nte'] == dict(game=True, community=False)
    assert not qq.svc.prefs['enabled']


def test_consent(qq, monkeypatch):
    from game_assistant.qq import checkin
    now = 10
    monkeypatch.setattr(checkin, 'monotonic', lambda: now)
    assert '关闭' in qq.send('自动签到')['text']
    prompt = qq.send('自动签到 开启')['text']
    assert all(x in prompt for x in ('异环', '游戏', '社区', '风险', '确认', '拒绝'))
    assert not qq.svc.edits
    qq.send('拒绝自动签到')
    qq.send('确认自动签到')
    assert not qq.svc.edits
    qq.send('自动签到 开启')
    now += 600
    qq.send('确认自动签到')
    assert not qq.svc.edits
    qq.send('自动签到 开启')
    qq.svc.prefs['excluded_roles'].append('new')
    qq.send('确认自动签到')
    assert not qq.svc.edits
    qq.send('自动签到 开启')
    other = dict(IDENTITY, sender_openid='77777')
    qq.bind(other)
    qq.send('确认自动签到', other)
    assert not qq.svc.edits
    qq.send('确认自动签到')
    assert qq.svc.edits[-1]['confirm'] and qq.svc.prefs['enabled']
    assert not any(qq.svc.prefs['games']['endfield'].values())
    qq.send('自动签到 关闭')
    qq.send('异环 社区签到 关闭')
    qq.send('自动签到 开启')
    assert qq.svc.prefs['enabled'] and not qq.svc.prefs['games']['nte']['community']


def enqueue(qq, mode='errors'):
    qq.svc.queue = [dict(user_id=qq.svc.owner.user_id, link_id=qq.svc.link, key='unique', day=DAY,
                         notify=mode, items=qq.svc.items)]


def test_private_delivery_resolves_store_at_request_time(qq, monkeypatch):
    enqueue(qq)
    with monkeypatch.context() as patch:
        patch.setattr(qq.state, 'qq_bindings', object())
        assert qq.claim() is None
        path = BASE + '/' + 'a' * 32 + '/ack'
        assert qq.client.post(path, headers=AUTH, json={'status': 'sent'}).status_code == 404
    assert qq.claim()['user_id'] == '30000'


@pytest.mark.parametrize('status', ['unknown', 'sent', 'failed', None])
def test_private_unknown(qq, status):
    enqueue(qq)
    assert qq.client.post(BASE+'/claim').status_code == 401
    result = qq.claim()
    assert result['user_id'] == '30000' and re.fullmatch('[0-9a-f]{32}', result['id'])
    assert '验证' in result['text'] and 'private' not in result['text'] and 'image' not in result
    assert result['expires_at'] > time.time()
    if status:
        path = BASE+'/'+result['id']+'/ack'
        assert qq.client.post(path, json={'status': status}).status_code == 401
        assert qq.client.post(path, headers=AUTH, json={'status': 'invalid'}).status_code == 422
        assert qq.client.post(path, headers=AUTH, json={'status': status}).json() == {'ok': True}
        assert qq.client.post(path, headers=AUTH, json={'status': status}).json() == {'ok': True}
    assert qq.claim() is None


def test_private_pinned(qq):
    enqueue(qq)
    qq.bind(dict(IDENTITY, sender_openid='77777'))
    assert qq.claim() is None
    qq.state.qq_bindings.unlink(qq.svc.owner, qq.svc.link)
    qq.bind()
    assert qq.claim() is None


def test_restricted_confirmation_and_empty_policy(qq):
    qq.send('自动签到 开启')
    qq.state.qq_group_settings.save(APP, '20000', GroupSettings(allowed_games=['nte']))
    assert '失效' in qq.send('确认自动签到')['text']
    assert not qq.svc.edits
    qq.state.qq_group_settings.save(APP, '20000', GroupSettings(allowed_games=[]))
    assert '未开放' in qq.send('签到')['text']
    assert not qq.svc.calls
    assert '异环' not in qq.send('签到记录')['text']


def test_only_exceptions_and_same_sender_multiple_groups(qq):
    qq.bind(dict(IDENTITY, group_openid='77777'))
    enqueue(qq, 'silent')
    assert qq.claim() is None
    enqueue(qq)
    qq.svc.queue[0]['items'] = [item()]
    assert qq.claim() is None
    enqueue(qq)
    result = qq.claim()
    assert '终末地' in result['text'] and '异环' not in result['text']


def test_daily_image_recheck_and_fallback(qq, monkeypatch):
    enqueue(qq, 'daily')

    async def changed(*args, **kwargs):
        qq.svc.queue[0]['key'] = 'another'
        return dict(text='old', image='aW1hZ2U=')

    monkeypatch.setattr(qq.state.qq_query, 'notice_reply', changed)
    assert qq.claim() is None

    async def picture(*args, **kwargs):
        return dict(text='日报', image='aW1hZ2U=')

    monkeypatch.setattr(qq.state.qq_query, 'notice_reply', picture)
    notice = qq.claim()
    assert notice['image'] == 'aW1hZ2U=' and notice['text'] == '日报'

    async def failed(*args, **kwargs):
        raise RuntimeError('private')

    monkeypatch.setattr(qq.state.qq_query, 'notice_reply', failed)
    qq.svc.queue[0]['key'] = 'third'
    notice = qq.claim()
    assert 'image' not in notice and '星石' in notice['text'] and 'private' not in notice['text']
    reply = qq.send('签到', image_requested=True, render_budget_seconds=3)
    assert 'image' not in reply and '本次' in reply['text'] and len(qq.svc.calls) == 1


def test_c2c_and_unlink_during_render(qq, monkeypatch):
    identity = dict(IDENTITY, scene='c2c', group_openid=None)
    qq.svc.link = qq.bind(identity)
    reply = qq.send('异环 签到', identity)
    assert '星石' in reply['text'] and 'private' not in reply['text']
    enqueue(qq, 'daily')

    async def unlink(*args, **kwargs):
        qq.state.qq_bindings.unlink(qq.svc.owner, qq.svc.link)
        return dict(text='old')

    monkeypatch.setattr(qq.state.qq_query, 'notice_reply', unlink)
    assert qq.claim() is None
    assert '绑定' in qq.send('签到', identity)['text']


def test_history(qq):
    qq.svc.items = [item(day=f'2026-12-{day:02}') for day in range(1, 27)]
    qq.svc.items.extend([item(day='2026-11-27'), item(day='2026-11-26')])
    assert '签到记录 2' in qq.send('签到记录')['text']
    end = qq.send('签到记录 3')['text']
    assert '11-27' in end and '11-26' not in end
    assert '×' not in qq.send('签到状态')['text']


def test_timeout_and_replay(qq, monkeypatch):
    from game_assistant.qq import checkin
    monkeypatch.setattr(checkin, 'RUN_SECONDS', 0.001)
    finished = asyncio.Event()

    async def slow(*args, **kwargs):
        qq.svc.calls.append('started')
        await asyncio.sleep(.05)
        finished.set()
        return dict(today=DAY, items=[])

    monkeypatch.setattr(qq.svc, 'run', slow)
    for expected in ('已受理', '重复消息'):
        reply = qq.client.post('/internal/qq/message', json=body('签到'), headers=AUTH).json()
        assert expected in reply['text']
    qq.client.portal.call(asyncio.wait_for, finished.wait(), 2)
    assert qq.svc.calls == ['started']
