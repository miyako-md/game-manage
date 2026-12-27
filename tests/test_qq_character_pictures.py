"""One character, all characters and the guides: what they read, say and leave out."""
import asyncio
from copy import deepcopy
from datetime import datetime, timedelta
from io import BytesIO
import importlib.util
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from PIL import Image
import pytest

from game_assistant import web_art
from game_assistant.accounts.models import QueryResult
from game_assistant.qq import assets, guides, render_snapshot as shared, role_sheet
from game_assistant.qq.bindings import QqBindingError
from game_assistant.qq.browser_rendering import validate_snapshot
from game_assistant.qq.commands import parse_command
from game_assistant.qq.query_routes import QqQueryService
from game_assistant.qq.rendering import RenderedImage, RenderingUnavailable, RenderQueue

spec = importlib.util.spec_from_file_location('qq_samples', Path(__file__).resolve().parents[1] / 'scripts/qq_samples.py')
samples = importlib.util.module_from_spec(spec)
sys.modules['qq_samples'] = samples
spec.loader.exec_module(samples)

NOW = samples.NOW
SAMPLES = samples.character_variants(NOW)


def ask(command, person, **options):
    """(service, context, text) of one message."""
    accounts = samples.SampleAccounts()
    accounts.use(person)
    service = QqQueryService(SimpleNamespace(resolve_qq_identity=accounts.principal), accounts, SimpleNamespace(read=lambda game, capability: QueryResult(None, None, 'never', None)),
                             clock=lambda: NOW, dashboard_url='https://example.invalid', urls_approved=True, **options)
    parsed, context = parse_command(command, owned=lambda *_: True), {}
    text = service.query(samples.GROUP, parsed.command, parsed.game, role_name=parsed.role_name, image_context=context)['text']
    return service, context, text


def data(context):
    return context['render_snapshot']['display_data']


@pytest.mark.parametrize('name', SAMPLES)
def test_every_sample_is_a_valid_picture_without_identifiers(name):
    _, context, text = ask(*SAMPLES[name])
    snapshot = context['render_snapshot']
    assert snapshot['kind'] in ('role', 'roster', 'guide') and validate_snapshot(snapshot) == snapshot
    both = text + json.dumps(snapshot, ensure_ascii=False)
    assert 'PRIVATE' not in both and 'account_id' not in both and '"role_id"' not in both and 'op-1' not in both and 'example.invalid' not in both
    assert all(assets.safe_public_url(url) and mode in ('icon', 'event', 'portrait') for url, mode in shared.asset_requests(snapshot))


@pytest.mark.parametrize('new,old', [('鸣潮 今汐', '鸣潮 角色 今汐'), ('异环 真红', '异环 角色 真红'), ('终末地 伊冯', '终末地 干员 伊冯'), ('鸣潮 今汐 攻略', '鸣潮 攻略 今汐')])
def test_the_former_words_give_the_same_picture(new, old):
    person = samples.fake_characters()
    assert ask(new, person)[1]['render_snapshot'] == ask(old, person)[1]['render_snapshot']


# --- one character

def test_one_character_of_every_game_carries_its_reading_score_and_guide():
    wuwa, nte, endfield = (data(ask(*SAMPLES[name])[1]) for name in ('今汐', '真红', '伊冯'))
    assert (wuwa['art'], wuwa['guide'], nte['art'], nte['guide'], endfield['art'], endfield['guide']) == ('今汐', '今汐', '真红', '真红', '伊冯', '伊冯')
    assert [item['value'] for item in wuwa['detail']['assessment']['item_results']][:4] == ['37.22', '36.58', '36.58', '35.96'] and wuwa['detail']['assessment']['partial'] is True
    assert nte['entry']['assessment']['attribution'] == 'nte_workshop' and nte['detail'] is None and nte['observed'] is None
    assert endfield['entry']['weapon']['name'] == '艺术暴君' and endfield['entry']['obtained_at'].startswith('2026-09-15') and endfield['observed']['fetched_at'] == endfield['source']['fetched_at']
    # The catalogue fills in every icon the source left out.
    assert all(row['icon_url'] for row in wuwa['detail']['role_attribute_list']) and wuwa['detail']['weapon_data']['weapon']['weapon_icon'] and endfield['entry']['weapon']['icon_url']
    assert all(echo['phantom_prop']['icon_url'] and echo['fetter_detail']['icon_url'] for echo in wuwa['detail']['phantom_data']['equip_phantom_list'])


@pytest.mark.parametrize('kind', [int, str])
def test_the_score_of_an_echo_keeps_the_nine_digits_it_is_found_by(kind):
    """The number was hidden as a private one, and every echo was shown as not scored."""
    person = samples.fake_characters()
    for detail in person['kuro']['details'].values():
        for echo in detail['phantom_data']['equip_phantom_list']:
            echo['phantom_prop']['phantom_id'] = kind(echo['phantom_prop']['phantom_id'])
    detail = data(ask('鸣潮 今汐', person)[1])['detail']
    worn = [str(echo['phantom_prop']['phantom_id']) for echo in detail['phantom_data']['equip_phantom_list']]
    assert len(worn) == 5 and all(len(number) == 9 for number in worn)
    assert [item['item_id'] for item in detail['assessment']['item_results']] == [f'echo:{index}:{number}' for index, number in enumerate(worn)]


def test_other_long_numbers_stay_hidden():
    copied = role_sheet._copy({'assessment': {'reason': '用户 123456789', 'item_results': [{'item_id': '123456789'}, {'item_id': 'echo:0:123456789 987654321'}]}, 'name': '123456789'})
    assert '123456789' not in json.dumps(copied, ensure_ascii=False)


def test_a_guide_is_only_named_when_there_is_one():
    person = samples.fake_characters()
    assert data(ask('鸣潮 名字特别长的示例联动角色限定演出形态', SAMPLES['鸣潮长名'][1])[1])['guide'] == ''
    assert data(ask('终末地 管理员', SAMPLES['管理员'][1])[1])['guide'] == '管理员'
    rover = data(ask('鸣潮 角色 漂泊者', SAMPLES['漂泊者'][1])[1])
    assert (rover['form'], rover['guide'], rover['art']) == ('湮灭', '漂泊者·湮灭', '漂泊者-男') and parse_command('鸣潮 漂泊者·湮灭 攻略').command == 'guide' and parse_command('鸣潮 漂泊者·湮灭').role_name == '漂泊者·湮灭'
    for game, key in (('wuthering_waves', 'kuro'), ('nte', 'tajiduo')):
        rows = person[key]['roles'] if game == 'wuthering_waves' else person[key]['roles']['entries']
        for row in rows:
            word = guides.guide_name(game, row)
            assert not word or guides.reply(game, word, NOW)[1]['kind'] == 'guide', row['name']


def test_a_missing_reading_stays_missing():
    bare = data(ask(*SAMPLES['鸣潮没有详情'])[1])
    assert bare['detail'] is None and bare['observed'] is None and bare['entry']['level'] == 90
    gaps = data(ask(*SAMPLES['鸣潮缺数据'])[1])
    assert gaps['detail']['weapon_data'] is None and {row['level'] for row in gaps['detail']['skill_list']} == {None}
    assert gaps['observed']['fetched_at'] < gaps['source']['fetched_at']
    assert data(ask(*SAMPLES['终末地缺数据'])[1])['entry']['level'] is None
    expired = data(ask(*SAMPLES['异环数据过期'])[1])
    assert expired['source']['stale'] is True and expired['source']['state'] == 'auth_expired'


def test_only_known_fields_reach_the_picture_and_nothing_else_passes():
    person = samples.fake_characters()
    person['kuro']['details']['1304'].update(uid='123456789', token='PRIVATE')
    person['kuro']['details']['1304']['weapon_data']['weapon'].update(weapon_name='武器123456789', weapon_icon='https://evil.invalid/a.png')
    person['tajiduo']['roles']['entries'][0].update(account_id='PRIVATE', icon_url='https://evil.invalid/a.png')
    person['skland']['details']['op-1'].update(uid='PRIVATE')
    for command in ('鸣潮 今汐', '异环 真红', '终末地 伊冯', '鸣潮 角色', '异环 角色', '终末地 角色'):
        _, context, _ = ask(command, person)
        text = json.dumps(context['render_snapshot'], ensure_ascii=False)
        assert 'PRIVATE' not in text and '123456789' not in text and 'evil' not in text, command
    for command, where, change in (('鸣潮 今汐', 'entry', {'uid': 1}), ('鸣潮 今汐', 'entry', {'icon_url': 'https://evil.invalid/a.png'}), ('鸣潮 今汐', 'source', {'more': 1}), ('异环 真红', 'entry', {'id': '1076'}), ('鸣潮 角色', 'entries', {'role_id': 1})):
        broken = deepcopy(ask(command, person)[1]['render_snapshot'])
        target = broken['display_data'][where]
        (target[0] if isinstance(target, list) else target).update(change)
        with pytest.raises(RenderingUnavailable):
            validate_snapshot(broken)


def test_the_large_picture_is_found_by_published_names_only():
    find = role_sheet.art_name
    assert (find('wuthering_waves', '今汐'), find('wuthering_waves', '漂泊者', '1501'), find('wuthering_waves', '漂泊者', '1605'), find('wuthering_waves', '漂泊者'), find('wuthering_waves', '新角色')) == ('今汐', '漂泊者-男', '漂泊者-女', '', '')
    assert (find('nte', '异能者·零', 1051), find('nte', '异能者·零(男)'), find('nte', '法蒂娅'), find('nte', None)) == ('零-女', '零-男', '法帝娅', '')
    assert (find('endfield', '佩丽卡'), find('endfield', '管理员')) == ('佩丽卡', '')


# --- all characters

@pytest.mark.parametrize('name,first,count', [('鸣潮角色', 90, 32), ('异环角色', 80, 21), ('终末地干员', 90, 24)])
def test_the_list_runs_from_the_highest_level_and_keeps_the_order_of_the_site(name, first, count):
    from game_assistant.role_order import overview_roles
    command, person = SAMPLES[name]
    _, context, _ = ask(command, person)
    found, game = data(context), context['render_snapshot']['game']
    levels = [row['level'] for row in found['entries']]
    assert len(levels) == count and levels == sorted(levels, reverse=True) and levels[0] == first
    raw = {'wuthering_waves': lambda: person['kuro']['roles'], 'nte': lambda: person['tajiduo']['roles']['entries'], 'endfield': lambda: person['skland']['account']['operators']}[game]()
    order = [row['name'] for row in overview_roles(game, raw)]
    for level in set(levels):
        same = [order.index(row['name']) for row in found['entries'] if row['level'] == level]
        assert same == sorted(same)
    # Only the six large tiles ask for more than an avatar.
    assert sum(mode != 'icon' for _, mode in shared.asset_requests(context['render_snapshot'])) == (6 if game == 'endfield' else 0)


def test_unknown_levels_come_last_and_stay_unknown():
    rows = data(ask(*SAMPLES['鸣潮角色六十名'])[1])['entries']
    assert len(rows) == 60 and [row['level'] for row in rows].index(None) == 60 - sum(row['level'] is None for row in rows)
    assert any(row['grade'] is None for row in rows) and any(row['rank'] is None for row in rows)
    assert data(ask(*SAMPLES['鸣潮角色没有人'])[1])['entries'] == []


@pytest.mark.parametrize('command', ['鸣潮 角色', '异环 角色', '终末地 角色'])
def test_a_list_that_was_never_read_is_not_an_empty_one(command):
    person = samples.fake_characters()
    for part, key in (('kuro', 'roles'), ('tajiduo', 'roles'), ('skland', 'account')):
        person[part][key] = None
    _, context, text = ask(command, person)
    assert context['render_snapshot']['kind'] == 'tip' and '还没有数据' in text


# --- guides

def blocks(name):
    return {block['key']: block for block in data(ask(*SAMPLES[name])[1])['guide']['blocks']}


def test_sources_of_one_subject_stand_in_one_block():
    found = blocks('伊冯攻略没绑定')
    assert list(found) == ['teams', 'weapons', 'sets', 'skills'] and [block['title'] for block in found.values()] == ['配队', '武器', '装备', '技能加点']
    assert found['teams']['parts'][0].startswith('伊冯主控') and found['teams']['parts'][1].startswith('其他组合：艾尔黛拉')
    assert found['weapons']['listed'] == ['艺术暴君', '作品：众生'] and found['weapons']['also'] == ['作品：众生'] and len(found['sets']['parts']) == 2
    assert [block['title'] for block in blocks('真红攻略').values()] == ['配队', '弧盘', '卡带', '卡带词条', '技能加点']


def test_the_end_names_authors_versions_and_the_day_it_was_checked_without_an_address():
    assert data(ask(*SAMPLES['没有绑定的攻略'])[1])['guide']['credit'] == '来源：蝉酱《今汐攻略》，3.5 版本。2026年9月25日 核对，已满 90 天，可能过时。'
    assert data(ask(*SAMPLES['伊冯攻略没绑定'])[1])['guide']['credit'] == '来源：Gachage 伊冯养成与配装；梦弈笑《伊冯培养一图流攻略》，版本未确认。2026年12月20日 核对。'
    _, context, text = ask(*SAMPLES['管理员攻略'])
    assert text.endswith('2026年12月20日 核对。') and 'http' not in text + data(context)['guide']['credit']


def test_what_still_waits_for_a_check_is_said_first(monkeypatch):
    guide = {'game': 'wuthering_waves', 'blocks': [{}], 'missing': ['武器'], 'freshness': {'mark': guides.DRAFT_MARK, 'lines': ['库街区有新攻略帖，待核查（检查于 2026-12-24 08:00）', '攻略检查于 2026-12-24 08:00', '网站 → 鸣潮 → 查看原帖']}}
    assert guides.warnings(guide, '图文可能存在差异。') == ['自动提炼的内容，还没有人核对过', '库街区有新攻略帖，还没有核对（检查于 2026-12-24 08:00）', '还没有整理出文字：武器', '图文可能存在差异']
    assert guides.credit({'sources': [{'author': '甲', 'title': '乙', 'version': '1.7（作者暂标）'}, {'author': '丙 · 丁', 'title': '戊 · 培养参考', 'version': None}]}, '核查日期未确认') == ('来源：甲《乙》 1.7 版本（作者暂标）；丙 丁 版本未确认。', '没有核对日期。')


def test_the_characters_of_the_sender_are_matched_without_naming_the_others():
    _, context, text = ask(*SAMPLES['今汐攻略'])
    assert data(context)['guide']['suggestion'].startswith('你能组这一队：今汐 + 折枝 + 守岸人') and '你能组这一队' in text and context['grants']
    assert '凌阳' not in json.dumps(context['render_snapshot'], ensure_ascii=False)
    _, context, text = ask(*SAMPLES['没有绑定的攻略'])
    assert 'suggestion' not in data(context)['guide'] and not context['grants']


def test_every_guide_fits_the_text_and_the_picture():
    rows = {**guides.catalog()['guides'], 'endfield': guides.endfield_catalog()}
    for game, group in rows.items():
        for row in group:
            name = f"{row['name']}·{row['attribute']}" if row['name'] == '漂泊者' else row['name']
            card, snapshot = guides.reply(game, name, NOW)
            guide = snapshot['display_data']['guide']
            assert guide['blocks'] and all(len(line) <= 180 for line in card['notices']) and parse_command(f"{samples.GAMES[game][0]} {guide['command']}", owned=lambda *_: True).command == 'roles', name


# --- cache and privacy

async def test_a_changed_reading_grant_or_person_never_gets_an_older_picture():
    class Renderer:
        asset_cache = None
        def __init__(self):
            self.seen = []
        async def render_summary_async(self, scope, result, **options):
            self.seen.append((scope, json.dumps(result.payload['snapshot_fingerprints']), json.dumps(result.payload['render_snapshot'])))
            return RenderedImage(b'png')
        def invalidate_account(self, user):
            self.seen.append(user)
    for command in ('鸣潮 今汐', '异环 真红', '终末地 伊冯', '鸣潮 角色'):
        renderer, person = Renderer(), samples.fake_characters()
        queue = RenderQueue(renderer)
        service, _, _ = ask(command, person, render_queue=queue)
        parsed = parse_command(command)
        async def reply():
            return await service.query_reply(samples.GROUP, parsed.command, parsed.game, role_name=parsed.role_name, image_requested=True, budget_seconds=10)
        assert 'image' in await reply()
        person['kuro']['details']['1304']['weapon_data']['level'] = 80
        person['kuro']['roles'][0]['chain'] = 5
        person['tajiduo']['roles']['entries'][0]['level'] = 70
        person['skland']['details']['op-1']['weapon']['level'] = 80
        assert 'image' in await reply()
        assert renderer.seen[0][1] != renderer.seen[1][1] and renderer.seen[0][2] != renderer.seen[1][2] and renderer.seen[0][0].user_id == 'sample'
        # Unbound while the picture was drawn: it is not sent.
        draw = renderer.render_summary_async
        async def unbound(*args, **options):
            service.query_service.bound = False
            return await draw(*args, **options)
        renderer.render_summary_async = unbound
        answer = await reply()
        assert 'image' not in answer and '绑定或授权已变更' in answer['text'] and renderer.seen[-1] == 'sample', command
        await queue.aclose()


# --- official pictures and memory

def test_every_character_of_the_three_games_has_its_large_picture_and_a_place_for_it():
    roles = web_art.MANIFEST['endfield']['roles']
    assert len(roles) == 35 and [name for name, role in roles.items() if 'full' not in role] == ['佩丽卡']
    from game_assistant.qq.public_asset_catalog import CATALOG
    known = {name for name in CATALOG['games']['endfield']['portrait'] if not name.isascii()}
    assert set(roles) == known
    for name, role in roles.items():
        if 'full' in role:
            (left, top, right, bottom), (x, y) = role['box'], role['head']
            assert left < x < right and top < y < bottom and role['facts'][2] in (4, 5, 6), name
            assert web_art.NAMES['endfield-full-' + role['id']][1]['width'] <= 1500
    assert sum(name.startswith('wuwa-full-') for name in web_art.NAMES) == 60
    assert len(web_art.NAMES.keys() - web_art.ON_DEMAND) == 353


async def test_the_site_gets_its_pictures_before_those_only_qq_shows(tmp_path, monkeypatch):
    made = []
    async def get(self, name):
        made.append(name)
    monkeypatch.setattr(web_art.WebArt, 'get', get)
    art = web_art.WebArt(tmp_path / 'web-art')
    art.start_prewarm(delay=0, pause=0)
    await art._prewarm
    assert set(made) == web_art.NAMES.keys() - web_art.ON_DEMAND
    newest = 'wuwa-full-' + web_art.MANIFEST['wuwa']['roles'][web_art.MANIFEST['wuwa']['newest']]['id']
    only = [name for name in made if '-full-' in name and name != newest]
    assert made[-len(only):] == only and len(only) == 93 and made.index(newest) < made.index('nte-card-an')


async def test_at_most_two_pictures_are_decoded_at_once(monkeypatch):
    running, most = [], []
    async def download(url, **options):
        return b'raw'
    def sanitize(raw, **options):
        import time
        running.append(1)
        most.append(len(running))
        time.sleep(.01)
        running.pop()
        output = BytesIO()
        Image.new('RGB', (8, 8)).save(output, 'PNG')
        return output.getvalue()
    monkeypatch.setattr(assets, '_download', download)
    monkeypatch.setattr(assets, 'sanitize_event_image', sanitize)
    monkeypatch.setattr(assets, 'sanitize_image', sanitize)
    cache = assets.PublicAssetCache(concurrency=8)
    refs = [cache.register_url(f'https://web.hycdn.cn/{index}.png', event=index % 2 == 0) for index in range(16)]
    assert (await cache.prefetch(refs, budget_seconds=5))['failed'] == 0
    assert max(most) <= assets.DECODING == 2
    await cache.aclose()
