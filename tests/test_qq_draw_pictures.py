"""The pulls, the plan and the trial: what they read, say and leave out."""
from copy import deepcopy
from datetime import timedelta
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from game_assistant import draw_decisions, draw_odds
from game_assistant.accounts.models import QueryResult
from game_assistant.qq import assets, draw_decision, draw_sheet, overview, pull_sheet, render_snapshot as shared
from game_assistant.qq.browser_rendering import validate_snapshot
from game_assistant.qq.commands import parse_command
from game_assistant.qq.query_routes import QqQueryService
from game_assistant.qq.rendering import RenderedImage, RenderingUnavailable, RenderQueue

spec = importlib.util.spec_from_file_location('qq_samples', Path(__file__).resolve().parents[1] / 'scripts/qq_samples.py')
samples = importlib.util.module_from_spec(spec)
sys.modules['qq_samples'] = samples
spec.loader.exec_module(samples)

NOW = samples.NOW
SAMPLES = samples.draw_variants(NOW)
GAMES = {'wuthering_waves': 'kuro', 'nte': 'tajiduo', 'endfield': 'hypergryph'}


def ask(command, person, luck=None, monkeypatch=None, **options):
    """(service, context, text) of one message."""
    if luck is not None:
        monkeypatch.setattr(draw_decisions, 'SystemRandom', luck)
    accounts = samples.SampleAccounts()
    accounts.use(person)
    service = QqQueryService(SimpleNamespace(resolve_qq_identity=accounts.principal), accounts, SimpleNamespace(read=lambda game, capability: QueryResult(None, None, 'never', None)),
                             clock=lambda: NOW, dashboard_url='https://example.invalid', urls_approved=True, **options)
    parsed, context = parse_command(command), {}
    text = service.query(samples.GROUP, parsed.command, parsed.game, pool=parsed.pool, pulls=parsed.pulls, image_context=context)['text']
    return service, context, text


def data(command, person):
    return ask(command, person)[1]['render_snapshot']['display_data']


@pytest.mark.parametrize('name', SAMPLES)
def test_every_sample_is_a_valid_picture_that_names_nobody(name, monkeypatch):
    command, person, luck = SAMPLES[name]
    _, context, text = ask(command, person, luck, monkeypatch)
    snapshot = context['render_snapshot']
    assert snapshot['kind'] in ('pulls', 'plan', 'trial', 'tip') and validate_snapshot(snapshot) == snapshot
    both = text + json.dumps(snapshot, ensure_ascii=False)
    assert 'PRIVATE' not in both and 'example.invalid' not in both and len(text) <= 1800
    # Balances stay on the site, and so does the ledger: the picture has at most fifteen pulls.
    assert not any(word in both for word in ('9600', '6400', 'explicit:', 'balances', 'draw_id'))
    assert all(assets.safe_public_url(url) and mode in ('icon', 'event', 'portrait') for url, mode in shared.asset_requests(snapshot))
    assert '「' not in str(snapshot['display_data']) and '`' not in text


# --- commands

@pytest.mark.parametrize('new,old', [('鸣潮 抽卡', '鸣潮 保底'), ('异环 抽卡', '异环 保底 限定'), ('终末地 抽卡', '终末地 寻访战报'), ('鸣潮 抽卡规划', '鸣潮 决策'), ('异环 抽卡规划', '异环 规划'), ('终末地 抽卡规划', '终末地 概率')])
def test_the_former_words_give_the_same_picture(new, old):
    person = samples.fake_pulls()
    assert data(new, person) == data(old, person)


def test_a_former_word_with_a_pool_or_a_number_changes_what_it_named():
    person = samples.fake_pulls()
    weapon = data('鸣潮 保底 武器', person)
    assert weapon['head'] == {'state': 'lower_bound', 'count': 30, 'hard': 80, 'text': '武器活动唤取，更早的记录缺失，保底未知'}
    assert [pool['name'] for pool in weapon['pools']] == ['角色活动唤取', '常驻唤取'] and weapon['figures'][0]['value'] == '82'
    odds = data('异环 概率 武器 60', person)
    assert odds['hero']['label'] == '抽到真红' and [row['pulls'] for row in odds['odds']['bars'] if row['hot']] == [60] and '当期 S' in odds['odds']['title']
    # The first valid goal of the pool gives its name.
    assert data('鸣潮 概率 武器 40', person)['odds']['title'] == '抽多少次能抽到赫奕流明'


@pytest.mark.parametrize('game', ['鸣潮', '异环', '终末地'])
def test_without_a_saved_plan_only_a_number_has_an_answer(game):
    person = samples.fake_accounts()
    for part in person.values():
        part['plan'] = None
    for command in ('抽卡规划', '决策', '概率 武器'):
        assert '还没有抽卡规划' in ask(f'{game} {command}', person)[2]
    alone = data(f'{game} 概率 武器 80', person)
    assert alone['hero']['value'] == '100' and not alone['targets'] and not alone['figures'] and not alone['shared']
    assert ask(f'{game} 试抽 60', person)[1]['render_snapshot']['kind'] == 'trial'
    # Chance needs no plan: without a number it is 60 pulls.
    for command, note in (('试抽', '没有写次数，抽的是 60 次。'), ('试抽 武器', '没有写次数，抽的是 60 次。'), ('试抽 60', '')):
        trial = data(f'{game} {command}', person)
        assert trial['cells'] == 60 and note in ''.join(trial['notes']) and '还没有填' not in ''.join(trial['notes'])


@pytest.mark.parametrize('game', ['鸣潮', '异环', '终末地'])
def test_a_trial_needs_neither_binding_nor_account(game):
    from tests.test_qq_unified_queries import IDENTITY
    from game_assistant.qq.bindings import QqBindingError
    def nobody(identity):
        raise QqBindingError('unbound')
    # No account service at all: nothing of anyone can be read.
    service = QqQueryService(SimpleNamespace(resolve_qq_identity=nobody), None, None, clock=lambda: NOW)
    for text in ('试抽 60', '试抽', '试抽 武器 80'):
        parsed, context = parse_command(f'{game} {text}'), {}
        reply = service.query(IDENTITY, parsed.command, parsed.game, pool=parsed.pool, pulls=parsed.pulls, image_context=context)
        assert '还没有绑定' not in reply['text'] and '从 0 抽开始' in reply['text']
        assert context['render_snapshot']['kind'] == 'trial' and not context['grants'] and context['user_id'] is None
    for text in ('抽卡规划', '概率 60', '抽卡'):
        parsed = parse_command(f'{game} {text}')
        assert '还没有绑定' in service.query(IDENTITY, parsed.command, parsed.game, pool=parsed.pool, pulls=parsed.pulls)['text']


def test_pools_of_ten_refuse_other_numbers():
    for command, word in (('异环 试抽 武器 15', '试抽'), ('终末地 概率 武器 15', '概率')):
        text = ask(command, samples.fake_pulls())[2]
        assert '10 的倍数' in text and f'{word} 武器 80' in text
    assert parse_command('鸣潮 试抽 501').command == 'help' and parse_command('鸣潮 模拟 60') == parse_command('鸣潮 试抽 60')


# --- the pulls

@pytest.mark.parametrize('game', GAMES)
def test_the_count_is_the_one_of_the_overview(game):
    for change in ('', '手动填写', '至少', '已垫未知'):
        name = {'wuthering_waves': '鸣潮', 'nte': '异环', 'endfield': '终末地'}[game]
        command, person, _ = SAMPLES[f'{name}抽卡{change}']
        service, _, _ = ask(command, person)
        card = service._overview_card(game, service._accounts(service.bindings.resolve_qq_identity(None), game), None, None, {}, full=True)
        shown = data(command, person)
        states = {pool['name']: (pool['state'], pool['count']) for pool in shown['pools']}
        for kind, draw in zip(overview.POOLS[game], card['draws']):
            known = (draw['state'] if draw['state'] in pull_sheet.KNOWN else 'unknown', draw['count'])
            found = (shown['head']['state'], shown['head']['count']) if kind == 'limited' else states.get(draw_sheet.pool_name(game, kind), ('unknown', None))
            assert found == known, (change, kind)


def test_an_average_only_counts_what_is_exact_and_is_never_zero():
    person = samples.fake_pulls()
    assert [row['value'] for row in data('鸣潮 抽卡', person)['figures']] == ['236', '4', '61.3']
    assert [row['value'] for row in data('终末地 抽卡', person)['figures']] == ['212', '3', '40']
    for event in person['kuro']['ledger']['analytics']['pools'][0]['events']:
        event['interval'] = None
    assert [row['label'] for row in data('鸣潮 抽卡', person)['figures']] == ['共抽', '五星']


def test_unknown_counts_times_and_pools_say_so():
    nte = data(*SAMPLES['异环抽卡'][:2])
    assert (nte['rows'][-1]['name'], nte['rows'][-1]['count'], nte['rows'][-1]['text']) == ('错误的门', None, '弧盘研募，时间未知')
    wuwa, endfield = data(*SAMPLES['鸣潮抽卡已垫未知'][:2]), data(*SAMPLES['终末地抽卡已垫未知'][:2])
    assert '另有 7 抽的卡池没有认出来，没有归类。' in wuwa['notes'] and all('12' != pool['name'] for pool in wuwa['pools'])
    notes = ''.join(endfield['notes'])
    assert '基础寻访没有抽卡记录' in notes and '2 处缺口' in notes and '没有同步完' in notes and '“示例武库”这次没有读到' in notes and '最近一次读取失败' in notes
    assert [pool['name'] for pool in endfield['pools']] == ['武器申领'] and '每期重新算' in endfield['pools'][0]['text']


def test_the_two_sources_of_nte_are_named_and_never_added():
    person = samples.fake_pulls()
    both = data('异环 抽卡', person)
    assert both['figures'][0]['value'] == '268' and '塔吉多' in both['notes'][0] and '按导入的记录计算' in both['notes'][1]
    person['tajiduo']['gacha'] = None
    own = data('异环 抽卡', person)
    assert not any('塔吉多' in note for note in own['notes']) and own['figures'][0]['value'] == '268' and not own['rows']
    person = samples.fake_pulls()
    person['tajiduo']['gacha']['pools'] = person['tajiduo']['gacha']['pools'][:1]
    assert next(pool for pool in data('异环 抽卡', person)['pools'] if pool['name'] == '弧盘研募')['text'] == '共 80 抽，按导入的记录'
    person['tajiduo']['ledger'] = None
    assert '没有导入抽卡记录，塔吉多不提供已垫多少抽。' in data('异环 抽卡', person)['notes']


@pytest.mark.parametrize('count', [200, 500, 2000])
def test_a_long_history_keeps_every_total_and_a_short_list(count):
    ledger = samples.wuwa_history(count)
    person = samples.fake_pulls()
    person['kuro'].update(ledger=ledger, plan=None)
    shown = data('鸣潮 抽卡', person)
    best = sum(pool['rarity_distribution'].get('5', 0) for pool in ledger['pools'])
    assert ledger['total'] == count and len(shown['rows']) == min(15, best) and (f'更早的 {best - 15} 个没有列出' if best > 15 else '') == shown['more']
    assert int(shown['figures'][0]['value']) == next(pool['total'] for pool in ledger['pools'] if pool['pool'] == '1')
    # The single pulls never travel to the page.
    assert len(json.dumps(shown)) < 12000


def test_the_ledger_summary_counts_past_the_window_of_a_page():
    """A pool that was last drawn more than 500 pulls ago keeps its pity; the paged answer cannot tell it."""
    import sqlite3
    import threading
    from game_assistant.wuwa_gacha import GachaStore
    store = GachaStore(sqlite3.connect(':memory:'), threading.Lock())
    rows = [{'uid': 'a', 'server_id': 's', 'time': (NOW - timedelta(minutes=2000 - index)).strftime('%Y-%m-%d %H:%M:%S'), 'cardPoolType': '3' if index < 40 else '1', 'resourceType': '角色', 'resourceId': str(index), 'name': '样例',
             'qualityLevel': 5 if index in (10, 25) or index >= 40 and index % 70 == 0 else 3} for index in range(700)]
    store.commit_preview(store.preview(rows, 'a', 's', latest_confirmed=True, continuity_confirmed=True)['preview_id'], 'a', 's')
    facts = lambda payload: overview.draw_facts('wuthering_waves', QueryResult(payload, None, 'ok', False), None, NOW, 'standard')
    summary = store.summary('a', 's')
    assert (facts(summary)['state'], facts(summary)['count']) == ('exact', 14) and facts(store.read('a', 's', 500, 0))['state'] == 'unknown'
    assert summary['total'] == 700 and summary['gold_total'] == len(summary['gold']) == 11 and len(summary['items']) < 100
    events = {pool['id']: pool['events'] for pool in summary['analytics']['pools']}
    # The oldest of each has nothing before it: at least as many as the record holds.
    assert [(event['interval'], event.get('least')) for event in events['3']] == [(15, None), (None, 11)]
    assert events['1'][-1]['least'] == 31 and all('least' not in event for pool in store.read('a', 's')['analytics']['pools'] for event in pool['events'])


def test_a_break_or_an_unconfirmed_import_proves_no_minimum():
    import sqlite3
    import threading
    from game_assistant.wuwa_gacha import GachaStore
    store = GachaStore(sqlite3.connect(':memory:'), threading.Lock())
    rows = [{'uid': 'a', 'server_id': 's', 'time': f'2026-12-20 10:00:{index:02}', 'cardPoolType': '1', 'resourceType': '角色', 'resourceId': '1', 'name': '样例', 'qualityLevel': 5 if index == 30 else 3} for index in range(40)]
    store.import_records(rows, 'a', 's')
    assert 'least' not in store.summary('a', 's')['analytics']['pools'][0]['events'][0]


def test_a_failed_a_missing_and_an_empty_record_keep_their_notices():
    person = samples.fake_accounts()
    for part in person.values():
        part.update(plan=None, ledger=None)
    assert '导入抽卡记录' in ask('鸣潮 抽卡', person)[2]
    assert '还没有读到寻访记录' in ask('终末地 抽卡', person)[2]
    del person['hypergryph']
    assert '没有接入鹰角通行证' in ask('终末地 抽卡', person)[2]
    service, _, _ = ask('鸣潮 抽卡', person)
    def broken(scope, kind):
        raise OSError('PRIVATE path')
    service.query_service.private.ledger = broken
    text = service.query(samples.GROUP, 'gacha', 'wuthering_waves')['text']
    assert '读取抽卡记录时出错' in text and 'PRIVATE' not in text


# --- the plan

@pytest.mark.parametrize('value,shown', [(0, '0%'), (1, '100%'), (.00001, '不足 0.01%'), (.99999, '超过 99.99%'), (.0003, '0.03%'), (.9998, '99.98%'), (.706, '70.6%'), (.22, '22%'), (.0159, '1.6%')])
def test_what_is_not_certain_is_never_zero_or_a_hundred(value, shown):
    assert draw_sheet.percent_text(value) == shown


def test_the_plan_repeats_the_numbers_of_the_model():
    person = samples.fake_pulls()
    for name, provider, game in (('鸣潮', 'kuro', 'wuthering_waves'), ('异环', 'tajiduo', 'nte'), ('终末地', 'hypergryph', 'endfield')):
        shown, plan = data(f'{name} 抽卡规划', person), person[provider]['plan']
        result = draw_decisions.decide(game, plan, int(NOW.timestamp() * 1000))
        for row, target in zip(shown['targets'], result['targets']):
            assert [cell['value'] for cell in row['figures']] == [str(target['required']), str(target['projected']), draw_sheet.percent(target['probability'])[1]]
            assert f"{target['targetRemaining']} 抽" in row['advice'] and (f"还差 {target['guaranteeGap']} 抽" in row['advice']) == bool(target['guaranteeGap'])
        for bar in shown['odds']['bars']:
            state = (plan.get('pity') or {}).get(result['pool'], {})
            assert bar['value'] == draw_sheet.percent(draw_odds.analyze(game, result['pool'], state, bar['pulls'])['probability'])[1]


def test_the_chart_has_at_most_five_bars_and_none_beside_the_marked_one():
    for name, (command, person, _) in SAMPLES.items():
        if '规划' in command or '概率' in command:
            context = ask(command, person)[1]['render_snapshot']
            bars = [row['pulls'] for row in context['display_data']['odds']['bars']]
            hot = [row['pulls'] for row in context['display_data']['odds']['bars'] if row['hot']]
            assert 1 <= len(bars) <= 5 and bars == sorted(bars) and len(hot) <= 1, name
            assert all(abs(bar - hot[0]) >= 10 for bar in bars if hot and bar in (40, 80, 120, 160) and bar != hot[0] and bar != bars[-1]), name
    used = data(*SAMPLES['首保失效'][:2])['odds']
    assert [row['pulls'] for row in used['bars']] == [40, 62, 80, 120, 160] and '没有必定抽到' in used['notes'][-1]
    assert all(row['pulls'] % 10 == 0 for row in data('终末地 概率 武器 50', samples.fake_pulls())['odds']['bars'])


def test_a_target_is_plain_text_and_only_an_official_name_has_a_picture():
    shown = data(*SAMPLES['鸣潮目标很多'][:2])
    names = [row['name'] for row in shown['targets']]
    assert len(names) == 5 and '还有 2 个目标没有列出' in shown['more'] and '七' not in names[0] and names[0].endswith('…') and len(names[0]) == 16
    assert names[1] == 'b CQ:at,qq=1 /b' and not any(shown['targets'][1][key] for key in ('art', 'icon', 'big'))
    assert shown['targets'][2]['art'] == '今汐' and shown['targets'][4]['icon'] and shown['targets'][4]['item'] and not shown['targets'][3]['icon']


def test_goals_that_are_missing_due_or_standing():
    none, due, standing = (data(*SAMPLES[name][:2]) for name in ('鸣潮没有目标', '目标都截止', '常驻目标'))
    assert (none['hero']['label'], none['hero']['value'], none['targets']) == ('现在够抽', '74', []) and '还没有填目标' in none['hero']['text'] and '都截止了' in due['hero']['text']
    assert any('`网站`' in note for note in none['notes'])
    assert standing['hero']['label'] == '出 S' and standing['targets'][0]['figures'][2]['label'] == '出 S 的概率' and '抽不了指定的角色' in standing['targets'][0]['advice']
    # With a standing goal nobody can promise all of them.
    many = samples.fake_pulls()
    many['kuro']['plan']['targets'][1]['pool'] = 'standard'
    assert '都抽到的概率' not in data('鸣潮 抽卡规划', many)['more']


def test_an_unknown_balance_is_a_minimum():
    person = samples.fake_pulls()
    person['kuro']['plan']['balances']['currency'] = None
    shown = data('鸣潮 抽卡规划', person)
    assert {row['prefix'] for row in shown['figures']} == {'至少'} and '到时至少够抽' in shown['hero']['text'] and shown['targets'][0]['figures'][1]['label'] == '到时至少够抽'


# --- the trial

def test_a_trial_shows_every_pull_and_what_came_out(monkeypatch):
    shown = ask(*SAMPLES['鸣潮试抽'], monkeypatch)[1]['render_snapshot']['display_data']
    assert (shown['cells'], shown['left'], shown['marks']) == (120, 0, [{'pull': 68, 'hit': False}, {'pull': 107, 'hit': True}])
    assert [(row['title'], row['text'], row['note'], row['look']) for row in shown['events']] == [('第 68 抽', '五星，不是当期角色', '', 'top'), ('第 107 抽', '当期五星', '又抽了 39 抽', 'hit')]
    none = ask(*SAMPLES['异环试抽'], monkeypatch)[1]['render_snapshot']['display_data']
    assert (none['cells'], none['left'], none['hero']['title']) == (60, 18, '60 抽没出 S')
    standing = ask(*SAMPLES['常驻试抽'], monkeypatch)[1]['render_snapshot']['display_data']
    assert all(mark['hit'] for mark in standing['marks']) and standing['hero']['unit'] == '抽，出了五星'


def test_a_plan_says_that_coming_resources_count_but_not_how_much_when_or_how_many():
    person = samples.fake_pulls()
    plan = person['kuro']['plan']
    deadline, first = plan['targets'][0]['deadline'], plan['income'][0]
    def shown():
        _, context, text = ask('鸣潮 抽卡规划', person)
        content = context['render_snapshot']['display_data']
        return content, text + json.dumps(content, ensure_ascii=False)
    one, words = shown()
    assert '在网站上填的，算上了截止前会到账的资源。' in words
    assert '4800' not in words and '1月5日' not in words
    plan['income'] = [first, {**first, 'at': first['at'] + 86400000}, {'resource': 'limited', 'amount': 7, 'at': first['at']}]
    several, words = shown()
    assert several['notes'] == one['notes'] and not any(word in words for word in ('笔资源', '7 张', '1月6日'))
    # The plan still counts them.
    assert several['targets'][0]['figures'][1] != one['targets'][0]['figures'][1]
    for income in ([], [{**first, 'at': deadline + 1}], [{**first, 'resource': 'moon'}]):
        plan['income'] = income
        assert '到账' not in shown()[1]


def test_a_long_trial_lists_eight_and_counts_the_rest(monkeypatch):
    shown = ask(*SAMPLES['鸣潮试抽五百'], monkeypatch)[1]['render_snapshot']['display_data']
    assert shown['cells'] == 500 and len(shown['events']) == 8 and shown['more'] == f"还有 {len(shown['marks']) - 8} 个没有列出" and not shown['tens']
    ten = ask(*SAMPLES['终末地武器试抽'], monkeypatch)[1]['render_snapshot']['display_data']
    assert ten['tens'] and ten['cells'] == 80


def test_a_trial_with_nothing_to_spend_asks_for_a_number():
    person = samples.fake_pulls()
    person['kuro']['plan'].update(balances={'currency': 0, 'limited': 0, 'standard': 0, 'weapon': 0}, income=[], targets=[])
    assert '试抽 60' in ask('鸣潮 试抽', person)[2]


# --- privacy, cache and delivery

@pytest.mark.parametrize('command,change', [
    ('鸣潮 抽卡', lambda content: content.update(balances=1)), ('鸣潮 抽卡', lambda content: content['rows'][0].update(draw_id='1')), ('鸣潮 抽卡', lambda content: content['rows'][0].update(icon='https://evil.invalid/a.png')),
    ('鸣潮 抽卡', lambda content: content['rows'].extend(content['rows'] * 5)), ('鸣潮 抽卡规划', lambda content: content['targets'][0].update(name='123456789')), ('鸣潮 抽卡规划', lambda content: content['hero'].update(text='https://evil.invalid')),
    ('鸣潮 试抽 60', lambda content: content.update(cells='60'))])
def test_only_known_fields_pass(command, change):
    snapshot = deepcopy(ask(command, samples.fake_pulls())[1]['render_snapshot'])
    assert validate_snapshot(snapshot) == snapshot
    change(snapshot['display_data'])
    with pytest.raises(RenderingUnavailable):
        validate_snapshot(snapshot)


async def test_new_data_a_new_trial_and_another_person_make_a_new_picture_and_a_lost_binding_none(monkeypatch):
    class Renderer:
        asset_cache = None
        def __init__(self):
            self.seen = []
        async def render_summary_async(self, scope, result, **options):
            self.seen.append((scope.user_id, json.dumps(result.payload['snapshot_fingerprints']), json.dumps(result.payload['render_snapshot'])))
            return RenderedImage(b'png')
        def invalidate_account(self, user):
            self.seen.append(user)
    monkeypatch.setattr(draw_decisions, 'SystemRandom', samples.Rolls(seed=3))
    changes = {
        '鸣潮 抽卡': lambda person: person['kuro']['ledger']['pools'][0]['pity'].update(count=13), '终末地 抽卡规划': lambda person: person['hypergryph']['plan']['balances'].update(currency=500 * 41), '异环 试抽 200': None,
    }
    for command, change in changes.items():
        renderer, person = Renderer(), samples.fake_pulls()
        queue = RenderQueue(renderer)
        service, _, _ = ask(command, person, render_queue=queue)
        parsed = parse_command(command)
        async def reply():
            return await service.query_reply(samples.GROUP, parsed.command, parsed.game, pool=parsed.pool, pulls=parsed.pulls, image_requested=True, budget_seconds=10)
        assert 'image' in await reply()
        if change is None:
            rolls = samples.Rolls(seed=9)
            monkeypatch.setattr(draw_decisions, 'SystemRandom', rolls)
        else:
            assert 'image' in await reply()
            assert renderer.seen[0] == renderer.seen[1], 'the same content may come from the cache'
            change(person)
            service.query_service.use(person)
        assert 'image' in await reply()
        first, last = renderer.seen[0], renderer.seen[-1]
        assert first[0] == 'sample' and first[1] != last[1] and first[2] != last[2], command
        draw = renderer.render_summary_async
        async def unbound(*args, **options):
            service.query_service.bound = False
            return await draw(*args, **options)
        renderer.render_summary_async = unbound
        answer = await reply()
        assert 'image' not in answer and '绑定或授权已变更' in answer['text'] and renderer.seen[-1] == 'sample', command
        await queue.aclose()


def test_the_cache_key_belongs_to_one_person(tmp_path):
    from game_assistant.accounts.models import AccountScope
    from game_assistant.qq.browser_rendering import BrowserRenderer
    (tmp_path / 'render-b.html').write_text('x')
    renderer = BrowserRenderer(dist_path=str(tmp_path))
    result = QueryResult({'text': 'x', 'render_snapshot': ask('鸣潮 抽卡', samples.fake_pulls())[1]['render_snapshot']}, NOW.isoformat(), 'ok', None)
    assert renderer.cache_key(AccountScope('one', 'a', 'r'), result) != renderer.cache_key(AccountScope('two', 'a', 'r'), result)


def test_the_help_names_the_chance_again():
    from game_assistant.qq.commands import REGISTRY
    assert next(entry.description for entry in REGISTRY if entry.command == 'draw_plan') == '够抽多少次，抽到目标的概率'
    listed = {entry.command for entry in REGISTRY if entry.section}
    assert not listed & {'draw_pity', 'draw_odds', 'draw_decision'}
