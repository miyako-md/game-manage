"""Group bot notices: store, generator rules, scheduler slot and pull routes."""
import asyncio
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from game_assistant.bot_notices import BotNoticeGenerator, enabled
from game_assistant.config import Settings
from game_assistant.scoped_reminders import ReminderStore

BJ = timezone(timedelta(hours=8))
NOW = datetime(2026, 12, 6, 12, 0, tzinfo=BJ)


def iso(stamp):
    return stamp.isoformat()


def event(name, start, end, category='限时活动'):
    return {'name':name,'category':category,'start_at':iso(start) if start else None,'end_at':iso(end) if end else None}


class Public:
    def __init__(self, events=None, news=None, games=('wuthering_waves',)):
        self.sources = list(games)
        self.data = {('wuthering_waves','events'):events,('wuthering_waves','news'):news}

    def read(self, game, capability):
        return SimpleNamespace(payload=self.data.get((game, capability)))


@pytest.fixture
def store():
    value = ReminderStore(':memory:')
    yield value
    value.close()


def generator(store, public, now=NOW, **settings):
    clock = [now]
    result = BotNoticeGenerator(store, public, Settings(qq_app_id='onebot:10000', **settings), clock=lambda:clock[0])
    result.now = clock
    return result


def queued(store, now=NOW):
    return store.pending(50, now)


# ---- store ----

def test_store_expires_counts_attempts_acks_idempotently_and_purges(store):
    first = store.enqueue(now=NOW, dedupe_key='a', kind='announcement', game_id='nte', text='A', card=None, expires_at=NOW+timedelta(hours=1))
    assert store.enqueue(now=NOW, dedupe_key='a', kind='announcement', game_id='nte', text='again', card=None, expires_at=NOW+timedelta(hours=9)) is None
    late = store.enqueue(now=NOW, dedupe_key='b', kind='announcement', game_id='nte', text='B', card='events', expires_at=NOW+timedelta(minutes=5))
    rows = store.pending(10, NOW)
    assert [(row['id'], row['text'], row['attempts']) for row in rows] == [(first, 'A', 1), (late, 'B', 1)]
    assert [row['attempts'] for row in store.pending(10, NOW)] == [2, 2]
    # Expired before being sent: never pulled again, still acknowledgeable.
    assert [row['id'] for row in store.pending(10, NOW+timedelta(minutes=10))] == [first]
    assert store.db.execute('SELECT status FROM bot_notices WHERE id=?', (late,)).fetchone()[0] == 'expired'
    assert store.ack(first, NOW) and store.ack(first, NOW+timedelta(minutes=1)) and store.ack(late, NOW)
    assert not store.ack(999, NOW)
    row = store.db.execute('SELECT status,sent_at FROM bot_notices WHERE id=?', (first,)).fetchone()
    assert row['status'] == 'sent' and row['sent_at'] == NOW.timestamp()
    assert store.pending(10, NOW) == []
    keep = store.enqueue(now=NOW+timedelta(days=29), dedupe_key='c', kind='announcement', game_id='nte', text='C', card=None, expires_at=NOW+timedelta(days=40))
    assert store.purge(NOW+timedelta(days=31)) == 2
    assert [row[0] for row in store.db.execute('SELECT id FROM bot_notices')] == [keep]


def test_seen_items_and_notice_share_one_transaction(store):
    with pytest.raises(AttributeError):
        store.enqueue(now=NOW, seen=[('nte','event_ending','k')], dedupe_key='x', kind='event_ending', game_id='nte', text='t', card=None, expires_at=None)
    assert store.notice_seen('nte', 'event_ending') == set()


# ---- generator: activity ending ----

@pytest.mark.parametrize('left,bucket', [
    (timedelta(hours=72), '3 天'), (timedelta(hours=72, seconds=1), None), (timedelta(hours=24, seconds=1), '3 天'),
    (timedelta(hours=24), '24 小时'), (timedelta(seconds=1), '24 小时'), (timedelta(0), None), (-timedelta(minutes=1), None),
])
def test_ending_bucket_boundaries(store, left, bucket):
    gen = generator(store, Public(events=[event('深塔', NOW-timedelta(days=5), NOW+left)]))
    gen.run()
    rows = queued(store)
    if bucket is None:
        assert rows == []
    else:
        assert len(rows) == 1 and rows[0]['kind'] == 'event_ending' and rows[0]['card'] is None
        assert rows[0]['text'].startswith('【鸣潮】活动还剩不到 '+bucket)


def test_first_seen_under_24h_sends_only_the_24h_notice_and_each_bucket_once(store):
    end = NOW+timedelta(hours=30)
    gen = generator(store, Public(events=[event('深塔', NOW-timedelta(days=5), end), event('晚到', NOW-timedelta(days=1), NOW+timedelta(hours=10))]))
    gen.run()
    texts = sorted(row['text'] for row in queued(store))
    assert texts[0].startswith('【鸣潮】活动还剩不到 24 小时') and '「晚到」12-06 22:00 结束' in texts[0] and '深塔' not in texts[0]
    assert texts[1].startswith('【鸣潮】活动还剩不到 3 天') and '「深塔」12-07 18:00 结束' in texts[1]
    gen.run()
    assert len(queued(store)) == 2
    gen.now[0] = NOW+timedelta(hours=7)
    gen.run()
    rows = queued(store, gen.now[0])
    assert [row['text'].splitlines()[1] for row in rows if '深塔' in row['text']] == ['「深塔」12-07 18:00 结束', '「深塔」12-07 18:00 结束']
    assert len(rows) == 2  # the first 24 h notice expired after 6 h; 深塔 got its 24 h notice


def test_ending_activities_of_one_run_are_merged_and_expire_by_cap_or_end(store):
    events = [event(f'活动{i}', NOW-timedelta(days=1), NOW+timedelta(hours=2+i)) for i in range(12)]
    generator(store, Public(events=events)).run()
    rows = queued(store)
    assert len(rows) == 1
    lines = rows[0]['text'].splitlines()
    assert lines[1] == '「活动0」12-06 14:00 结束' and len(lines) == 12 and '等共 12 项' in lines[-1]
    assert rows[0]['expires_at'] == (NOW+timedelta(hours=6)).timestamp()


def test_unknown_precision_unstarted_and_invalid_activities_are_skipped(store):
    events = [
        {'name':'只有日期','start_at':iso(NOW-timedelta(days=1)),'end_at':'2026-12-07','end_precision':'day'},
        {'name':'相对时间','start_at':None,'end_at':iso(NOW+timedelta(hours=5)),'start_precision':'relative'},
        event('未开始', NOW+timedelta(hours=1), NOW+timedelta(hours=5)),
        event('颠倒', NOW+timedelta(hours=6), NOW+timedelta(hours=5)),
    ]
    generator(store, Public(events=events)).run()
    rows = queued(store)
    # The relative start is unknown, not in the future: its explicit end is still reminded.
    assert len(rows) == 1 and rows[0]['text'].splitlines()[1:] == ['「相对时间」12-06 17:00 结束']


def test_naive_and_utc_times_are_read_as_beijing_instants(store):
    events = [{'name':'无时区','start_at':'2026-12-01T10:00:00','end_at':'2026-12-06T20:00:00'},
              {'name':'UTC','start_at':'2026-12-01T00:00:00Z','end_at':'2026-12-06T20:00:00Z'}]
    generator(store, Public(events=events)).run()
    rows = queued(store)
    # Naive source times are Beijing; 20:00 UTC is 04:00 the next Beijing day.
    assert len(rows) == 1
    assert rows[0]['text'].splitlines()[1:] == ['「无时区」12-06 20:00 结束', '「UTC」12-07 04:00 结束']


# ---- generator: activity started ----

def test_started_baseline_then_new_activities_merged_with_events_card(store):
    events = [event('老活动', NOW-timedelta(days=2), NOW+timedelta(days=10)),
              event('下半卡池', NOW+timedelta(hours=1), NOW+timedelta(days=20), '角色唤取')]
    public = Public(events=events)
    gen = generator(store, public)
    gen.run()
    assert queued(store) == []  # baseline: what already started is not news
    gen.now[0] = NOW+timedelta(hours=2)
    public.data[('wuthering_waves','events')] = events+[event('新活动', NOW+timedelta(hours=1, minutes=30), NOW+timedelta(days=7))]
    gen.run()
    rows = queued(store, gen.now[0])
    assert len(rows) == 1 and rows[0]['kind'] == 'event_started' and rows[0]['card'] == 'events'
    assert rows[0]['text'].splitlines() == ['【鸣潮】新活动和卡池开始', '「下半卡池」角色唤取 12-06 13:00 – 12-26 12:00',
                                            '「新活动」限时活动 12-06 13:30 – 12-13 12:00']
    assert rows[0]['expires_at'] == (NOW+timedelta(hours=25, minutes=30)).timestamp()
    gen.run()
    assert len(queued(store, gen.now[0])) == 1


def test_started_long_ago_but_first_seen_now_is_not_pushed(store):
    gen = generator(store, Public(events=[]))
    gen.run()
    gen.public.data[('wuthering_waves','events')] = [event('补录', NOW-timedelta(days=3), NOW+timedelta(days=3))]
    gen.run()
    assert [row['kind'] for row in queued(store)] == ['event_ending']
    assert any(key.startswith('event_start:') for key in store.notice_seen('wuthering_waves', 'event_started'))


def planned_pool(name, category, maintenance, start_date, end, version='4.0', **changes):
    """A pool that opens after the version update, as the public parsers store it."""
    return {'name':name,'category':category,'version':version,'start_at':None,'start_date':start_date,'start_precision':'relative',
            'start_text':version+'版本更新后','start_basis':'scheduled_maintenance','start_source':{'time_text':maintenance},
            'end_at':end,'end_precision':'minute', **changes}


def opened(store, events, now, before=timedelta(minutes=1)):
    """Lines queued when ``now`` is reached, after a run ``before`` it that must stay quiet."""
    public = Public(events=[])
    gen = generator(store, public, now=now-timedelta(days=2))
    gen.run()
    public.data[('wuthering_waves','events')] = events
    gen.now[0] = now-before
    gen.run()
    assert [row for row in queued(store, gen.now[0]) if row['kind'] == 'event_started'] == []
    gen.now[0] = now
    gen.run()
    gen.run()
    return [row for row in queued(store, now) if row['kind'] == 'event_started']


def test_wuwa_pools_after_maintenance_are_split_and_marked_as_planned(store):
    # 2026-12-22: the calendar packs both pool kinds of the phase into one row.
    category = '、[飞星自春天启航]、[纵使星光于无穷远]角色活动唤取，「魇欲」、「永远的启明星」、「宙算仪轨」武器活动唤取限时开启！'
    events = [planned_pool('沉溺猩红夜色', category, '✦更新维护时间：2026年12月22日04:00 ~ 2026年12月22日11:00（UTC+8）',
                           '2026-12-22', '2027-01-14T09:59:00+08:00'),
              {'name':'沙与泪的晨曲','category':'角色活动唤取','version':'4.0','start_at':None,'end_at':None,'announced_pool':True,
               'start_precision':'unknown','end_precision':'unknown','start_text':'分项唤取公告时间待确认'}]
    [row] = opened(store, events, datetime(2026, 12, 22, 11, 0, tzinfo=BJ))
    assert row['text'].splitlines() == ['【鸣潮】新卡池开始',
        '「沉溺猩红夜色」「飞星自春天启航」「纵使星光于无穷远」角色活动唤取 预计 12-22 11:00 – 01-14 09:59',
        '「魇欲」「永远的启明星」「宙算仪轨」武器活动唤取 预计 12-22 11:00 – 01-14 09:59',
        '预计时间为官方公告的计划维护结束时间，以实际开服为准。']
    assert row['card'] is None  # the activity card has no row for these pools
    assert row['expires_at'] == datetime(2026, 12, 23, 11, 0, tzinfo=BJ).timestamp()


def test_a_pool_listed_alone_and_in_a_packed_row_is_announced_once(store):
    # 2026-12-22 on the live service: Bilibili has one post per pool and one for the phase.
    maintenance, end = '2026年12月22日04:00 ~ 2026年12月22日11:00', '2027-01-14T09:59:00+08:00'
    packed = planned_pool('甲', '、[乙]角色活动唤取，「丙」、「丁」武器活动唤取限时开启！', maintenance, '2026-12-22', end)
    alone = [planned_pool('甲', '角色活动唤取', maintenance, '2026-12-22', end), planned_pool('丙', '武器活动唤取', maintenance, '2026-12-22', end)]
    linked = planned_pool('戊', '武器联动唤取', maintenance, '2026-12-22', '2027-02-01T11:59:00+08:00')
    now = datetime(2026, 12, 22, 11, 0, tzinfo=BJ)
    [row] = opened(store, [*alone, packed, linked], now)
    assert row['text'].splitlines()[1:-1] == ['「戊」武器联动唤取 预计 12-22 11:00 – 02-01 11:59',
        '「甲」「乙」角色活动唤取 预计 12-22 11:00 – 01-14 09:59', '「丙」「丁」武器活动唤取 预计 12-22 11:00 – 01-14 09:59']
    # A single post that is collected later belongs to the phase already announced.
    late = Public(events=[planned_pool('丁', '武器活动唤取', maintenance, '2026-12-22', end)])
    generator(store, late, now=now+timedelta(hours=1)).run()
    assert len([row for row in queued(store, now+timedelta(hours=1)) if row['kind'] == 'event_started']) == 1


def test_an_estimated_end_is_marked(store):
    now = datetime(2026, 12, 16, 12, 0, tzinfo=BJ)
    item = {**event('绯红瑰宝', now, datetime(2027, 1, 7, 4, 0, tzinfo=BJ), '角色寻访'), 'end_estimated':True, 'end_basis':'参考本版多期理智补给的最后截止时间预计'}
    [row] = opened(store, [item], now)
    assert row['text'].splitlines()[1] == '「绯红瑰宝」角色寻访 12-16 12:00 – 预计 01-07 04:00'


def test_nte_pools_after_maintenance_are_merged_without_the_other_activities(store):
    # 2026-12-17: the maintenance line repeats no date for its end.
    line = '● 更新维护时间：2026年12月17日06:00 - 11:00'
    rows = [('妮夏','角色卡池'), ('错误的门','弧盘研募'), ('环期赠礼','签到活动')]
    events = [planned_pool(name, category, line, '2026-12-17', '2027-01-07T05:59:00+08:00', '1.6') for name, category in rows]
    [row] = opened(store, events, datetime(2026, 12, 17, 11, 0, tzinfo=BJ))
    assert row['text'].splitlines()[:3] == ['【鸣潮】新卡池开始', '「妮夏」角色卡池 预计 12-17 11:00 – 01-07 05:59',
                                            '「错误的门」弧盘研募 预计 12-17 11:00 – 01-07 05:59']
    assert '环期赠礼' not in row['text']


def test_an_exact_start_is_announced_when_the_end_is_not_known_yet(store):
    # 2026-12-16: Endfield pools and activities that last until the next version.
    def until_update(name, category):
        return {'name':name,'category':category,'start_at':'2026-12-16T12:00:00+08:00','start_precision':'minute',
                'end_at':None,'end_text':'版本更新维护前','end_precision':'version_end'}
    [row] = opened(store, [until_update('绯红瑰宝','角色寻访'), until_update('赤獠申领','武器申领'), until_update('方兴！竞技大会！','限时活动')],
                   datetime(2026, 12, 16, 12, 0, tzinfo=BJ))
    lines = row['text'].splitlines()
    # Pools come before activities that start at the same time.
    assert lines == ['【鸣潮】新活动和卡池开始', '「绯红瑰宝」角色寻访 12-16 12:00 – 版本更新维护前',
                     '「赤獠申领」武器申领 12-16 12:00 – 版本更新维护前', '「方兴！竞技大会！」限时活动 12-16 12:00 – 版本更新维护前']
    assert '预计' not in row['text'] and row['card'] is None


@pytest.mark.parametrize('changes', [
    {'start_source':None}, {'start_source':{'time_text':'更新维护时间另行通知'}}, {'start_basis':'notice_relative_date'},
    {'start_text':'4.0版本期间'}, {'start_source':{'time_text':'2026年12月22日04:00起'}},
    {'start_source':{'time_text':'2026年12月22日04:00 ~ 2026年12月22日25:00'}}, {'end_at':'2026-12-22T10:00:00+08:00'}])
def test_a_pool_without_a_scheduled_maintenance_end_is_not_guessed(store, changes):
    pool = planned_pool('甲', '角色活动唤取', '2026年12月22日04:00 ~ 2026年12月22日11:00', '2026-12-22', '2027-01-14T09:59:00+08:00')
    assert opened(store, [{**pool, **changes}], datetime(2026, 12, 22, 11, 0, tzinfo=BJ)) == []


def test_a_planned_pool_is_announced_once_when_the_exact_time_follows(store):
    now = datetime(2026, 12, 22, 11, 0, tzinfo=BJ)
    pool = planned_pool('甲', '角色活动唤取', '2026年12月22日04:00 ~ 2026年12月22日11:00', '2026-12-22', '2027-01-14T09:59:00+08:00')
    public = Public(events=[])
    gen = generator(store, public, now=now)
    gen.run()
    for item in (pool, {**pool,'end_at':'2027-01-15T09:59:00+08:00'}, {**pool,'start_at':'2026-12-22T11:30:00+08:00','start_precision':'minute'}):
        public.data[('wuthering_waves','events')] = [item]
        gen.run()
        gen.now[0] += timedelta(hours=1)
    assert len([row for row in queued(store, gen.now[0]) if row['kind'] == 'event_started']) == 1


def test_missing_snapshot_skips_and_takes_no_baseline(store):
    gen = generator(store, Public(events=None, news=None))
    assert gen.run() == 0
    assert store.notice_seen('wuthering_waves', 'event_started') == set()
    assert store.notice_seen('wuthering_waves', 'announcement') == set()
    class Broken(Public):
        def read(self, game, capability):raise RuntimeError('source')
    assert generator(store, Broken()).run() == 0


def test_only_onebot_bots_enable_notices():
    assert enabled(Settings(qq_app_id='onebot:10000'))
    assert not enabled(Settings(qq_app_id='102000000')) and not enabled(Settings())


# ---- generator: announcements ----

def news(title, published=NOW-timedelta(hours=1), ident=None, url=None):
    return {'title':title,'published_at':iso(published) if published else None,'id':ident or title,'url':url}


def test_announcement_baseline_keywords_dedupe_and_links(store):
    public = Public(news=[news('2.8 版本更新说明')])
    gen = generator(store, public, qq_dashboard_urls_approved=True)
    gen.run()
    assert queued(store) == []
    public.data[('wuthering_waves','news')] = [news('2.8 版本更新说明'), news('3.0 前瞻特别节目', url='https://www.kurobbs.com/forum/post/1450123456789012'),
        news('周末摄影大赛'), news('停服维护公告 12345678', published=None), news('旧卡池回顾', published=NOW-timedelta(days=3))]
    gen.run()
    rows = queued(store)
    assert [row['text'] for row in rows] == [
        # The post id stays intact: safe_text would turn its digits into ***.
        '【鸣潮】重要公告\n《3.0 前瞻特别节目》 12-06 11:00\nhttps://www.kurobbs.com/forum/post/1450123456789012',
        '【鸣潮】重要公告\n《停服维护公告 ***》']
    assert rows[0]['expires_at'] == (NOW+timedelta(hours=47)).timestamp() and rows[1]['expires_at'] == (NOW+timedelta(hours=48)).timestamp()
    gen.run()
    assert len(queued(store)) == 2


def test_announcement_links_are_masked_unless_approved(store):
    public = Public(news=[])
    gen = generator(store, public)
    gen.run()
    public.data[('wuthering_waves','news')] = [news('新角色卡池', url='https://example.com/x')]
    gen.run()
    assert queued(store)[0]['text'].splitlines()[-1] == '[链接未启用]'


@pytest.mark.parametrize('url,kept', [
    ('https://t.bilibili.com/1012345678901234567', True), ('https://endfield.hypergryph.com/news/1234567', True),
    ('https://www.kurobbs.com/forum/post/1', True), ('https://example.com/a?id=1', False),
    ('https://www.kurobbs.com@evil.example/x', False), ('https://evilkurobbs.com/x', False),
    ('http://www.kurobbs.com/forum/post/1', False), ('https://www.kurobbs.com/a b', False),
    ('https://www.kurobbs.com/' + 'a' * 300, False)])
def test_only_official_https_links_are_appended(store, url, kept):
    public = Public(news=[])
    gen = generator(store, public, qq_dashboard_urls_approved=True)
    gen.run()
    public.data[('wuthering_waves','news')] = [news('新角色卡池 1234567', url=url)]
    gen.run()
    lines = queued(store)[0]['text'].splitlines()
    assert lines[1].startswith('《新角色卡池 ***》')
    assert lines[2:] == ([url] if kept else [])


@pytest.mark.parametrize('title,hit', [('「某」角色唤取开启', True), ('限定寻访', True), ('新版本内容', True), ('更新维护预告', True),
                                       ('社区活动公告', False), ('同人征集', False),
                                       ('「穿越甚大蘑境与你相逢」版本预下载与更新预告', True),
                                       ('限定S级角色「伊洛伊」即将返场', True), ('「流形理论」限定棋盘即将开启', True),
                                       ('限定周边开售', False), ('「魇欲」武器活动唤取', False), ('新弧盘卡池开启', False),
                                       ('武器调整与停服维护公告', True)])
def test_keyword_match(title, hit):
    from game_assistant.bot_notices import keyword_hit
    assert keyword_hit(title) is hit


# Titles announced on the live service from 2026-12-09 to 12-22, one list per run.
HISTORY = [
    (['《异环》1.6版本前瞻特别节目回顾', '《异环》1.6版本前瞻特别节目 | 情报回顾'], [0]),
    (['《鸣潮》× 《赛博朋克：边缘行者》联动唤取返场资讯'], [0]),
    (['《鸣潮》4.0版本更新维护预告'], [0]),
    (['「流形理论」限定棋盘即将开启'], [0]),
    (['限定S级角色「伊洛伊」即将返场'], [0]),
    (['「绯红瑰宝」重构寻访1与「赤獠申领」重构申领1开放'], [0]),
    (['活动期间，5星武器「碎骨」，4星武器「异响空灵」、「不归孤军」、「今州守望」唤取概率限时提升！',
      '[怒 烬中重燃]角色联动唤取', '「蜃影」武器联动唤取', '[梦 行于月畔]角色联动唤取',
      '【4.0版本】[角色/武器活动唤取・第一阶段]', '「魇欲」武器活动唤取', '[沉溺猩红夜色]角色活动唤取',
      '「碎骨」武器联动唤取'], [1, 3, 4]),
    (['「归于暮乡的旧痂」4.0版本内容说明'], [0]),
]


@pytest.mark.parametrize('titles,kept', HISTORY)
def test_announcements_drop_weapon_posts_and_repeats(store, titles, kept):
    public = Public(news=[])
    gen = generator(store, public)
    gen.run()
    # Newest first, as collected: the first recap is the latest one.
    public.data[('wuthering_waves','news')] = [news(title, published=NOW-timedelta(minutes=5*index)) for index, title in enumerate(titles)]
    gen.run()
    assert [row['text'].splitlines()[1] for row in queued(store)] == [
        f"《{titles[index]}》 {(NOW-timedelta(minutes=5*index)).strftime('%m-%d %H:%M')}" for index in kept]
    # Dropped posts count as seen: they are not announced once the summary is gone.
    public.data[('wuthering_waves','news')] = [news(title) for index, title in enumerate(titles) if index not in kept]
    gen.run()
    assert len(queued(store)) == len(kept)


def test_character_banners_are_announced_without_a_live_phase_summary(store):
    public = Public(news=[])
    gen = generator(store, public)
    gen.run()
    public.data[('wuthering_waves','news')] = [news('[甲]角色活动唤取'), news('[乙]角色活动唤取'),
        news('[角色/武器活动唤取・第一阶段]', published=NOW-timedelta(days=3))]
    gen.run()
    assert [row['text'].splitlines()[1].rsplit(' ', 2)[0] for row in queued(store)] == ['《[甲]角色活动唤取》', '《[乙]角色活动唤取》']


# ---- scheduler ----

async def test_scheduler_queues_notices_every_300_seconds_only_for_onebot(tmp_path):
    from tests.test_account_queries import query_fixture
    from game_assistant.scheduler import AccountPollingScheduler, BOT_NOTICES_KEY
    accounts, scope, snapshots, query = await query_fixture(tmp_path)
    reminders = SimpleNamespace(store=ReminderStore(tmp_path/'reminders.db'))
    public = SimpleNamespace(sources=[], provider=lambda game:'public_sources')
    (tmp_path/'off').mkdir()
    (tmp_path/'on').mkdir()
    off = AccountPollingScheduler(accounts, query, Settings(qq_app_id='102000000'), tmp_path/'off', public=public, reminders=reminders)
    assert off.bot_notices is None
    polling = AccountPollingScheduler(accounts, query, Settings(qq_app_id='onebot:10000'), tmp_path/'on', public=public, reminders=reminders)
    assert polling.bot_notices is not None
    clock = [1000.0]
    runs = []
    polling.bot_notices = SimpleNamespace(run=lambda:runs.append(clock[0]))
    polling.clock = lambda:clock[0]
    polling.start(periodic=False)
    try:
        for now in (1000.0, 1100.0, 1299.0, 1300.0, 1500.0, 1600.0):
            clock[0] = now
            await polling.tick()
            await polling.drain()
        assert runs == [1000.0, 1300.0, 1600.0] and polling._due[BOT_NOTICES_KEY] == 1900.0
    finally:
        await polling.shutdown()
        reminders.store.close()


async def test_generator_failure_is_logged_not_raised(tmp_path, caplog):
    from tests.test_account_queries import query_fixture
    from game_assistant.scheduler import AccountPollingScheduler
    accounts, scope, snapshots, query = await query_fixture(tmp_path)
    reminders = SimpleNamespace(store=ReminderStore(':memory:'))
    polling = AccountPollingScheduler(accounts, query, Settings(qq_app_id='onebot:10000'), tmp_path,
                                      public=SimpleNamespace(sources=[]), reminders=reminders)
    def broken():raise RuntimeError('secret detail')
    polling.bot_notices = SimpleNamespace(run=broken)
    await polling._run_bot_notices()
    assert 'bot_notice_generation_failed' in caplog.text and 'secret detail' not in caplog.text
    reminders.store.close()


# ---- pull routes ----

@pytest.fixture
def cloud(tmp_path):
    from game_assistant.cloud_app import create_cloud_app
    from tests.test_account_queries import cloud_settings
    app = create_cloud_app(cloud_settings(tmp_path, qq_app_id='onebot:10000', qq_service_token='fixture-service-secret'), start_scheduler=False)
    with TestClient(app, base_url='https://cloud.example', client=('127.0.0.1', 1234)) as client:
        yield app, client


AUTH = {'Authorization':'Bearer fixture-service-secret'}


def test_notice_routes_need_service_auth_and_render_cards_once_per_game(cloud):
    app, client = cloud
    store = app.state.reminders.store
    now = datetime.now(timezone.utc)
    for key, card, game in (('a', 'events', 'nte'), ('b', None, 'nte'), ('c', 'events', 'nte'), ('d', 'events', 'endfield')):
        store.enqueue(now=now, dedupe_key=key, kind='event_started', game_id=game, text='text '+key, card=card, expires_at=now+timedelta(hours=1))
    store.enqueue(now=now-timedelta(hours=2), dedupe_key='old', kind='announcement', game_id='nte', text='old', card=None, expires_at=now-timedelta(hours=1))
    renders = []
    async def reply(identity, command, game, **options):
        renders.append((identity.app_id, command, game, options))
        if game == 'endfield':raise RuntimeError('renderer')
        return {'text':'card text','image':'aW1n'}
    app.state.qq_query.query_reply = reply
    assert client.get('/internal/qq/notices/pending').status_code == 401
    original = client._transport.app
    async def remote(scope, receive, send):
        scope['client'] = ('192.0.2.1', 1234)
        await original(scope, receive, send)
    client._transport.app = remote
    assert client.get('/internal/qq/notices/pending', headers=AUTH).status_code == 401
    client._transport.app = original
    assert client.get('/internal/qq/notices/pending?limit=0', headers=AUTH).status_code == 422
    notices = client.get('/internal/qq/notices/pending?limit=10', headers=AUTH).json()['notices']
    assert [(n['text'], n.get('image')) for n in notices] == [('text a','aW1n'),('text b',None),('text c','aW1n'),('text d',None)]
    assert all(abs(n['created_at'] - now.timestamp()) < 1 for n in notices)
    assert renders == [('onebot:10000','events','nte',dict(image_requested=True,budget_seconds=8)),
                       ('onebot:10000','events','endfield',dict(image_requested=True,budget_seconds=8))]
    first = notices[0]['id']
    assert client.post(f'/internal/qq/notices/{first}/ack').status_code == 401
    assert client.post(f'/internal/qq/notices/{first}/ack', headers=AUTH).json() == {'ok':True}
    assert client.post(f'/internal/qq/notices/{first}/ack', headers=AUTH).json() == {'ok':True}
    assert client.post('/internal/qq/notices/99999/ack', headers=AUTH).status_code == 404
    again = client.get('/internal/qq/notices/pending', headers=AUTH).json()['notices']
    assert [n['text'] for n in again] == ['text b','text c','text d'] and again[0]['attempts'] == 2
