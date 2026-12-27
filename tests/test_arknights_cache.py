"""Warm reads still go through the mocked passport, role, category and live page endpoints."""
import asyncio
from types import SimpleNamespace

import httpx
import pytest

from game_assistant import arknights_sync as ak
from tests.test_arknights_sync import (
    ACCOUNT, AUTH, BILI, CATE, HISTORY, INFO, LIST, LOGIN, OFFICIAL, OTHER, T, U8, UID,
    api, bindings, clean, draw, ok, page,
)


HOUR = 3600 * 1000
DAY = 24 * HOUR


def older(n=31):
    return [draw(ts=T-i*1000) for i in range(n)]


@pytest.fixture
def site(api, monkeypatch):
    routes, calls, _ = api
    site = SimpleNamespace(now=T + DAY, data={'normal': older()}, cache=ak.HistoryCache(),
                           routes=routes, calls=calls, pages=[])
    monkeypatch.setattr(ak, 'time', lambda: site.now / 1000)
    routes[CATE] = lambda _: ok([{'id': name} for name in site.data])

    def history(request):
        query = request.url.params
        category = query['category']
        site.pages.append(category)
        rows = site.data[category]
        start = 0
        if 'pos' in query:
            start = 1 + next(i for i, row in enumerate(rows)
                             if (row['gachaTs'], row['pos']) == (query['gachaTs'], int(query['pos'])))
        return page(rows[start:start+10], start + 10 < len(rows))

    routes[HISTORY] = history
    return site


async def read(site, *, owner='one', uid=UID, channel='official', revision='v1'):
    site.pages.clear()
    site.calls.clear()
    return await ak.arknights_history(ACCOUNT, uid, channel, cache=site.cache, owner=owner, revision=revision)


async def test_full_live_authorization_and_cursor_overlap_reuse_only_an_exact_old_suffix(site):
    original = [draw(i) for i in reversed(range(10))] + older()[1:]
    site.data['normal'] = original
    first = await read(site)
    assert len(site.pages) == 4
    first['list'][-1]['charName'] = 'caller modification'
    site.data['normal'] = [draw(ts=site.now, charName='翎羽')] + original
    second = await read(site)
    assert [str(call.url).split('?')[0] for call in site.calls[:6]] == [AUTH, LIST, U8, LOGIN, INFO, CATE]
    assert len(site.pages) == 2
    assert second == {'uid': UID, 'list': [dict(row, category='normal') for row in site.data['normal']]}
    assert [row['pos'] for row in second['list'][1:11]] == list(reversed(range(10)))
    clean(second)
    clean(vars(site.cache))


@pytest.mark.parametrize(('minutes_old', 'delay'), [(0, 100), (100, 140.5)])
async def test_refresh_must_read_all_recent_pages_and_cannot_skip_delayed_draws(site, minutes_old, delay):
    recent = [draw(ts=site.now-(minutes_old+i)*60000) for i in range(30)]
    site.data['normal'] = recent + older()
    await read(site)
    site.now += 25*60000
    late = draw(ts=site.now-int(delay*60000), charName='翎羽')
    site.data['normal'] = sorted(recent + [late] + older(), key=lambda row: row['gachaTs'], reverse=True)
    doc = await read(site)
    assert 4 <= len(site.pages) < 7
    assert doc['list'] == [dict(row, category='normal') for row in site.data['normal']]


async def test_matching_timestamp_alone_does_not_prove_a_complete_ten_pull(site):
    site.data['normal'] = [draw(i) for i in reversed(range(10))] + older()[1:]
    await read(site)
    site.data['normal'].insert(0, draw(ts=site.now))
    site.data['normal'][10]['charName'] = '最后位置已修正'
    site.data['normal'][-1]['charName'] = '另一条修正'
    result = await read(site)
    assert len(site.pages) == 5
    assert result['list'][-1]['charName'] == '另一条修正'


async def test_never_stop_within_a_second_even_when_the_milliseconds_differ(site):
    site.data['normal'][10] = draw(ts=T-9100)
    await read(site)
    site.data['normal'][10]['charName'] = '同秒另一抽已修正'
    doc = await read(site)
    assert len(site.pages) == 4
    assert doc['list'][10]['charName'] == '同秒另一抽已修正'


@pytest.mark.parametrize('change', ['name', 'missing', 'inserted', 'category', 'retention', 'recent_only'])
async def test_unproven_old_boundary_or_retention_change_falls_back_to_live_pages(site, change):
    await read(site)
    rows = site.data['normal']
    if change == 'name':
        rows[3]['poolName'] = '官网已修正'
    elif change == 'missing':
        rows.pop(3)
    elif change == 'inserted':
        rows.insert(2, draw(ts=T-1500))
    elif change == 'category':
        site.data = {'classic': rows}
    elif change == 'retention':
        site.now = T + 90 * DAY - 31000
        await read(site, revision='baseline')
        site.now += 20000
        del rows[11:]
    else:
        site.data['normal'] = rows = [draw(ts=site.now-i*1000) for i in range(32)]
    rows[-1]['charName'] = '官网尾部'
    doc = await read(site, revision='baseline' if change == 'retention' else 'v1')
    assert len(site.pages) == (len(rows)+9)//10
    assert doc['list'] == [dict(row, category=next(iter(site.data))) for row in rows]


async def test_empty_and_removed_categories_are_never_resurrected(site):
    site.data['classic'] = [draw(ts=T-DAY)]
    await read(site)
    site.data['classic'] = []
    assert all(row['category'] == 'normal' for row in (await read(site))['list'])
    assert 'classic' in site.pages
    site.data = {'classic': []}
    with pytest.raises(ak.ArknightsSyncError, match='未返回'):
        await read(site)
    assert site.pages == ['classic']


async def test_live_empty_category_invalidates_its_stale_suffix_even_if_other_pool_was_reused(site):
    site.data['classic'] = [draw(ts=T-DAY-i*1000) for i in range(31)]
    await read(site)
    old = site.data['classic']
    site.data['classic'] = []
    await read(site)
    assert site.pages == ['normal', 'classic']
    site.data['classic'] = old[:12]
    doc = await read(site)
    assert len([row for row in doc['list'] if row['category'] == 'classic']) == 12


async def test_an_empty_response_cannot_reappear_later_as_a_cached_tail(site):
    await read(site)
    site.data['normal'] = []
    with pytest.raises(ak.ArknightsSyncError, match='未返回'):
        await read(site)
    site.data['normal'] = older(12)
    assert len((await read(site))['list']) == 12


async def test_interrupted_scan_after_a_live_deletion_cannot_revive_old_rows(site):
    site.data['classic'] = [draw(ts=T-DAY)]
    await read(site)
    site.data['normal'] = []
    site.data['classic'][0]['rarity'] = 6
    with pytest.raises(ak.ArknightsSyncError):
        await read(site)
    site.data['normal'] = older(12)
    site.data['classic'][0]['rarity'] = 5
    assert len((await read(site))['list']) == 13


async def test_cancelled_refresh_neither_returns_partial_data_nor_keeps_a_stale_tail(site):
    await read(site)
    handler = site.routes[HISTORY]

    def cancel(_):
        raise asyncio.CancelledError

    site.routes[HISTORY] = cancel
    with pytest.raises(asyncio.CancelledError):
        await read(site)
    site.routes[HISTORY] = handler
    await read(site)
    assert len(site.pages) == 4


async def test_unchanged_cached_pages_strip_unknown_private_fields_and_expire_mid_read(site):
    site.data['normal'][-1]['ignored'] = {'passport': ACCOUNT}
    await read(site)
    clean(site.cache._entries['one'].payload)
    handler = site.routes[HISTORY]

    def expire(request):
        if not site.pages:
            site.now += 31 * 60000
        return handler(request)

    site.routes[HISTORY] = expire
    clean(await read(site))
    assert len(site.pages) == 4


async def test_cached_rows_obey_current_login_redaction_and_total_result_limits(site, monkeypatch):
    monkeypatch.setattr(ak, '_PAGE_LIMIT', 4)
    site.data = {'normal': older(21), 'classic': [draw(ts=T-DAY)]}
    site.data['normal'][-1]['charName'] = 'new-role-secret'
    await read(site)
    site.routes[U8] = ok({'token': 'new-role-secret'}, 'status')
    site.data['normal'][-1]['charName'] = '翎羽'
    assert 'new-role-secret' not in str(await read(site))
    site.data['classic'] = [draw(ts=T-DAY-i*1000) for i in range(20)]
    with pytest.raises(ak.ArknightsSyncError, match='上限'):
        await read(site)


async def test_no_rolling_extension_scope_reuse_or_unscoped_caching(site):
    await read(site)
    site.now += 29 * 60000
    await read(site)
    assert len(site.pages) == 1
    site.now += 60000
    for scope in ({}, {'owner': 'two'}, {'revision': 'v2'}, {'owner': ''}, {'revision': ''}):
        await read(site, **scope)
        assert len(site.pages) == 4
    site.routes[INFO] = ok({'uid': OTHER, 'channelId': 2})
    await read(site, uid=OTHER, channel='bilibili', revision='v2')
    assert len(site.pages) == 4


async def test_binding_checks_isolate_changed_uid_or_changed_channel_independently(site):
    await read(site)
    site.routes[LIST] = bindings({**OFFICIAL, 'uid': OTHER})
    site.routes[INFO] = ok({'uid': OTHER, 'channelId': 1})
    await read(site, uid=OTHER)
    assert len(site.pages) == 4
    site.routes[LIST] = bindings(BILI)
    site.routes[INFO] = ok({'uid': OTHER, 'channelId': 2})
    await read(site, uid=OTHER, channel='')
    assert len(site.pages) == 4
    await read(site, uid=OTHER, channel='bilibili')
    assert len(site.pages) == 1
    site.cache.discard('one')
    await read(site, uid=OTHER, channel='bilibili')
    assert len(site.pages) == 4


async def test_idle_timer_discards_the_payload_without_needing_another_request(site, monkeypatch):
    monkeypatch.setattr(ak, '_CACHE_TTL', .02)
    await read(site)
    assert len(site.cache._entries) == 1
    await asyncio.sleep(.08)
    assert not site.cache._entries


async def test_no_cache_response_on_authorization_failure_empty_live_page_or_discard_while_reading(site):
    await read(site)
    site.routes[INFO] = ok({'uid': OTHER, 'channelId': 1})
    with pytest.raises(ak.ArknightsSyncError, match='角色'):
        await read(site)
    assert not site.pages
    site.routes[INFO] = ok({'uid': UID, 'channelId': 1})
    handler = site.routes[HISTORY]
    site.routes[HISTORY] = httpx.Response(403)
    with pytest.raises(ak.ArknightsSyncError):
        await read(site)
    site.routes[HISTORY] = page([])
    with pytest.raises(ak.ArknightsSyncError, match='未返回'):
        await read(site)
    site.routes[HISTORY] = lambda req: (site.cache.discard('one'), handler(req))[1]
    await read(site)
    site.routes[HISTORY] = handler
    await read(site)
    assert len(site.pages) == 4


async def test_an_incomplete_second_pool_never_publishes_a_snapshot(site):
    site.data['classic'] = [draw(ts=T-DAY, rarity=6)]
    with pytest.raises(ak.ArknightsSyncError):
        await read(site)
    site.data['classic'][0]['rarity'] = 5
    await read(site)
    assert site.pages == ['normal']*4 + ['classic']


async def test_bounded_owner_and_serialized_byte_budget(site, monkeypatch):
    monkeypatch.setattr(ak, '_CACHE_OWNERS', 2)
    for owner in ('a', 'b', 'c', 'a'):
        await read(site, owner=owner)
        assert len(site.pages) == 4
    payload_size = len(site.cache._entries['a'].payload)
    monkeypatch.setattr(ak, '_CACHE_BYTES', 2 * payload_size - 1)
    site.cache = ak.HistoryCache()
    for owner in ('a', 'b', 'a'):
        await read(site, owner=owner)
        assert len(site.pages) == 4
        assert list(site.cache._entries) == [owner]
    monkeypatch.setattr(ak, '_CACHE_BYTES', 64)
    site.cache = ak.HistoryCache()
    for _ in range(2):
        await read(site)
        assert len(site.pages) == 4
