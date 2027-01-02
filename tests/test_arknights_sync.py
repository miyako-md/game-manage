"""Only synthetic accounts. All official HTTP traffic is replaced by MockTransport."""
import asyncio
import json
import logging

import httpx
import pytest

from game_assistant import arknights_sync as ak


ACCOUNT, GRANT, ROLE, COOKIE = 'sample-passport', 'sample-grant+/=', 'sample-role', 'sample-cookie'
UID, OTHER = '12345678901234567890', '88998899'
OFFICIAL = {'uid': UID, 'channelMasterId': '1', 'isOfficial': True, 'nickName': '博士'}
BILI = {'uid': OTHER, 'isOfficial': False, 'channelName': 'bilibili服', 'nickName': '博士二号'}
AUTH = 'https://as.hypergryph.com/user/oauth2/v2/grant'
BIND = 'https://binding-api-account-prod.hypergryph.com/account/binding/v1/'
LIST, U8 = BIND + 'binding_list', BIND + 'u8_token_by_uid'
BASE = 'https://ak.hypergryph.com/user/api/'
LOGIN, INFO = BASE + 'role/login', BASE + 'role/info'
CATE, HISTORY = BASE + 'inquiry/gacha/cate', BASE + 'inquiry/gacha/history'
T = 1767225600345


def ok(data, key='code', **kwargs):
    return httpx.Response(200, json={key: 0, 'data': data, 'msg': 'sample-private'}, **kwargs)


def bindings(*entries):
    return ok({'list': [
        {'appCode': 'endfield', 'bindingList': [{**OFFICIAL, 'uid': '909090'}]},
        {'appCode': 'arknights', 'bindingList': list(entries)},
    ]}, 'status')


def draw(pos=0, ts=T, **changes):
    return {'poolId': 'NORM_01', 'poolName': '常驻标准寻访', 'charId': 'char_001',
            'charName': '芬', 'rarity': 2, 'isNew': False, 'gachaTs': str(ts), 'pos': pos, **changes}


def page(rows, more=False, **changes):
    return ok({'list': list(rows), 'hasMore': more, **changes})


@pytest.fixture
def api(monkeypatch):
    """One fake host set, optionally overriding any stage with a response or handler."""
    real_client = httpx.AsyncClient
    calls, delays = [], []
    routes = {
        AUTH: ok({'token': GRANT}, 'status'), LIST: bindings(OFFICIAL, BILI),
        U8: ok({'token': ROLE}, 'status'),
        LOGIN: ok({}, headers={'Set-Cookie': f'ak-user-center={COOKIE}; Path=/; Secure; HttpOnly'}),
        INFO: ok({'uid': UID, 'channelId': 1, 'name': '博士'}),
        CATE: ok([{'id': 'normal'}]), HISTORY: page([draw()]),
    }

    def respond(request):
        calls.append(request)
        route = routes[str(request.url).split('?')[0]]
        return route(request) if callable(route) else route

    def factory(**kwargs):
        assert kwargs['trust_env'] is False and kwargs['follow_redirects'] is False
        return real_client(transport=httpx.MockTransport(respond), **kwargs)

    async def pause(delay):
        delays.append(delay)

    monkeypatch.setattr(httpx, 'AsyncClient', factory)
    monkeypatch.setattr(ak, 'sleep', pause)
    return routes, calls, delays


def clean(value):
    for private in (ACCOUNT, GRANT, 'sample-grant', ROLE, COOKIE, 'sample-private'):
        assert private not in str(value)


async def test_roles_use_only_passport_authorization_and_eligible_arknights_bindings(api, caplog):
    routes, calls, _ = api
    caplog.set_level(logging.DEBUG)
    routes[LIST] = bindings(OFFICIAL, BILI, {**OFFICIAL, 'uid': '12', 'isDeleted': True},
                            {**OFFICIAL, 'uid': '13', 'isBanned': True},
                            {**OFFICIAL, 'uid': '14', 'channelMasterId': 2}, {'uid': '42'},
                            {**OFFICIAL, 'uid': '15', 'nickName': 'cookie=sample-private'})
    roles = await ak.arknights_roles(ACCOUNT)
    assert roles == [{'uid': UID, 'channel': 'official', 'display_name': '博士'},
                     {'uid': OTHER, 'channel': 'bilibili', 'display_name': '博士二号'},
                     {'uid': '15', 'channel': 'official', 'display_name': '15'}]
    assert len(calls) == 2
    assert calls[0].method == 'POST'
    assert json.loads(calls[0].content) == {'token': ACCOUNT, 'appCode': 'be36d44aa36bfb5b', 'type': 1}
    assert calls[1].method == 'GET'
    assert dict(calls[1].url.params) == {'token': GRANT, 'appCode': 'arknights'}
    clean(caplog.text)
    routes[LIST] = bindings()
    assert await ak.arknights_roles(ACCOUNT) == []


async def test_every_category_cursor_and_overlapping_ten_pull_without_credential_leaks(api, caplog):
    routes, calls, delays = api
    caplog.set_level(logging.DEBUG)
    routes[CATE] = ok([{'id': 'normal'}, {'id': 'classic'}, {'id': 'MH_02', 'name': '限定寻访\n联动'}])
    queries = []

    def history(request):
        query = dict(request.url.params)
        queries.append(query)
        if query['category'] == 'normal':
            if 'pos' not in query:
                return page([draw(i, extra=ACCOUNT) for i in range(9, 3, -1)], True)
            return page([draw(i) for i in range(4, -1, -1)])
        if query['category'] == 'classic':
            return page([])
        return page([draw(ts=T-1, rarity=5, isNew=True, poolId='MH_02', ignored=COOKIE)])

    routes[HISTORY] = history
    result = await ak.arknights_history(ACCOUNT, UID, 'official')
    assert result['uid'] == UID and set(result) == {'uid', 'list'}
    assert result['list'][:10] == [{**draw(i), 'category': 'normal'} for i in reversed(range(10))]
    assert result['list'][10:] == [{**draw(ts=T-1, rarity=5, isNew=True, poolId='MH_02'), 'category': 'MH_02'}]
    first = {'uid': UID, 'category': 'normal', 'size': '10'}
    assert queries == [first, {**first, 'gachaTs': str(T), 'pos': '4'},
                       {**first, 'category': 'classic'}, {**first, 'category': 'MH_02'}]
    assert len(delays) >= len(queries)-1 and all(delay > 0 for delay in delays)
    assert json.loads(calls[2].content) == {'token': GRANT, 'uid': UID}
    tracking = {'source_from': '', 'share_type': '', 'share_by': ''}
    assert json.loads(calls[3].content) == {'token': ROLE, **tracking}
    assert dict(calls[4].url.params) == tracking
    assert dict(calls[5].url.params) == {'uid': UID}
    for request in calls[:4]:
        assert 'x-role-token' not in request.headers and 'x-account-token' not in request.headers
    for request in calls[4:]:
        assert request.headers['x-role-token'] == ROLE
        assert request.headers['cookie'] == 'ak-user-center=' + COOKIE
        clean(request.url)
    for request in calls[5:]:
        assert request.headers['x-account-token'] == ACCOUNT
    clean(result)
    clean(caplog.text)


async def test_bilibili_must_be_bound_and_match_role_info_cookie_can_arrive_on_role_info(api):
    routes, calls, _ = api
    routes[LOGIN] = ok({})
    routes[INFO] = ok({'uid': OTHER, 'channelId': '2'},
                      headers={'Set-Cookie': f'ak-user-center={COOKIE}; Path=/user; Secure'})
    result = await ak.arknights_history(ACCOUNT, OTHER)
    assert result['uid'] == OTHER
    assert json.loads(calls[2].content)['uid'] == OTHER
    assert calls[-1].headers['cookie'] == 'ak-user-center=' + COOKIE


async def test_only_an_active_role_cookie_scoped_to_the_inquiry_path_allows_history(api):
    routes, calls, _ = api
    routes[LOGIN] = ok({}, headers={'Set-Cookie': f'ak-user-center={COOKIE}; Path=/user/api/role; Secure'})
    with pytest.raises(ak.ArknightsSyncError) as error:
        await ak.arknights_history(ACCOUNT, UID)
    assert not error.value.expired
    assert len(calls) == 5


async def test_cookie_flags_cannot_hide_real_pool_identifiers(api):
    routes, _, _ = api
    routes[INFO] = ok({'uid': UID, 'channelId': 1}, headers={'Set-Cookie': 'site_flag=1; Path=/; Secure'})
    assert (await ak.arknights_history(ACCOUNT, UID))['list'][0]['poolId'] == 'NORM_01'


async def test_conflicting_bindings_do_not_get_a_role_grant(api):
    routes, calls, _ = api
    routes[LIST] = bindings(OFFICIAL, {**BILI, 'uid': UID})
    with pytest.raises(ak.ArknightsSyncError, match='渠道'):
        await ak.arknights_history(ACCOUNT, UID, 'official')
    assert len(calls) == 2


async def test_security_challenge_is_not_retried_or_treated_as_revocation(api):
    routes, calls, _ = api
    routes[AUTH] = httpx.Response(200, json={'status': 4, 'msg': '请完成安全验证 sample-private'})
    with pytest.raises(ak.ArknightsSyncError, match='安全验证') as error:
        await ak.arknights_roles(ACCOUNT)
    assert len(calls) == 1 and not error.value.expired
    clean(error.value)


async def test_duplicate_categories_are_requested_once_and_new_queries_have_no_stale_cookies(api):
    routes, calls, _ = api
    routes[CATE] = ok([{'id': 'normal'}, {'id': 'normal'}])
    await ak.arknights_history(ACCOUNT, UID)
    await ak.arknights_history(ACCOUNT, UID)
    assert len(calls) == 14
    for request in calls[7:11]:
        assert 'cookie' not in request.headers


@pytest.mark.parametrize(('uid', 'channel', 'count'), [
    ('not-numeric', '', 0), (UID, 'other', 0), ('99', '', 2), (UID, 'bilibili', 2),
])
async def test_unknown_or_unbound_selection_never_requests_a_role_grant(api, uid, channel, count):
    _, calls, _ = api
    with pytest.raises(ak.ArknightsSyncError, match='UID|角色|渠道'):
        await ak.arknights_history(ACCOUNT, uid, channel)
    assert len(calls) == count


@pytest.mark.parametrize(('endpoint', 'response', 'expired'), [
    (AUTH, httpx.Response(401), True),
    (AUTH, httpx.Response(403), False),
    (LIST, httpx.Response(401), False),
    (HISTORY, httpx.Response(403), False),
    (AUTH, httpx.Response(200, json={'status': 4, 'msg': '授权已失效 sample-private'}), True),
    (LIST, httpx.Response(200, json={'status': 8, 'msg': 'sample-private'}), False),
    (U8, httpx.Response(429), False),
    (LOGIN, httpx.Response(200, json={'code': 1001, 'msg': 'sample-private'}), False),
    (LOGIN, ok({}), False),
    (INFO, ok({'uid': OTHER, 'channelId': 1}), False),
    (INFO, ok({'uid': UID, 'channelId': 2}), False),
    (CATE, httpx.Response(200, json={'reason': 'UN_LOGIN', 'message': ACCOUNT}), False),
    (HISTORY, httpx.Response(200, json={'reason': 'MissingCookie', 'message': COOKIE}), False),
    (HISTORY, httpx.Response(200, json={'code': 99, 'message': '临时授权已过期'}), False),
    (HISTORY, httpx.Response(200, text='<html>sample-private</html>'), False),
    (HISTORY, httpx.Response(307, headers={'Location': 'https://example.invalid/sample-private'}), False),
    (CATE, ok([{'id': 'https://example.invalid/'}]), False),
    (HISTORY, page([], more=True), False), (HISTORY, page([]), False),
    (HISTORY, page([draw()], uid=OTHER), False),
    (HISTORY, page([draw(uid=OTHER)]), False),
    (HISTORY, page([draw(category='classic')]), False),
    (HISTORY, page([draw(), draw(charName='翎羽')]), False),
    (HISTORY, page([draw(), draw(ts=T+1)]), False),
    (HISTORY, page([draw()], more='false'), False),
    (HISTORY, page([draw(ts=T-i) for i in range(11)]), False),
])
async def test_fail_closed_on_expiry_identity_changes_and_invalid_pages(api, caplog, endpoint, response, expired):
    routes, calls, _ = api
    caplog.set_level(logging.DEBUG)
    routes[endpoint] = response
    with pytest.raises(ak.ArknightsSyncError) as error:
        await ak.arknights_history(ACCOUNT, UID)
    assert error.value.expired is expired
    assert all(request.url.host.endswith('.hypergryph.com') for request in calls)
    clean(str(error.value) + caplog.text)


@pytest.mark.parametrize('change', [
    {'rarity': True}, {'rarity': 6}, {'isNew': 'false'}, {'pos': -1}, {'pos': 10},
    {'gachaTs': '0'}, {'charName': ''}, {'poolName': 'cookie=sample-private'}, {'charName': ROLE},
    {'charId': COOKIE}, {'poolId': GRANT}, {'poolName': ACCOUNT}, {'charName': 'https://example.invalid'},
])
async def test_row_whitelist_also_validates_the_values(api, change):
    routes, _, _ = api
    routes[HISTORY] = page([draw(**change)])
    with pytest.raises(ak.ArknightsSyncError) as error:
        await ak.arknights_history(ACCOUNT, UID)
    clean(error.value)


async def test_no_partial_result_on_repeated_cursor_or_late_timeout(api):
    routes, calls, _ = api
    routes[HISTORY] = lambda _: page([draw()], True)
    with pytest.raises(ak.ArknightsSyncError, match='分页|重复'):
        await ak.arknights_history(ACCOUNT, UID)
    assert len(calls) == 8

    def fail(request):
        if 'gachaTs' in request.url.params:
            raise httpx.ReadTimeout(ROLE)
        return page([draw()], True)

    routes[HISTORY] = fail
    with pytest.raises(ak.ArknightsSyncError, match='超时') as error:
        await ak.arknights_history(ACCOUNT, UID)
    clean(error.value)


@pytest.mark.parametrize(('key', 'value'), [('_PAGE_LIMIT', 1), ('_MAX_RESPONSE', 20), ('_MAX_TOTAL', 100)])
async def test_pagination_and_response_limits(api, monkeypatch, key, value):
    routes, _, _ = api
    routes[HISTORY] = lambda _: page([draw()], True)
    monkeypatch.setattr(ak, key, value)
    with pytest.raises(ak.ArknightsSyncError, match='超出|上限'):
        await ak.arknights_history(ACCOUNT, UID)


async def test_too_many_categories_stop_before_requesting_any_history(api, monkeypatch):
    routes, calls, _ = api
    routes[CATE] = ok([{'id': 'normal'}, {'id': 'classic'}])
    monkeypatch.setattr(ak, '_PAGE_LIMIT', 1)
    with pytest.raises(ak.ArknightsSyncError, match='超出|上限'):
        await ak.arknights_history(ACCOUNT, UID)
    assert len(calls) == 6


async def test_cancelled_requests_do_not_return_a_partial_result(api):
    routes, _, _ = api

    def cancel(_):
        raise asyncio.CancelledError

    routes[HISTORY] = cancel
    with pytest.raises(asyncio.CancelledError):
        await ak.arknights_history(ACCOUNT, UID)
