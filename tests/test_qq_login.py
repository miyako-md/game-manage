"""登录 in the group through /internal/qq/message, with an invented passport service: codes, accounts, links and words."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from io import BytesIO
import json
import logging
import os
import sqlite3
from types import SimpleNamespace

import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from game_assistant.adapters.endfield import endpoints, skland_client
from game_assistant.auth.store import CredentialStoreError
from game_assistant.cloud_app import create_cloud_app
from game_assistant.identity.models import Principal
from game_assistant.qq import login as sign_in
from game_assistant.qq.bindings import QqBindingService
from game_assistant.qq.commands import Command, command_matched, parse_command
from game_assistant.qq.models import QqIdentity
from game_assistant.qq.replies import GROUP_POLICY_ERRORS
from game_assistant.qq.rendering import RenderedImage
from tests.test_account_queries import cloud_settings
from tests.test_endfield_scan_login import answer, binding
from tests.test_identity import write
from tests.test_qq_onebot_message import APP, AUTH, IDENTITY

PERSON, OTHER = QqIdentity(**IDENTITY), {**IDENTITY, 'sender_openid': '30001'}
SECRETS = ('SCANID', 'EXCHANGE', 'PASSPORT', 'GRANT-SECRET', 'SKLAND-CODE', 'scan_login', 'CRED-SECRET')


# --- words

@pytest.mark.parametrize('content,game,channel', [
    ('登录 终末地', 'endfield', None), ('登陆 终末地', 'endfield', None), ('登录终末地', 'endfield', None), ('终末地 登录', 'endfield', None), ('终末地登录', 'endfield', None), ('/登录  终末地', 'endfield', None),
    ('登录 终末地 B服', 'endfield', 'bilibili'), ('登录 终末地 b服', 'endfield', 'bilibili'), ('登录终末地b服', 'endfield', 'bilibili'), ('终末地 登录 官服', 'endfield', 'official'), ('登录 B服', 'endfield', 'bilibili'),
    ('登录 endfield', 'endfield', None), ('注册 终末地', 'endfield', None), ('登录 鸣潮', 'wuthering_waves', None), ('登录 异环', 'nte', None), ('登录', None, None), ('登陆', None, None), ('注册', None, None),
])
def test_every_way_to_write_a_sign_in(content, game, channel):
    assert parse_command(content) == Command('login', game, channel=channel) and command_matched(content, parse_command(content))


def test_done_belongs_to_endfield_and_other_words_stay_unknown():
    assert parse_command('完成') == parse_command('扫好了') == parse_command('终末地 完成') == Command('login_done', 'endfield')
    for content in ('登录 原神', '登录 终末地 日服', '异环 完成', '完成 了', '登录网站 怎么弄', '退出网站 吧', '退出', '我要登录'):
        assert parse_command(content).command == 'help' and not command_matched(content, parse_command(content)), content


@pytest.mark.parametrize('content,found', [
    ('登录 终末地 13800138000', True), ('登录 13800138000 123456', True), ('13800138000', True), ('+86 138 0013 8000', True), ('138-0013-8000 验证码 123456', True), ('１３８００１３８０００', True),
    ('手机号：13800138000，验证码：1234', True), ('绑定 13800138000', True), ('123456 13800138000', True), ('我想登录，号码是13800138000', True),
    ('绑定 abcd1234', False), ('12345678901', False), ('138001380001', False), ('订阅动态 13800138000', False), ('异环 角色 13800138000', False), ('登录 123456', False),
])
def test_phone_numbers_are_noticed(content, found):
    assert (parse_command(content).command == 'phone') is found


# --- the flow

class Skland:
    """The same person at 森空岛. ``gate`` keeps the connection waiting."""
    gate = roles = None

    async def cred_by_code(self, code):
        if Skland.gate is not None:
            await asyncio.wait_for(Skland.gate.wait(), 10)
        return 'CRED-SECRET'

    async def refresh(self, cred):
        return 'SIGN'

    async def binding(self, *args):
        return binding(*Skland.roles)

    async def user(self, *args):
        return {'user': {'id': 'sk-user'}}


class Queue:
    """Takes the place of the browser and keeps what it was asked to draw."""
    def __init__(self):
        self.drawn, self.works = [], True
        self.renderer = SimpleNamespace(invalidate_account=lambda user: None)

    async def render(self, scope, result, *, budget_seconds):
        self.drawn.append(result.payload['render_snapshot'])
        return RenderedImage(b'drawn') if self.works else None

    async def aclose(self):
        pass


class World:
    def __init__(self, app, client, router):
        self.app, self.client, self.count, self.queue, self.now = app, client, 0, Queue(), 1_800_000_000.0
        app.state.qq_query.render_queue = self.queue
        app.state.qq_login.clock = lambda: self.now
        app.state.qq_group_settings.clock = lambda: datetime.fromtimestamp(self.now + 60 * self.count, timezone.utc)
        self.start = router.post(endpoints.GEN_SCAN_LOGIN).mock(side_effect=self._code)
        self.state = router.get(endpoints.SCAN_STATUS).mock(return_value=answer(status=100))
        self.exchange = router.post(endpoints.TOKEN_BY_SCAN_CODE).mock(return_value=answer({'token': 'PASSPORT'}))
        router.post(endpoints.OAUTH_GRANT).mock(side_effect=lambda request: answer({'code': 'SKLAND-CODE'} if json.loads(request.content)['type'] == 0 else {'token': 'GRANT-SECRET'}))
        self.binding = router.get(endpoints.BINDING_LIST)
        self.roles('official')
        self.collected = []
        app.state.account_query.request_refresh = lambda scope, capability: self.collected.append(capability)

    def _code(self, request):
        scan = f'SCANID{self.start.call_count:026d}'
        return answer({'scanId': scan, 'scanUrl': 'hypergryph://scan_login?scanId=' + scan})

    def roles(self, *channels):
        self.binding.mock(return_value=answer(binding(*channels)))
        Skland.roles = channels

    def confirm(self):
        self.state.mock(return_value=answer({'scanCode': 'EXCHANGE'}))

    def raw(self, content, identity=IDENTITY, message_id=None, images=True):
        self.count += message_id is None
        reply = self.client.post('/internal/qq/message', headers=AUTH, json={'identity': identity, 'message_id': message_id or f'm{self.count}', 'content': content, 'image_requested': images, 'render_budget_seconds': 8 if images else 0})
        assert reply.status_code == 200, reply.text
        assert not any(secret in reply.text for secret in SECRETS)
        return reply.json()

    def send(self, content, identity=IDENTITY, **options):
        """The content of the picture that answers."""
        reply = self.raw(content, identity, **options)
        assert reply['matched'] and reply['image'] == 'ZHJhd24=' and set(reply) == {'text', 'image', 'page', 'total_pages', 'matched'}
        return self.queue.drawn[-1]['display_data']

    def rows(self, query, *values):
        with self.app.state.identity.store.connect() as db:
            return [tuple(row) for row in db.execute(query, values)]

    def users(self):
        return self.rows("SELECT user_id,username,is_admin FROM users WHERE username<>'admin'")

    def grants(self, user=None):
        return self.rows('SELECT provider,state FROM grants WHERE user_id=? ORDER BY provider', user or self.users()[0][0])

    def link_admin(self):
        self.raw('绑定 ' + write(self.client, '/api/qq/link-codes').json()['code'])
        return self.rows("SELECT user_id FROM users WHERE username='admin'")[0][0]


@pytest.fixture
def world(tmp_path, monkeypatch, request):
    monkeypatch.setattr(skland_client, 'SklandClient', Skland)
    Skland.gate = None
    app = create_cloud_app(cloud_settings(tmp_path, qq_app_id=APP, qq_service_token='fixture-service-secret', qq_dashboard_url='https://site.example', qq_dashboard_urls_approved=True, **getattr(request, 'param', {})), start_scheduler=False)
    app.state.identity.bootstrap_admin('admin', 'Admin-password-123')
    with respx.mock(assert_all_called=False) as router, TestClient(app, base_url='https://cloud.example', client=('127.0.0.1', 1234)) as client:
        write(client, '/api/identity/login', dict(username='admin', password='Admin-password-123'))
        yield World(app, client, router)


def test_a_new_person_gets_an_account_only_after_the_sign_in(world, caplog, tmp_path):
    caplog.set_level(logging.DEBUG)
    assert world.send('我的')['steps'][0] == '终末地：发 `登录 终末地`，用森空岛扫码'
    asked = world.send('登录 终末地')
    assert (asked['title'], asked['reason']) == ('用森空岛扫码', '只给发起人用，16:03 前有效。不要扫别人的码，扫了会把你的资料登录到对方名下') and '自动建好账号' in asked['footer'] and '先别扫' in asked['footer']
    assert asked['qr'] == sign_in.matrix(json.loads(world.start.calls[0].response.content)['data']['scanUrl'])
    waiting = world.send('完成')
    assert (waiting['title'], waiting['reason']) == ('还没有扫码', '二维码还有 3 分钟有效')
    world.state.mock(return_value=answer(status=101))
    assert world.send('扫好了')['title'] == '还没有在手机上确认'
    assert world.users() == [] and world.rows('SELECT * FROM qq_links') == [] and world.rows('SELECT * FROM qq_link_codes') == []
    world.confirm()
    done = world.send('完成')
    assert (done['title'], done['reason']) == ('登录好了', '示例管理员，官服') and '已自动建好账号' in done['footer'] and '数据正在读取' in done['footer']
    assert [(row['title'], row['status']) for row in done['rows']] == [('鹰角通行证', '已登录'), ('森空岛', '已连接')] and [row['syntax'] for row in done['lines']] == ['终末地', '我的', '账号']
    [(user, name, admin)] = world.users()
    assert name.startswith('qq_') and '30000' not in name and not admin and world.grants() == [('hypergryph', 'active'), ('skland', 'active')]
    assert world.app.state.qq_bindings.resolve_qq_identity(PERSON) == Principal(user, False)
    # The first reading is asked for at once, for both sources.
    assert {'gacha', 'account', 'combat'} <= set(world.collected)
    # 完成 again repeats the result for a few minutes, without a request and without a second account.
    calls = world.state.call_count
    assert world.send('完成')['title'] == '登录好了' and world.state.call_count == calls and len(world.users()) == 1
    world.now += sign_in.RESULT_SECONDS
    assert world.send('完成')['title'] == '没有正在进行的登录'
    # The account answers like every other one, and the website lists the link.
    assert world.send('账号')['reason'] == '2 个授权，都正常'
    assert not any(secret in caplog.text for secret in SECRETS)
    files = [path for path in tmp_path.rglob('*') if path.is_file()]
    assert len(files) > 3 and not any(secret.encode() in path.read_bytes() for path in files for secret in SECRETS)


def test_nobody_can_sign_in_with_the_password_of_an_automatic_account(world):
    world.confirm(); world.send('登录 终末地'); world.send('完成')
    stored = world.rows("SELECT password_hash FROM users WHERE username<>'admin'")[0][0]
    assert stored.startswith('$argon2id$') and world.app.state.identity.unusable_password() != world.app.state.identity.unusable_password()


def test_a_linked_person_keeps_the_account_and_renews_both_sources(world):
    user = world.link_admin()
    world.confirm()
    first = world.send('登录 终末地')
    assert '自动建好账号' not in first['footer'] and '不要扫别人的码' in first['reason']
    assert '已自动' not in world.send('完成')['footer'] and world.users() == [] and world.grants(user) == [('hypergryph', 'active'), ('skland', 'active')]
    before = dict(world.rows('SELECT grant_id,version FROM grants WHERE user_id=?', user))
    world.send('登录 终末地')
    assert world.send('完成')['rows'][1]['status'] == '已连接'
    after = dict(world.rows('SELECT grant_id,version FROM grants WHERE user_id=?', user))
    assert set(after) == set(before) and all(after[key] > before[key] for key in before) and world.grants(user) == [('hypergryph', 'active'), ('skland', 'active')]


@pytest.mark.parametrize('command,roles,title,reason', [
    ('登录 终末地', ('bilibili',), '登录好了', '示例管理员，B 服'), ('登录 终末地', ('official', 'bilibili'), '登录好了', '示例管理员，官服'),
    ('登录 终末地 B服', ('official', 'bilibili'), '登录好了', '示例管理员，B 服'), ('登录 终末地 b服', ('official',), '没有终末地角色', '这个通行证里没有终末地 B 服角色，没有登录'),
    ('登录 终末地', (), '没有终末地角色', '这个通行证里没有终末地角色，没有登录'),
])
def test_the_channel_that_was_asked_for_decides(world, command, roles, title, reason):
    world.roles(*roles); world.confirm(); world.send(command)
    found = world.send('完成')
    assert (found['title'], found['reason']) == (title, reason) and len(world.users()) == (title == '登录好了')
    if title != '登录好了':
        assert world.send('完成')['title'] == '没有正在进行的登录'


def test_only_the_initiator_can_finish_and_a_new_code_replaces_the_old(world):
    world.send('登录 终末地'); world.confirm()
    assert world.send('完成', OTHER)['title'] == '没有正在进行的登录' and world.send('完成', {**IDENTITY, 'group_openid': '20001'})['title'] == '没有正在进行的登录'
    assert world.users() == [] and world.state.call_count == 0
    world.send('登录 终末地'); world.send('完成')
    assert world.state.calls.last.request.url.params['scanId'] == f'SCANID{1:026d}' and len(world.app.state.qq_login._people) <= 3


def test_the_code_expires_here_and_upstream_but_a_late_confirmation_counts(world):
    world.send('登录 终末地')
    world.state.mock(return_value=answer(status=102))
    assert world.send('完成')['title'] == '二维码过期了' and world.send('完成')['title'] == '没有正在进行的登录'
    world.send('登录 终末地'); world.state.mock(return_value=answer(status=100)); world.now += sign_in.SCAN_SECONDS
    assert world.send('完成')['title'] == '二维码过期了'
    world.send('登录 终末地'); world.confirm(); world.now += sign_in.SCAN_SECONDS + 5
    assert world.send('完成')['title'] == '登录好了'


def test_the_same_message_gets_the_same_code_and_makes_one_account(world):
    first, again = world.send('登录 终末地', message_id='same')['qr'], world.send('登录 终末地', message_id='same')['qr']
    assert first == again and world.start.call_count == 1 and world.send('登录 终末地', message_id='next')['qr'] != first
    world.confirm()
    assert world.send('完成', message_id='done')['title'] == world.send('完成', message_id='done')['title'] == '登录好了' and len(world.users()) == 1


def test_two_at_once_make_one_account(world):
    world.send('登录 终末地'); world.confirm()
    with ThreadPoolExecutor(4) as pool:
        replies = list(pool.map(lambda number: world.raw('完成', message_id=f'both{number}'), range(4)))
    assert all('登录好了' in reply['text'] for reply in replies) and world.exchange.call_count == 1
    assert len(world.users()) == 1 and len(world.rows('SELECT * FROM qq_links WHERE revoked_at IS NULL')) == 1


def test_several_processes_make_one_account_and_no_half_one(world):
    store = world.app.state.identity.store
    services = [QqBindingService(type(store)(store.path), app_id=APP) for _ in range(6)]
    with ThreadPoolExecutor(6) as pool:
        made = list(pool.map(lambda service: service.linked_or_new(PERSON, 'hash', limit=30), services))
    assert sum(new for _, new in made) == 1 and len({principal for principal, _ in made}) == 1 and len(world.users()) == 1
    # A failure in the middle leaves nothing behind.
    with store.connect(write=True) as db:
        db.execute("CREATE TRIGGER refuse BEFORE INSERT ON qq_links BEGIN SELECT RAISE(ABORT,'no'); END")
    with pytest.raises(sqlite3.Error):
        services[0].linked_or_new(QqIdentity(**OTHER), 'hash', limit=30)
    assert len(world.users()) == 1 and len(world.rows('SELECT * FROM qq_link_codes')) == 1


@pytest.mark.parametrize('world', [dict(qq_register_limit=1)], indirect=True)
def test_the_limit_counts_enabled_automatic_accounts_only(world):
    # A website account with a name like that is not one of them.
    with world.app.state.identity.store.connect(write=True) as db:
        db.execute("INSERT INTO users(user_id,username,password_hash) VALUES('w','qq_0123456789abcdef','x')")
    assert world.app.state.qq_bindings.automatic_accounts() == 0
    world.confirm(); world.send('登录 终末地'); world.send('登录 终末地', OTHER)
    assert world.send('完成')['title'] == '登录好了' and world.app.state.qq_bindings.automatic_accounts() == 1
    # The other one had a code before the last place was taken.
    assert world.send('完成', OTHER)['title'] == '自动建的账号满了'
    calls = world.start.call_count
    assert world.send('登录 终末地', OTHER)['title'] == '自动建的账号满了' and world.start.call_count == calls
    # Who has an account signs in again, and a disabled account makes room.
    assert world.send('登录 终末地')['title'] == '用森空岛扫码'
    with world.app.state.identity.store.connect(write=True) as db:
        db.execute("UPDATE users SET disabled_at='x' WHERE username LIKE 'qq_%' AND user_id<>'w'")
    assert world.send('登录 终末地', OTHER)['title'] == '用森空岛扫码'


@pytest.mark.parametrize('world', [dict(qq_register_limit=0)], indirect=True)
def test_zero_turns_automatic_accounts_off_and_keeps_the_sign_in(world):
    assert world.send('登录 终末地')['title'] == '没有开放自动建账号' and world.start.call_count == 0
    assert '登录 终末地' not in str(world.send('我的')['steps']) and [row['syntax'] for row in world.send('登录')['lines']] == ['网站', '账号']
    world.link_admin()
    assert [row['syntax'] for row in world.send('登录')['lines']] == ['登录 鸣潮', '登录 异环', '登录 终末地', '登录网站', '账号'] and world.send('登录 终末地')['title'] == '用森空岛扫码'


def test_a_disabled_account_is_never_replaced_by_another(world):
    user = world.link_admin()
    world.confirm(); world.send('登录 终末地')
    with world.app.state.identity.store.connect(write=True) as db:
        db.execute("UPDATE users SET disabled_at='x' WHERE user_id=?", (user,))
    assert world.send('完成')['title'] == '这个账号被停用了' and world.users() == [] and world.grants(user) == []
    calls = world.start.call_count
    for command in ('登录 终末地', '登录', '登录 鸣潮'):
        assert world.send(command)['title'] == '这个账号被停用了'
    assert world.start.call_count == calls


def test_five_codes_in_ten_minutes(world):
    world.app.state.qq_bindings.clock = lambda: world.now
    for _ in range(5):
        assert world.send('登录 终末地')['title'] == '用森空岛扫码'
    assert world.send('登录 终末地')['title'] == '登录请求太多' and world.start.call_count == 5
    assert world.send('登录 终末地', OTHER)['title'] == '用森空岛扫码'
    # The last code is still good.
    assert world.send('完成')['title'] == '还没有扫码'


def test_without_pictures_nothing_is_asked_for_and_no_steps_are_sent(world):
    write(world.client, '/api/admin/qq/groups/20000/settings', dict(allowed_games=['wuthering_waves', 'nte', 'endfield'], image_preference=False, requests_per_minute=60), 'put')
    for reply in (world.raw('登录 终末地'), world.raw('登录 终末地', images=False)):
        assert 'image' not in reply and '二维码没有发出来' in reply['text'] and '扫一扫' not in reply['text']
    assert world.start.call_count == 0 and '登录 终末地' not in world.raw('我的')['text']


def test_a_code_that_could_not_be_drawn_is_dropped(world):
    world.queue.works = False
    reply = world.raw('登录 终末地')
    assert 'image' not in reply and reply['text'].startswith('终末地：二维码没有发出来') and '扫一扫' not in reply['text']
    world.queue.works = True
    assert world.send('完成')['title'] == '没有正在进行的登录'
    # What the bot says when it cannot deliver the picture.
    assert '二维码没有发出来' in world.raw('登录 终末地')['text']


def test_the_group_policy_covers_signing_in(world):
    write(world.client, '/api/admin/qq/groups/20000/settings', dict(allowed_games=['endfield'], image_preference=True, requests_per_minute=60), 'put')
    world.confirm()
    assert world.send('登录 终末地')['title'] == '用森空岛扫码' and world.send('完成')['title'] == '登录好了' and world.send('登录')['title'] == '登录游戏'
    assert world.raw('登录 鸣潮') == {'text': GROUP_POLICY_ERRORS['group_game_disabled'], 'matched': True}
    write(world.client, '/api/admin/qq/groups/20000/settings', dict(allowed_games=['nte'], image_preference=True, requests_per_minute=60), 'put')
    assert world.raw('登录 终末地') == world.raw('完成') == {'text': GROUP_POLICY_ERRORS['group_game_disabled'], 'matched': True}
    assert [row['syntax'] for row in world.send('登录')['lines']] == ['登录 异环', '网站', '账号'] and '登录 终末地' not in str(world.send('异环', OTHER))


def test_a_private_chat_makes_no_account(world):
    alone = {**IDENTITY, 'scene': 'c2c', 'group_openid': None}
    assert world.send('登录 终末地', alone)['title'] == '要在群里登录' and world.start.call_count == 0
    assert '登录 终末地' not in str(world.send('我的', alone)['steps']) and world.send('完成', alone)['title'] == '没有正在进行的登录'
    from game_assistant.qq.bindings import QqBindingError
    with pytest.raises(QqBindingError, match='qq_register_group_only'):
        world.app.state.qq_bindings.linked_or_new(QqIdentity(**alone), 'hash', limit=30)


def test_the_other_games_go_to_the_website_when_no_address_may_be_sent(world):
    assert world.send('注册')['reason'] == '没有账号会自动建好，并绑定这个 QQ'
    world.app.state.qq_query.urls_approved = False
    new = world.send('登录 鸣潮')
    assert new['title'] == '鸣潮要在网站登录' and '管理员' in new['steps'][0] and '`绑定 绑定码`' in new['steps'][2]
    assert [row['syntax'] for row in world.send('注册')['lines']] == ['登录 终末地', '账号'] and '登录 鸣潮' not in str(world.send('我的'))
    world.link_admin()
    assert world.send('登录 异环')['steps'] == ['打开网站，登录', '在账号页登录异环', '回来发 `异环`'] and world.send('登录')['reason'] == '这个 QQ 已经绑定，登录后数据会加进你的账号'
    assert world.start.call_count == 0


@pytest.mark.parametrize('break_', ['state', 'exchange', 'binding'])
def test_trouble_changes_nothing_and_done_tries_again_without_a_new_scan(world, break_):
    world.send('登录 终末地'); world.confirm()
    route = getattr(world, break_)
    good = route.return_value
    for bad in (httpx.Response(503), httpx.Response(200, text='<html>')):
        route.mock(return_value=bad)
        assert world.send('完成')['title'] == '登录服务暂时连不上' and world.users() == []
    route.mock(return_value=good)
    assert world.send('完成')['title'] == '登录好了' and world.start.call_count == 1


def test_no_code_when_the_service_is_down(world):
    world.start.mock(side_effect=httpx.ConnectError('x'))
    assert world.send('登录 终末地')['title'] == '登录服务暂时连不上' and world.send('完成')['title'] == '没有正在进行的登录'


def test_a_slow_service_is_left_in_time(world, monkeypatch):
    monkeypatch.setattr(sign_in, 'WORK_SECONDS', .2)
    async def slow(request):
        await asyncio.sleep(3)
        return answer(status=100)
    world.send('登录 终末地'); world.state.mock(side_effect=slow)
    assert world.send('完成')['title'] == '登录服务暂时连不上'


def test_slow_skland_goes_on_after_the_reply(world, monkeypatch):
    monkeypatch.setattr(sign_in, 'WORK_SECONDS', .6)
    Skland.gate = asyncio.Event()
    world.send('登录 终末地'); world.confirm()
    assert [row['status'] for row in world.send('完成')['rows']] == ['已登录', '正在连接'] and world.grants() == [('hypergryph', 'active')]
    async def finish():
        Skland.gate.set()
        await asyncio.gather(*world.app.state.qq_login._tasks)
    world.client.portal.call(finish)
    assert world.send('完成')['rows'][1]['status'] == '已连接' and world.grants() == [('hypergryph', 'active'), ('skland', 'active')] and not world.app.state.qq_login._tasks


def test_a_new_sign_in_replaces_a_connection_that_still_runs(world, monkeypatch):
    monkeypatch.setattr(sign_in, 'WORK_SECONDS', .6)
    Skland.gate = asyncio.Event()
    world.confirm(); world.send('登录 终末地'); world.send('完成'); world.send('登录 终末地')
    Skland.gate = None
    assert world.send('完成')['rows'][1]['status'] == '已连接'


def test_shutdown_ends_a_connection_that_still_runs(world, monkeypatch):
    monkeypatch.setattr(sign_in, 'WORK_SECONDS', .6)
    Skland.gate = asyncio.Event()
    world.confirm(); world.send('登录 终末地'); world.send('完成')
    assert len(world.app.state.qq_login._tasks) == 1
    world.client.portal.call(world.app.state.qq_login.aclose)
    assert not world.app.state.qq_login._tasks


def test_refused_skland_is_said_and_the_passport_stays(world):
    world.send('登录 终末地'); world.confirm()
    Skland.roles = ('bilibili',)
    done = world.send('完成')
    assert (done['rows'][1]['status'], done['rows'][1]['warn']) == ('没连上', True) and '再发 `登录 终末地`' in done['footer'] and world.grants() == [('hypergryph', 'active')]


def test_a_grant_that_was_not_saved_is_said_and_the_account_is_used_again(world, monkeypatch):
    world.send('登录 终末地'); world.confirm()
    credentials = world.app.state.accounts.credentials
    save = credentials.save_grant
    def fail(*args):raise CredentialStoreError('x')
    monkeypatch.setattr(credentials, 'save_grant', fail)
    failed = world.send('完成')
    assert (failed['title'], failed['reason']) == ('登录没有保存', '账号已经建好并绑定，但游戏授权没有保存') and len(world.users()) == 1 and world.grants() == []
    monkeypatch.setattr(credentials, 'save_grant', save)
    # Again without a scan, and the reply still says that the account is new.
    assert '已自动建好账号' in world.send('完成')['footer'] and len(world.users()) == 1 and world.exchange.call_count == 1
    world.send('登录 终末地')
    assert '已自动' not in world.send('完成')['footer'] and len(world.users()) == 1


def test_a_phone_number_is_answered_with_a_warning_and_kept_nowhere(world, caplog, tmp_path):
    caplog.set_level(logging.DEBUG)
    for content in ('登录 终末地 13812345678', '13812345678 654321'):
        reply = world.raw(content)
        warned = world.queue.drawn[-1]['display_data']
        assert warned['title'] == '不要在群里发手机号' and warned['steps'][0] == '先撤回那条消息' and '1381234' not in str(reply) + str(warned)
    assert world.start.call_count == 0 and '13812345678' not in caplog.text
    assert not any(b'13812345678' in path.read_bytes() for path in tmp_path.rglob('*') if path.is_file())


def test_binding_answers_as_a_picture(world):
    bad = world.send('绑定 unknown-code')
    assert bad['title'] == '绑定码不对' and bad['steps'][-1] == '2 分钟内回来发 `绑定 绑定码`'
    good = world.send('绑定 ' + write(world.client, '/api/qq/link-codes').json()['code'])
    assert good['title'] == '绑定好了' and [row['syntax'] for row in good['lines']] == ['我的', '账号', '帮助']


def test_who_was_given_an_account_is_told_why_another_code_does_not_work(world):
    world.confirm(); world.send('登录 终末地'); world.send('完成')
    refused = world.send('绑定 ' + write(world.client, '/api/qq/link-codes').json()['code'])
    assert refused['title'] == '这个 QQ 绑定过了' and '发 `登录网站`' in refused['footer']


def test_the_people_in_memory_are_bounded(world):
    service = world.app.state.qq_login
    for number in range(sign_in.MAX_PEOPLE + 20):
        with service._person(QqIdentity(**{**IDENTITY, 'sender_openid': str(number)})) as person:
            person.pending = sign_in._Pending('m', None, world.now + 180, 'SCANID', 'scan_login')
    assert len(service._people) == sign_in.MAX_PEOPLE
    assert not any(word in repr(person.pending) for word in ('SCANID', 'scan_login', 'token'))
    world.now += 1000
    world.send('完成')
    assert len(service._people) == 1


# --- the code

@pytest.mark.parametrize('rows', [['01'], ['1' * 21] * 20, ['2' * 21] * 21, ['1' * 61] * 61, ['1' * 22] * 22, '1' * 21, [[1] * 21] * 21])
def test_only_a_square_of_modules_is_a_code(rows):
    from game_assistant.qq import tips
    with pytest.raises(ValueError):
        tips.clean({**tips.expired('endfield', ['skland']).content, 'qr': rows})


async def test_the_drawn_code_is_read_back_exactly(tmp_path):
    executable, font = os.environ.get('QQ_RENDER_TEST_EXECUTABLE'), os.environ.get('QQ_RENDER_TEST_FONT')
    if not executable or not font:
        pytest.skip('Set isolated Chromium/font paths for native acceptance')
    import cv2
    import numpy
    from PIL import Image
    from game_assistant.config import Settings
    from game_assistant.qq.long_image_encoding import encode_sheet
    from tests.test_qq_sheet_rendering import samples
    import secrets
    url = 'hypergryph://scan_login?scanId=' + secrets.token_hex(16)
    pending = sign_in._Pending('m', None, 1_800_000_000, 'x', url)
    cards = {'code': ('登录 终末地', sign_in.code(pending, True))}
    original, samples.login_variants = samples.login_variants, lambda now: cards
    try:
        [row] = await samples.draw(tmp_path, only=['code'], browser=executable, font=font, dist=os.environ.get('QQ_RENDER_TEST_DIST', ''))
    finally:
        samples.login_variants = original
    [path] = tmp_path.glob('code.*')
    def read(data):
        return cv2.QRCodeDetector().detectAndDecode(cv2.imdecode(numpy.frombuffer(data, numpy.uint8), cv2.IMREAD_COLOR))[0]
    data = path.read_bytes()
    assert row['width'] == 1080 and row['bytes'] <= Settings().qq_image_max_bytes and read(data) == url
    # With the official pictures behind the title the sheet is larger and goes the JPEG way.
    with Image.open(BytesIO(data)) as image:
        photo = BytesIO(); Image.blend(image.convert('RGB'), image.convert('RGB'), 0).save(photo, 'PNG', compress_level=0)
        jpeg, encoding = encode_sheet(photo.getvalue(), Settings().qq_image_max_bytes)
        assert encoding['format'] == 'jpeg' and read(jpeg) == url
        # QQ shows a smaller copy first.
        small = BytesIO(); image.convert('RGB').resize((540, image.height // 2)).save(small, 'JPEG', quality=70)
        assert read(small.getvalue()) == url
