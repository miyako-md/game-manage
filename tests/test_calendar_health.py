from datetime import datetime, timedelta, timezone

from game_assistant.sources.public_content import parse_post_events


def test_nte_costume_discount_and_section_evidence():
    post = dict(id='51', source_name='B站官方动态', title='1.6版本更新公告',
                published_at='2026-12-16T03:00:00+00:00', url='https://example.com', decision='accepted',
                body='''1.6版本更新公告
● 妮夏全新时装「静水奇想」上架商城
折扣时间：12月17日版本更新后 - 1月28日05:59
● 妮夏全新时装「雪停的夜」上架商城
折扣时间：12月23日06:30 - 1月28日05:59
● 「零度同行」限时活动
活动时间：12月25日10:00-1月28日05:59
参与条件：完成序章
活动奖励：环石 × 100
● 「未知」限时活动
活动时间：12月25日10:00-1月28日05:59''')
    rows = parse_post_events(post, 'nte', '1.6')
    assert [r['name'] for r in rows] == ['静水奇想', '雪停的夜', '零度同行', '未知']
    assert rows[0]['category'] == '时装折扣'
    assert rows[1]['start_at'].startswith('2026-12-23T06:30')
    assert rows[1]['end_at'].startswith('2027-01-28')
    assert rows[2]['participation'] == '完成序章'
    assert rows[2]['rewards'] == '环石 × 100'
    assert not any(r.get('rewards') for r in rows[:2] + rows[3:])


def test_collapse_and_version_changes_are_distinguished():
    from game_assistant.sources.calendar_health import regression
    old = [dict(version='1.5', name=str(i)) for i in range(12)]
    assert regression(old, old[:3])
    assert regression(old, [])
    assert regression(old, [dict(version='1.4')]*12)
    assert not regression(old, [dict(version='1.10')])
    assert not regression(old, old[:9])


def test_check_excludes_future_versions_and_bounds_retries():
    from game_assistant.sources.calendar_health import inspect_calendar
    now = datetime(2026, 12, 19, tzinfo=timezone.utc)
    post = dict(title='1.6版本更新公告', body='更新维护时间：2026年12月17日06:00',
                decision='excluded', published_at='2026-12-16T08:00:00+00:00')
    rows = [dict(version='1.5', name='活动')]
    report = inspect_calendar(rows, '1.5', [post], {}, now)
    assert len(report['issues']) == 2
    assert report['retry']
    second = inspect_calendar(rows, '1.5', [post], report, now + timedelta(hours=1))
    assert not second['retry']
    future = dict(post, body='更新维护时间：2026年12月25日06:00')
    assert not inspect_calendar(rows, '1.5', [future], {}, now)['issues']
    recent = dict(post, title='活动公告', decision='accepted', published_at=(now+timedelta(days=3)).isoformat())
    assert inspect_calendar(rows, '1.5', [recent], report, now+timedelta(days=3))['issues']


async def test_recovery_polls_once_and_respects_retry_deadline(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from game_assistant.sources import bilibili_service
    from game_assistant.sources.bilibili import RULE_VERSION
    from game_assistant.config import Settings
    from game_assistant.models import FetchResult
    from game_assistant.sources.calendar_health import calendar_health, DROP
    from tests.test_cloud_public_sources import forced_query, save
    bili = bilibili_service.BilibiliService(
        Settings(db_path=str(tmp_path / 'public.db')), {'nte': '1'},
        client_factory=lambda *args: SimpleNamespace(page=None),
        credential_store=SimpleNamespace(load=lambda: {}))
    calls = []

    async def collect(*args, mode, **kwargs):
        calls.append(mode)
        return dict(cutoff='ok')

    monkeypatch.setattr(bilibili_service, 'collect_pages', collect)
    now = datetime.now(timezone.utc).isoformat()
    bili.store.set_state('nte', '1', status='ok', rule_version=RULE_VERSION, history_complete=True, last_success=now)
    public, adapter = forced_query('nte', bili)
    old = [dict(version='1.6', name=str(i)) for i in range(10)]
    save(public.snapshots, 'nte', 'events', old, now)
    response = []

    async def fetch(cap):
        return FetchResult(ok=True, payload=response if cap.value == 'events' else [])

    adapter.fetch = fetch
    try:
        assert (await public.poll('nte'))['failed'] == ['events']
        assert len(public.read('nte', 'events').payload) == len(old)
        assert calendar_health(public, 'nte')['issues'] == [DROP]
        assert (await public.poll('nte'))['bilibili'] == 'cooldown'
        assert calls == ['incremental']
        for _ in range(2):
            bili.store.set_state('nte', '1', next_retry=0)
            await public.poll('nte')
        assert calls == ['incremental', 'backfill', 'incremental']
        response.extend(old)
        bili.store.set_state('nte', '1', next_retry=0)
        await public.poll('nte')
        assert calendar_health(public, 'nte')['state'] == 'ok'
    finally:
        await public.aclose()


def test_endfield_named_version_compares_published_maintenance_windows():
    from game_assistant.sources.calendar_health import inspect_calendar, LAG, FILTERED
    now = datetime(2026, 12, 19, tzinfo=timezone.utc)
    def notice(name, day, decision):
        return dict(title=f'「{name}」版本更新说明', body=f'维护时间：2026/12/{day} 06:00',
                    decision=decision, published_at=f'2026-12-{day}T00:00:00+00:00')
    posts = [notice('新', 17, 'excluded'), notice('旧', 11, 'accepted')]
    result = inspect_calendar([], '旧', posts, {}, now)
    assert LAG in result['issues'] and FILTERED in result['issues']
    assert not inspect_calendar([], '新', [notice('新', 17, 'accepted'), notice('旧', 11, 'excluded')], {}, now)['issues']


def test_wuwa_newer_native_calendar_survives_delayed_primary():
    from tests.test_cloud_public_sources import query, save
    now = datetime.now(timezone.utc)
    game = 'wuthering_waves'
    public, store = query(game, rows=[dict(name='过期', version='3.6')], status='ok', last_success=now.isoformat())
    meta = dict(id='3.7', start_date=(now-timedelta(days=1)).date().isoformat())
    save(store, game, 'events', [dict(name='新版', version='3.7', version_metadata=meta)], now.isoformat())
    result = public.read(game, 'events')
    assert result.version == '3.7'
    assert [x['name'] for x in result.payload] == ['新版']


def test_bili_keeps_last_complete_set_as_stale_on_collapse(tmp_path, monkeypatch):
    from game_assistant.sources import public_content, bilibili_service
    from game_assistant.config import Settings
    bili = bilibili_service.BilibiliService(Settings(db_path=str(tmp_path / 'public.db')), {'nte': '1'})
    rows = [dict(name=str(i), version='1.6') for i in range(10)]
    monkeypatch.setattr(public_content, 'calendar_from_posts', lambda *_: dict(events=list(rows), version='1.6'))
    try:
        assert len(bili.calendar('nte')['events']) == 10
        del rows[1:]
        fallback = bili.calendar('nte')['events']
        assert len(fallback) == 10 and all(item['source_stale'] for item in fallback)
        rows[0] = dict(name='新版', version='1.7')
        assert len(bili.calendar('nte')['events']) == 1
    finally:
        bili.store.close()
