"""The page behind the link of 登录 鸣潮 and 登录 异环, 登录网站 and 退出网站, with an invented community."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import logging
import re

from fastapi.testclient import TestClient
import pytest

from game_assistant.auth.providers import AuthError
from game_assistant.auth.store import CredentialStoreError
from game_assistant.identity.models import Principal
from game_assistant.qq import web_login
from game_assistant.qq.commands import Command, command_matched, parse_command
from game_assistant.qq.models import QqIdentity
from game_assistant.qq.replies import GROUP_POLICY_ERRORS
from tests.test_identity import write
from tests.test_qq_login import IDENTITY, OTHER, PERSON, world  # noqa: F401  (the fixture)

MOBILE, SMS, PROOF = '13812345678', '246813', 'CAPTCHA-PROOF'
ALONE = {**IDENTITY, 'scene': 'c2c', 'group_openid': None}


class Community:
    """Takes the place of 库街区 and 塔吉多. ``gate`` keeps the named request waiting."""
    def __init__(self):
        self.calls, self.gates, self.broken = [], {}, set()

    async def _ask(self, what, *values):
        self.calls.append((what, *values))
        if what in self.gates:
            await asyncio.wait_for(self.gates[what].wait(), 10)
        if what in self.broken:
            raise AuthError('短信验证码错误，请重新输入', 130)

    def count(self, what):
        return sum(call[0] == what for call in self.calls)

    async def start_context(self):
        await self._ask('start')
        return {}

    async def send_sms(self, context, mobile, captcha=None):
        await self._ask('sms', mobile, captcha)

    async def login(self, context, mobile, code):
        await self._ask('login', mobile, code)
        return {'token': 'TOKEN-SECRET', 'user_id': 'u1', 'center_uid': 'u1', 'access_token': 'TOKEN-SECRET', 'refresh_token': 'TOKEN-SECRET', 'device_id': 'd', 'did': 'd', 'dev_code': 'd', 'b_at': 'b',
                'role_id': '101', 'server_id': 'official', 'nickname': '示例漂泊者', '_verified_roles': [{'role_id': '101', 'server_id': 'official', 'nickname': '示例漂泊者'}]}


class Browser:
    """One browser at the site. All of them share the event loop of the running app."""
    def __init__(self, world, address='127.0.0.1'):
        self.http = TestClient(world.app, base_url='https://cloud.example', client=(address, 1234))
        self.http.portal = world.client.portal

    def post(self, path, payload=None):
        return write(self.http, path, payload)

    def ask(self, step, ticket, **more):
        return self.post('/api/qq/login/' + step, {'ticket': ticket, **more})

    def sign_in(self, ticket, mobile=MOBILE):
        """Every step of the page; the answer to the last."""
        session = self.ask('sessions', ticket).json()['session_id']
        assert self.ask('sms', ticket, session_id=session, mobile=mobile, captcha={'pass_token': PROOF}).json() == {'ok': True, 'retry_after': 60}
        return self.ask('login', ticket, session_id=session, mobile=mobile, code=SMS)

    def code(self):
        return self.post('/api/identity/qq-login').json()['code']

    def check(self):
        return self.post('/api/identity/qq-login/check').json()

    def me(self):
        return self.http.get('/api/identity/me').status_code == 200


@pytest.fixture
def web(world):  # noqa: F811
    clock = lambda: world.now
    world.app.state.qq_bindings.clock = clock
    world.community = Community()
    world.app.state.accounts.login.providers.update(kuro=world.community, tajiduo=world.community)
    world.browser = lambda: Browser(world)
    def link(game='鸣潮', identity=IDENTITY, **options):
        reply = world.raw(f'登录 {game}', identity, **options)
        assert set(reply) == {'text', 'matched'} and reply['matched'], reply
        return re.search(r'^https://site\.example/#/qq-login/([\w-]+)$', reply['text'], re.M)[1]
    world.link = link
    return world


def problem(reply):
    return reply.status_code, reply.json().get('error_code')


# --- words

@pytest.mark.parametrize('content,code', [
    ('登录网站 K7M2QX', 'K7M2QX'), ('登录 网站 k7m2qx', 'K7M2QX'), ('登录网站K7M2QX', 'K7M2QX'), ('登陆网站  Ｋ７Ｍ２ＱＸ', 'K7M2QX'), ('网站登录 K7M-2QX', 'K7M2QX'), ('登录网站 [K7M 2QX]', 'K7M2QX'),
    ('登录网站 1234', '1234'), ('登录网站', None), ('/登录 网站', None), ('登录网站 短码', None), ('登录网站 [短码]', None),
])
def test_every_way_to_write_a_website_sign_in(content, code):
    assert parse_command(content) == Command('site_login', code=code) and command_matched(content, parse_command(content))


def test_leaving_the_website_and_a_phone_number_in_its_place():
    assert parse_command('退出网站') == parse_command('登出 网站') == Command('site_logout')
    assert parse_command('登录网站 13800138000').command == 'phone'


# --- the reply with the link

def test_the_reply_is_text_with_steps_and_a_link_of_its_own_line(web):
    text = web.raw('登录 鸣潮')['text']
    lines = text.split('\n')
    assert lines[:2] == ['登录鸣潮', '1. 打开链接，16:10 前有效'] and re.fullmatch(r'https://site\.example/#/qq-login/[\w-]{43}', lines[2]) and lines[2][-1].isalnum()
    assert lines[3:] == ['2. 先过人机验证，再填手机号和短信验证码', '3. 登录好以后，回到群里 @ 机器人，发「鸣潮」或「我的」', '只给发起人用。不要打开别人的链接，登录了会把你的资料登录到对方名下。',
                         '登录后会自动建好账号，并绑定这个 QQ。已经有网站账号的先别登录，发「网站」登录后用绑定码绑定。']
    assert '人机验证' not in web.raw('登录 异环')['text'] and not web.queue.drawn
    web.link_admin()
    assert '自动建好账号' not in web.raw('登录 异环')['text']


@pytest.mark.parametrize('game,linked', [('鸣潮', False), ('异环', True)])
def test_login_image_has_instructions_but_only_the_message_contains_the_ticket(web, game, linked, caplog):
    if linked:
        web.link_admin()
        web.queue.drawn.clear()
    caplog.set_level(logging.DEBUG)
    web.client.headers['X-GM-Login-Link'] = '1'
    reply = web.raw(f'登录 {game}')
    assert reply['image'] == 'ZHJhd24='
    link = reply['login_link']
    assert link == reply['text'].splitlines()[2]
    ticket = link.split('/#/qq-login/')[1]
    [snapshot] = web.queue.drawn
    assert ticket not in repr(snapshot) and ticket not in caplog.text
    card = snapshot['display_data']
    assert game in card['title'] and '16:10' in card['reason'] and '别人' in card['reason']
    assert ('人机验证' in card['steps'][1]) == (game == '鸣潮')
    assert '短信验证码' in card['steps'][1] and '我的' in card['steps'][2]
    assert ('绑定码' in card['footer']) == (not linked)
    assert web.browser().ask('open', ticket).status_code == 200


@pytest.mark.parametrize('images', [False, True])
def test_login_without_a_picture_keeps_the_same_link_and_all_steps(web, images):
    previous = web.raw('登录 鸣潮', message_id='same')
    web.client.headers['X-GM-Login-Link'] = '1'
    web.queue.works = False
    reply = web.raw('登录 鸣潮', message_id='same', images=images)
    assert reply == {**previous, 'login_link': previous['text'].splitlines()[2]}
    assert len(web.queue.drawn) == int(images)


@pytest.mark.parametrize('address', ['https://site.example/', 'https://site.example/#/today', 'https://site.example/?a=1#x', 'https://site.example'])
def test_the_link_starts_with_the_address_of_the_site(address):
    assert web_login.site_base(address) == 'https://site.example'


def test_the_same_message_gets_the_same_link_and_a_new_one_replaces_it(web):
    first = web.link(message_id='same')
    assert web.link(message_id='same') == first
    other_game, other_person = web.link('异环'), web.link(identity=OTHER)
    second = web.link(message_id='next')
    page = web.browser()
    assert second != first and problem(page.ask('open', first)) == (404, 'ticket_unknown')
    assert [page.ask('open', ticket).json()['game'] for ticket in (second, other_game, other_person)] == ['wuthering_waves', 'nte', 'wuthering_waves']


def test_five_links_in_ten_minutes_with_the_codes_of_endfield(web):
    web.link(message_id='first'); web.send('登录 终末地')
    for _ in range(3):
        web.link('异环')
    refused = web.send('登录 鸣潮')
    assert refused['title'] == '登录请求太多' and '链接' in refused['steps'][0] and web.link(message_id='first') and web.link(identity=OTHER)


def test_refusals_come_before_a_link(web):
    alone = web.send('登录 鸣潮', ALONE)
    assert alone['title'] == '要在群里登录' and '`登录 鸣潮`' in alone['steps'][0]
    write(web.client, '/api/admin/qq/groups/20000/settings', dict(allowed_games=['endfield'], image_preference=True, requests_per_minute=60), 'put')
    assert web.raw('登录 鸣潮')['text'] == GROUP_POLICY_ERRORS['group_game_disabled']
    assert not web.app.state.qq_login.links._links


@pytest.mark.parametrize('world', [dict(qq_register_limit=1)], indirect=True)
def test_the_limit_of_automatic_accounts(web):
    mine, late = web.link(), web.link(identity=OTHER)
    assert web.browser().sign_in(mine).json()['new'] is True
    refused = web.browser().sign_in(late, '13912345678')
    assert problem(refused) == (400, 'account_full') and len(web.users()) == 1
    assert web.send('登录 鸣潮', OTHER)['title'] == '自动建的账号满了' and web.link('异环')


def test_a_linked_person_gets_a_link_in_private_too(web):
    code = write(web.client, '/api/qq/link-codes').json()['code']
    web.raw('绑定 ' + code, ALONE)
    assert '回到这里，发「鸣潮」' in web.raw('登录 鸣潮', ALONE)['text']
    assert [row['syntax'] for row in web.send('登录', ALONE)['lines']] == ['登录 鸣潮', '登录 异环', '网站', '账号']
    page = web.browser()
    assert page.sign_in(web.link('异环', ALONE)).json() == {'ok': True, 'game': 'nte', 'name': '示例漂泊者', 'new': False} and web.users() == []


# --- the page

@pytest.mark.parametrize('game,provider', [('鸣潮', 'kuro'), ('异环', 'tajiduo')])
def test_the_account_is_made_after_the_sign_in_and_nothing_secret_is_kept(web, caplog, tmp_path, game, provider):
    caplog.set_level(logging.DEBUG)
    page, ticket = web.browser(), web.link(game)
    opened = page.ask('open', ticket).json()
    assert opened['expires_in'] == 600 and opened['done'] is None and 'set-cookie' not in str(page.ask('open', ticket).headers)
    started = page.ask('sessions', ticket)
    cookie = started.headers['set-cookie']
    assert cookie.startswith('__Host-ga_ticket=') and all(word in cookie for word in ('HttpOnly', 'Secure', 'SameSite=strict', 'Path=/')) and 'Domain' not in cookie
    assert started.json()['expires_in'] == 600 and set(started.json()) == {'session_id', 'expires_in', 'captcha_id'}
    session = started.json()['session_id']
    assert page.ask('sms', ticket, session_id=session, mobile=MOBILE, captcha={'pass_token': PROOF}).status_code == 200
    assert web.users() == [] and web.rows('SELECT * FROM qq_links') == []
    done = page.ask('login', ticket, session_id=session, mobile=MOBILE, code=SMS)
    assert done.json() == {'ok': True, 'game': parse_command(game).game, 'name': '示例漂泊者', 'new': True}
    [(user, name, _)] = web.users()
    assert name.startswith('qq_') and web.grants(user) == [(provider, 'active')] and web.collected
    assert web.app.state.qq_bindings.resolve_qq_identity(PERSON) == Principal(user, False)
    # Again: the same result without a second sign-in. The website itself stays closed.
    assert page.ask('login', ticket, session_id=session, mobile=MOBILE, code=SMS).json() == done.json() and web.community.count('login') == 1
    assert page.ask('open', ticket).json()['done'] == {'name': '示例漂泊者', 'new': True} and not page.me()
    assert problem(page.ask('sessions', ticket)) == (410, 'ticket_expired')
    secrets = (ticket, MOBILE, SMS, PROOF, 'TOKEN-SECRET', session, page.http.cookies['__Host-ga_ticket'])
    assert not any(secret in caplog.text or secret in str(web.app.state.qq_login.links._links) for secret in secrets)
    files = [path for path in tmp_path.rglob('*') if path.is_file()]
    assert len(files) > 3 and not any(secret.encode() in path.read_bytes() for path in files for secret in secrets)


def test_unknown_and_expired_links(web):
    page, ticket = web.browser(), web.link()
    assert problem(page.ask('open', 'x' * 43)) == problem(page.ask('sessions', 'x')) == (404, 'ticket_unknown')
    web.now += web_login.LINK_SECONDS
    for step in ('open', 'sessions'):
        assert problem(page.ask(step, ticket)) == (410, 'ticket_expired')
    assert not web.app.state.qq_login.links._links
    web.now += web_login.GONE_SECONDS
    assert problem(page.ask('open', ticket)) == (404, 'ticket_unknown') and not web.app.state.qq_login.links._gone


def test_the_browser_that_starts_has_the_link(web):
    mine, theirs, ticket = web.browser(), web.browser(), web.link()
    assert theirs.ask('open', ticket).status_code == 200  # looking takes nothing
    session = mine.ask('sessions', ticket).json()['session_id']
    for step, more in (('open', {}), ('sessions', {}), ('sms', dict(session_id=session, mobile=MOBILE)), ('login', dict(session_id=session, mobile=MOBILE, code=SMS))):
        reply = theirs.ask(step, ticket, **more)
        assert problem(reply) == (409, 'ticket_taken') and 'set-cookie' not in str(reply.headers).lower().replace('ga_preauth', '')
    assert web.community.count('sms') == 0 and mine.sign_in(ticket).status_code == 200


def test_two_browsers_at_once_and_one_has_the_link(web):
    pages, ticket = [web.browser() for _ in range(4)], web.link()
    async def slow():
        web.community.gates['start'] = asyncio.Event()
        asyncio.get_running_loop().call_later(.3, web.community.gates['start'].set)
    web.client.portal.call(slow)
    with ThreadPoolExecutor(4) as pool:
        replies = list(pool.map(lambda page: page.ask('sessions', ticket), pages))
    assert sorted(reply.status_code for reply in replies) == [200, 409, 409, 409]


def test_a_failed_start_leaves_the_link_free(web):
    ticket = web.link()
    web.community.broken.add('start')
    assert problem(web.browser().ask('sessions', ticket)) == (502, 'login_failed')
    web.community.broken.clear()
    assert web.browser().ask('sessions', ticket).status_code == 200


def test_starting_late_leaves_time_to_finish_but_only_once(web):
    page, ticket = web.browser(), web.link()
    web.now += web_login.LINK_SECONDS - 1
    assert page.ask('sessions', ticket).json()['expires_in'] == 600
    web.now += 400
    session = page.ask('sessions', ticket).json()
    assert session['expires_in'] == 200
    web.now += 200
    assert problem(page.ask('login', ticket, session_id=session['session_id'], mobile=MOBILE, code=SMS)) == (410, 'ticket_expired')


def test_a_session_that_is_over_is_told_apart_from_the_link(web):
    page, ticket = web.browser(), web.link()
    page.ask('sessions', ticket)
    reply = page.ask('sms', ticket, session_id='other', mobile=MOBILE)
    assert problem(reply) == (410, 'session_expired') and web.community.count('sms') == 0


def test_one_browser_can_have_a_link_of_each_game(web):
    page, first, second = web.browser(), web.link('鸣潮'), web.link('异环')
    page.ask('sessions', first); page.ask('sessions', second)
    assert page.ask('open', first).status_code == page.ask('open', second).status_code == 200
    # A cookie the service does not know is not taken over.
    stranger = web.browser()
    stranger.http.cookies.set('__Host-ga_ticket', 'chosen', domain='cloud.example', path='/')
    stranger.ask('sessions', web.link(identity=OTHER))
    assert 'chosen' not in [cookie.value for cookie in stranger.http.cookies.jar if cookie.name == '__Host-ga_ticket' and cookie.domain != 'cloud.example'] and \
        web_login.digest('chosen') not in {link.browser for link in web.app.state.qq_login.links._links.values()}


def test_a_failed_sign_in_stores_nothing_and_says_why(web):
    page, ticket = web.browser(), web.link()
    session = page.ask('sessions', ticket).json()['session_id']
    page.ask('sms', ticket, session_id=session, mobile=MOBILE)
    web.community.broken.add('login')
    reply = page.ask('login', ticket, session_id=session, mobile=MOBILE, code=SMS)
    assert reply.status_code == 400 and reply.json()['detail'] == '短信验证码错误，请重新输入' and web.users() == [] and web.rows('SELECT * FROM grants') == []
    web.community.broken.clear()
    assert page.ask('login', ticket, session_id=session, mobile=MOBILE, code=SMS).json()['new'] is True


def test_several_sign_ins_at_once_make_one_account(web):
    page, ticket, other = web.browser(), web.link('鸣潮'), web.link('异环')
    second = web.browser()
    sessions = page.ask('sessions', ticket).json()['session_id'], second.ask('sessions', other).json()['session_id']
    page.ask('sms', ticket, session_id=sessions[0], mobile=MOBILE); second.ask('sms', other, session_id=sessions[1], mobile='13912345678')
    csrf = page.http.get('/api/identity/csrf').json()['csrf_token'], second.http.get('/api/identity/csrf').json()['csrf_token']
    jobs = [(page, ticket, sessions[0], MOBILE, csrf[0])] * 3 + [(second, other, sessions[1], '13912345678', csrf[1])] * 3
    def finish(job):
        browser, link, session, mobile, token = job
        return browser.http.post('/api/qq/login/login', headers={'X-CSRF-Token': token}, json=dict(ticket=link, session_id=session, mobile=mobile, code=SMS)).json()
    with ThreadPoolExecutor(6) as pool:
        replies = list(pool.map(finish, jobs))
    assert all(reply['ok'] for reply in replies) and web.community.count('login') == 2
    assert len(web.users()) == 1 and len(web.rows('SELECT * FROM qq_links')) == 1 and web.grants() == [('kuro', 'active'), ('tajiduo', 'active')]
    # The account was made by one of the two, and its page says so every time.
    told = {(reply['game'], reply['new']) for reply in replies}
    assert len(told) == 2 and {new for _, new in told} == {True, False}


def test_a_link_replaced_during_the_sign_in_saves_nothing(web):
    page, ticket = web.browser(), web.link()
    session = page.ask('sessions', ticket).json()['session_id']
    page.ask('sms', ticket, session_id=session, mobile=MOBILE)
    async def gate(): web.community.gates['login'] = asyncio.Event()
    web.client.portal.call(gate)
    with ThreadPoolExecutor(1) as pool:
        waiting = pool.submit(page.ask, 'login', ticket, session_id=session, mobile=MOBILE, code=SMS)
        while not web.community.count('login'):
            pass
        web.link()
        web.client.portal.call(lambda: _set(web.community.gates['login']))
        assert problem(waiting.result()) == (404, 'ticket_unknown')
    assert web.users() == []


async def _set(event):
    event.set()


def test_an_account_that_was_disabled_meanwhile_is_not_replaced(web):
    user = web.link_admin()
    page, ticket = web.browser(), web.link()
    with web.app.state.identity.store.connect(write=True) as db:
        db.execute("UPDATE users SET disabled_at='x' WHERE user_id=?", (user,))
    assert problem(page.sign_in(ticket)) == (400, 'account_disabled') and web.users() == [] and web.grants(user) == []
    assert web.send('登录 鸣潮')['title'] == '这个账号被停用了'


def test_a_grant_that_was_not_saved_is_said_and_saved_without_a_new_sms(web, monkeypatch, caplog):
    page, ticket = web.browser(), web.link()
    credentials = web.app.state.accounts.credentials
    save = credentials.save_grant
    def fail(*args): raise CredentialStoreError('x')
    monkeypatch.setattr(credentials, 'save_grant', fail)
    failed = page.sign_in(ticket)
    assert problem(failed) == (502, 'not_saved') and '账号也建好并绑定了，但登录信息没有保存' in failed.json()['detail'] and len(web.users()) == 1 and web.grants() == []
    session = next(iter(web.app.state.qq_login.links._links.values())).verified[0]
    monkeypatch.setattr(credentials, 'save_grant', save)
    assert page.ask('login', ticket, session_id=session, mobile=MOBILE, code=SMS).json()['new'] is True
    assert web.community.count('login') == 1 and len(web.users()) == 1 and web.grants() == [('kuro', 'active')]


def test_a_new_session_after_a_failed_save_uses_the_account_and_forgets_the_old_credentials(web, monkeypatch):
    page, ticket = web.browser(), web.link()
    credentials = web.app.state.accounts.credentials
    save = credentials.save_grant
    def fail(*args): raise CredentialStoreError('x')
    monkeypatch.setattr(credentials, 'save_grant', fail)
    page.sign_in(ticket)
    monkeypatch.setattr(credentials, 'save_grant', save)
    assert page.sign_in(ticket, '13912345678').json()['new'] is True and web.community.count('login') == 2 and len(web.users()) == 1


def test_sms_limits_count_over_all_links(web):
    def ask(identity, mobile, game='鸣潮'):
        page, ticket = web.browser(), web.link(game, identity)
        return page.ask('sms', ticket, session_id=page.ask('sessions', ticket).json()['session_id'], mobile=mobile)
    assert ask(IDENTITY, MOBILE).status_code == 200
    web.now += 15
    # Another person, another game: the same phone waits.
    refused = ask(OTHER, MOBILE, '异环')
    assert refused.status_code == 429 and refused.headers['retry-after'] == '45' and MOBILE not in refused.text and web.community.count('sms') == 1
    web.now += 45
    assert ask(OTHER, MOBILE, '异环').status_code == 200
    # Five for one person in ten minutes, in any group and for any phone.
    elsewhere = {**IDENTITY, 'group_openid': '20001'}
    for number in range(3):
        assert ask(IDENTITY, f'1391234567{number}').status_code == 200
    page, ticket = web.browser(), web.link('异环', elsewhere)
    session = page.ask('sessions', ticket).json()['session_id']
    assert page.ask('sms', ticket, session_id=session, mobile='13912345674').status_code == 200
    refused = page.ask('sms', ticket, session_id=session, mobile='13912345674')
    assert refused.status_code == 429 and 60 < int(refused.headers['retry-after']) <= 600 and '分钟' in refused.json()['detail']
    kept = web.app.state.qq_login.links
    assert not any('139' == str(key)[:3] or MOBILE in str(key) for key in (*kept._sms_phones, *kept._sms_people))
    web.now += 600
    kept._reserve(PERSON, MOBILE)
    assert len(kept._sms_phones) == len(kept._sms_people) == 1


def test_a_wrong_phone_number_costs_no_sms(web):
    page, ticket = web.browser(), web.link()
    session = page.ask('sessions', ticket).json()['session_id']
    reply = page.ask('sms', ticket, session_id=session, mobile='23812345678')
    assert reply.status_code == 400 and '238' not in reply.text and not web.app.state.qq_login.links._sms_phones


def test_bad_requests_echo_nothing(web):
    page, ticket = web.browser(), web.link()
    for payload in (dict(ticket=ticket, session_id='s', mobile=MOBILE * 5, code=SMS), dict(ticket=ticket, session_id='s', mobile=MOBILE, code=[SMS]), dict(ticket=ticket, mobile=MOBILE, code=SMS, more=PROOF)):
        reply = page.post('/api/qq/login/login', payload)
        assert reply.status_code == 422 and reply.json() == {'detail': 'invalid_request'}


def test_every_route_wants_the_csrf_token(web):
    ticket = web.link()
    paths = [f'/api/qq/login/{step}' for step in ('open', 'sessions', 'sms', 'login')] + ['/api/identity/qq-login', '/api/identity/qq-login/check']
    for path in paths:
        page = web.browser()
        assert page.http.post(path, json={'ticket': ticket}).status_code == 401
        page.http.get('/api/identity/csrf')
        assert page.http.post(path, json={'ticket': ticket}).status_code == 403
        assert page.http.get(path).status_code == 404
    # A browser that is signed in to the website uses the token of its session.
    assert write(web.client, '/api/qq/login/open', {'ticket': ticket}).status_code == 200


def test_the_links_in_memory_are_bounded_and_end_with_the_service(web):
    links = web.app.state.qq_login.links
    for number in range(web_login.MAX_LINKS + 5):
        links.issue(QqIdentity(**{**IDENTITY, 'sender_openid': str(number)}), 'nte', 'm')
    assert len(links._links) == web_login.MAX_LINKS and 'secret' not in repr(next(iter(links._links.values())))
    web.client.portal.call(web.app.state.qq_login.aclose)
    assert not links._links


def test_the_other_commands_name_the_ways_that_work(web):
    from game_assistant.qq.tips import ways
    assert web.send('我的')['steps'][1] == ways(('wuthering_waves', 'nte'))[0]
    web.browser().sign_in(web.link())
    assert web.send('异环')['steps'][0] == '发 `登录 异环`，打开机器人给的链接登录'
    whens = {row['game_id']: row['when'] for row in web.send('账号')['grants']}
    assert whens['nte'] == '发 登录 异环' and whens['endfield'] == '发 登录 终末地'
    assert '登录 异环' in str(web.send('13812345678')['steps'])


# --- 登录网站

def test_a_code_signs_in_the_browser_that_shows_it_once(web, caplog, tmp_path):
    caplog.set_level(logging.DEBUG)
    web.browser().sign_in(web.link())
    [(user, _, _)] = web.users()
    page, other = web.browser(), web.browser()
    begun = page.post('/api/identity/qq-login')
    code = begun.json()['code']
    assert re.fullmatch('[A-HJKMNP-Z2-9]{6}', code) and begun.json()['expires_in'] == 300
    assert all(word in begun.headers['set-cookie'] for word in ('__Host-ga_qq_login=', 'HttpOnly', 'Secure', 'SameSite=strict', 'Path=/'))
    assert page.check() == {'state': 'waiting', 'expires_in': 300} and other.check() == {'state': 'expired'}
    raw = web.raw('登录网站 ' + code.lower())
    shown = web.queue.drawn[-1]['display_data']
    assert (shown['title'], shown['reason']) == ('已登录网站', '已在一个浏览器登录你的网站账号') and shown['steps'][1] == '不是你操作的，马上发 `退出网站`' and '不是你操作的，马上发「退出网站」' in raw['text']
    assert code not in json.dumps([raw, web.queue.drawn[-1]], ensure_ascii=False).upper()
    assert other.check() == {'state': 'expired'} and not other.me()
    kept = page.http.cookies['__Host-ga_qq_login']
    assert page.check() == {'state': 'signed_in', 'user_id': user, 'is_admin': False} and page.me()
    assert page.http.get('/api/accounts').status_code == 200 and '__Host-ga_qq_login' not in page.http.cookies
    # Used up, for the same cookie as well; the same person hears the same again, somebody else does not.
    other.http.cookies.set('__Host-ga_qq_login', kept, domain='cloud.example', path='/')
    assert other.check() == {'state': 'expired'}
    assert web.send('登录网站 ' + code)['title'] == '已登录网站'
    web.browser().sign_in(web.link(identity=OTHER), '13912345678')
    assert web.send('登录网站 ' + code, OTHER)['title'] == '短码不能用' and not other.me()
    files = [path for path in tmp_path.rglob('*') if path.is_file()]
    for secret in (code, kept):
        assert secret not in caplog.text and not any(secret.encode() in path.read_bytes() for path in files)


def test_wrong_expired_and_replaced_codes_get_one_notice_and_five_tries(web):
    web.browser().sign_in(web.link())
    page = web.browser()
    replaced, late = page.code(), page.code()
    web.now += web_login.CODE_SECONDS
    current = page.code()
    notices = [web.send('登录网站 ' + code) for code in (replaced, late, 'ZZZZZZ', '1234')]
    assert all(notice == notices[0] for notice in notices) and notices[0]['title'] == '短码不能用'
    assert web.send('登录网站 ' + current)['title'] == '已登录网站'
    # The sixth is refused even when it is right; the approved one may still be sent again.
    assert web.send('登录网站 ' + web.browser().code())['title'] == '试的次数太多' and web.send('登录网站 ' + current)['title'] == '已登录网站'
    assert page.check()['state'] == 'signed_in'
    # Tries of codes do not use up the sign-ins to games.
    assert web.link('异环')


def test_an_approval_in_the_last_moment_is_still_collected(web):
    web.browser().sign_in(web.link())
    page = web.browser()
    code = page.code()
    web.now += web_login.CODE_SECONDS - 1
    web.send('登录网站 ' + code)
    web.now += 10
    assert page.check()['state'] == 'signed_in'


def test_who_cannot_use_a_code(web):
    page = web.browser()
    code = page.code()
    first = web.send('登录网站 ' + code)
    assert first['title'] == '还没有网站账号' and first['steps'][-1] == '登录好以后，再发 `登录网站`' and web.send('登录网站 ' + code, ALONE)['steps'] == ['发 `登录`，看怎么开始']
    user = web.link_admin()
    assert web.send('登录网站 ' + code)['title'] == web.send('登录网站')['title'] == '管理员要用密码登录'
    with web.app.state.identity.store.connect(write=True) as db:
        db.execute("UPDATE users SET disabled_at='x' WHERE user_id=?", (user,))
    assert web.send('登录网站 ' + code)['title'] == web.send('退出网站')['title'] == '这个账号被停用了'
    assert page.check()['state'] == 'waiting' and not page.me()


@pytest.mark.parametrize('change', ["UPDATE users SET disabled_at='x' WHERE user_id=?", "UPDATE users SET is_admin=1 WHERE user_id=?", "UPDATE qq_links SET revoked_at='x' WHERE user_id=?"])
def test_a_change_between_approval_and_collection_ends_it(web, change):
    web.browser().sign_in(web.link())
    page = web.browser()
    web.send('登录网站 ' + page.code())
    with web.app.state.identity.store.connect(write=True) as db:
        db.execute(change, (web.users()[0][0],))
    assert page.check() == {'state': 'expired'} and not page.me() and page.check() == {'state': 'expired'}


def test_how_to_sign_in_and_the_code_in_a_private_chat(web):
    web.raw('绑定 ' + write(web.client, '/api/qq/link-codes').json()['code'], ALONE)
    with web.app.state.identity.store.connect(write=True) as db:
        db.execute("UPDATE users SET is_admin=0 WHERE username='admin'")
    asked = web.send('登录网站', ALONE)
    assert asked['title'] == '用 QQ 登录网站' and asked['steps'][0] == '发 `网站` 拿到网址，在登录框选“用 QQ 登录”'
    page = web.browser()
    web.send('登录网站 ' + page.code(), ALONE)
    assert page.check()['state'] == 'signed_in'
    web.app.state.qq_query.urls_approved = False
    assert web.send('登录网站', ALONE)['steps'][0] == '打开网站，在登录框选“用 QQ 登录”'


def test_leaving_ends_every_session_and_what_was_not_collected(web):
    web.browser().sign_in(web.link())
    assert web.send('退出网站')['title'] == '网站没有登录着'
    pages = [web.browser() for _ in range(3)]
    codes = [page.code() for page in pages]
    for code in codes:
        web.send('登录网站 ' + code)
    assert [page.check()['state'] for page in pages[:2]] == ['signed_in'] * 2
    left = web.send('退出网站')
    assert left['title'] == '已退出网站' and '3 个浏览器' in left['reason'] and not any(page.me() for page in pages) and pages[2].check() == {'state': 'expired'}
    assert web.send('登录网站 ' + codes[0])['title'] == '短码不能用' and web.client.get('/api/identity/me').status_code == 200
    # An administrator leaves the same way, and nobody without an account.
    assert web.send('退出网站', OTHER)['title'] == '还没有网站账号'
    code = write(web.client, '/api/qq/link-codes').json()['code']
    web.raw('绑定 ' + code, OTHER)
    assert '1 个浏览器' in web.send('退出网站', OTHER)['reason'] and web.client.get('/api/identity/me').status_code == 401


def test_the_website_commands_ignore_the_games_of_the_group_but_count(web):
    write(web.client, '/api/admin/qq/groups/20000/settings', dict(allowed_games=['nte'], image_preference=True, requests_per_minute=2), 'put')
    web.app.state.qq_group_settings.clock = lambda: datetime(2027, 1, 1, tzinfo=timezone.utc)
    assert web.send('登录网站')['title'] == web.send('退出网站')['title'] == '还没有网站账号'
    assert web.raw('登录网站')['text'] == GROUP_POLICY_ERRORS['group_rate_limited']


def test_asking_for_codes_is_limited_and_bounded(web, monkeypatch):
    page = web.browser()
    replies = [page.post('/api/identity/qq-login') for _ in range(21)]
    assert [reply.status_code for reply in replies] == [200] * 20 + [429] and replies[-1].json() == {'detail': 'rate_limited'}
    codes = web.app.state.qq_login.codes
    assert len(codes._codes) == len(codes._browsers) == 1
    monkeypatch.setattr(web.app.state.identity, 'limit_qq_login', lambda source: None)
    for _ in range(web_login.MAX_CODES + 5):
        codes.begin('x', None)
    assert len(codes._codes) == len(codes._browsers) == web_login.MAX_CODES


def test_without_qq_there_are_no_routes(tmp_path):
    from game_assistant.cloud_app import create_cloud_app
    from tests.test_account_queries import cloud_settings
    app = create_cloud_app(cloud_settings(tmp_path), start_scheduler=False)
    with TestClient(app, base_url='https://cloud.example') as client:
        for path in ('/api/qq/login/open', '/api/identity/qq-login', '/api/identity/qq-login/check'):
            reply = write(client, path, {})
            assert (reply.status_code, reply.json()) == (404, {'detail': 'route_not_available'})
