"""Exercise the real local/cloud connection routes against a synthetic Hypergryph."""
import asyncio
import base64
from contextlib import closing
import json
import logging
from pathlib import Path
import sqlite3
from types import SimpleNamespace
from unittest.mock import Mock

from fastapi.testclient import TestClient
import httpx
import pytest
import respx

from game_assistant import archive_passport as passport
from game_assistant import draw_archive_routes as routes
from game_assistant.adapters.endfield import endpoints
from game_assistant.api import create_app
from game_assistant.cloud_app import create_cloud_app
from game_assistant.config import Settings
from tests.test_account_queries import cloud_settings
from tests.test_identity import write


ROOT = '/api/draw-archive/arknights/'
PATH = ROOT + 'connection'
SITE = 'https://cloud.example'
AK = 'https://ak.hypergryph.com/user/api/'
SCAN, CODE = 'SYNTHETIC_SCAN_IDENTIFIER', 'SYNTHETIC_ONE_TIME_CODE'
TOKEN, PARENT = 'synthetic-passport-value', 'synthetic-endfield-parent'
GRANT, ROLE, COOKIE = 'synthetic-grant', 'synthetic-role', 'synthetic-role-cookie'
UID, OTHER = '12345678901234567890', '332211'
SECRET = 'upstream-private-detail'
OWNER = {'username': 'owner', 'password': 'Admin-password-123'}


def safe(value):
    for secret in (SCAN, CODE, TOKEN, PARENT, GRANT, ROLE, COOKIE, SECRET):
        assert secret not in str(value)


def account(data=None, status=0):
    return httpx.Response(200, json={'status': status, 'data': data, 'msg': SECRET})


def success(data, **kwargs):
    return httpx.Response(200, json={'code': 0, 'data': data, 'msg': SECRET}, **kwargs)


@pytest.fixture
def hg(monkeypatch):
    # Keep QR generation speed on cold machines from racing the simulated
    # three-second throttle. Only the passport's deadlines use this clock.
    fake = SimpleNamespace(now=1000)
    timers = []

    def advance(seconds):
        fake.now += seconds
        for timer in list(timers):
            deadline, callback, args = timer
            if deadline <= fake.now:
                timers.remove(timer)
                callback(*args)

    def schedule(delay, callback, *args):
        timer = (fake.now+delay, callback, args)
        timers.append(timer)
        return Mock(cancel=lambda: timer in timers and timers.remove(timer))

    fake.advance = advance
    fake.timers = timers
    monkeypatch.setattr(passport, 'time', SimpleNamespace(monotonic=lambda: fake.now))
    monkeypatch.setattr(passport, 'asyncio', SimpleNamespace(
        get_running_loop=lambda: SimpleNamespace(call_later=schedule)))
    with respx.mock(assert_all_called=False, assert_all_mocked=True) as remote:
        fake.start = remote.post(endpoints.GEN_SCAN_LOGIN).mock(return_value=account({
            'scanId': SCAN, 'scanUrl': 'hypergryph://scan_login?scanId=' + SCAN,
        }))
        fake.poll = remote.get(endpoints.SCAN_STATUS).mock(return_value=account({'scanCode': CODE}))
        fake.exchange = remote.post(endpoints.TOKEN_BY_SCAN_CODE).mock(return_value=account({'token': TOKEN}))
        fake.grant = remote.post(endpoints.OAUTH_GRANT).mock(return_value=account({'token': GRANT}))
        fake.roles = remote.get(endpoints.BINDING_LIST).mock(return_value=account({'list': [
            {'appCode': 'arknights', 'bindingList': [
                {'uid': UID, 'isOfficial': True, 'nickName': '博士'},
                {'uid': OTHER, 'channelMasterId': '2', 'isOfficial': False, 'nickName': '博士二号'},
            ]},
        ]}))
        remote.post(endpoints.U8_TOKEN_BY_UID).mock(return_value=account({'token': ROLE}))
        remote.post(AK+'role/login').mock(return_value=success({}, headers={
            'Set-Cookie': f'ak-user-center={COOKIE}; Path=/; Secure; HttpOnly',
        }))
        fake.info = remote.get(AK+'role/info').mock(return_value=success({'uid': UID, 'channelId': 1}))
        remote.get(AK+'inquiry/gacha/cate').mock(return_value=success([{'id': 'normal'}]))
        fake.history = remote.get(AK+'inquiry/gacha/history').mock(return_value=success({
            'hasMore': False, 'list': [{'poolName': '标准寻访', 'charName': '芬', 'pos': 0,
                                      'gachaTs': '1767225600345', 'rarity': 2, 'ignored': SECRET}],
        }))
        yield fake


@pytest.fixture
def settings(tmp_path):
    return Settings(db_path=str(tmp_path/'game.db'), auth_store_path=str(tmp_path/'auth.json'),
                    wuwa_enabled=False, nte_enabled=False, endfield_enabled=False, endfield_hg_token='',
                    arknights_enabled=True, star_rail_enabled=False)


def local(settings, host='127.0.0.1'):
    return TestClient(create_app(settings=settings, start_scheduler=False), base_url='http://127.0.0.1:8010',
                      client=(host, 4321), headers={'X-Game-Assistant': '1'})


def request(client, action, status=200, **fields):
    body = {'action': action, **fields}
    reply = write(client, PATH, body) if client.base_url.scheme == 'https' else client.post(PATH, json=body)
    safe(reply.text)
    assert reply.status_code == status, reply.text
    assert 'no-store' in reply.headers['cache-control']
    return reply.json()


def start(client):
    result = request(client, 'start')
    assert set(result) == {'attempt', 'state', 'qr'} and result['state'] == 'waiting'
    assert result['qr'].startswith('data:image/png;base64,')
    assert base64.b64decode(result['qr'].split(',')[1], validate=True).startswith(b'\x89PNG\r\n\x1a\n')
    return result['attempt']


def bind(client, attempt, uid=UID, channel='official'):
    result = request(client, 'bind', attempt=attempt, uid=uid, channel=channel)['connection']
    assert set(result) == {'uid', 'channel', 'display_name', 'revision', 'source', 'authorized_at'}
    assert result['uid'] == uid and result['channel'] == channel
    return result


def authorize(client, uid=UID, channel='official'):
    attempt = start(client)
    roles = request(client, 'poll', attempt=attempt)
    assert roles['state'] == 'roles' and roles['attempt'] == attempt
    return bind(client, attempt, uid, channel)


def login(client, principal):
    assert write(client, '/api/identity/login', OWNER).is_success
    client.headers['X-Archive-User'] = principal.user_id


def test_scan_poll_bind_restart_refresh_and_forget_are_explicit_and_private(settings, hg, caplog):
    caplog.set_level(logging.DEBUG)
    with local(settings) as c:
        assert request(c, 'status') == {'reuse': False, 'connection': None}
        attempt = start(c)
        vault = c.app.state.archive_passport.vault
        assert not vault.path.exists()
        request(c, 'start', 429)
        request(c, 'bind', 400, attempt=attempt, uid=UID, channel='official')
        for state, status in [('waiting', 100), ('scanned', 101)]:
            hg.poll.mock(return_value=account(status=status))
            for _ in range(2):
                assert request(c, 'poll', attempt=attempt) == {'state': state}
            hg.advance(2)
        assert hg.poll.call_count == 2 and not hg.exchange.called
        hg.poll.mock(return_value=account({'scanCode': CODE}))
        result = request(c, 'poll', attempt=attempt)
        assert result['roles'] == [
            {'uid': UID, 'channel': 'official', 'display_name': '博士'},
            {'uid': OTHER, 'channel': 'bilibili', 'display_name': '博士二号'},
        ]
        assert request(c, 'poll', attempt=attempt) == result
        assert hg.exchange.call_count == 1 and json.loads(hg.exchange.calls.last.request.content) == {'scanCode': CODE}
        assert not vault.path.exists() and request(c, 'status')['connection'] is None
        request(c, 'bind', 400, attempt=attempt, uid=UID, channel='bilibili')
        request(c, 'bind', 400, attempt=attempt, uid='111', channel='official')
        grant = bind(c, attempt)
        request(c, 'poll', 409, attempt=attempt)
        assert grant['source'] == 'scan'
        raw = vault.path.read_bytes()
        assert raw.startswith((b'DPAPI1\n', b'AESGCM1\n'))
        safe(raw)
        assert UID.encode() not in raw and not Path(settings.auth_store_path).exists()
    with local(settings, host='192.0.2.1') as remote:
        assert remote.get(ROOT+'profiles').json() == {'profiles': []}
        request(remote, 'status', 403)
    with local(settings) as c:
        assert request(c, 'status')['connection'] == grant
        doc = request(c, 'refresh', revision=grant['revision'])['history']
        assert doc['uid'] == UID and doc['list'][0]['charName'] == '芬'
        assert hg.start.call_count == 1 and hg.exchange.call_count == 1
        assert c.get(ROOT+'profiles').json() == {'profiles': [], 'passport': {'connection': grant, 'reuse': False}}
        assert request(c, 'forget', revision=grant['revision']) == {'ok': True}
        assert c.app.state.archive_passport.vault.cipher.load() == {}
        request(c, 'refresh', 409, revision=grant['revision'])
    with local(settings) as c:
        assert request(c, 'status')['connection'] is None
    safe(caplog.text)


def test_cancel_origin_and_local_clock_expiry_never_persist_a_pending_scan(settings, hg):
    with local(settings, host='192.0.2.1') as remote:
        request(remote, 'start', 403)
    with local(settings) as c:
        assert c.post(PATH, headers={'Origin': 'https://example.invalid'}, json={'action': 'start'}).status_code == 403
        for body in [[], {}, {'action': []}, {'action': 'start', 'token': SECRET},
                     {'action': 'poll', 'attempt': 2}, {'action': 'forget', 'revision': 'x'*129}]:
            response = c.post(PATH, json=body)
            assert response.status_code == 400
            safe(response.text)
        assert c.post(PATH, content=b'X'*2049).status_code == 413
        assert not hg.start.called
        attempt = start(c)
        request(c, 'poll', attempt=attempt)
        request(c, 'cancel', 409, attempt='wrong')
        assert request(c, 'cancel', attempt=attempt) == {'ok': True}
        request(c, 'bind', 409, attempt=attempt, uid=UID, channel='official')
        hg.advance(4)
        attempt = start(c)
        hg.advance(181)
        assert not c.app.state.archive_passport.pending
        request(c, 'poll', 409, attempt=attempt)
        assert hg.poll.call_count == 1
        attempt = start(c)
        hg.poll.mock(return_value=account(status=102))
        request(c, 'poll', 409, attempt=attempt)
        request(c, 'poll', 409, attempt=attempt)
        assert hg.poll.call_count == 2 and not c.app.state.archive_passport.pending
        assert not c.app.state.archive_passport.vault.path.exists()


def test_reuse_stores_only_a_reference_and_tracks_the_original_local_login(settings, hg):
    settings.endfield_hg_token = PARENT
    with local(settings) as c:
        request(c, 'reuse', 409)
    settings.endfield_enabled = True
    with local(settings) as c:
        assert request(c, 'status')['reuse']
        roles = request(c, 'reuse')
        assert roles['state'] == 'roles'
        grant = bind(c, roles['attempt'])
        assert grant['source'] == 'reuse'
        vault = c.app.state.archive_passport.vault
        stored, = vault.cipher.load().values()
        assert 'marker' in stored and 'token' not in stored
        safe(stored)
        request(c, 'refresh', revision=grant['revision'])
        assert json.loads(hg.grant.calls.last.request.content)['token'] == PARENT
        assert not hg.start.called and not hg.exchange.called
    with local(settings) as c:
        request(c, 'refresh', revision=grant['revision'])
        settings.endfield_hg_token = 'synthetic-replacement'
        assert request(c, 'status')['stale']
        request(c, 'refresh', 409, revision=grant['revision'])
        assert hg.history.call_count == 2
        assert c.delete('/api/auth/endfield').is_success
        assert not request(c, 'status')['reuse']
        request(c, 'refresh', 409, revision=grant['revision'])
        request(c, 'forget', revision=grant['revision'])


def test_rebind_invalidates_old_revisions_and_an_upstream_expiry_clears_only_the_grant(settings, hg):
    with local(settings) as c:
        first = authorize(c)
        hg.advance(4)
        attempt = start(c)
        request(c, 'cancel', attempt=attempt)
        assert request(c, 'status')['connection'] == first
        hg.advance(4)
        other = authorize(c, OTHER, 'bilibili')
        assert other['revision'] != first['revision']
        for action in ('refresh', 'forget'):
            request(c, action, 409, revision=first['revision'])
        assert not hg.info.called
        request(c, 'refresh', 422, revision=other['revision'])
        assert not hg.history.called and request(c, 'status')['connection'] == other
        hg.info.mock(return_value=success({'uid': OTHER, 'channelId': 2}))
        assert request(c, 'refresh', revision=other['revision'])['history']['uid'] == OTHER
        hg.history.mock(return_value=httpx.Response(200, json={'reason': 'UN_LOGIN', 'message': SECRET}))
        request(c, 'refresh', 422, revision=other['revision'])
        assert request(c, 'status')['connection'] == other
        hg.grant.mock(return_value=httpx.Response(403))
        request(c, 'refresh', 422, revision=other['revision'])
        assert request(c, 'status')['connection'] == other
        hg.grant.mock(return_value=httpx.Response(401))
        request(c, 'refresh', 409, revision=other['revision'])
        assert request(c, 'status')['connection'] is None


def test_transient_errors_and_unexpected_role_response_do_not_disclose_or_replace_a_grant(
        settings, hg, monkeypatch, caplog):
    async def wrong_role(*args, **kwargs):
        return {'uid': OTHER, 'secret': SECRET}

    async def broken(*args, **kwargs):
        raise RuntimeError(SECRET + ':' + TOKEN)

    with local(settings) as c:
        grant = authorize(c)
        monkeypatch.setattr(passport, 'arknights_history', wrong_role)
        request(c, 'refresh', 409, revision=grant['revision'])
        monkeypatch.setattr(passport, 'arknights_history', broken)
        request(c, 'refresh', 502, revision=grant['revision'])
        assert request(c, 'status')['connection'] == grant
        hg.advance(4)
        attempt = start(c)
        hg.exchange.mock(return_value=account(status=4))
        request(c, 'poll', 409, attempt=attempt)
        request(c, 'poll', 409, attempt=attempt)
        assert request(c, 'status')['connection'] == grant
    safe(caplog.text)


def test_late_expiry_of_an_old_refresh_does_not_erase_a_newer_binding(settings, hg, monkeypatch):
    # Service replacement can briefly run two independent request handlers.
    # Both use the same encrypted store, but their in-flight sets are separate.
    with local(settings) as old, local(settings) as new:
        original = authorize(old)
        replacement = {}

        async def expire_after_rebind(*args, **kwargs):
            replacement.update(await asyncio.to_thread(authorize, new, OTHER, 'bilibili'))
            raise passport.ArknightsSyncError('旧的鹰角登录已失效', expired=True)

        monkeypatch.setattr(passport, 'arknights_history', expire_after_rebind)
        request(old, 'refresh', 409, revision=original['revision'])
        assert replacement['uid'] == OTHER
        assert request(new, 'status')['connection'] == replacement


def test_cloud_endfield_reference_rechecked_after_restart_or_reauthorization(tmp_path, hg):
    config = cloud_settings(tmp_path, endfield_enabled=True, endfield_hg_token=PARENT)
    app = create_cloud_app(config, start_scheduler=False)
    admin = app.state.identity.bootstrap_admin(OWNER['username'], OWNER['password'])
    data = {'uid': 'site-subject', 'role_id': '100001', 'server_id': '1',
            'channel': 'official', 'hg_token': TOKEN, 'nickname': '管理员'}

    with TestClient(app, base_url=SITE) as c:
        login(c, admin)
        assert request(c, 'sources')['sources'] == []
        scope = c.portal.call(app.state.accounts.save_verified, admin, 'hypergryph', data)
        source, = request(c, 'sources')['sources']
        assert set(source) == {'account_id', 'role_id', 'game_uid', 'channel', 'display_name'}
        assert source['game_uid'] == data['role_id']
        fields = {key: scope[key] for key in ('account_id', 'role_id')}
        request(c, 'endfield', 409, **{**fields, 'role_id': 'unlisted'})
        request(c, 'endfield', 400, **fields, token=PARENT)
        selection = request(c, 'endfield', **fields)
        assert not hg.start.called
        assert request(c, 'status')['connection'] is None
        saved = bind(c, selection['attempt'])
        assert saved['source'] == 'endfield'
        reference = app.state.archive_passport.vault.read(admin.user_id)
        assert 'parent' in reference and 'token' not in reference
        safe(reference)
        assert request(c, 'refresh', revision=saved['revision'])['history']['uid'] == UID
        assert json.loads(hg.grant.calls[-1].request.content)['token'] == TOKEN

    app = create_cloud_app(config, start_scheduler=False)
    with TestClient(app, base_url=SITE) as c:
        login(c, admin)
        assert c.get(ROOT+'profiles').json()['passport']['connection'] == saved
        assert request(c, 'rescan', revision=saved['revision'])['history']['uid'] == UID
        before = hg.grant.call_count
        c.portal.call(app.state.accounts.save_verified, admin, 'hypergryph', {**data, 'hg_token': 'new-passport'})
        assert c.get(ROOT+'profiles').json()['passport']['stale']
        request(c, 'refresh', 409, revision=saved['revision'])
        assert hg.grant.call_count == before
        request(c, 'forget', revision=saved['revision'])
        assert len(request(c, 'sources')['sources']) == 1


def test_cloud_endfield_references_are_never_accepted_on_device(settings, hg):
    with local(settings) as c:
        request(c, 'sources', 400)
        request(c, 'endfield', 400, account_id='not-local', role_id='not-local')
        assert not hg.grant.called


def test_reject_excess_cloud_refreshes_without_consuming_website_capacity(tmp_path, hg):
    config = cloud_settings(tmp_path)
    app = create_cloud_app(config, start_scheduler=False)
    admin = app.state.identity.bootstrap_admin(OWNER['username'], OWNER['password'])
    with TestClient(app, base_url=SITE) as c:
        login(c, admin)
        saved = authorize(c)
        active = app.state.archive_passport.reading
        active.update(str(n) for n in range(6))
        request(c, 'refresh', 429, revision=saved['revision'])
        assert not hg.history.called
        assert request(c, 'status')['connection'] == saved
        active.clear()
        assert request(c, 'refresh', revision=saved['revision'])['history']['uid'] == UID
        assert not active


def test_cloud_user_session_and_ciphertext_isolation_across_restart(tmp_path, hg):
    config = cloud_settings(tmp_path, endfield_enabled=True, endfield_hg_token=PARENT)
    app = create_cloud_app(config, start_scheduler=False)
    admin = app.state.identity.bootstrap_admin(OWNER['username'], OWNER['password'])
    with TestClient(app, base_url=SITE) as c:
        assert c.post(PATH, json={'action': 'start'}).status_code == 401
        login(c, admin)
        assert c.post(PATH, json={'action': 'start'}).status_code == 403
        assert request(c, 'status') == {'reuse': False, 'connection': None}
        request(c, 'reuse', 400)
        attempt = start(c)
        login(c, admin)
        for action in ('poll', 'cancel'):
            request(c, action, 409, attempt=attempt)
        request(c, 'bind', 409, attempt=attempt, uid=UID, channel='official')
        assert not hg.poll.called
        hg.advance(4)
        first = authorize(c)
        invite = app.state.identity.create_invite(admin)
        registered = write(c, '/api/identity/register', {
            'username': 'another', 'password': 'Guest-password-456', 'invite': invite,
        })
        assert registered.is_success
        request(c, 'status', 401)
        guest = registered.json()['user_id']
        c.headers['X-Archive-User'] = guest
        assert request(c, 'status')['connection'] is None
        assert c.get(ROOT+'profiles').json() == {'profiles': []}
        for action in ('refresh', 'forget'):
            request(c, action, 409, revision=first['revision'])
        request(c, 'status', 400, owner=admin.user_id)
        second = authorize(c, OTHER, 'bilibili')
        assert second['uid'] == OTHER
        path = app.state.archive_passport.vault.path
        safe(path.read_bytes())
        with closing(sqlite3.connect(path)) as db:
            rows = db.execute('SELECT owner,sealed FROM passports').fetchall()
        assert {row[0] for row in rows} == {admin.user_id, guest}
        assert all(raw.startswith(b'GRANT1\n') and UID.encode() not in raw for _, raw in rows)
        request(c, 'forget', revision=second['revision'])
    with TestClient(create_cloud_app(config, start_scheduler=False), base_url=SITE) as c:
        login(c, admin)
        assert request(c, 'status')['connection'] == first
        assert request(c, 'refresh', revision=first['revision'])['history']['uid'] == UID
        assert c.get(ROOT+'profiles').json() == {'profiles': [], 'passport': {'connection': first, 'reuse': False}}
        request(c, 'forget', revision=first['revision'])
        with closing(sqlite3.connect(path)) as db:
            assert db.execute('SELECT count(*) FROM passports').fetchone()[0] == 0


def test_cloud_revocation_during_refresh_withholds_private_history_and_lost_key_preserves_storage(
        tmp_path, hg, monkeypatch):
    config = cloud_settings(tmp_path)
    app = create_cloud_app(config, start_scheduler=False)
    identity = app.state.identity
    admin = identity.bootstrap_admin(OWNER['username'], OWNER['password'])
    with TestClient(app, base_url=SITE) as c:
        login(c, admin)
        grant = authorize(c)
        vault = app.state.archive_passport.vault
        previous = vault.path.read_bytes()
        with monkeypatch.context() as patch:
            patch.setattr(vault.cipher, 'key_path', tmp_path/'unavailable')
            request(c, 'status', 503)
            request(c, 'forget', 503, revision=grant['revision'])
            assert c.get(ROOT+'profiles').json() == {'profiles': [], 'passport': {'unavailable': True}}
        assert vault.path.read_bytes() == previous and request(c, 'status')['connection'] == grant
        session = identity.authenticate(c.cookies.get('__Host-ga_session'))

        async def revoke(*args, **kwargs):
            identity.revoke(session.principal, session.session_id)
            return {'uid': UID, 'list': [{'name': SECRET}]}

        monkeypatch.setattr(passport, 'arknights_history', revoke)
        request(c, 'refresh', 401, revision=grant['revision'])
        assert c.get(ROOT+'profiles').status_code == 401


def test_a_session_ended_before_binding_cannot_write_a_grant(tmp_path, hg, monkeypatch):
    app = create_cloud_app(cloud_settings(tmp_path), start_scheduler=False)
    identity, service = app.state.identity, app.state.archive_passport
    admin = identity.bootstrap_admin(OWNER['username'], OWNER['password'])
    with TestClient(app, base_url=SITE) as c:
        login(c, admin)
        attempt = start(c)
        request(c, 'poll', attempt=attempt)
        session = identity.authenticate(c.cookies.get('__Host-ga_session'))
        read = routes._body

        async def revoked_while_reading(*args):
            body = await read(*args)
            identity.revoke(session.principal, session.session_id)
            return body

        monkeypatch.setattr(routes, '_body', revoked_while_reading)
        request(c, 'bind', 401, attempt=attempt, uid=UID, channel='official')
        assert service.vault.read(admin.user_id) is None
        assert not service.pending


def test_a_session_ended_during_identification_or_refresh_keeps_nothing_in_memory(tmp_path, hg, monkeypatch):
    app = create_cloud_app(cloud_settings(tmp_path), start_scheduler=False)
    identity, service = app.state.identity, app.state.archive_passport
    admin = identity.bootstrap_admin(OWNER['username'], OWNER['password'])

    def revoke():
        session = identity.authenticate(c.cookies.get('__Host-ga_session'))
        identity.revoke(session.principal, session.session_id)

    async def roles(token):
        revoke()
        return [{'uid': UID, 'channel': 'official', 'display_name': '博士'}]

    async def expired(*args, **kwargs):
        revoke()
        raise passport.ArknightsSyncError('鹰角登录已失效', expired=True)

    with TestClient(app, base_url=SITE) as c:
        login(c, admin)
        grant = authorize(c)
        hg.advance(4)
        attempt = start(c)
        with monkeypatch.context() as patch:
            patch.setattr(passport, 'arknights_roles', roles)
            request(c, 'poll', 401, attempt=attempt)
        assert not service.pending
        login(c, admin)
        monkeypatch.setattr(passport, 'arknights_history', expired)
        request(c, 'refresh', 401, revision=grant['revision'])
        assert service.vault.read(admin.user_id)['revision'] == grant['revision']


async def test_starts_waiting_for_the_publisher_count_towards_the_limit(settings, hg, monkeypatch):
    service = passport.ArchivePassport(settings)
    service.pending = {str(n): {} for n in range(127)}
    release = asyncio.Event()

    async def scan():
        await release.wait()
        return SCAN, 'hypergryph://scan_login?scanId=' + SCAN

    monkeypatch.setattr(service.provider, 'scan_start', scan)
    first = asyncio.create_task(service.handle('first', 's', {'action': 'start'}))
    await asyncio.sleep(0)
    with pytest.raises(passport.HTTPException) as exc:
        await asyncio.wait_for(service.handle('second', 's', {'action': 'start'}), 5)
    assert exc.value.status_code == 429
    release.set()
    assert (await first)['state'] == 'waiting'
    assert len(service.pending) == 128 and not service.starting


def test_shutdown_cancels_timers_and_forgets_unfinished_logins(tmp_path, settings, hg):
    cloud = create_cloud_app(cloud_settings(tmp_path), start_scheduler=False)
    admin = cloud.state.identity.bootstrap_admin(OWNER['username'], OWNER['password'])
    with TestClient(cloud, base_url=SITE) as c:
        login(c, admin)
        start(c)
        assert hg.timers
    assert not hg.timers and not cloud.state.archive_passport.pending
    with local(settings) as c:
        start(c)
        assert hg.timers
    assert not hg.timers and not c.app.state.archive_passport.pending


def test_cloud_paths_do_not_follow_a_later_working_directory(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    service = passport.ArchivePassport(SimpleNamespace(cloud_data_root='data', cloud_credentials_key_path=''), cloud=True)
    assert service.vault.path == tmp_path.resolve() / 'data' / 'draw-credentials.db'


def test_manual_archives_never_become_a_bilibili_source(settings):
    settings.bilibili_sources = {'arknights': '123456'}
    with local(settings) as c:
        assert c.app.state.bilibili is None
