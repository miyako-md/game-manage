"""Synthetic warp links only. Every HTTP request stays in MockTransport."""
import json
import logging

import httpx
import pytest

from game_assistant import star_rail_link as rail


CN_HOST = 'public-operation-hkrpg.mihoyo.com'
OS_HOST = 'public-operation-hkrpg-sg.hoyoverse.com'
API = '/common/hkrpg_gacha_record/api/'
VIEW = '/hkrpg/event/e20211215gacha-v2/index.html'
KEY = 'synthetic%2Bkey%2F%3D'
LINK = f'https://webstatic.mihoyo.com{VIEW}?authkey={KEY}&game_biz=hkrpg_cn'


def row(pool='11', record_id='1683425160001357994', uid='100000001'):
    return {'uid': uid, 'id': record_id, 'time': '2026-12-06 12:00:00',
            'gacha_id': '2015', 'gacha_type': pool, 'item_id': '1001', 'rank_type': '4',
            'name': '三月七', 'item_type': '角色', 'count': '1'}


def page(rows=(), zone=8):
    return httpx.Response(200, json={'retcode': 0, 'data': {
        'region_time_zone': zone, 'list': list(rows), 'extra': 'private'}})


@pytest.fixture
def network(monkeypatch):
    client = httpx.AsyncClient
    calls, delays = [], []

    async def pause(seconds):
        delays.append(seconds)

    def setup(handler):
        def respond(request):
            calls.append(request)
            return handler(request)

        def factory(**options):
            assert options.get('trust_env') is False
            assert not options.get('follow_redirects')
            return client(transport=httpx.MockTransport(respond), **options)

        monkeypatch.setattr(httpx, 'AsyncClient', factory)
        monkeypatch.setattr(rail, 'sleep', pause)
        return calls, delays

    return setup


async def test_iterates_each_family_with_exact_cursor_and_no_secrets_in_data_or_logs(network, caplog):
    caplog.set_level(logging.DEBUG)

    def respond(request):
        args = request.url.params
        if args['gacha_type'] == '11':
            if args['page'] == '1':
                return page(row(record_id=str(1683425160001357994 - index)) for index in range(20))
            return page([{**row(record_id='1683425160001357974'), 'url': 'private', 'authkey': 'private'}])
        if args['gacha_type'] == '22':
            return page([row('22', '1683425160001357973')])
        return page()

    calls, delays = network(respond)
    doc = await rail.load_history(LINK + '&size=1&gacha_type=22&page=7&end_id=123&other=private#/log')
    assert len(calls) == 7
    assert len(delays) == 6 and min(delays) >= .2
    pools = set()
    for request in calls:
        assert request.method == 'GET'
        assert request.url.scheme == 'https' and request.url.host == CN_HOST
        args = request.url.params
        pool = args['gacha_type']
        pools.add(pool)
        action = 'getLdGachaLog' if pool in ('21', '22') else 'getGachaLog'
        assert request.url.path == API + action
        assert args['authkey'] == 'synthetic+key/='
        assert args['size'] == '20'
        assert 'other' not in args
        if args['page'] == '2':
            assert pool == '11' and args['end_id'] == '1683425160001357975'
        else:
            assert args['page'] == '1' and args['end_id'] == '0'
    assert pools == {'1', '2', '11', '12', '21', '22'}
    assert doc['retcode'] == 0
    assert doc['data']['uid'] == '100000001'
    assert doc['data']['region_time_zone'] == 8
    assert len(doc['data']['list']) == 22
    assert row(record_id='1683425160001357974') in doc['data']['list']
    assert 'private' not in json.dumps(doc)
    assert 'synthetic' not in caplog.text + json.dumps(doc)


@pytest.mark.parametrize('base', [
    f'https://gs.hoyoverse.com{VIEW}',
    f'https://{OS_HOST}{API}getLdGachaLog',
    f'https://{OS_HOST}/common/gacha_record/api/getGachaLog',
])
async def test_global_links_are_routed_only_to_current_global_api(network, base):
    def respond(request):
        pool = request.url.params['gacha_type']
        return page([row(pool, uid='600000001')] if pool == '1' else [], zone='-5')
    calls, _ = network(respond)
    doc = await rail.load_history(base + '?authkey=' + KEY + '&game_biz=hkrpg_global&lang=en-us')
    assert doc['data']['region_time_zone'] == -5
    assert doc['data']['uid'] == '600000001'
    assert all(req.url.host == OS_HOST and req.url.path.startswith(API) for req in calls)


@pytest.mark.parametrize('link', [
    'http://webstatic.mihoyo.com' + VIEW + '?authkey=synthetic',
    LINK.replace('.com', '.com.other.test'), LINK.replace('.com', '.com:1234'),
    LINK.replace('https://', 'https://user@'), LINK.replace(VIEW, '/bad'),
    LINK.replace('hkrpg_cn', 'hkrpg_global'), LINK.replace('hkrpg_cn', 'hk4e_cn'),
    LINK + '&authkey=duplicate', LINK + '&auth_appid=another', LINK + '&uid=invalid',
    LINK.split('?')[0], LINK + '\n', LINK + 'x' * 8192, '', None,
])
async def test_bad_links_rejected_before_connecting(network, link):
    calls, _ = network(lambda req: pytest.fail('unexpected HTTP request'))
    with pytest.raises(ValueError) as error:
        await rail.load_history(link)
    assert not calls and 'synthetic' not in str(error.value)


@pytest.mark.parametrize('problem', ['redirect', 'timeout', 'expired', 'too_large', 'invalid_json',
                                      'missing_data', 'empty', 'wrong_pool', 'many', 'invalid_id'])
async def test_failures_are_redacted_and_do_not_return_partial_results(network, problem, caplog):
    caplog.set_level(logging.DEBUG)

    def respond(request):
        if problem == 'redirect':
            return httpx.Response(302, headers={'location': 'https://private.example/'})
        if problem == 'timeout':
            raise httpx.ReadTimeout('private ' + str(request.url))
        if problem == 'expired':
            return httpx.Response(200, json={'retcode': -101, 'message': 'private'})
        if problem == 'too_large':
            return httpx.Response(200, content=b' ' * 1048576 + b'{"retcode":0,"data":{"list":[]}}')
        if problem == 'invalid_json':
            return httpx.Response(200, content=b'private')
        if problem == 'missing_data':
            return httpx.Response(200, json={'retcode': 0, 'data': {}})
        if problem == 'invalid_id':
            return page([row(request.url.params['gacha_type'], 'private')])
        if problem == 'many':
            return page([row(request.url.params['gacha_type'], str(i)) for i in range(21)])
        return page([row('999')] if problem == 'wrong_pool' else [])

    calls, _ = network(respond)
    with pytest.raises(ValueError) as error:
        await rail.load_history(LINK)
    assert len(calls) == (6 if problem == 'empty' else 1)
    message = caplog.text + str(error.value)
    assert not any(value in message for value in ['private', 'synthetic', 'authkey'])


@pytest.mark.parametrize('mismatch', ['uid', 'zone', 'declared_uid', 'same_page_uid'])
async def test_account_or_server_changes_abort_entire_import(network, mismatch):
    def respond(request):
        pool = request.url.params['gacha_type']
        if len(calls) == 1:
            return page([row(pool), row(pool, '1', '222')]) if mismatch == 'same_page_uid' else page([row(pool)])
        if mismatch == 'zone':
            return page([row(pool, '1')], zone=-5)
        return page([row(pool, '2', '333')])

    calls, _ = network(respond)
    with pytest.raises(ValueError, match='UID|角色|时区'):
        await rail.load_history(LINK + ('&uid=222' if mismatch == 'declared_uid' else ''))
    assert len(calls) == (1 if mismatch in {'declared_uid', 'same_page_uid'} else 2)


async def test_stuck_cursor_never_loops_or_returns_duplicates(network):
    def respond(request):
        return page(row(request.url.params['gacha_type'], str(i)) for i in range(100, 80, -1))
    calls, _ = network(respond)
    with pytest.raises(ValueError, match='重复|分页'):
        await rail.load_history(LINK)
    assert len(calls) == 2


@pytest.mark.parametrize('bad', ['last_page', 'inside_page', 'empty_uid', 'empty_zone'])
async def test_short_and_empty_pages_cannot_hide_a_cursor_or_account_change(network,bad):
    def respond(request):
        pool=request.url.params['gacha_type']
        if bad=='inside_page':
            return page([row(pool,'100'),row(pool,'102')])
        if len(calls)==1:
            return page(row(pool,str(i)) for i in range(100,80,-1))
        if bad=='last_page':
            return page([row(pool,'120')])
        if bad=='empty_zone':
            return page([],zone=-5)
        return httpx.Response(200,json={'retcode':0,'data':{'list':[],'uid':'222'}})
    calls,_ = network(respond)
    with pytest.raises(ValueError,match='UID|角色|时区|分页'):
        await rail.load_history(LINK)
    assert len(calls)==(1 if bad=='inside_page' else 2)


@pytest.mark.parametrize('zone', [8, -5])
@pytest.mark.parametrize('blank', [
    {'region': '', 'region_time_zone': 0}, {'region_time_zone': 0}, {'uid': ''},
    {'uid': '', 'region': '', 'region_time_zone': '0'},
])
async def test_zero_values_on_empty_pools_do_not_describe_another_account(network, zone, blank):
    def respond(request):
        pool = request.url.params['gacha_type']
        if pool == '11':
            return page([row(pool)], zone=zone)
        return httpx.Response(200, json={'retcode': 0, 'data': {'list': [], **blank}})
    calls, _ = network(respond)
    data = (await rail.load_history(LINK))['data']
    assert len(calls) == 6 and len(data['list']) == 1
    assert (data['uid'], data['region_time_zone']) == ('100000001', zone)


@pytest.mark.parametrize('data', [
    {'list': [], 'region': 'prod_official_eur', 'region_time_zone': 0}, {'list': [], 'region_time_zone': 1},
    {'list': [], 'uid': '222'}, {'list': [row('2')], 'region_time_zone': 0},
    {'list': [row('2')], 'region_time_zone': 8, 'uid': ''},
])
async def test_only_blank_metadata_on_empty_pages_is_ignored(network, data):
    network(lambda request: page([row('1')]) if request.url.params['gacha_type'] == '1'
            else httpx.Response(200, json={'retcode': 0, 'data': data}))
    with pytest.raises(ValueError, match='UID|时区'):
        await rail.load_history(LINK)


async def test_query_accepts_literal_base64_plus_but_never_replays_cookies(network):
    def respond(request):
        assert 'cookie' not in request.headers
        assert request.url.params['authkey'] == 'synthetic+key/='
        pool = request.url.params['gacha_type']
        result = page([row(pool)] if pool == '11' else [])
        result.headers['set-cookie'] = 'session=private; Path=/'
        return result
    network(respond)
    doc = await rail.load_history(LINK.replace('%2B', '+'))
    assert len(doc['data']['list']) == 1


@pytest.mark.parametrize('name', ['token: private', 'authkey = private', 'app://private', 'synthetic+key/='])
async def test_reflected_secret_in_display_field_is_redacted(network, name, caplog):
    caplog.set_level(logging.DEBUG)
    network(lambda req: page([{**row(req.url.params['gacha_type']), 'name': name}]))
    with pytest.raises(ValueError) as error:
        await rail.load_history(LINK)
    assert 'private' not in str(error.value) + caplog.text
    assert 'synthetic' not in str(error.value) + caplog.text


@pytest.mark.parametrize('limit', ['pages', 'bytes'])
async def test_limits_apply_across_pools_and_pages(network, monkeypatch, limit):
    if limit == 'pages':
        monkeypatch.setattr(rail, '_PAGE_LIMIT', 2)
    else:
        monkeypatch.setattr(rail, '_MAX_TOTAL', 100)
    calls, _ = network(lambda req: page([]))
    with pytest.raises(ValueError, match='限制'):
        await rail.load_history(LINK)
    assert len(calls) == 2
