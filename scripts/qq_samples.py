"""Draw the QQ pictures from invented data, through the same service and renderer as the server.

  python scripts/qq_samples.py --out DIR                       invented events, drawn placeholder pictures
  python scripts/qq_samples.py --out DIR --events events.json  public events as /api/public/games/{game}/events answers,
                                                               {game: answer}; their official pictures are downloaded
  python scripts/qq_samples.py --out DIR 日历 异环日历          only these samples
  python scripts/qq_samples.py --out DIR overview help          all samples of a kind (calendar, overview, help, summary, news, account, tip)
  --news news.json takes public articles as {game: [article, …]}, like --events.

--art takes the server's web-art folder, or a folder of {name}.webp for names in web_art.json.
Build the frontend first (npm run build). Nothing is sent to QQ and no account is read.
Prints size, bytes, time and missing pictures. Official pictures must not be added to the repository.
"""
import argparse
import asyncio
import base64
from copy import deepcopy
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from io import BytesIO
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from types import SimpleNamespace

from fastapi import HTTPException
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from game_assistant.accounts.models import AccountScope, QueryResult  # noqa: E402
from game_assistant.endfield_challenges import build_challenge_report  # noqa: E402
from game_assistant.identity.models import Principal  # noqa: E402
from game_assistant.qq.assets import PublicAssetCache, sanitize_event_image  # noqa: E402
from game_assistant.qq.bindings import QqBindingError  # noqa: E402
from game_assistant.qq.browser_rendering import BrowserRenderer  # noqa: E402
from game_assistant.qq.commands import parse_command  # noqa: E402
from game_assistant.qq.query_routes import QqQueryService  # noqa: E402
from game_assistant.qq.rendering import RenderQueue  # noqa: E402
from game_assistant.snapshots import SnapshotStore  # noqa: E402
from game_assistant.web_art import NAMES, WebArt  # noqa: E402

BEIJING = timezone(timedelta(hours=8))
NOW = datetime(2026, 12, 24, 20, 30, tzinfo=BEIJING)
GAMES = {'wuthering_waves': ('鸣潮', 'kuro', '#38d4b7'), 'nte': ('异环', 'tajiduo', '#ff4d8d'), 'endfield': ('终末地', 'hypergryph', '#ffd400')}
IDENTITY = SimpleNamespace(app_id='sample', scene='private', group_openid=None, sender_openid='sample')
GROUP = SimpleNamespace(app_id='sample', scene='group', group_openid='group', sender_openid='sample')


@dataclass(frozen=True)
class PublicRow(QueryResult):
    """What the public reader returns, reduced to what the pictures use."""
    stale: bool = False


def placeholder(index, size=(960, 540), color='#38d4b7'):
    """A drawn stand-in for an official picture."""
    image = Image.new('RGB', size, '#1c2430')
    pen = ImageDraw.Draw(image)
    width, height = size
    for step in range(9):
        left = (step * 160 + index * 53) % (width + 160) - 160
        pen.polygon([(left + 90, 0), (left + 150, 0), (left + 60, height), (left, height)], fill=color if step % 3 == index % 3 else '#2c3a4c')
    radius = height // 4
    pen.ellipse([width // 2 - radius, height // 2 - radius, width // 2 + radius, height // 2 + radius], outline='#f2f5f7', width=max(2, height // 40))
    return image


def fake_events(now=NOW):
    """Invented events for every way the calendar shows one."""
    def at(days, clock='04:00', **more):
        day = (now + timedelta(days=days)).date().isoformat()
        return day, f'{day}T{clock}:00+08:00', more

    def event(name, category, start, end, picture=None, **more):
        row = {'name': name, 'category': category, 'source_name': '虚构公告', 'source_stale': False, 'fetched_at': now.isoformat(), **more}
        for side, value in (('start', start), ('end', end)):
            if value:
                day, instant, _ = value
                row[f'{side}_date'] = day
                if not more.get(f'{side}_day'):
                    row[f'{side}_at'] = instant
        if picture is not None:
            row['own_images'] = [picture]
        return {key: value for key, value in row.items() if not key.endswith('_day')}

    def own(host, number):
        return f'https://{host}/upload/sample-{number}.png'
    kuro, tajiduo, hycdn = 'prod-alicdn-community.kurobbs.com', 'bbs-upload.tajiduo.com', 'web.hycdn.cn'
    return {
        'wuthering_waves': [
            event('示例角色池甲', '角色活动唤取', at(-2), at(21, '09:59'), own(kuro, 1)),
            event('示例武器池甲', '武器活动唤取', at(-2), at(21, '09:59'), own(kuro, 2)),
            event('示例签到', '七日签到活动', at(-2), at(39, '03:59'), own(kuro, 3)),
            event('示例探索地图', '区域探索活动', at(-2), None, own(kuro, 4), permanent=True, end_precision='permanent'),
            event('示例挑战', '战斗活动', at(7), at(30), own(kuro, 5)),
            event('示例预告角色池', '角色活动唤取', None, None, own(kuro, 6), start_precision='unknown', end_precision='unknown'),
        ],
        'nte': [
            event('示例角色乙', '角色卡池', at(-7), at(14, '05:59'), own(tajiduo, 7)),
            event('示例角色丙', '角色卡池', at(-7), at(14, '05:59'), own(tajiduo, 8)),
            event('示例弧盘', '弧盘研募', at(-7), at(14, '05:59'), own(tajiduo, 9)),
            event('示例活力周', '限时活动', at(-3), at(11, '04:59'), f'{own(tajiduo, 10)}?imageMogr2/cut/264x84x640x2492/format/webp'),
            event('示例同行', '限时活动', at(1, '10:00'), at(35, '05:59')),
            event('示例赏令', '版本赏令', at(-7), at(22), own(tajiduo, 11)),
        ],
        'endfield': [
            event('示例干员池', '角色寻访', at(-8, '12:00'), at(14), own(hycdn, 12), end_estimated=True, end_precision='estimated'),
            event('示例武器申领', '武器申领', at(-8, '12:00'), at(14), own(hycdn, 13), end_estimated=True, end_precision='estimated'),
            event('示例建设', '限时活动', at(-29), at(14), end_estimated=True, end_precision='estimated'),
            event('示例赛季', '玩法更新', at(-8, '12:00'), at(5), own(hycdn, 14), end_day=True),
            event('示例补给', '限时活动', at(7), at(14), start_day=True),
            event('示例后续申领', '武器申领', at(-29), None, end_precision='dependent', end_text='于后续寻访结束时结束'),
        ],
    }


def fake_news(now=NOW):
    """Invented articles of every category, and some that only advertise."""
    titles = {
        'wuthering_waves': ['「示例之章」9.9版本内容说明', '9.9版本已知问题及更新说明', '《鸣潮》9.9版本更新维护预告', '[示例角色池甲]角色活动唤取', '「示例武器池甲」武器活动唤取', '《鸣潮》示例角色PV丨起点', '[示例签到]限时签到活动',
                            '[示例挑战]战斗活动', '9.9版本问题修复与补偿说明', '示例意见反馈方式', '[示例委托]限时委托活动', '9.9版本预下载开启', '[示例联动]角色联动唤取', '「示例联动武器」武器联动唤取', '示例同人作品征集'],
        'nte': ['《异环》示例曲目现已上架音乐平台！', '9.9版本「示例曲」活动日历现已发布！', '同人绘画展示 | 示例', '「示例约定」网页活动正式上线！', '《异环》全新盲盒「示例」即将上线', '示例理论 | 特惠礼包', '示例时装 | 静水', '角色档案介绍丨示例'],
        'endfield': ['「示例整理」趣味活动说明', '「示例瑰宝」重构寻访1与「示例申领」重构申领1开放', '示例答谢 | 给管理员的谢礼', '「示例相逢」版本更新说明', '示例音乐会 第二轮售票现已开启'],
    }
    host = {'wuthering_waves': 'prod-alicdn-community.kurobbs.com', 'nte': 'bbs-upload.tajiduo.com', 'endfield': 'web.hycdn.cn'}
    return {game: [{'title': title, 'published_at': (now - timedelta(hours=9 * index + 5)).isoformat(), 'url': 'https://example.invalid/article', 'content_status': 'full',
                    'images': [f'https://{host[game]}/upload/news-{index}.png'] if index % 5 != 4 else []} for index, title in enumerate(names)] for game, names in titles.items()}


def fake_accounts(now=NOW):
    """{provider: what its cache, ledger and plan hold} of an invented person. Counts are chosen, not observed."""
    def at(days, clock='04:00'):
        return f"{(now + timedelta(days=days)).date().isoformat()}T{clock}:00+08:00"
    read = (now - timedelta(minutes=3)).isoformat()
    def item(name, cur, total, reset=None, **more):
        return {'name': name, 'cur': cur, 'total': total, 'refresh_at': reset, **more}
    def plan(currency, limited, weapon):
        return {'balances': {'currency': currency, 'limited': limited, 'standard': 0, 'weapon': weapon}, 'calibratedAt': int(now.timestamp() * 1000), 'useMoon': False, 'targets': [], 'income': []}
    return {
        'kuro': {
            'account': {'nickname': '示例漂泊者', 'level': 80}, 'stamina': {'current': 152, 'maximum': 240, 'expected_full_at': at(1, '05:18')},
            'progress': [item('逆境深塔·深境区', 30, 36, at(19)), item('冥歌海墟·再生-湍渊', 22500, 24000, at(11)), item('战歌重奏收取次数', 1, 3), item('活跃度', 100, 100, at(1)),
                         item('结晶单质', 312, 480), item('先约电台', 42, 70, at(24)), item('千道门扉的异想', 4200, 6000, at(4))],
            'roles': [{'role_id': 1503, 'name': '维里奈', 'level': 80, 'star_level': 5}],
            'ledger': {'schema_version': 2, 'total': 12, 'coverage': {'imported_at': read}, 'pools': [{'pool': '1', 'total': 12, 'pity': {'status': 'exact', 'count': 12}}, {'pool': '2', 'pity': {'status': 'exact', 'count': 31}},
                                                                                                              {'pool': '3', 'pity': {'status': 'lower_bound', 'count': 21}}]},
            'plan': plan(160 * 59, 15, 4), 'read': read, 'state': 'ok',
        },
        'tajiduo': {
            'account': {'schema_version': 1, 'nickname': '示例鉴定师', 'level': 57},
            'stamina': {'schema_version': 1, 'current': 240, 'maximum': 240, 'city_current': 86, 'city_maximum': 100, 'daily_activity': 100, 'weekly_remaining': 2},
            'ledger': {'pools': [{'pool_id': 'Lottery_LimitedCharacter', 'pity': {'status': 'exact', 'count': 12, 'imported_at': read}},
                                 {'pool_id': 'Arc_MiracleBox', 'pity': {'status': 'exact', 'count': 8, 'imported_at': read}}]}, 'plan': None, 'read': read, 'state': 'ok',
        },
        'skland': {
            'account': {'base': {'name': '示例管理员', 'level': 60, 'role_id': 'PRIVATE'}, 'stamina': {'current': 74, 'maximum': 200, 'expected_full_at': at(1, '11:36')},
                        'progress': [{'id': 'daily', 'name': '每日活跃', 'cur': 100, 'total': 100}, {'id': 'weekly', 'name': '每周任务', 'cur': 7, 'total': 10}]},
            'combat': {'schema_version': 1, 'reports': [build_challenge_report({'kind': 'war', 'fetched_at': read, 'supported': True, 'records': [{'id': '1', 'name': '警觉赛季', 'stars': 21, 'start_at': at(-8, '12:00')}]}),
                build_challenge_report({'kind': 'monument', 'fetched_at': read, 'supported': True, 'records': [{'id': '1', 'name': '示例丰碑', 'groups': [
                    {'name': f'第 {group} 组', **{level: {'name': '示例关', 'isPass': group * 3 + index < 8} for index, level in enumerate(('normalDungeon', 'hardDungeon', 'cruelDungeon'))}} for group in range(1, 4)]}]})]},
            'read': read, 'state': 'ok',
        },
        'hypergryph': {
            'account': {'schema_version': 1, 'nickname': '示例管理员', 'level': 60},
            'ledger': {'pools': [{'key': 'E_CharacterGachaPoolType_Special', 'since_last_six': {'status': 'lower_bound', 'count': 34}, 'last_sync_at': read},
                                 {'key': 'weapon:1', 'label': '示例武器申领', 'newest_at': int(now.timestamp() * 1000) - 86400000, 'since_last_six': {'status': 'exact', 'count': 14}, 'last_sync_at': read},
                                 {'key': 'E_CharacterGachaPoolType_Standard', 'since_last_six': {'status': 'exact', 'count': 22}, 'last_sync_at': read}]}, 'plan': None, 'read': read, 'state': 'ok',
        },
    }


def account_variants(now):
    """{sample name: accounts} for every way the overview shows a person."""
    people = {name: fake_accounts(now) for name in ('我的', '都没满', '超过上限', '数据过期', '授权过期', '只有异环', '只有鸣潮和森空岛', '只有鹰角', '什么都没有', '周期已过', '名称很长', '内容特别多')}
    full = (now + timedelta(hours=5)).isoformat()
    people['都没满']['tajiduo']['stamina'].update(current=60, expected_full_at=full, daily_activity=40)
    people['超过上限']['tajiduo']['stamina'].update(current=300)
    old = (now - timedelta(days=4)).isoformat()
    for provider in ('kuro', 'tajiduo'):
        people['数据过期'][provider].update(read=old, state='error')
    people['数据过期']['skland']['read'] = (now - timedelta(hours=5)).isoformat()
    people['数据过期']['tajiduo']['ledger']['pools'][0]['pity']['imported_at'] = old
    for part in people['授权过期'].values():
        part.update(state='auth_expired', read=old)
    people['只有异环'] = {'tajiduo': people['只有异环']['tajiduo']}
    people['只有鸣潮和森空岛'] = {key: people['只有鸣潮和森空岛'][key] for key in ('kuro', 'skland')}
    people['只有鹰角'] = {'hypergryph': people['只有鹰角']['hypergryph']}
    people['什么都没有'] = {key: {'account': None, 'stamina': None, 'ledger': None, 'plan': None, 'read': None, 'state': 'never'} for key in people['什么都没有']}
    past = people['周期已过']
    for row in past['kuro']['progress']:
        row.update(cur=row['total'], refresh_at=(now - timedelta(hours=2)).isoformat())
    past['kuro']['ledger']['pools'][0]['pity'] = {'status': 'unknown', 'count': None}
    past['tajiduo']['plan'] = {**past['kuro']['plan'], 'pity': {'limited': {'pity': 33}}, 'balances': {'currency': None, 'limited': 9, 'standard': None, 'weapon': None}}
    past['skland']['combat']['reports'][0]['records'][0]['end_at'] = (now - timedelta(days=1)).isoformat()
    long = people['名称很长']
    long['kuro']['account']['nickname'] = '名字特别长的示例漂泊者一二三四五六七八九十甲乙丙丁戊己庚辛'
    long['tajiduo']['account']['nickname'] = 'ExtremelyLongUnbrokenNicknameOfASample'
    long['skland']['account']['base']['name'] = '示例管理员' * 6
    for index, row in enumerate(long['kuro']['progress']):
        if row['name'].startswith('逆境深塔'):
            row['name'] += '·名字特别长的示例区域一二三四五六七八'
    many = people['内容特别多']
    many['kuro']['progress'] += [item for number in range(1, 13) for item in ({'name': f'终焉矩阵-示例协议 {number}', 'cur': 1000 * number, 'total': 24000, 'refresh_at': (now + timedelta(days=9 + number)).isoformat()},
                                                                            {'name': f'示例周常 {number}', 'cur': number, 'total': 20, 'refresh_at': (now + timedelta(days=2, hours=number)).isoformat()})]
    many['kuro']['ledger']['pools'][0]['total'] = 20000
    return people


def variants(events, now):
    """{sample name: (command, {game: PublicRow}, accounts)}."""
    fresh = {game: PublicRow(rows['payload'], rows['fetched_at'], 'ok', None, bool(rows.get('stale'))) for game, rows in events.items()}
    old = (now - timedelta(days=4)).isoformat()
    long_names = deepcopy(fresh)
    for row in long_names.values():
        for index, event in enumerate(row.payload[:8]):
            event['name'] = (event['name'] + '：名字特别长的示例联动活动·限定演出形态') * (1 + index % 3) if index % 4 else 'ExtremelyLongUnbrokenEventName' * 3
    many = deepcopy(fresh)
    for row in many.values():
        row.payload.extend([{**event, 'name': f"{event['name']} {copy}", 'end_at': (now + timedelta(days=copy * 2 + index % 3, hours=1)).isoformat()}
                            for copy in range(1, 3) for index, event in enumerate(row.payload[:8])])
    partly = dict(fresh, wuthering_waves=PublicRow(fresh['wuthering_waves'].payload, old, 'error', None, True), endfield=PublicRow(None, None, 'error', None))
    partly['nte'] = PublicRow([{**event, 'source_stale': index < 2, 'fetched_at': old if index < 2 else now.isoformat()} for index, event in enumerate(fresh['nte'].payload)], fresh['nte'].fetched_at, 'ok', None)
    calendars = {
        '日历': ('日历', fresh), '鸣潮日历': ('鸣潮 日历', fresh), '异环日历': ('异环 日历', fresh), '终末地日历': ('终末地 日历', fresh),
        '没有数据': ('日历', {game: PublicRow(None, None, 'never', None) for game in GAMES}),
        '部分过期': ('日历', partly), '超长名称': ('日历', long_names), '活动特别多': ('日历', many),
    }
    public = {'部分活动过期': partly, '什么都没有': {game: PublicRow([], now.isoformat(), 'ok', None) for game in GAMES}, '名称很长': long_names, '内容特别多': many}
    people = account_variants(now)
    people['部分活动过期'] = fake_accounts(now)
    return {**{name: (*sample, people['我的']) for name, sample in calendars.items()},
            **{name: ('我的', public.get(name, fresh), person) for name, person in people.items()}, '帮助': ('帮助', fresh, people['我的'])}


def later_variants(events, news, now):
    """{sample name: (command, events, accounts or None without a binding, news, identity)} of one game, the articles, the accounts and the notices."""
    old, person = (now - timedelta(days=4)).isoformat(), fake_accounts(now)
    fresh = {game: PublicRow(rows['payload'], rows['fetched_at'], 'ok', None, bool(rows.get('stale'))) for game, rows in events.items()}
    articles = {game: PublicRow(rows, (now - timedelta(minutes=20)).isoformat(), 'ok', None) for game, rows in news.items()}
    none = {game: PublicRow(None, None, 'never', None) for game in GAMES}
    def people(change=lambda person: None):
        copy = fake_accounts(now)
        copy['skland']['read'] = now.replace(hour=19, minute=52).isoformat()
        change(copy)
        return copy
    def expire(*providers, at=None):
        return lambda person: [person[name].update(state='auth_expired', read=at or old) for name in providers]
    stopped = (now - timedelta(days=3)).replace(hour=8, minute=12).isoformat()
    def crisis(person):
        person['skland']['combat']['reports'].append(build_challenge_report({'kind': 'crisis', 'fetched_at': now.isoformat(), 'supported': True, 'records': [], 'summary': {'highest': 420}}))
    def later(person):
        person['hypergryph']['read'] = now.replace(hour=18, minute=40).isoformat()
        person['hypergryph']['ledger'] = None
        expire('tajiduo', at=stopped)(person)
    def mixed(person):
        person['kuro:2'] = {**person['kuro'], 'account': {'nickname': '示例第二账号', 'level': 41}}
        person['skland']['grant'] = 'credential_unavailable'
        del person['tajiduo']
    empty = {key: {'account': None, 'stamina': None, 'ledger': None, 'plan': None, 'read': None, 'state': 'never'} for key in person}
    long = {game: PublicRow([{**row, 'title': (row['title'] + '，标题特别长的示例公告') * (1 + index % 4) if index % 5 else 'ExtremelyLongUnbrokenArticleTitle' * 3} for index, row in enumerate(rows.payload)], rows.fetched_at, 'ok', None) for game, rows in articles.items()}
    partly = dict(articles, nte=PublicRow(None, None, 'error', None), endfield=PublicRow(articles['endfield'].payload, old, 'error', None, True))
    advertised = {game: PublicRow([{'title': '《鸣潮》示例角色PV', 'published_at': old}] if game == 'nte' else [], now.isoformat(), 'ok', None) for game in GAMES}
    two = {game: PublicRow([{**row, 'images': []} for row in rows.payload], rows.fetched_at, 'ok', None) for game, rows in articles.items()}
    everyone = people()
    return {
        '鸣潮': ('鸣潮', fresh, everyone, articles, GROUP), '异环': ('异环', fresh, everyone, articles, GROUP), '终末地': ('终末地', fresh, everyone, articles, GROUP),
        '终末地有危机合约': ('终末地', fresh, people(crisis), articles, GROUP), '鸣潮全缺': ('鸣潮', none, empty, none, GROUP), '终末地全缺': ('终末地', none, {'hypergryph': empty['hypergryph']}, none, GROUP),
        '异环授权过期': ('异环', fresh, people(expire('tajiduo', at=stopped)), articles, GROUP), '鸣潮名称很长': ('鸣潮', fresh, account_variants(now)['名称很长'], articles, GROUP),
        '公告': ('公告', fresh, None, articles, GROUP), '鸣潮公告': ('鸣潮 公告', fresh, None, articles, GROUP), '异环公告': ('异环 公告', fresh, None, articles, GROUP), '终末地公告': ('终末地 公告', fresh, None, articles, GROUP),
        '公告部分失败': ('公告', fresh, None, partly, GROUP), '公告标题很长': ('公告', fresh, None, long, GROUP), '单款公告标题很长': ('鸣潮 公告', fresh, None, long, GROUP),
        '只有宣传': ('公告', fresh, None, advertised, GROUP), '单款公告没有': ('鸣潮 公告', fresh, None, none, GROUP), '公告没有封面': ('鸣潮 公告', fresh, None, two, GROUP),
        '账号': ('账号', fresh, people(later), articles, GROUP), '账号全部正常': ('账号', fresh, everyone, articles, IDENTITY), '账号全部过期': ('账号', fresh, people(expire(*person)), articles, GROUP),
        '账号混合': ('账号', fresh, people(mixed), articles, GROUP), '账号没有授权': ('账号', fresh, {}, articles, GROUP),
        '没绑定': ('我的', fresh, None, articles, GROUP), '私聊没绑定': ('我的', fresh, None, articles, IDENTITY), '授权过期提示': ('刷新 异环', fresh, people(expire('tajiduo', at=stopped)), articles, GROUP),
        '没有这个角色': ('鸣潮 今汐', fresh, everyone, articles, GROUP), '刷新': ('刷新 终末地', fresh, everyone, articles, GROUP), '一个授权过期的刷新': ('刷新 终末地', fresh, people(expire('hypergryph')), articles, GROUP),
        '没有授权': ('我的', fresh, {}, articles, GROUP), '没有这款授权': ('异环 房产', fresh, {'kuro': person['kuro']}, articles, GROUP), '停用的指令': ('终末地 练度', fresh, None, articles, GROUP),
        '没有抽卡规划': ('异环 抽卡规划', fresh, everyone, articles, GROUP), '抽数不对': ('异环 试抽 武器 15', fresh, everyone, articles, GROUP), '攻略要写角色名': ('攻略', fresh, None, articles, GROUP),
        '没有这个攻略': ('终末地 攻略 示例干员', fresh, None, articles, GROUP),
    }


KINDS = {'calendar': '日历', 'overview': '我的', 'help': '帮助'}
KINDS_OF = {text: kind for kind, text in KINDS.items()}
LATER_KINDS = {'news': lambda text: '公告' in text, 'account': lambda text: text == '账号', 'summary': lambda text: text in ('鸣潮', '异环', '终末地')}


class SampleAccounts:
    """The cached reads of one invented person: snapshots, pull ledgers and saved plans."""
    GAMES = {'kuro': 'wuthering_waves', 'tajiduo': 'nte', 'skland': 'endfield', 'hypergryph': 'endfield'}
    # What the adapters of these sources can read.
    CAPABILITIES = {'kuro': ['account', 'stamina', 'progress', 'exploration', 'calabash', 'roles', 'combat', 'activities', 'resources'],
                    'tajiduo': ['account', 'stamina', 'roles', 'progress', 'exploration', 'gacha', 'record', 'realestate', 'vehicles'], 'skland': ['account', 'combat'], 'hypergryph': ['account', 'gacha']}

    def __init__(self):
        self.person = {}
        self.accounts = SimpleNamespace(_listeners=[], list_accounts=self.list_accounts, describe=lambda scope: {'version': 1},
                                        require_scope=lambda principal, account, role: AccountScope(principal.user_id, account, role))
        self.private = SimpleNamespace(ledger=lambda scope, kind: SimpleNamespace(read=lambda *args: self.part(scope).get('ledger'), summary=lambda *args: self.part(scope).get('ledger')))
        self.snapshots = None

    def principal(self, identity):
        if not self.bound:
            raise QqBindingError('qq_not_linked')
        return Principal('sample', False)

    def use(self, person):
        self.bound = person is not None
        self.person, self.snapshots = person or {}, SnapshotStore(':memory:')
        for provider, part in self.person.items():
            if part.get('plan') and provider != 'skland':
                key = ('sample', provider, 'sample', self.GAMES[provider.split(':')[0]])
                with self.snapshots._conn as db:
                    db.execute('CREATE TABLE IF NOT EXISTS draw_plans (user_id TEXT, account_id TEXT, role_id TEXT, game TEXT, version TEXT, payload TEXT)')
                    db.execute('INSERT INTO draw_plans VALUES(?,?,?,?,?,?)', (*key, '1', json.dumps(part['plan'])))

    def part(self, scope):
        return self.person[scope.account_id]

    def list_accounts(self, principal):
        """An account is named by its source; ``kuro:2`` is a second one of the same source."""
        return [dict(game=self.GAMES[name.split(':')[0]], provider=name.split(':')[0], account_id=name, state=part.get('grant', 'active'), is_default=':' not in name,
                     capabilities=self.CAPABILITIES[name.split(':')[0]] if part.get('grant', 'active') == 'active' else [], roles=[dict(role_id='sample', is_default=True)]) for name, part in self.person.items()]

    def capabilities(self, scope):
        return self.CAPABILITIES[scope.account_id.split(':')[0]]

    def read(self, scope, capability):
        part = self.part(scope)
        return QueryResult(part.get(capability), part['read'], part['state'], None)

    def status(self, scope, capability):
        return {'state': self.part(scope)['state'], 'last_success_at': self.part(scope)['read']}

    def request_refresh(self, scope, capability):
        if self.part(scope)['state'] == 'auth_expired':
            raise HTTPException(409, 'authorization_expired')
        return SimpleNamespace(state='queued')


SHOWN_ART = frozenset(('nte-card-baicang', 'wuwa-scene-anna', 'nte-card-nx', 'wuwa-card-jinxi', 'nte-card-zaowu', 'wuwa-scene-jinxi', 'nte-card-zhenhong', 'wuwa-scene-shorekeeper', 'nte-card-nanally'))


def prepare_art(directory, source=None):
    """A web-art folder: copies of the given pictures under the names the server gives them, or placeholders."""
    art = WebArt(directory)
    art.directory.mkdir(parents=True, exist_ok=True)
    for index, name in enumerate(NAMES):
        target = art.file(name)
        if source is None:
            if name.startswith('scene-') or name in SHOWN_ART:
                color = GAMES['nte' if 'nte' in name else 'endfield' if 'endfield' in name else 'wuthering_waves'][2]
                placeholder(index, (510, 700) if 'card' in name else (960, 540), color).save(target, 'WEBP', quality=70)
            continue
        found = next((path for path in (Path(source) / target.name, Path(source) / f'{name}.webp') if path.is_file()), None)
        if found:
            shutil.copyfile(found, target)
    return art.directory


def prepare_event_pictures(cache, events, news):
    """Placeholders in the cache for the invented addresses, so that nothing is downloaded."""
    index = 0
    for game, rows in events.items():
        for event in (*rows['payload'], *news[game]):
            for url in event.get('own_images') or event.get('images') or []:
                index += 1
                output = BytesIO()
                placeholder(index, (264, 84) if '?' in url else (1280, 720), GAMES[game][2]).save(output, 'PNG')
                ref = cache.register_url(url, event=True)
                if ref:
                    cache._store(ref, sanitize_event_image(output.getvalue()))


def prepare_portraits(cache):
    """The two official portraits the cards use, drawn as placeholders."""
    for index, name in enumerate(('伊冯', '洁尔佩塔')):
        output = BytesIO()
        placeholder(index, (512, 652), GAMES['endfield'][2]).save(output, 'PNG')
        cache._store(cache.ref_for('endfield', 'portrait', name), output.getvalue())


async def draw(out, *, events=None, news=None, now=NOW, art=None, only=(), font='', browser='', dist='', attempts=4):
    """Write the samples and return one row of numbers for each."""
    invented = events is None and news is None
    news = news or fake_news(now)
    events = events or {game: {'payload': rows, 'fetched_at': now.isoformat()} for game, rows in fake_events(now).items()}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory(prefix='qq-samples-') as folder:
        # The local proxy answers the system resolver with invented addresses.
        cache = PublicAssetCache(dns_resolver='cloudflare', cache_entries=256, cache_bytes=32 * 1024 * 1024, prefetch_tasks=192,
                                 disk_directory=None if invented else out / 'event-pictures')
        if invented:
            prepare_event_pictures(cache, events, news)
            prepare_portraits(cache)
        renderer = BrowserRenderer(template='a', font_path=font, executable_path=browser, dist_path=dist, asset_cache=cache,
                                   art_directory=prepare_art(Path(folder) / 'web-art', art))
        # The calendar and 我的 keep the answers they were approved with: no articles beside the events.
        public = SimpleNamespace(rows={}, news={}, read=lambda game, capability: public.rows[game] if capability == 'events' else public.news.get(game) or QueryResult(None, None, 'never', None))
        accounts = SampleAccounts()
        service = QqQueryService(SimpleNamespace(resolve_qq_identity=accounts.principal), accounts, public,
                                 dashboard_url='https://example.invalid', urls_approved=True, render_queue=RenderQueue(renderer), asset_cache=cache, clock=lambda: now)
        try:
            samples = {name: (KINDS_OF[text.split()[-1]], text, data, person, {}, IDENTITY) for name, (text, data, person) in variants(events, now).items()}
            for name, (text, *rest) in later_variants(events, news, now).items():
                samples[name] = (next((kind for kind, fits in LATER_KINDS.items() if fits(text)), 'tip'), text, *rest)
            for name, (kind, text, data, person, articles, identity) in samples.items():
                if only and name not in only and kind not in only:
                    continue
                accounts.use(person)
                command, public.rows, public.news = parse_command(text), data, articles
                for attempt in range(1 if invented else attempts):
                    renderer.cache.clear()
                    started = time.monotonic()
                    reply = await service.query_reply(identity, command.command, command.game, image_requested=True, budget_seconds=10, role_name=command.role_name,
                                                      retired=command.retired, pool=command.pool, pulls=command.pulls)
                    elapsed = round((time.monotonic() - started) * 1000)
                    timing = service.last_timing or {}
                    if timing.get('images') == timing.get('images_cached'):
                        break
                    # The first replies only wait a moment for downloads, like on the server; the rest arrive afterwards.
                    for _ in range(40):
                        if cache._drainer is None:
                            break
                        await asyncio.sleep(.5)
                state = renderer.last_state or {}
                row = {'sample': name, 'command': text, 'milliseconds': elapsed,
                       **{key: timing.get(key) for key in ('result', 'width', 'height', 'bytes', 'browser', 'ready_ms', 'mount_ms', 'screenshot_ms', 'encode_ms', 'images', 'images_cached')},
                       'encoding': (state.get('encoding') or {}).get('method'), 'quality': (state.get('encoding') or {}).get('quality'),
                       'min_font': state.get('min_font'), 'missing': state.get('missing_assets')}
                for old in out.glob(f'{name}.*'):
                    old.unlink()
                if 'image' in reply:
                    data = base64.b64decode(reply['image'])
                    (out / f"{name}.{'jpg' if data[:2] == bytes((0xff, 0xd8)) else 'png'}").write_bytes(data)
                else:
                    row['problem'] = {key: state.get(key) for key in ('state', 'error', 'overflow', 'layout_issues', 'layout_details', 'bad_name_matches') if state.get(key)}
                rows.append(row)
        finally:
            await service.aclose()
    return rows


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('samples', nargs='*', help='names of samples; all without one')
    parser.add_argument('--out', required=True)
    parser.add_argument('--events')
    parser.add_argument('--news')
    parser.add_argument('--now', type=datetime.fromisoformat, default=NOW)
    parser.add_argument('--art')
    parser.add_argument('--font', default=os.environ.get('QQ_RENDER_TEST_FONT', ''))
    parser.add_argument('--browser', default=os.environ.get('QQ_RENDER_TEST_EXECUTABLE', ''))
    parser.add_argument('--dist', default='')
    args = parser.parse_args(argv)
    if args.now.tzinfo is None:
        args.now = args.now.replace(tzinfo=BEIJING)
    events = json.loads(Path(args.events).read_text(encoding='utf-8')) if args.events else None
    news = json.loads(Path(args.news).read_text(encoding='utf-8')) if args.news else None
    rows = asyncio.run(draw(args.out, events=events, news=news, now=args.now, art=args.art, only=args.samples, font=args.font, browser=args.browser, dist=args.dist))
    for row in rows:
        print(json.dumps(row, ensure_ascii=False))
    return 0 if rows and all(row['result'] == 'image' for row in rows) else 1


if __name__ == '__main__':
    raise SystemExit(main())
