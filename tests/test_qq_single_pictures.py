"""公告, the picture of one game, 账号 and the notices: what they read, say and leave out."""
from copy import deepcopy
from datetime import timedelta
import importlib.util
import json
from pathlib import Path
import re
import sys
from types import SimpleNamespace

from fastapi import HTTPException
import pytest

from game_assistant.accounts.models import QueryResult
from game_assistant.qq import account_view, news, overview, render_snapshot as shared, tips
from game_assistant.qq.browser_rendering import validate_snapshot
from game_assistant.qq.commands import parse_command
from game_assistant.qq.query_routes import QqQueryService
from game_assistant.qq.rendering import RenderingUnavailable

spec = importlib.util.spec_from_file_location('qq_samples', Path(__file__).resolve().parents[1] / 'scripts/qq_samples.py')
samples = importlib.util.module_from_spec(spec)
sys.modules['qq_samples'] = samples
spec.loader.exec_module(samples)

NOW = samples.NOW
EVENTS = {game: {'payload': rows, 'fetched_at': NOW.isoformat()} for game, rows in samples.fake_events().items()}
SAMPLES = samples.later_variants(EVENTS, samples.fake_news(), NOW)


def ask(command, events=None, person=None, articles=None, identity=samples.GROUP, site=dict(dashboard_url='https://example.invalid', urls_approved=True)):
    """(service, context, text) of one message."""
    accounts = samples.SampleAccounts()
    accounts.use(person)
    sources = {'events': events or {}, 'news': articles or {}}
    public = SimpleNamespace(read=lambda game, capability: sources[capability].get(game) or QueryResult(None, None, 'never', None))
    service = QqQueryService(SimpleNamespace(resolve_qq_identity=accounts.principal), accounts, public, clock=lambda: NOW, **site)
    parsed, context = parse_command(command), {}
    text = service.query(identity, parsed.command, parsed.game, role_name=parsed.role_name, retired=parsed.retired, pool=parsed.pool, pulls=parsed.pulls, image_context=context)['text']
    return service, context, text


def shown(name):
    return ask(*SAMPLES[name])


def data(context):
    return context['render_snapshot']['display_data']


@pytest.mark.parametrize('name', SAMPLES)
def test_every_sample_is_a_valid_picture_and_a_text_a_reader_understands(name):
    _, context, text = shown(name)
    snapshot = context['render_snapshot']
    assert snapshot['kind'] in ('summary', 'news', 'account', 'tip') and validate_snapshot(snapshot) == snapshot
    both = text + json.dumps(snapshot, ensure_ascii=False)
    assert 'PRIVATE' not in both and 'account_id' not in both and 'role_id' not in both and '`' not in text and 'example.invalid' not in both
    said = text + json.dumps([value for key, value in snapshot['display_data'].items() if key != 'snapshots'], ensure_ascii=False)
    assert not any(word in said for word in ('看板', '缓存', '快照', '请稍候', '别担心')) and '·' not in text, text
    if snapshot['kind'] == 'tip':
        tip = snapshot['display_data']
        assert tip['title'] and tip['reason'] and len(tip['steps']) <= 3 and (len(tip['lines']) <= 3 or tip['look'] == 'role')
        # Every command it tells the reader to send is one.
        for command in (*re.findall('`(.+?)`', ' '.join(tip['steps'])), *(line['syntax'] for line in (*tip['lines'], *tip['also']))):
            assert command in ('帮助', '绑定 绑定码') or parse_command(command).command != 'help', command


# --- 公告

# Every title the sources answered with on 2026-12-24, with its category, or None for what is left out.
TITLES = [
    ('4.0版本已知问题及更新说明', '版本更新'),
    ('「归于暮乡的旧痂」4.0版本内容说明', '版本更新'),
    ('【4.0版本】[角色/武器活动唤取・第一阶段]', '卡池'),
    ('「碎骨」武器联动唤取', '卡池'),
    ('[怒 烬中重燃]角色联动唤取', '卡池'),
    ('「蜃影」武器联动唤取', '卡池'),
    ('[梦 行于月畔]角色联动唤取', '卡池'),
    ('「魇欲」武器活动唤取', '卡池'),
    ('[沉溺猩红夜色]角色活动唤取', '卡池'),
    ('《鸣潮》4.0版本更新维护预告', '维护'),
    ('[声弦涤荡]声骸材料限时双倍活动', '活动'),
    ('[风之所向]限时签到活动', '活动'),
    ('【3.8版本】[角色/武器活动唤取・第二期]', '卡池'),
    ('[梦野寻奇]战斗活动', '活动'),
    ('[呜呜企划・整备]限时委托活动', '活动'),
    ('《异环》妮夏Halfway to Somewhere现已上架音乐平台！', None),
    ('同人绘画展示 | 解开「心」的谜题', None),
    ('《异环》Merry go around现已上架音乐平台！', None),
    ('《异环》海特洛实录丨妮夏角色时装展示', None),
    ('《异环》妮夏EP丨Halfway to Somewhere', None),
    ('「下一次的约定」网页活动正式上线！', '活动'),
    ('《异环》全新盲盒「露营环游记」即将上线', '活动'),
    ('闲趣时光丨妮夏', None),
    ('角色档案介绍丨妮夏', None),
    ('《异环》妮夏角色PV丨努力', None),
    ('1.6版本「绯愿的终幕曲」活动日历现已发布！', '版本更新'),
    ('海特洛日常丨梦中来电？', None),
    ('海特洛衣橱 | 妮夏时装展示', None),
    ('流形理论 | 特惠礼包', '活动'),
    ('妮夏时装 | 静水奇想', '公告'),
    ('《异环》妮夏角色短片丨朋友', None),
    ('海特洛档案丨妮夏', None),
    ('格赫罗斯印象 | 涅米', None),
    ('格赫罗斯印象 | 艾凛', None),
    ('格赫罗斯印象 | 夭夭', None),
    ('「穿越甚大蘑境与你相逢」版本更新说明', '版本更新'),
    ('「穿越甚大蘑境与你相逢」版本研发通讯', None),
    ('「分拣吧！管礼员」趣味活动说明', '活动'),
    ('2027终末回响-镌宇留声 第二轮售票现已开启', None),
    ('「绯红瑰宝」重构寻访1与「赤獠申领」重构申领1开放', '卡池'),
    ('感恩答谢 | 致管理员的谢礼', '公告'),
    ('「穿越甚大蘑境与你相逢」版本创作征集活动进行中', None),
    ('「致每一个飘游之愿」重构寻访1与「飘行申领」重构申领1开放', '卡池'),
    ('「恣游申领」限时特卖说明', '卡池'),
    ('「锻砧、行囊与蜜糖」特许寻访说明', '卡池'),
]


@pytest.mark.parametrize('title,category', TITLES)
def test_real_titles_are_sorted_into_six_categories_and_only_advertising_is_left_out(title, category):
    assert news.promotional(title) is (category is None)
    assert category is None or news.category(title) == category


@pytest.mark.parametrize('title', ['版本PV内的音乐无法播放的问题修复说明', '4.1版本更新维护公告：直播活动顺延', '「短片」角色活动唤取', '同人征集活动奖励补偿说明', '4.1版本预下载与音乐更新', '前瞻直播后的版本更新公告'])
def test_a_version_maintenance_pool_or_repair_notice_is_never_left_out(title):
    assert not news.promotional(title) and news.category(title) in news.ALWAYS


@pytest.mark.parametrize('title', ['4.1版本前瞻直播预告', '主题曲试听', '角色演示 PV', '【EP】某某', '壁纸分享', '转发抽奖'])
def test_streams_songs_and_films_are_left_out(title):
    assert news.promotional(title)


def test_words_inside_other_words_do_not_count():
    assert not news.promotional('REPORT 机制调整') and not news.promotional('NPVE 玩法说明')


def rows(*items):
    return QueryResult([{'published_at': NOW.isoformat(), 'title': f'公告 {index}', **item} for index, item in enumerate(items)], NOW.isoformat(), 'ok', None)


def test_an_article_of_two_sources_is_listed_once_with_the_picture_of_either():
    cover = 'https://web.hycdn.cn/upload/a.jpg'
    _, articles = news.read('endfield', rows({'title': '《终末地》版本更新说明', 'source': 'official'}, {'title': '「版本」更新说明', 'images': [cover], 'source': 'bilibili'}, {'title': '版本更新说明', 'published_at': (NOW - timedelta(days=9)).isoformat()}), 12)
    assert [(row['title'], row['cover_url']) for row in articles] == [('版本更新说明', cover), ('版本更新说明', None)]


def test_what_a_source_rejected_stays_out_and_the_newest_come_first():
    source, articles = news.read('nte', rows({'title': '旧', 'published_at': '2026-12-01T00:00:00Z'}, {'title': '没有日期', 'published_at': None}, {'title': '不收', 'decision': 'rejected', 'reason': 'promotion', 'body': '正文'},
                                             {'title': '收', 'decision': 'accepted'}, {'title': '网页活动上线', 'decision': 'rejected', 'reason': 'not_ingame', 'body': '网页活动上线\n正文'}, {'title': ''}), 12)
    assert [row['title'] for row in articles] == ['收', '网页活动上线', '旧', '没有日期'] and source['left_out'] is False


def test_covers_keep_to_the_known_hosts_and_addresses_never_leave():
    _, articles = news.read('nte', rows({'images': ['https://evil.invalid/a.jpg', 'https://i0.hdslb.com/bfs/a.jpg'], 'title': '详见 https://example.com/x', 'url': 'https://bbs.tajiduo.com/post/1'}, {'cover': 'https://web.hycdn.cn/a.jpg?token=1'}), 12)
    assert [row['cover_url'] for row in articles] == ['https://i0.hdslb.com/bfs/a.jpg', None] and 'example.com' not in str(articles) and 'tajiduo.com/post' not in str(articles)
    service, context, text = ask('异环 公告', articles={'nte': rows({'images': ['https://i0.hdslb.com/bfs/a.jpg'], 'url': 'https://bbs.tajiduo.com/post/1'})})
    assert 'http' not in text and list(shared.asset_requests(context['render_snapshot'])) == [('https://i0.hdslb.com/bfs/a.jpg', 'event')]
    for change in ({'title': '某某PV'}, {'cover_url': 'https://evil.invalid/a.jpg'}, {'game_id': 'x'}, {'category': '别的'}, {'title': '9' * 9}):
        broken = deepcopy(context['render_snapshot'])
        broken['display_data']['articles'][0].update(change)
        with pytest.raises(RenderingUnavailable):
            validate_snapshot(broken)


def test_the_picture_of_all_games_has_four_of_each_and_that_of_one_game_twelve():
    _, context, text = shown('公告')
    found = data(context)
    assert [sum(row['game_id'] == game for row in found['articles']) for game in samples.GAMES] == [4, 4, 4] and context['render_snapshot']['game'] == 'all'
    assert '宣传片、音乐和同人投稿没有列出。' in text and '看一款游戏的更多公告，发「鸣潮 公告」' in text and not context['grants']
    _, context, text = shown('鸣潮公告')
    assert len(data(context)['articles']) == 12 and '公告更新于 12月24日 20:10' in text and '宣传片' in text and text.splitlines()[0] == '鸣潮公告'


@pytest.mark.parametrize('name,said', [
    ('公告部分失败', ('公告数据读取失败', '公告数据已过期，更新于 12月20日 20:30')), ('只有宣传', ('最近只有宣传内容，没有列出', '没有公告')), ('单款公告没有', ('还没有公告数据',)),
])
def test_a_game_without_readable_or_listable_articles_says_so(name, said):
    text = shown(name)[2]
    assert all(part in text for part in said), text


def test_old_rows_are_named_but_an_unreadable_text_is_not_an_old_row():
    found = news.content({'nte': rows({'source_stale': True}, {'source_stale': True, 'content_status': 'error'}, {})})
    assert found['sources'][0]['old'] == 1 and '1 条公告的数据已过期' in str(news.document(found, NOW))


# --- one game

def test_one_game_has_its_todos_periods_first_ends_and_every_pool():
    _, context, text = shown('鸣潮')
    lines = text.splitlines()
    for line in ('示例漂泊者 80 级', '体力：152 / 240，明天 05:18 回满', '活跃度：已完成', '战歌重奏：还剩 2 次', '结晶单质：312 / 480', '冥歌海墟：22500 / 24000，1月4日 重置', '千道门扉的异想：4200 / 6000，12月28日 重置',
                 '角色活动唤取：已垫 12 抽，68 抽内必出五星，现有资源够抽 74 次', '武器活动唤取：已垫 31 抽，49 抽内必出五星，现有资源够抽 63 次', '数据更新于 今天 20:27'):
        assert line in lines, line
    text = shown('终末地')[2]
    for line in ('理智和待办', '理智：74 / 200，明天 11:36 回满', '战争回响：21 星，来源没有提供结束时间', '影拓丰碑：5 / 9 关，来源没有提供结束时间', '示例武器申领：已垫 14 抽，30 抽内必出六星', '基础寻访：已垫 22 抽，58 抽内必出六星'):
        assert line in text.splitlines(), line
    assert '体力' not in text and '危机合约：历史最高 420' in shown('终末地有危机合约')[2]
    assert '常驻棋盘：没有记录，导入抽卡记录后显示' in shown('异环')[2]


def test_an_expired_authorization_gives_the_last_reading_at_the_end():
    _, context, text = shown('异环授权过期')
    assert text.splitlines()[-1] == '数据停在 12月21日 08:12' and data(context)['cards'][0]['stamina']['fetched_at'].startswith('2026-12-21T08:12')


def test_nothing_known_is_never_a_zero_and_an_old_reading_says_since_when():
    text = shown('鸣潮全缺')[2]
    assert '还没有体力数据' in text and '没有活动数据：鸣潮' in text and '本期进度' not in text and '0' not in text and text.endswith('没有可用的更新时间')
    assert '看不到理智' in shown('终末地全缺')[2] and shown('异环授权过期')[2].endswith('数据停在 12月21日 08:12')


def test_the_activities_that_end_first_are_six_and_never_one_that_waits():
    at = lambda days: (NOW + timedelta(days=days)).isoformat()
    listed = [{'name': f'活动 {index}', 'end_at': at(index)} for index in (9, 3, 5, 4, 8, 7, 6)] + [{'name': '活动 3', 'end_at': at(3)}, {'name': '没开始', 'start_at': at(1), 'end_at': at(2)}, {'name': '结束了', 'end_at': at(-1)}, {'name': '长期', 'permanent': True}]
    assert [row['name'] for _, _, _, row in overview.first_ends({'nte': listed}, NOW)] == [f'活动 {index}' for index in range(3, 9)]


@pytest.mark.parametrize('read,old', [(NOW - timedelta(days=3, hours=16), False), (NOW - timedelta(days=3, hours=17), True), (NOW - timedelta(days=9), True), (NOW, False)])
def test_a_weekly_count_from_before_monday_four_oclock_waits_for_an_update(read, old):
    # NOW is Thursday 20:30, so the week began three days and sixteen and a half hours earlier.
    person = samples.fake_accounts()
    for provider in ('kuro', 'tajiduo'):
        person[provider]['read'] = read.isoformat()
    for command, name in (('鸣潮', '战歌重奏'), ('异环', '周本')):
        for asked in (command, '我的'):
            text = ask(asked, person=person)[2]
            assert (f'{name}：待更新' in text, f'{name}：还剩 2 次' in text) == (old, not old), text


def test_the_guarantee_of_pulls_in_tens_is_reached_at_the_end_of_a_ten():
    def left(count, status='exact'):
        ledger = QueryResult({'pools': [{'key': 'weapon:old', 'label': '旧申领', 'newest_at': 1, 'since_last_six': {'count': 1, 'status': status}},
                                        {'key': 'weapon:new', 'label': '新申领', 'newest_at': 2, 'since_last_six': {'count': count, 'status': status}}]}, NOW.isoformat(), 'ok', None)
        found = overview.draw_facts('endfield', ledger, None, NOW, 'weapon')
        return found['pool'], found['left']
    assert left(0) == ('新申领', 40) and left(10) == ('新申领', 30) and left(37) == ('新申领', 10) and left(10, 'lower_bound') == ('新申领', None)


def test_a_monument_with_an_unread_stage_has_no_number():
    from game_assistant.endfield_challenges import build_challenge_report
    def found(*passed):
        groups = [{'name': '组', 'normalDungeon': {'name': '关', 'isPass': value}} for value in passed]
        return overview.monument_record(build_challenge_report({'kind': 'monument', 'fetched_at': 'x', 'records': [{'name': '丰碑', 'groups': groups}]}), NOW)
    assert (found(True, False)['passed'], found(True, False)['total']) == (1, 2) and found(True, None)['passed'] is None and found() is None


# --- 账号

def test_the_accounts_name_source_person_abilities_state_and_time():
    _, context, text = shown('账号')
    grants = {row['source']: row for row in data(context)['grants']}
    assert list(grants) == ['库街区', '塔吉多', '森空岛', '鹰角通行证'] and data(context)['reason'] == '4 个授权，1 个要重新授权'
    assert (grants['库街区']['who'], grants['库街区']['text'], grants['库街区']['status'], grants['库街区']['when']) == ('示例漂泊者 80 级', '体力、角色、抽卡、探索、挑战、资源', '正常', '更新于 20:27')
    assert (grants['塔吉多']['status'], grants['塔吉多']['when'], grants['塔吉多']['warn']) == ('授权过期', '停在 12月21日 08:12', True)
    assert grants['森空岛']['text'].startswith('理智、干员') and grants['鹰角通行证']['text'] == '寻访记录'
    assert data(context)['steps'] == ['发 `登录 异环`，打开机器人给的链接登录', '也可以发 `网站` 拿到网址，登录后在账号页重新登录异环的塔吉多'] and '在本群已经绑定' in text and '默认' not in text


def test_steps_appear_only_when_something_must_be_renewed():
    _, context, text = shown('账号全部正常')
    assert data(context)['steps'] == [] and '4 个授权，都正常' in text and '在私聊里已经绑定' in text and '重新授权' not in text
    _, context, text = shown('账号全部过期')
    # One scan renews both sources of 终末地.
    assert data(context)['steps'] == ['终末地：发 `登录 终末地`，用森空岛扫码', '鸣潮、异环：发 `登录 鸣潮` 或 `登录 异环`，打开机器人给的链接登录']
    # What cannot be signed in to in this conversation is renewed on the website.
    pairs = [('wuthering_waves', 'kuro'), ('nte', 'tajiduo'), ('endfield', 'skland')]
    assert tips.renewal_steps(pairs, ('endfield',)) == ('终末地：发 `登录 终末地`，用森空岛扫码', '发 `网站` 拿到网址，登录后在账号页重新登录鸣潮的库街区、异环的塔吉多', '回到这里发 `刷新 鸣潮`、`刷新 异环`')
    _, context, text = shown('账号混合')
    rows = data(context)['grants']
    assert [(row['source'], row['is_default'], row['status']) for row in rows] == [('库街区', True, '正常'), ('库街区', False, '正常'), ('塔吉多', False, '没有授权'), ('森空岛', False, '凭据不可用'), ('鹰角通行证', False, '正常')]
    assert '在账号页重新登录终末地的森空岛' in text
    assert [row['status'] for row in data(shown('账号没有授权')[1])['grants']] == ['没有授权'] * 3


def test_the_account_picture_has_no_identifier_and_follows_every_change():
    person = samples.fake_accounts()
    person['kuro']['account'].update(nickname='玩家123456789', uid='123456789', extra={'token': 'PRIVATE'})
    _, context, text = ask('账号', person=person)
    both = text + json.dumps(context['render_snapshot'], ensure_ascii=False)
    assert '123456789' not in both and 'PRIVATE' not in both and '玩家***' in text and len(context['grants']) == 4
    first = context['fingerprints'][-1]
    person['kuro']['state'] = 'auth_expired'
    assert ask('账号', person=person)[1]['fingerprints'][-1] != first
    broken = deepcopy(context['render_snapshot'])
    broken['display_data']['grants'][0]['account_id'] = 'x'
    with pytest.raises(RenderingUnavailable):
        validate_snapshot(broken)


def test_a_cancelled_authorization_is_only_named_without_a_working_one():
    person = samples.fake_accounts()
    person['kuro']['grant'] = 'revoked'
    assert '库街区\n状态：已取消授权' in ask('账号', person=person)[2]
    person['kuro:2'] = {**person['kuro'], 'grant': 'active'}
    text = ask('账号', person=person)[2]
    assert '已取消授权' not in text and '4 个授权，都正常' in text


def test_words_come_from_real_capabilities_that_a_command_answers():
    assert account_view.words('nte', 'tajiduo', ['account', 'stamina', 'record']) == ['体力'] and account_view.words('wuthering_waves', 'kuro', []) == []
    assert account_view.words('wuthering_waves', 'kuro', ['progress', 'calabash']) == ['抽卡'] and account_view.words('endfield', 'hypergryph', ['account', 'gacha', 'combat']) == ['寻访记录']


# --- notices

def test_the_four_approved_notices():
    group, private = data(shown('没绑定')[1]), data(shown('私聊没绑定')[1])
    assert group['title'] == '还没有绑定' and group['steps'][:2] == ['终末地：发 `登录 终末地`，用森空岛扫码', '鸣潮、异环：发 `登录 鸣潮` 或 `登录 异环`，打开机器人给的链接登录'] and '`绑定 绑定码`' in group['steps'][2] and private['steps'][2] == '回到这里发 `绑定 绑定码`'
    assert [row['syntax'] for row in group['also']] == ['日历', '公告', '鸣潮 今汐 攻略', '鸣潮 试抽 60', '帮助']
    expired = data(shown('授权过期提示')[1])
    assert (expired['title'], expired['reason'], expired['steps'][1]) == ('授权过期', '数据停在 12月21日 08:12', '也可以发 `网站` 拿到网址，登录后在账号页重新登录异环的塔吉多')
    role = data(shown('没有这个角色')[1])
    assert (role['title'], role['reason']) == ('没有今汐', '20:27 读到的角色里没有今汐') and [row['syntax'] for row in role['lines']] == ['鸣潮 角色', '刷新 鸣潮', '鸣潮 今汐 攻略']
    refresh = data(shown('刷新')[1])
    assert (refresh['title'], refresh['reason']) == ('已开始刷新', '完成后发 终末地 查看') and [(row['title'], row['status']) for row in refresh['rows']] == [('森空岛', '排队中'), ('鹰角通行证', '排队中')]


@pytest.mark.parametrize('site', [{}, dict(dashboard_url='https://example.invalid'), dict(urls_approved=True)])
def test_nothing_sends_the_reader_to_an_address_that_is_not_given(site):
    closed = 0
    for name, sample in SAMPLES.items():
        (_, open_, _), (_, context, text) = ask(*sample), ask(*sample, site=site)
        if context['render_snapshot']['kind'] not in ('tip', 'account'):
            continue
        assert validate_snapshot(context['render_snapshot']) == context['render_snapshot']
        before, after = data(open_), data(context)
        assert '`网站`' not in str(after) and '「网站」' not in text and '网站：' not in text and all(line['syntax'] != '网站' for line in after.get('lines', [])), name
        # A link to the site cannot be sent either, so 登录 鸣潮 and 登录 异环 are no way in.
        assert '登录 鸣潮' not in str(after) and '登录 异环' not in str(after), name
        if '机器人给的链接' in str(before['steps']):
            continue
        assert [step.replace('发 `网站` 拿到网址', '打开网站').replace('发 `网站` 登录', '打开网站登录') for step in before['steps']] == after['steps'], name
        if before['steps']:
            closed += 1
            assert any('发 `网站` ' in step for step in before['steps']) and '发「网站」' in ask(*sample)[2] and '打开网站' in text
    assert closed >= 3
    assert data(ask(*SAMPLES['私聊没绑定'], site=site)[1])['steps'][0] == '打开网站，登录后授权游戏'
    assert data(ask(*SAMPLES['没绑定'], site=site)[1])['steps'][1].startswith('已经有网站账号的，打开网站登录，在账号页')


@pytest.mark.parametrize('command,change,first,private', [
    ('终末地', lambda person: person.clear(), '终末地：', '在账号页授权'),
    ('终末地 抽卡', lambda person: person.pop('hypergryph'), '', '在账号页授权终末地的鹰角通行证'), ('终末地 角色', lambda person: person.pop('skland'), '', '在账号页授权终末地的森空岛'),
    ('终末地 挑战', lambda person: person.pop('skland'), '', '在账号页授权终末地的森空岛'), ('终末地 抽卡规划', lambda person: person.pop('hypergryph'), '', '在账号页授权终末地的鹰角通行证'),
    ('刷新 终末地', lambda person: [person[name].update(state='auth_expired') for name in ('skland', 'hypergryph')], '', '在账号页重新登录终末地的森空岛、终末地的鹰角通行证'),
    ('账号', lambda person: person['skland'].update(state='auth_expired'), '', '在账号页重新登录终末地的森空岛'), ('我的', lambda person: person.clear(), '终末地：', '在账号页授权'),
])
def test_the_code_is_the_first_way_in_the_group_and_unknown_in_private(command, change, first, private):
    person = samples.fake_accounts()
    change(person)
    group = data(ask(command, person=person)[1])['steps']
    assert group[0] in (first + '发 `登录 终末地`，用森空岛扫码', '发 `登录 终末地`，用森空岛扫码') and any('`网站`' in step or '机器人给的链接' in step for step in group)
    alone = data(ask(command, person=person, identity=samples.IDENTITY)[1])['steps']
    assert alone[0] == '发 `网站` 拿到网址，登录' and alone[1].startswith(private) and '登录 终末地' not in str(alone)


def test_the_overview_and_the_accounts_offer_the_code_for_the_missing_game():
    person = {'kuro': samples.fake_accounts()['kuro']}
    _, context, text = ask('我的', person=person)
    assert data(context)['missing'] == [{'game_id': 'nte', 'reason': 'here'}, {'game_id': 'endfield', 'reason': 'here'}] and '发「登录 异环」' in text and '发「登录 终末地」' in text
    assert [row['reason'] for row in data(ask('我的', person=person, identity=samples.IDENTITY)[1])['missing']] == ['none', 'none']
    whens = {row['game_id']: row['when'] for row in data(ask('账号', person=person)[1])['grants']}
    assert whens['nte'] == '发 登录 异环' and whens['endfield'] == '发 登录 终末地'
    assert data(ask('异环', person=person)[1])['steps'][0] == '发 `登录 异环`，打开机器人给的链接登录'
    assert '登录 异环' not in str(data(ask('异环', person=person, identity=samples.IDENTITY)[1])['steps'])


def test_a_refresh_says_what_really_happened():
    accounts = lambda service: service.query_service
    def answer(reply, person=None):
        service, _, _ = ask('帮助', person=person or samples.fake_accounts())
        def request(scope, capability):
            result = reply(scope, capability)
            if isinstance(result, Exception):
                raise result
            return SimpleNamespace(state=result)
        accounts(service).request_refresh = request
        context = {}
        service.query(samples.GROUP, 'refresh', 'endfield', image_context=context)
        return data(context)
    again = answer(lambda scope, capability: 'coalesced')
    assert again['title'] == '已经在排队' and {row['status'] for row in again['rows']} == {'已在排队'}
    part = answer(lambda scope, capability: HTTPException(409, 'authorization_expired') if scope.account_id == 'skland' else 'queued')
    assert part['title'] == '已开始刷新' and [(row['status'], row['warn']) for row in part['rows']] == [('授权过期', True), ('排队中', False)]
    assert answer(lambda scope, capability: HTTPException(409, 'authorization_expired'))['title'] == '授权过期'
    assert answer(lambda scope, capability: HTTPException(503, 'scheduler_unavailable'))['title'] == '现在刷新不了'


def test_an_unusable_authorization_names_its_own_source_and_a_cancelled_one_counts_as_none():
    person = samples.fake_accounts()
    person['skland']['grant'] = 'credential_unavailable'
    del person['hypergryph']
    assert '重新登录终末地的森空岛' in ask('终末地', person=person)[2]
    person['skland']['grant'] = 'revoked'
    assert ask('终末地', person=person)[2].startswith('终末地：还没有授权')
    service, _, _ = ask('帮助', person=samples.fake_accounts())
    from game_assistant.auth.store import CredentialStoreError
    listed = service.query_service.list_accounts
    service.query_service.list_accounts = lambda principal: [{**row, **({'query_state': 'credential_unavailable'} if row['provider'] == 'hypergryph' else {})} for row in listed(principal)]
    def unreadable(scope):
        raise CredentialStoreError()
    service.query_service.capabilities = unreadable
    text = service.query(samples.GROUP, 'ship', 'endfield')['text']
    assert '授权过期' in text and '重新登录终末地的鹰角通行证' in text


def test_several_characters_that_fit_are_listed_by_name_without_numbers():
    person = samples.fake_accounts()
    person['kuro']['roles'] = [{'role_id': 990000 + index, 'name': f'示例角色{index:02}', 'level': index or None} for index in range(15)]
    service, _, _ = ask('帮助', person=person)
    context = {}
    text = service.query(samples.GROUP, 'roles', 'wuthering_waves', role_name='示例', image_context=context)['text']
    found = data(context)
    assert found['title'] == '有 15 个相近的角色' and len(found['lines']) == 12 and '9900' not in json.dumps(found) + text
    assert found['lines'][0] == {'syntax': '鸣潮 示例角色00', 'text': '等级未知'} and '前 12 个' in found['reason']


def test_a_character_is_not_missing_when_no_roster_was_read():
    person = samples.fake_accounts()
    person['kuro']['roles'] = None
    assert '还没有数据' in ask('鸣潮 今汐', person=person)[2]
    person['kuro']['state'] = 'auth_expired'
    assert '授权过期' in ask('鸣潮 今汐', person=person)[2]


def test_a_notice_only_takes_known_fields():
    card = tips.tip('nte', '标题 https://example.com', '原因\n第二行', lines=(('异环', '看'),))
    assert card.content['title'] == '标题 [链接未启用]' and '\n' not in card.content['reason']
    snapshot = shared.tip_snapshot(card, NOW)
    for change in ({'look': 'x'}, {'steps': ['1'] * 4}, {'portrait_url': 'https://evil.invalid/a.png'}, {'lines': [{'syntax': 'x', 'text': 'y', 'url': 'z'}]}):
        broken = deepcopy(snapshot)
        broken['display_data'].update(change)
        with pytest.raises(RenderingUnavailable):
            validate_snapshot(broken)
