"""我的 and the help picture: what they read, say and leave out."""
import base64
from copy import deepcopy
from datetime import datetime, timedelta
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from game_assistant.accounts.models import QueryResult
from game_assistant.identity.models import Principal
from game_assistant.qq import overview, render_snapshot as shared
from game_assistant.qq.browser_rendering import validate_snapshot
from game_assistant.qq.query_routes import QqQueryService
from game_assistant.qq.rendering import RenderingUnavailable

spec = importlib.util.spec_from_file_location('qq_samples', Path(__file__).resolve().parents[1] / 'scripts/qq_samples.py')
samples = importlib.util.module_from_spec(spec)
sys.modules['qq_samples'] = samples
spec.loader.exec_module(samples)

NOW, GAMES = samples.NOW, tuple(samples.GAMES)
EVENTS = {game: {'payload': rows, 'fetched_at': NOW.isoformat()} for game, rows in samples.fake_events().items()}
SAMPLES = {name: sample for name, sample in samples.variants(EVENTS, NOW).items() if sample[0] == '我的'}


def ask(person, events=None, **options):
    """(service, context, text) of 我的 for an invented person."""
    accounts = samples.SampleAccounts()
    accounts.use(person)
    rows = events if events is not None else SAMPLES['我的'][1]
    public = SimpleNamespace(read=lambda game, capability: rows[game] if capability == 'events' else QueryResult(None, None, 'never', None))
    service = QqQueryService(SimpleNamespace(resolve_qq_identity=lambda identity: Principal('sample', False)), accounts, public, clock=lambda: NOW, **options)
    context = {}
    return service, context, service.query(samples.IDENTITY, 'overview', image_context=context)['text']


def card(snapshot, game):
    return next(row for row in snapshot['display_data']['cards'] if row['game_id'] == game)


@pytest.mark.parametrize('name', SAMPLES)
def test_every_state_is_a_valid_picture_and_a_text_without_private_values(name):
    _, events, person = SAMPLES[name]
    _, context, text = ask(person, events)
    snapshot = context['render_snapshot']
    assert snapshot['kind'] == 'overview' and snapshot['next_command'] == '我的' and validate_snapshot(snapshot) == snapshot
    assert len(text) <= 1800 and text.startswith('我的\n')
    for part in ('体力和待办', '近期活动', '抽卡'):
        assert part in text
    both = text + json.dumps(snapshot, ensure_ascii=False)
    assert 'PRIVATE' not in both and 'account_id' not in both and 'role_id' not in both and '角色装备' not in text


def test_the_text_has_the_facts_of_the_picture():
    _, context, text = ask(samples.fake_accounts())
    for line in ('鸣潮 · 示例漂泊者 80 级', '体力：152 / 240，明天 05:18 回满', '战歌重奏：还剩 2 次', '体力：240 / 240，已满', '都市活力：86 / 100', '每周任务：还差 3 项',
                 '鸣潮 冥歌海墟：22500 / 24000，1月4日 重置', '异环：示例同行，明天 10:00 开始', '鸣潮 角色活动唤取：已垫 12 抽，68 抽内必出五星，现有资源够抽 74 次',
                 '异环 限定角色棋盘：已垫 12 抽，78 抽内必出 S', '终末地 特许寻访：至少已垫 34 抽，更早的记录缺失，保底未知', '数据更新于 今天 20:27'):
        assert line in text.splitlines(), line
    assert len(context['grants']) == 4


@pytest.mark.parametrize('name,said,unsaid', [
    ('数据过期', ('12月20日 20:30 的数据，待更新',), ('已满',)),
    ('授权过期', ('授权已过期，需要重新授权', '没有可用的更新时间'), ('回满', '已满', '已完成')),
    ('只有鸣潮和森空岛', ('授权：还没有授权，请到网站授权', '没有接入鹰角通行证，看不到寻访记录'), ('异环 限定角色棋盘',)),
    ('只有鹰角', ('没有接入森空岛，看不到理智',), ('本期进度', ' 0 ')),
    ('什么都没有', ('还没有体力数据', '没有进行中或即将开始的活动', '没有逐抽记录'), ('本期进度', '0', '已完成')),
    ('周期已过', ('冥歌海墟：已重置，等待更新', '战争回响：已重置，等待更新', '抽卡记录不完整，保底未知', '至少够抽 9 次'), ('24000 / 24000', '36 / 36')),
    ('超过上限', ('300 / 240，已满',), ()),
    ('部分活动过期', ('没有活动数据：终末地', '活动数据已过期：鸣潮'), ()),
])
def test_missing_old_and_expired_data_are_named_and_never_a_zero(name, said, unsaid):
    _, events, person = SAMPLES[name]
    text = ask(person, events)[2]
    assert all(part in text for part in said), text
    assert not any(part in text for part in unsaid), text


def test_a_reading_much_older_than_the_others_says_so_on_its_card():
    person = samples.fake_accounts()
    person['skland']['read'] = (NOW - timedelta(hours=5)).isoformat()
    text = ask(person)[2]
    assert '体力更新于：今天 15:30' in text and '数据更新于 今天 20:27' in text


def test_a_grant_that_stopped_working_is_told_apart_from_none():
    accounts = samples.SampleAccounts()
    person = samples.fake_accounts()
    accounts.use(person)
    rows = accounts.list_accounts(None)
    accounts.accounts.list_accounts = accounts.list_accounts = lambda principal: [{**row, 'state': 'revoked' if row['provider'] == 'kuro' else 'active'} for row in rows if row['game'] != 'nte']
    service = QqQueryService(SimpleNamespace(resolve_qq_identity=lambda identity: Principal('sample', False)), accounts, None, clock=lambda: NOW)
    context = {}
    service.query(samples.IDENTITY, 'overview', image_context=context)
    assert context['render_snapshot']['display_data']['missing'] == [{'game_id': 'wuthering_waves', 'reason': 'inactive'}, {'game_id': 'nte', 'reason': 'none'}]
    assert [row['game_id'] for row in context['render_snapshot']['display_data']['cards']] == ['endfield'] and set(context['render_snapshot']['display_data']['snapshots']) == {'endfield'}
    accounts.accounts.list_accounts = accounts.list_accounts = lambda principal: []
    context = {}
    assert '还没有授权' in service.query(samples.IDENTITY, 'overview', image_context=context)['text'] and context['render_snapshot']['kind'] == 'tip'


# --- privacy and the image cache

def test_only_known_fields_reach_the_picture():
    person = samples.fake_accounts()
    person['kuro']['account'].update(uid='123456789', extra={'token': 'PRIVATE'}, nickname='玩家123456789 https://example.com/x')
    person['kuro']['stamina']['role_id'] = 'PRIVATE'
    person['kuro']['progress'][0]['secret'] = 'PRIVATE'
    person['kuro']['ledger'].update(role_id='PRIVATE', gold=[{'name': 'PRIVATE'}])
    person['skland']['account']['operators'] = [{'name': 'PRIVATE'}]
    _, context, text = ask(person)
    snapshot = context['render_snapshot']
    both = text + json.dumps(snapshot, ensure_ascii=False)
    assert 'PRIVATE' not in both and '123456789' not in both and 'example.com' not in both
    assert card(snapshot, 'wuthering_waves')['account']['payload'] == {'nickname': '玩家*** [链接未启用]', 'level': 80}
    for change in (lambda row: row.update(operators=[]), lambda row: row['stamina']['payload'].update(role_id='x'), lambda row: row['draw'].update(gold=1),
                   lambda row: row['account']['payload'].update(nickname='123456789'), lambda row: row.update(portrait_url='https://evil.invalid/a.png')):
        broken = deepcopy(snapshot)
        change(broken['display_data']['cards'][0])
        with pytest.raises(RenderingUnavailable):
            validate_snapshot(broken)


def test_every_shown_value_changes_the_snapshot_and_the_fingerprints():
    def state(change=lambda person: None, events=None):
        person = samples.fake_accounts()
        change(person)
        _, context, _ = ask(person, events)
        return json.dumps(context['render_snapshot'], sort_keys=True), tuple(context['fingerprints'])
    first = state()
    assert state() == first
    later = deepcopy(SAMPLES['我的'][1])
    later['nte'].payload[3]['end_at'] = '2027-01-03T04:59:00+08:00'
    changed = [state(events=later)] + [state(change) for change in (
        lambda person: person['kuro']['stamina'].update(current=153), lambda person: person['kuro']['progress'][0].update(cur=31),
        lambda person: person['tajiduo']['ledger']['pools'][0]['pity'].update(count=13), lambda person: person['kuro']['plan']['balances'].update(limited=5),
        lambda person: person['skland']['combat']['reports'][0]['records'][0].update(stars=22), lambda person: person['skland'].update(state='error'))]
    assert all(other[0] != first[0] and other[1] != first[1] for other in changed) and len(set(changed)) == len(changed)


@pytest.mark.parametrize('change', ['grant', 'binding'])
async def test_a_changed_grant_or_binding_never_releases_the_old_picture(change):
    invalidated, bound, version = [], ['sample'], [1]
    class Queue:
        renderer = SimpleNamespace(invalidate_account=lambda *args: invalidated.append(args))
        async def render(self, scope, result, **options):
            assert {item['account_id'] for item in result.payload['scopes']} == {'kuro', 'tajiduo', 'skland', 'hypergryph'}
            if change == 'grant':
                version[0] = 2
            else:
                bound[0] = 'other'
            return b'png'
    service, _, _ = ask(samples.fake_accounts())
    service.render_queue = Queue()
    service.bindings = SimpleNamespace(resolve_qq_identity=lambda identity: Principal(bound[0], False))
    service.query_service.accounts.describe = lambda scope: {'version': version[0]}
    reply = await service.query_reply(samples.IDENTITY, 'overview', image_requested=True, budget_seconds=5)
    assert 'image' not in reply and '变更' in reply['text'] and '示例' not in reply['text'] and invalidated


def test_the_overview_reads_no_roster_and_asks_for_nothing_new():
    service, _, _ = ask(samples.fake_accounts())
    read, asked = service.query_service.read, []
    service.query_service.request_refresh = lambda *args: pytest.fail('a query must not refresh')
    service.query_service.read = lambda scope, capability: asked.append(capability) or read(scope, capability)
    service.query_service.capabilities = lambda scope: ['account', 'stamina', 'progress', 'combat', 'roles', 'calabash', 'gacha'] if scope.account_id != 'hypergryph' else ['account', 'gacha']
    service.query(samples.IDENTITY, 'overview')
    assert set(asked) <= {'account', 'stamina', 'progress', 'combat'}


# --- pictures

def test_only_pictures_that_are_shown_are_asked_for():
    _, context, _ = ask(samples.fake_accounts())
    snapshot = context['render_snapshot']
    asked = list(shared.asset_requests(snapshot))
    shown = [row for part in snapshot['display_data']['snapshots'].values() for row in part['events']['payload'] if row.get('shown')]
    assert [row['name'] for row in shown] == ['示例角色池甲', '示例活力周', '示例同行', '示例赛季']
    own = {url for row in shown for url in row.get('own_images') or []}
    assert {url for url, mode in asked if mode == 'event'} == own and len(own) == 3
    assert [url.rsplit('/', 1)[1].split('.')[0] for url, mode in asked if mode == 'portrait'] == ['yvonne'] and len(asked) == 4
    help_ = shared.help_snapshot(NOW)
    assert [(url.rsplit('/', 1)[1].split('.')[0], mode) for url, mode in shared.asset_requests(help_)] == [('gilberta', 'portrait')]
    assert validate_snapshot(help_) == help_


def test_checkin_in_overview_picture_and_text():
    _, events, person = SAMPLES['我的']
    service, context, _ = ask(person, events)
    game = context['render_snapshot']['display_data']['cards'][0]['game_id']
    row = dict(day='2026-12-26', status='unknown', game=game, account_id='private-id', rewards=['private-reward'])
    service.checkin_service = lambda: SimpleNamespace(history=lambda owner, days: dict(today=row['day'], items=[row]))
    text = service.query(samples.IDENTITY, 'overview', image_context=context)['text']
    snapshot = validate_snapshot(context['render_snapshot'])
    assert '今日签到 0/1' in text and '今日签到 0/1' in str(snapshot)
    assert 'private-id' not in str(snapshot) and 'private-reward' not in text


def test_help_is_one_picture_for_every_game_and_reads_nothing():
    class Never:
        def __getattr__(self, name):
            raise AssertionError('help must not read ' + name)
    service = QqQueryService(Never(), Never(), Never(), clock=lambda: NOW)
    pictures, texts = [], set()
    for game in (None, *GAMES):
        context = {}
        texts.add(service.query(samples.IDENTITY, 'help', game, image_context=context)['text'])
        pictures.append(context['render_snapshot'])
        assert not context['grants'] and not context['snapshots']
    assert all(picture == pictures[0] for picture in pictures) and len(texts) == 1
    lines = {section['title']: [line['syntax'] for line in section['lines']] for section in pictures[0]['display_data']['sections']}
    assert list(lines) == ['三款游戏一起看', '看一款游戏', '各游戏专属', '绑定和账号', '签到'] and lines['绑定和账号'] == ['登录 [鸣潮]', '完成', '网站', '登录网站 [短码]', '退出网站', '绑定 [绑定码]', '账号', '刷新 [鸣潮]']
    assert '自动签到' in lines['签到'] and '签到记录' in lines['签到']
    assert '看板' not in str(lines) and lines['三款游戏一起看'] == ['我的', '日历', '公告'] and lines['看一款游戏'][-1] == '[鸣潮] 公告'


# --- events

def moment(days, clock='04:00'):
    return f'{(NOW + timedelta(days=days)).date().isoformat()}T{clock}:00+08:00'


def test_the_next_start_and_the_first_end_of_each_game_are_chosen():
    rows = {'nte': [{'name': '已结束', 'end_at': moment(-1)}, {'name': '后开始', 'start_at': moment(3), 'end_at': moment(4)}, {'name': '晚截止', 'end_at': moment(9)}, {'name': '先截止', 'end_date': '2026-12-26', 'end_precision': 'day'},
                    {'name': '长期', 'permanent': True}, {'name': '写反了', 'start_at': moment(-1), 'end_at': moment(-2)}],
            'endfield': [{'name': '先开始', 'start_at': moment(2), 'end_at': moment(3)}], 'wuthering_waves': None}
    found = overview.near_events(rows, NOW)
    assert [(game, side, row['name']) for game, side, _, row in found] == [('endfield', 'start', '先开始'), ('nte', 'end', '先截止')]
    assert found[1][2] == datetime(2026, 12, 26, 23, 59, 59, 999999, tzinfo=samples.BEIJING)
    assert overview.near_events({'nte': []}, NOW) == []


def test_an_event_listed_twice_is_marked_twice_so_that_the_better_one_stays():
    row = {'name': '卡池', 'category': '、[另一个]角色活动唤取', 'end_at': moment(5)}
    snapshot, _ = shared.overview_snapshot([], [], {'nte': samples.PublicRow([row, {**row, 'category': '角色卡池'}, {**row, 'name': '别的', 'end_at': moment(6)}], NOW.isoformat(), 'ok', None)}, NOW)
    assert [event.get('shown') for event in snapshot['display_data']['snapshots']['nte']['events']['payload']] == [True, True, None]


# --- pulls

def wuwa_ledger(rarities, *, missing=('pool_reset_sharing_rule',), known=None, **more):
    items = [{'draw_id': str(index), 'pool': '1', 'rarity': rarity, 'time': f'2026-12-20T10:{59 - index:02}:00'} for index, rarity in enumerate(rarities)]
    segment = {'pool': '1', 'draw_ids': [item['draw_id'] for item in items][:known], 'imported_at': '2026-12-20T03:00:00+00:00'}
    return QueryResult({'items': items, 'coverage': {'segments': [segment]}, 'pools': [{'pool': '1', 'pity': {'status': 'unknown', 'count': None, 'missing_requirements': list(missing)}}], **more}, '2026-12-20T03:00:00+00:00', 'ok', False)


@pytest.mark.parametrize('ledger,state,count', [
    (wuwa_ledger('33435'), 'exact', 4), (wuwa_ledger('334'), 'lower_bound', 3), (wuwa_ledger('5'), 'exact', 0), (wuwa_ledger('33435', known=2), 'lower_bound', 2),
    (wuwa_ledger('33435', missing=('pool_reset_sharing_rule', 'latest_records_confirmation')), 'unknown', None), (wuwa_ledger('3x5'), 'unknown', None), (wuwa_ledger('3' * 80 + '5'), 'unknown', None),
    (QueryResult({'pools': []}, None, 'ok', None), 'none', None), (None, 'none', None),
])
def test_wuwa_pity_uses_the_published_rule_when_none_was_set_by_hand(ledger, state, count):
    facts = overview.draw_facts('wuthering_waves', ledger, None, NOW)
    assert (facts['state'], facts['count'], facts['hard'], facts['available']) == (state, count, 80, None)


def test_wuwa_pity_equals_the_ledgers_own_count_once_the_rule_is_set(tmp_path):
    """The same imported draws through the real store, without and with the rule."""
    from game_assistant.accounts.models import AccountScope
    from game_assistant.wuwa_gacha import GachaStore
    scope = AccountScope('u', 'a', 'r')
    ledger = GachaStore.for_scope(scope, tmp_path, role_uid='123456789', server_id='server')
    draws = [{'uid': '123456789', 'server_id': 'server', 'time': f'2026-12-20 10:00:{second:02}', 'cardPoolType': '1', 'resourceType': '角色', 'resourceId': '1', 'name': '样例', 'qualityLevel': 5 if second == 3 else 3} for second in range(10)]
    ticket = ledger.preview(scope, draws, source='json_import', latest_confirmed=True, continuity_confirmed=True)
    ledger.commit_preview(scope, ticket['preview_id'])
    def read():
        payload = ledger.read(scope, 500, 0)
        return payload['pools'][0]['pity'], overview.draw_facts('wuthering_waves', QueryResult(payload, payload['coverage']['imported_at'], 'ok', False), None, NOW)
    own, facts = read()
    assert own['count'] is None and (facts['state'], facts['count']) == ('exact', 6)
    ledger.close()


def test_a_count_entered_by_hand_only_fills_what_the_ledger_cannot_tell():
    plan = {'balances': dict.fromkeys(('currency', 'limited', 'standard', 'weapon')), 'calibratedAt': None, 'useMoon': False, 'targets': [], 'income': [], 'pity': {'limited': {'pity': 40}}}
    exact = overview.draw_facts('wuthering_waves', wuwa_ledger('33435'), plan, NOW)
    guessed = overview.draw_facts('wuthering_waves', wuwa_ledger('334'), {**plan, 'calibratedAt': int(NOW.timestamp() * 1000)}, NOW)
    # Pulls made after the number was entered, or an unknown time of either, make it useless.
    drawn = datetime(2026, 12, 20, 10, 59, tzinfo=samples.BEIJING)
    for entered in (None, int((drawn - timedelta(minutes=1)).timestamp() * 1000)):
        found = overview.draw_facts('wuthering_waves', wuwa_ledger('334'), {**plan, 'calibratedAt': entered}, NOW)
        assert (found['state'], found['count'], found['left']) == ('lower_bound', 3, None)
    assert overview.draw_facts('wuthering_waves', None, plan, NOW)['state'] == 'manual'
    assert (exact['state'], exact['count']) == ('exact', 4) and (guessed['state'], guessed['count']) == ('manual', 40)
    # A plan without any balance pays for an unknown number of pulls, not for none.
    assert exact['available'] is None
    plan['balances'].update(currency=0, limited=0)
    assert overview.draw_facts('wuthering_waves', None, plan, NOW)['available'] == 0
    assert overview.draw_facts('endfield', None, None, NOW, access=False)['state'] == 'no_access'


def test_an_unreadable_ledger_says_so():
    service, _, _ = ask(samples.fake_accounts())
    def broken(scope, kind):
        raise PermissionError('PRIVATE path')
    service.query_service.private.ledger = broken
    text = service.query(samples.IDENTITY, 'overview')['text']
    assert text.count('抽卡记录读取失败') == 3 and 'PRIVATE' not in text


# --- the season of 战争回响

def test_the_end_of_a_season_comes_from_its_record_or_the_activity_of_the_same_name():
    from game_assistant.endfield_challenges import build_challenge_report
    def record(*rows, events=()):
        return overview.war_record(build_challenge_report({'kind': 'war', 'fetched_at': 'x', 'records': list(rows)}), list(events), NOW)
    season = {'name': '警觉赛季', 'stars': 21, 'start_at': moment(-8)}
    listed = {'name': '战争回响·警觉赛季', 'end_at': moment(14), 'end_estimated': True}
    assert record() is None and record(season)['end_at'] is None
    found = record({'name': '旧赛季', 'stars': 9, 'start_at': moment(-30), 'end_at': moment(-9)}, season, events=[{'name': '战争回响·别的赛季', 'end_at': moment(3)}, listed])
    assert (found['stars'], found['end_at'], found['end_estimated']) == (21, moment(14), True)
    found = record({**season, 'end_at': moment(5)}, events=[listed])
    assert (found['end_at'], found['end_estimated']) == (moment(5), False)
    assert record({**season, 'end_at': moment(-1)})['end_at'] == moment(-1)


async def test_the_picture_is_sent_for_every_state(monkeypatch):
    """The reply path with a stand-in renderer: a picture, and the text for a failed delivery."""
    class Queue:
        renderer = SimpleNamespace(invalidate_account=lambda *args: None)
        async def render(self, scope, result, **options):
            assert result.payload['render_snapshot']['kind'] == command
            return b'png'
    service, _, _ = ask(samples.fake_accounts(), render_queue=None)
    service.render_queue = Queue()
    for command in ('overview', 'help'):
        reply = await service.query_reply(samples.IDENTITY, command, image_requested=True, budget_seconds=5)
        assert base64.b64decode(reply['image']) == b'png' and reply['text']
