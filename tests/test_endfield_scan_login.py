"""Signing in to the Hypergryph passport with a QR code: the protocol, and what may not reach a log."""
import logging

import httpx
import pytest
import respx

from game_assistant.adapters.endfield import endpoints
from game_assistant.auth.providers import AuthError, EndfieldLoginProvider, NoGameRole

SCAN, URL = 'SCANID00' * 4, 'hypergryph://scan_login?scanId=' + 'SCANID00' * 4


def answer(data=None, status=0, code=200):
    return httpx.Response(code, json={'status': status, 'msg': 'x', 'data': data})


def binding(*channels):
    return {'list': [{'appCode': 'endfield', 'bindingList': [
        {'uid': f'uid-{name}', 'channelMasterId': {'official': 1, 'bilibili': 2}[name], 'channelName': {'official': '官服', 'bilibili': 'bilibili服'}[name], 'isOfficial': name == 'official',
         'roles': [{'roleId': f'role-{name}', 'serverId': '1', 'nickName': '示例管理员', 'isDefault': True}]} for name in channels]}]}


@respx.mock
async def test_a_code_is_asked_for_and_checked():
    route = respx.post(endpoints.GEN_SCAN_LOGIN).mock(return_value=answer({'scanId': SCAN, 'scanUrl': URL, 'enableScanAppList': []}))
    assert await EndfieldLoginProvider().scan_start() == (SCAN, URL)
    assert route.calls.last.request.read() == b'{"appCode":"4ca99fa6b56cc2ba"}'
    for data in ({'scanId': SCAN}, {'scanId': SCAN, 'scanUrl': 'https://evil.invalid/?scanId=x'}, {'scanId': '../x', 'scanUrl': URL}, None, {'scanId': SCAN, 'scanUrl': URL + '\nx'}):
        route.mock(return_value=answer(data))
        with pytest.raises(AuthError):
            await EndfieldLoginProvider().scan_start()


@pytest.mark.parametrize('status,state', [(100, 'waiting'), (101, 'scanned'), (102, 'expired'), (103, 'scanned'), (999, 'scanned')])
@respx.mock
async def test_only_known_codes_mean_more_than_not_finished(status, state):
    respx.get(endpoints.SCAN_STATUS, params={'scanId': SCAN}).mock(return_value=answer(status=status))
    assert await EndfieldLoginProvider().scan_state(SCAN) == (state, '')


@respx.mock
async def test_trouble_is_not_a_state():
    route = respx.get(endpoints.SCAN_STATUS)
    for reply in (httpx.Response(500), httpx.Response(429), httpx.Response(403), httpx.Response(200, text='x'), answer({})):
        route.mock(return_value=reply)
        with pytest.raises(AuthError) as error:
            await EndfieldLoginProvider().scan_state(SCAN)
        assert error.value.code != 401
    route.mock(side_effect=httpx.ConnectTimeout('x'))
    with pytest.raises(AuthError):
        await EndfieldLoginProvider().scan_state(SCAN)


@respx.mock
async def test_a_refused_exchange_needs_a_new_scan_and_a_failed_one_does_not():
    route = respx.post(endpoints.TOKEN_BY_SCAN_CODE).mock(return_value=answer(status=5))
    with pytest.raises(AuthError) as refused:
        await EndfieldLoginProvider().scan_token('CODE')
    route.mock(return_value=httpx.Response(502))
    with pytest.raises(AuthError) as failed:
        await EndfieldLoginProvider().scan_token('CODE')
    assert (refused.value.code, failed.value.code) == (401, 502)


@pytest.mark.parametrize('have,ask,found', [(('official', 'bilibili'), ('official', 'bilibili'), 'official'), (('bilibili',), ('official', 'bilibili'), 'bilibili'),
                                           (('official', 'bilibili'), ('bilibili',), 'bilibili'), (('official',), ('bilibili',), None), ((), ('official', 'bilibili'), None)])
@respx.mock
async def test_the_character_comes_from_the_first_channel_that_has_one(have, ask, found):
    respx.post(endpoints.OAUTH_GRANT).mock(return_value=answer({'token': 'GRANT'}))
    route = respx.get(endpoints.BINDING_LIST).mock(return_value=answer(binding(*have)))
    if found is None:
        with pytest.raises(NoGameRole):
            await EndfieldLoginProvider().passport('TOKEN', ask)
    else:
        saved = await EndfieldLoginProvider().passport('TOKEN', ask)
        assert (saved['channel'], saved['uid'], saved['nickname'], saved['hg_token']) == (found, f'uid-{found}', '示例管理员', 'TOKEN')
    assert route.call_count == 1


@respx.mock
async def test_no_address_with_a_secret_reaches_a_log(caplog):
    caplog.set_level(logging.DEBUG)
    respx.get(endpoints.SCAN_STATUS).mock(return_value=answer({'scanCode': 'EXCHANGE'}))
    respx.post(endpoints.OAUTH_GRANT).mock(return_value=answer({'token': 'GRANTSECRET'}))
    respx.get(endpoints.BINDING_LIST).mock(return_value=answer(binding('official')))
    await EndfieldLoginProvider().scan_state(SCAN)
    await EndfieldLoginProvider().passport('PASSPORT', ('official',))
    assert not any(secret in caplog.text for secret in (SCAN, 'EXCHANGE', 'GRANTSECRET', 'PASSPORT'))
    # Only these requests are silent.
    respx.get('https://public.example/').mock(return_value=httpx.Response(200))
    async with httpx.AsyncClient() as client:
        await client.get('https://public.example/')
    assert 'public.example' in caplog.text
