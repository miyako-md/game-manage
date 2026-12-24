"""Exploration, challenges, income, property, teams, the ship and the medals: what they read, say and leave out."""
from copy import deepcopy
from datetime import timedelta
from functools import lru_cache
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import pytest

from game_assistant.accounts.models import AccountScope, QueryResult
from game_assistant.qq import assets, render_snapshot as shared, report_sheet
from game_assistant.qq.browser_rendering import BrowserRenderer, validate_snapshot
from game_assistant.qq.commands import parse_command
from game_assistant.qq.query_routes import QqQueryService
from game_assistant.qq.rendering import RenderedImage, RenderingUnavailable, RenderQueue

spec = importlib.util.spec_from_file_location('qq_samples', Path(__file__).resolve().parents[1] / 'scripts/qq_samples.py')
samples = importlib.util.module_from_spec(spec)
sys.modules['qq_samples'] = samples
spec.loader.exec_module(samples)

NOW = samples.NOW
SAMPLES = samples.report_variants(NOW)
KINDS = {'鸣潮探索': 'lands', '鸣潮挑战': 'combat', '鸣潮资源': 'income', '异环探索': 'areas', '异环成就': 'achievements', '异环房产': 'houses', '异环车辆': 'cars', '异环配队': 'teams',
         '终末地探索': 'regions', '终末地挑战': 'challenges', '终末地帝江号': 'ship', '终末地奖章': 'medals'}
# Commands that read an account of their own.
PRIVATE = [name for name in KINDS if name != '异环配队']


def ask(command, person, teams=None, **options):
    """(service, context, text) of one message."""
    accounts = samples.SampleAccounts()
    accounts.use(person)
    never = QueryResult(None, None, 'never', None)
    public = SimpleNamespace(read=lambda game, capability: QueryResult(teams, NOW.isoformat(), 'ok', None) if capability == 'teams' and teams else never)
    service = QqQueryService(SimpleNamespace(resolve_qq_identity=accounts.principal), accounts, public, clock=lambda: NOW, dashboard_url='https://example.invalid', urls_approved=True, **options)
    parsed, context = parse_command(command), {}
    text = service.query(samples.GROUP, parsed.command, parsed.game, image_context=context)['text']
    return service, context, text


def data(name, person=None):
    command, own, teams = SAMPLES[name]
    return ask(command, person or own, teams)[1]['render_snapshot']['display_data']


@lru_cache(maxsize=None)
def _said(name):
    return ask(*SAMPLES[name])[2]


def changed(change):
    person = samples.fake_reports(NOW)
    change(person)
    return person


def strings(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from strings(item)
    elif isinstance(value, list):
        for item in value:
            yield from strings(item)
    elif isinstance(value, str):
        yield value


# --- every picture

@pytest.mark.parametrize('name', SAMPLES)
def test_every_sample_is_a_valid_picture_that_names_nobody(name):
    _, context, text = ask(*SAMPLES[name])
    snapshot = context['render_snapshot']
    assert snapshot['kind'] == next(kind for start, kind in KINDS.items() if name.startswith(start))
    assert validate_snapshot(snapshot) == snapshot and len(text) <= 1800
    both = text + json.dumps(snapshot, ensure_ascii=False)
    assert 'PRIVATE' not in both and 'example.invalid' not in both
    # Numbers of characters, places and the raw values of the source stay behind; only addresses of public pictures have some.
    shown = ' '.join(word for word in strings(snapshot['display_data']) if not word.startswith('https://'))
    assert not any(word in shown + text for word in ('char_', 'map01', 'map02', 'vehicle0', 'bigword', 'role_id', 'physicalStrength', 'nan', 'None'))
    assert all(assets.safe_public_url(url) and mode in ('icon', 'event', 'portrait') for url, mode in shared.asset_requests(snapshot))


def test_the_kinds_and_their_words_belong_together():
    assert set(KINDS.values()) == set(report_sheet.SHAPES) == set(report_sheet.WORDS) and set(KINDS.values()) <= shared.SHEET_KINDS


@pytest.mark.parametrize('name', KINDS)
def test_the_text_says_what_the_picture_shows(name):
    shown, text = data(name), _said(name)
    top = shown['hero']
    for word in filter(None, (top['title'], top['label'], top['value'], top['text'])):
        assert word in text, word
    for row in shown.get('rows', ()):
        assert row['name'] in text
    for note in shown['notes']:
        assert note.replace(' `', '「').replace('`', '」') in text


@pytest.mark.parametrize('name', PRIVATE)
def test_an_old_reading_says_so_in_picture_and_text(name):
    text = _said(name + '缺数据')
    assert '读取失败' in text and ('数据停在' in text or '旧数据' in text)
    assert '更新于 20:27' not in text.splitlines()[-1]


@pytest.mark.parametrize('name', PRIVATE)
def test_an_expired_authorization_is_named_beside_the_old_numbers(name):
    person = samples.fake_reports(NOW)
    for part in person.values():
        part.update(state='auth_expired')
    text = ask(SAMPLES[name][0], person)[2]
    assert '授权已过期' in text and '更新于' not in text.splitlines()[-1]


@pytest.mark.parametrize('name', PRIVATE)
def test_nothing_read_is_a_tip_and_never_a_zero(name):
    keys = ('exploration', 'combat', 'resources', 'progress', 'realestate', 'vehicles')
    def empty(person):
        for part in person.values():
            for key in keys:
                part.pop(key, None)
            if 'account' in part:
                part['account'] = {'base': part['account'].get('base')}
    _, context, text = ask(SAMPLES[name][0], changed(empty))
    assert context['render_snapshot']['kind'] == 'tip' and '还没有' in text and ' 0 ' not in text


# --- 鸣潮

def test_the_nearly_finished_areas_are_the_highest_and_the_unknown_ones_are_not_counted():
    shown = data('鸣潮探索')
    assert (shown['hero']['value'], shown['hero']['unit']) == ('15', '/ 52 个区域') and '另有 1 个区域未知' in shown['hero']['text']
    near = [row['now'] for row in shown['near']]
    assert near == sorted(near, reverse=True) and len(near) == 4 and all(85 <= value < 100 for value in near)
    for region in shown['regions']:
        values = [row['now'] for row in region['open']]
        known = [value for value in values if value is not None]
        assert known == sorted(known, reverse=True) and values[:len(known)] == known, 'unknown areas come last'
    # The number of a region is the one of the source, no average of its areas.
    assert shown['regions'][0]['value'] == '66.56%' and '不是各区域的平均' in ''.join(shown['notes'])
    assert [row['word'] for row in shown['small']] == ['', '还没开始']


def test_an_unknown_echo_level_is_no_zero():
    person = changed(lambda person: person['kuro']['exploration']['detections']['by_level'].update(怒涛级=None))
    assert {row['name']: row['value'] for row in data('鸣潮探索', person)['echoes']['levels']} == {'海啸级': '12', '怒涛级': '未知', '巨浪级': '67', '轻波级': '96'}


def test_many_areas_share_one_picture_and_the_rest_is_counted():
    shown = data('鸣潮探索特别多')
    assert len(shown['regions']) <= 6 and sum(len(region['open']) for region in shown['regions']) <= 48
    assert any('没有列出' in region['more'] for region in shown['regions']) and any('个地区没有列出' in note for note in shown['notes'])


def test_the_tower_adds_what_is_known_and_a_floor_without_stars_is_unknown():
    shown = data('鸣潮挑战')
    assert (shown['hero']['value'], shown['hero']['unit']) == ('30', '/ 36 星') and '还有 19 天' in shown['hero']['text']
    assert [area['value'] for area in shown['tower']['areas']] == ['12', '6', '12']
    assert [floor['stars'] for floor in shown['tower']['areas'][1]['floors']] == [3, 3, 0, 0]
    # The rank and the score of one half do not make up the score of the other one.
    halves = shown['sea']['zones'][0]['stages'][1]['halves']
    assert [half['value'] for half in halves] == ['4,400', ''] and halves[1]['text'] == '没有数据'
    assert shown['sea']['zones'][1]['text'].startswith('得分未知')
    bare = data('鸣潮挑战缺数据')
    assert bare['hero']['title'] == '逆境深塔' and '星数未知' in bare['hero']['text'] and bare['bosses']['missing'] == '战术全息的数据读取失败'


def test_the_best_clear_of_a_boss_is_the_hardest_one():
    shown = data('鸣潮挑战')['bosses']['rows']
    assert [(row['name'], row['text'], row['value']) for row in shown][:2] == [('角', '难度 6', '208'), ('无归的谬误', '难度 5', '142')]


def test_a_season_that_is_over_waits_for_the_next_reading():
    person = changed(lambda person: person['kuro']['combat']['tower']['data'].update(season_end_at=(NOW - timedelta(hours=1)).isoformat()))
    assert '已重置，等待更新' in data('鸣潮挑战', person)['hero']['text']


def test_the_share_of_a_source_needs_all_of_them():
    shown = data('鸣潮资源')
    assert [row['share'] for row in shown['coin']['rows']] == ['35%', '28%', '22%', '5%', '5%', '5%'] and shown['star']['rows'][-1]['value'] == '未知' and not shown['star']['rows'][-1]['share']
    assert not any(row['share'] for row in data('鸣潮资源缺数据')['coin']['rows'])
    many = data('鸣潮资源特别多')
    assert len(many['star']['rows']) == len(many['coin']['rows']) == 8 and '没有列出' in many['star']['more'] + many['star']['rows'][-1]['name']


# --- 异环

def test_an_area_without_a_goal_is_neither_done_nor_a_remainder():
    shown = data('异环探索')
    last = shown['rows'][-1]
    assert last['name'] == '桥间地' and '没有给出目标' in _said('异环探索') and last['max'] is None
    assert '还差 560' in shown['hero']['text']
    # More than the goal stays the number of the source.
    assert '支线 14 / 13' in _said('异环探索') and '壁画 未知 / 30' in _said('异环探索')


def test_the_achievements_say_when_the_source_counts_more_than_there_are():
    shown = data('异环成就')
    assert '完成了 55%' in shown['hero']['text'] and '引力的完成数比目标多' in ''.join(shown['notes'])
    assert [row['value'] for row in data('异环成就缺数据')['figures']] == ['未知', '87', '未知']
    assert len(data('异环成就特别多')['rows']) == 40 and '没有列出' in data('异环成就特别多')['more']


def test_a_house_names_its_residents_but_never_their_numbers():
    shown = data('异环房产')
    assert [[person['name'] for person in row['people']] for row in shown['rows']][:2] == [['早雾', '娜娜莉', '真红'], ['明音']]
    assert '还缺 唱片机、书架、落地窗帘' in _said('异环房产') and shown['left'] == 3
    bare = data('异环房产缺数据')
    # 9999 is nobody the game has published, and an unknown ownership is not counted on either side.
    assert '9999' not in str(bare) and '另有 1 人' in _said('异环房产缺数据') and '山间别墅没有写明是否拥有' in ''.join(bare['notes'])
    assert bare['hero']['title'] == '房产数未知' and '至少还缺' in bare['hero']['text']


def test_the_car_on_show_comes_first_and_the_others_by_speed():
    shown = data('异环车辆')
    assert [row['shown'] for row in shown['rows']] == [True, False, False, False, False]
    speeds = [int(row['value']) for row in shown['rows'][1:]]
    assert speeds == sorted(speeds, reverse=True) and '最快的是夜航' in shown['hero']['text']
    bare = data('异环车辆缺数据')
    assert [row['value'] for row in bare['rows']][-2:] == ['', ''] and bare['hero']['text'].startswith('已知最快的是') and '-1' not in str(bare)


def test_teams_are_those_with_an_own_character_and_public_for_everybody_else():
    everybody, own = data('异环配队'), ask(*SAMPLES['异环配队按已有角色'])
    assert len(everybody['rows']) == 4 and '只列你有' not in everybody['hero']['text']
    shown = own[1]['render_snapshot']['display_data']
    # 主角·零配队 names no known character, so nobody can say that it does not fit.
    assert [row['name'] for row in shown['rows']] == ['早雾配队', '主角·零配队'] and '只列你有对应角色的 2 队' in shown['hero']['text']
    # What decides is private, so the answer belongs to that user; the public one to nobody.
    assert own[1]['user_id'] == 'sample' and len(own[1]['grants']) == 1
    public = ask(*SAMPLES['异环配队'])[1]
    assert public['user_id'] is None and not public['grants']


# --- 终末地

def test_a_sum_with_an_unknown_part_is_unknown():
    shown = data('终末地探索')
    assert shown['hero']['value'] == '36' and '一共还差 43 个' in shown['hero']['text']
    assert [row['name'] for row in shown['rows']] == ['四号谷地', '武陵']
    assert [cell['value'] for cell in shown['rows'][1]['sums']] == ['3', '5', '', '', ''] and '合计写未知' in ''.join(shown['notes'])
    partly = changed(lambda person: person['skland']['account']['regions'][0]['levels'][0].pop('chests'))
    assert data('终末地探索', partly)['hero']['prefix'] == '至少'


def test_challenges_read_three_kinds_on_their_own():
    shown = data('终末地挑战')
    assert shown['hero']['value'] == '21' and [week['value'] for week in shown['war']['weeks']] == ['12', '9']
    assert shown['war']['text'] == '赛季更新于 20:27' and shown['monument']['text'] == '12月21日 的数据'
    # One stage of four passed ones is unknown, so there may be more.
    assert shown['monument']['records'][0]['unit'] == '至少通关 4 关'
    bare = data('终末地挑战缺数据')
    assert bare['war']['missing'] == '战争回响读取失败' and bare['monument']['missing'] == '影拓丰碑读取失败' and bare['crisis']['figures'][0]['value'] == '未知'


def test_only_a_known_mood_under_twenty_is_low():
    shown = data('终末地帝江号')
    people = {row['name']: row for room in shown['rooms'] for row in room['people']}
    assert {name for name, row in people.items() if row['low']} == {'弧光', '小刻'} and shown['hero']['value'] == '2'
    assert (people['佩丽卡']['value'], people['佩丽卡']['now'], people['佩丽卡']['low']) == ('', None, False)
    assert [(row['name'], row['text']) for row in shown['empty']] == [('培育舱', '2 级，没有安排干员'), ('会客室', '等级和干员未知')]
    good = data('终末地帝江号都正常')
    assert (good['hero']['label'], good['hero']['value'], good['hero']['text']) == ('进驻', '8', '心情都不低于 20%')


def test_the_newest_medals_are_listed_and_all_are_counted():
    shown = data('终末地奖章')
    assert shown['hero']['value'] == '54' and sum(int(row['value']) for row in shown['kinds']) == 54 and shown['kinds'][-1]['name'] == '未分类'
    assert len(shown['rows']) == 16 and shown['rows'][0]['name'] == '远行者' and shown['more'] == '更早的 38 枚没有列出。'
    bare = data('终末地奖章缺数据')
    assert '已镀层' not in bare['hero']['text'] and '已知最近一枚' in bare['hero']['text']
    assert [row['name'] for row in data('终末地奖章特别多')['kinds']][-1] == '其余分类'


# --- privacy, cache and delivery

@pytest.mark.parametrize('name,change', [
    ('鸣潮探索', lambda content: content.update(uid='1')), ('鸣潮挑战', lambda content: content['tower']['areas'][0]['floors'][0].update(role_id=1)), ('鸣潮资源', lambda content: content['hero'].update(text='https://evil.invalid')),
    ('异环房产', lambda content: content['rows'][0].update(big='https://evil.invalid/a.png')), ('异环配队', lambda content: content['rows'][0].update(owned_role_names=['早雾'])),
    ('异环成就', lambda content: content['rows'].extend(content['rows'] * 9)), ('终末地帝江号', lambda content: content['rooms'][0]['people'][0].update(id='char_1')),
    ('终末地奖章', lambda content: content['rows'][0].update(icon='https://evil.invalid/a.png')), ('终末地挑战', lambda content: content['war']['weeks'][0].update(value=12))])
def test_only_known_fields_and_official_pictures_pass(name, change):
    snapshot = deepcopy(ask(*SAMPLES[name])[1]['render_snapshot'])
    assert validate_snapshot(snapshot) == snapshot
    change(snapshot['display_data'])
    with pytest.raises(RenderingUnavailable):
        validate_snapshot(snapshot)


CHANGES = {
    '鸣潮探索': lambda person: person['kuro']['exploration']['country_groups'][0].update(progress=70.0), '鸣潮挑战': lambda person: person['kuro']['combat']['tower']['data']['difficulty_list'][2]['tower_area_list'][1].update(star=9),
    '鸣潮资源': lambda person: person['kuro']['resources']['current']['data'].update(total_star=6000), '异环探索': lambda person: person['tajiduo']['exploration']['areas'][0].update(current=1769),
    '异环成就': lambda person: person['tajiduo']['progress'].update(gold=15), '异环房产': lambda person: person['tajiduo']['realestate'].update(owned_count=4), '异环车辆': lambda person: person['tajiduo']['vehicles'].update(owned_count=6),
    '终末地探索': lambda person: person['skland']['account']['regions'][0].update(level=13), '终末地挑战': lambda person: person['skland']['combat']['reports'][2]['summary'].update(highest=901),
    '终末地帝江号': lambda person: person['skland']['account']['ship'][0].update(level=5), '终末地奖章': lambda person: person['skland']['account']['achievements'].update(count=55),
}


@pytest.mark.parametrize('name', PRIVATE)
async def test_new_data_makes_a_new_picture_and_a_lost_binding_none(name):
    class Renderer:
        asset_cache = None
        def __init__(self):
            self.seen = []
        async def render_summary_async(self, scope, result, **options):
            self.seen.append((scope.user_id, json.dumps(result.payload['snapshot_fingerprints']), json.dumps(result.payload['render_snapshot'])))
            return RenderedImage(b'png')
        def invalidate_account(self, user):
            self.seen.append(user)
    renderer, person = Renderer(), samples.fake_reports(NOW)
    queue = RenderQueue(renderer)
    service, _, _ = ask(SAMPLES[name][0], person, render_queue=queue)
    parsed = parse_command(SAMPLES[name][0])
    async def reply():
        return await service.query_reply(samples.GROUP, parsed.command, parsed.game, image_requested=True, budget_seconds=10)
    assert 'image' in await reply() and 'image' in await reply()
    assert renderer.seen[0] == renderer.seen[1], 'the same content may come from the cache'
    CHANGES[name](person)
    service.query_service.use(person)
    assert 'image' in await reply()
    first, last = renderer.seen[0], renderer.seen[-1]
    assert first[0] == 'sample' and first[1] != last[1] and first[2] != last[2]
    draw = renderer.render_summary_async
    async def unbound(*args, **options):
        service.query_service.bound = False
        return await draw(*args, **options)
    renderer.render_summary_async = unbound
    answer = await reply()
    assert 'image' not in answer and '绑定或授权已变更' in answer['text'] and renderer.seen[-1] == 'sample'
    await queue.aclose()


def test_the_cache_key_belongs_to_one_person(tmp_path):
    for name in ('render.html', 'render-a.html', 'render-b.html'):
        (tmp_path / name).write_text('x')
    renderer = BrowserRenderer(template='a', dist_path=str(tmp_path))
    for name in ('鸣潮探索', '异环配队按已有角色', '终末地帝江号'):
        result = QueryResult({'text': 'x', 'render_snapshot': ask(*SAMPLES[name])[1]['render_snapshot']}, NOW.isoformat(), 'ok', None)
        assert renderer.cache_key(AccountScope('one', 'a', 'r'), result) != renderer.cache_key(AccountScope('two', 'a', 'r'), result)


def test_pictures_taken_off_the_new_page_bring_the_former_ones_back(monkeypatch):
    monkeypatch.setattr(shared, 'SHEET_KINDS', shared.SHEET_KINDS - set(report_sheet.SHAPES))
    for name in KINDS:
        snapshot = ask(*SAMPLES[name])[1]['render_snapshot']
        assert snapshot['kind'] == 'game_snapshot' and validate_snapshot(snapshot) == snapshot, name
