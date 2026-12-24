"""Draw the QQ pictures from invented data, through the same service and renderer as the server.

  python scripts/qq_samples.py --out DIR                       invented events, drawn placeholder pictures
  python scripts/qq_samples.py --out DIR --events events.json  public events as /api/public/games/{game}/events answers,
                                                               {game: answer}; their official pictures are downloaded
  python scripts/qq_samples.py --out DIR 日历 异环日历          only these samples
  python scripts/qq_samples.py --out DIR overview help          all samples of a kind (calendar, overview, help, summary, news, account, tip,
                                                               role, roster, guide, pulls, plan, trial)
  --news news.json takes public articles as {game: [article, …]}, like --events.

--art takes the server's web-art folder, or a folder of {name}.webp for names in web_art.json. With it the
icons of characters, weapons and equipment are the official ones too; without it everything is drawn.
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
from random import SystemRandom
import shutil
import sys
import tempfile
import time
from types import SimpleNamespace

from fastapi import HTTPException
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))

from game_assistant import draw_decisions  # noqa: E402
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


def stat(name, value, identity=None):
    return {'name': name, 'value': value, **({'id': identity} if identity else {})}


def fake_detail(name='今汐', identity=1304, element='衍射', kind='长刃', weapon='时和岁稔', echoes=5):
    """The separate reading of one character of 鸣潮. Names are those of the game, the numbers are invented."""
    def rows(*pairs):
        return [{'attribute_name': key, 'attribute_value': value} for key, value in pairs]
    worn = [('角', 4, 25, ('暴击', '22%'), ('攻击', '150')), ('霁息兽尊', 3, 25, (f'{element}伤害加成', '30%'), ('攻击', '100')), ('天傀劫煞', 3, 25, ('攻击', '30%'), ('攻击', '100')),
            ('融躯战士', 1, 25, ('攻击', '18%'), ('生命', '2280')), ('不熄猎手', 1, 10, ('攻击', '18%'), ('生命', '2280'))][:echoes]
    minor = rows(('暴击', '8.7%'), ('暴击伤害', '17.4%'), ('攻击', '9.4%'), ('共鸣效率', '10%'), ('防御', '50'))
    return {'level': 90, 'role': {'role_id': identity, 'role_name': name, 'attribute_name': element, 'weapon_type_name': kind, 'star_level': 5, 'level': 90, 'breach': 6},
            'role_attribute_list': rows(('生命', '14800'), ('攻击', '2040'), ('防御', '1190'), ('共鸣效率', '119.2%'), ('暴击', '63.4%'), ('暴击伤害', '241.6%'), (f'{element}伤害加成', '52%')),
            'weapon_data': {'level': 90, 'breach': 6, 'reson_level': 1, 'weapon': {'weapon_name': weapon, 'weapon_star_level': 5}, 'main_prop_list': rows(('攻击', '587'), ('暴击', '24.3%'))},
            'skill_list': [{'level': level, 'skill': {'name': '示例' + type_, 'type': type_}} for type_, level in (('常态攻击', 9), ('共鸣技能', 8), ('共鸣回路', 7), ('共鸣解放', 9), ('变奏技能', 8), ('固有技能', None))],
            'chain_list': [{'order': index, 'unlocked': index <= 2} for index in range(1, 7)],
            'phantom_data': {'cost': 12, 'equip_phantom_list': [{'level': level, 'cost': cost, 'quality': 5, 'phantom_prop': {'phantom_id': 390080 + index, 'name': echo}, 'fetter_detail': {'name': '浮星祛暗', 'num': 5},
                                                                  'main_props': rows(*main), 'sub_props': None if index == 4 else minor} for index, (echo, cost, level, *main) in enumerate(worn)]},
            'equip_phantom_attribute_list': rows(('攻击', '680'), ('暴击', '56.8%')), 'equip_phantom_add_prop_list': rows((f'{element}伤害加成', '30%'))}


def fake_nte_role():
    def piece(identity, name, main, *minor):
        return {'id': identity, 'name': name, 'level': 20, 'main_properties': main, 'properties': list(minor)}
    drive, minor = [stat('攻击力', '63', 'atkadd')], [stat('暴击率', '3%', 'critbase'), stat('暴击伤害', '6%', 'critdamagebase'), stat('攻击力百分比', '3.8%', 'atkup'), stat('生命值', '420', 'hpadd')]
    return {'id': '1076', 'name': '真红', 'quality': 'S', 'element': '光', 'level': 80, 'awaken_level': 2, 'mix_level': 3,
            'weapon': {'name': '穿过胭红蜃景', 'level': 80, 'mix_level': 1, 'breakthrough_level': 4, 'properties': [stat('基础攻击力', '570'), stat('暴击率', '18%')]},
            'properties': [stat(*pair) for pair in (('生命值', '16060'), ('攻击力', '1932'), ('防御力', '892'), ('暴击率', '54.8%'), ('暴击伤害', '112.6%'), ('充能效率', '100%'), ('环合强度', '108'), ('治疗加成', '0%'), ('光属性异能伤害增强', '0%'), ('通用伤害增强', '10.2%'))],
            'skills': [{'name': name, 'level': level} for name, level in (('普通攻击', 8), ('变轨技能', 7), ('极轨终结', 6), ('援护技', 5))], 'city_skills': [{'name': '偶尔摸鱼', 'level': 2}, {'name': '处处好胜', 'level': 1}],
            'suit': {'name': '失落光芒', 'activation_count': 4, 'core': [piece('nature_orange', '失落光芒', [stat('暴击率', '30%', 'CritBase')], stat('暴击伤害', '20%', 'critdamagebase'), stat('攻击力百分比', '9.6%', 'atkup'), stat('防御力', '80', 'defadd'), stat('环合强度', '24', 'magbase'))],
                     'pie': [piece('cell2_style1_1_orange', 'Ⅱ型驱动', drive, *minor), piece('cell3_style5_1_purple', 'Ⅲ型驱动', drive, *minor), piece('cell4_style5_1_orange', 'Ⅳ型驱动', drive, *minor), piece('cell4_style6_1_purple', 'Ⅳ型驱动', [])]}}


def fake_operator():
    return {'id': 'op-1', 'name': '伊冯', 'weapon': {'name': '艺术暴君', 'level': 90, 'refine_level': 2, 'gem': {'name': '示例基质', 'terms': [{'name': '攻击提升', 'cost': 3}, {'name': '源石技艺', 'cost': None}]}},
            'skills': [{'name': '普通攻击', 'level': 9}, {'name': '示例战技', 'level': 12, 'mastery': 3}, {'name': '示例连携技', 'level': 9}, {'name': '示例终结技', 'level': None}],
            'equipment': [{'slot': 'bodyEquip', 'name': '拓荒护甲', 'level': 70}, {'slot': 'armEquip', 'name': '拓荒手套', 'level': 70}, {'slot': 'firstAccessory', 'name': '示例挂件', 'level': 50}],
            'tactical_item': {'name': '示例信标', 'rarity': 5, 'active_effect': '恢复生命值。', 'passive_effect': '生命值低于一半时，恢复量提高。'}}


WUWA_FIVE = '今汐 长离 守岸人 折枝 坎特蕾拉 菲比 弗洛洛 椿 珂莱塔 相里要 忌炎 吟霖 维里奈 安可 凌阳 鉴心 卡卡罗 布兰特 洛可可 赞妮 露帕 奥古斯塔'.split()
WUWA_FOUR = '渊武 丹瑾 散华 莫特斐 秋水 白芷 炽霞 桃祈 灯灯 釉瑚'.split()
OPERATORS = '伊冯 洁尔佩塔 小刻 弧光 秋栗 阿列什 余烬 佩丽卡 别礼 卡契尔 卡缪 噗切娜 埃特拉 大潘 安塔尔 庄方宜 弭弗 提弗洛斯 明河 昼雪 梨诺 汤汤 洛茜 狼卫'.split()


def fake_characters(now=NOW):
    """The accounts of fake_accounts with characters, as in the approved pictures."""
    from game_assistant.qq.public_asset_catalog import CATALOG
    from game_assistant.web_art import MANIFEST
    person = fake_accounts(now)
    ids = {url: key for key, url in CATALOG['games']['wuthering_waves']['role'].items() if key.isdigit()}
    high = [90, 90, 90, 80, 80, 80, 70, 70, 70, 70, 60, 60]
    def level(index):
        return high[index] if index < 12 else 50 if index < 20 else 40 if index < 26 else 20
    chains = [2, 1, 0, 0, 0, 1, 0, 3, 0, 0, 1, 0]
    known = CATALOG['games']['wuthering_waves']['role']
    person['kuro']['roles'] = [{'role_id': int(ids.get(known.get(name), 900000 + index)), 'name': name, 'level': level(index), 'star_level': 5 if name in WUWA_FIVE else 4, 'attribute': '衍射' if name == '今汐' else '热熔',
                                'chain': chains[index] if index < 12 else 6 if index % 5 == 0 else index % 3} for index, name in enumerate(WUWA_FIVE + WUWA_FOUR)]
    person['kuro']['details'] = {str(row['role_id']): fake_detail() if row['name'] == '今汐' else fake_detail('长离', row['role_id'], '热熔', '迅刀', '赫奕流明') for row in person['kuro']['roles'] if row['name'] in ('今汐', '长离')}
    names = [name for name in MANIFEST['nte']['roles'] if not name.startswith('零-') and name != '真红']
    person['tajiduo']['roles'] = {'schema_version': 1, 'entries': [fake_nte_role(), *({'id': str(1100 - index), 'name': name, 'quality': 'S' if index % 3 else 'A', 'level': 80 - index * 3, 'awaken_level': index % 7, 'mix_level': index % 5} for index, name in enumerate(names))]}
    facts = MANIFEST['endfield']['roles']
    person['skland']['account']['operators'] = [{'id': f'op-{index + 1}', 'name': name, 'level': 90 if index < 2 else 80 if index < 6 else 70 if index < 12 else 40 if index < 18 else 20, 'rarity': facts[name]['facts'][2], 'potential': [2, 0, 1, 5, 0, 1][index] if index < 6 else index % 3,
                                                  'evolve_phase': 4 if index < 2 else 3, 'profession': facts[name]['facts'][0], 'property': facts[name]['facts'][1]} for index, name in enumerate(OPERATORS)]
    person['skland']['account']['operators'][0]['obtained_at'] = '2026-09-15T12:00:00+08:00'
    person['skland']['details'] = {'op-1': fake_operator()}
    person['skland']['read'] = now.replace(hour=19, minute=52).isoformat()
    return person


def character_variants(now):
    """{sample name: (command, accounts)} of one character, all characters and the guides."""
    full, old = fake_characters(now), (now - timedelta(days=4)).isoformat()
    def changed(change):
        person = fake_characters(now)
        change(person)
        return person
    def early(person):
        person['skland']['read'] = (now - timedelta(minutes=3)).isoformat()
    def rows(person):
        return person['kuro']['roles'], person['tajiduo']['roles']['entries'], person['skland']['account']['operators']
    def bare(person):
        person['kuro']['details'] = {}
        nte = rows(person)[1]
        nte[0] = {key: value for key, value in nte[0].items() if key not in ('weapon', 'properties', 'skills', 'city_skills', 'suit')}
        person['skland']['details'] = {}
    def gaps(person):
        detail = person['kuro']['details']['1304']
        detail.update(weapon_data=None, equip_phantom_attribute_list=[], equip_phantom_add_prop_list=[])
        detail['role_attribute_list'] = [row for row in detail['role_attribute_list'] if row['attribute_name'] not in ('暴击', '衍射伤害加成')] + [{'attribute_name': '共鸣技能伤害加成', 'attribute_value': '30.9%'}, {'attribute_name': '治疗效果加成', 'attribute_value': '0%'}]
        for skill in detail['skill_list']:
            skill['level'] = None
        worn = detail['phantom_data']['equip_phantom_list']
        worn[0]['sub_props'] = [{'attribute_name': name, 'attribute_value': '10.1%'} for name in ('暴击', '共鸣技能伤害加成', '共鸣解放伤害加成', '普攻伤害加成', '共鸣效率')]
        del worn[3:]
        detail['observed_at'] = old
        nte = rows(person)[1][0]
        nte.update(weapon=None, level=None, awaken_level=None)
        nte['skills'][1]['level'] = None
        del nte['suit']['pie'][1:]
        nte['suit']['pie'][0]['properties'] = []
        operator = person['skland']['details']['op-1']
        operator.update(weapon=None, equipment=[], tactical_item=None)
        rows(person)[2][0].update(level=None, potential=None, obtained_at=None, evolve_phase=None)
    def names(person):
        wuwa, nte, endfield = rows(person)
        wuwa[1].update(name='名字特别长的示例联动角色限定演出形态')
        nte[1].update(name='名字特别长的示例联动角色·限定演出形态', icon_url=None)
        endfield[1].update(name='名字特别长的示例干员丙·第二形态')
        wuwa[2].update(name='漂泊者', role_id=1604, attribute='湮灭')
        nte[2].update(name='异能者·零', id='1051')
        endfield[2].update(name='管理员')
    def crowd(person):
        from game_assistant.web_art import MANIFEST
        for index, group in enumerate(rows(person)):
            have = {row['name'] for row in group}
            more = [name for name in MANIFEST[('wuwa', 'nte', 'endfield')[index]]['roles'] if name not in have and '-' not in name]
            while len(group) + len(more) < 60:
                more.append(f'示例新角色{len(more)}')
            group.extend({**group[-1], 'name': name, 'id': str(700 + place), 'role_id': 700 + place, 'level': None if place % 9 == 0 else 1 + place % 60, 'star_level': None if place % 11 == 0 else 5, 'chain': None if place % 7 == 0 else 1} for place, name in enumerate(more[:60 - len(group)]))
    def one(person):
        for group in rows(person):
            del group[1:]
    def nobody(person):
        for group in rows(person):
            del group[:]
    def expired(person):
        for part in person.values():
            part.update(state='auth_expired', read=old)
    group = {'今汐': ('鸣潮 今汐', full), '长离': ('鸣潮 长离', full), '真红': ('异环 真红', full), '伊冯': ('终末地 伊冯', changed(early)), '鸣潮角色': ('鸣潮 角色', full), '异环角色': ('异环 角色', full), '终末地干员': ('终末地 角色', full)}
    for label, change in (('没有详情', bare), ('缺数据', gaps), ('数据过期', expired)):
        group.update({f'鸣潮{label}': ('鸣潮 今汐', changed(change)), f'异环{label}': ('异环 真红', changed(change)), f'终末地{label}': ('终末地 伊冯', changed(change))})
    long = changed(names)
    group.update({'鸣潮长名': ('鸣潮 名字特别长的示例联动角色限定演出形态', long), '异环长名': ('异环 名字特别长的示例联动角色·限定演出形态', long), '终末地长名': ('终末地 名字特别长的示例干员丙·第二形态', long), '漂泊者': ('鸣潮 角色 漂泊者', long), '异能者零': ('异环 角色 异能者·零', long), '管理员': ('终末地 管理员', long),
                  '鸣潮角色长名': ('鸣潮 角色', long)})
    for label, change in (('一名', one), ('六十名', crowd), ('没有人', nobody)):
        group.update({f'鸣潮角色{label}': ('鸣潮 角色', changed(change)), f'异环角色{label}': ('异环 角色', changed(change)), f'终末地角色{label}': ('终末地 角色', changed(change))})
    group.update({'今汐攻略': ('鸣潮 今汐 攻略', full), '真红攻略': ('异环 真红 攻略', full), '伊冯攻略': ('终末地 伊冯 攻略', full), '没有绑定的攻略': ('鸣潮 今汐 攻略', None), '没有场景图的攻略': ('鸣潮 散华 攻略', full), '伊冯攻略没绑定': ('终末地 伊冯 攻略', None), '管理员攻略': ('终末地 管理员 攻略', full), '漂泊者攻略': ('鸣潮 漂泊者·湮灭 攻略', full)})
    return group


def wuwa_history(count, *, now=NOW):
    """The ledger of an invented person with ``count`` pulls, through the real store."""
    import random
    import sqlite3
    import threading
    from game_assistant.wuwa_gacha import GachaStore
    chance, stores = random.Random(count), GachaStore(sqlite3.connect(':memory:'), threading.Lock())
    names, rows, pity = WUWA_FIVE + ['时和岁稔', '赫奕流明'], [], {'1': 0, '2': 0, '3': 0}
    for index in range(count):
        pool = chance.choice('1112' + '3' * (index < count - 600))
        pity[pool] += 1
        best = pity[pool] >= 80 or chance.random() < (.008 if pity[pool] < 66 else .2)
        if best:
            pity[pool] = 0
        name = chance.choice(names[-2:] if pool == '2' else names[:-2]) if best else '示例四星' if index % 10 == 0 else '示例三星'
        rows.append({'uid': 'PRIVATE', 'server_id': 'sample', 'time': (now - timedelta(hours=3 * (count - index))).strftime('%Y-%m-%d %H:%M:%S'), 'cardPoolType': pool, 'resourceType': '武器' if name in names[-2:] else '角色',
                     'resourceId': str(index), 'name': name, 'qualityLevel': 5 if best else 4 if index % 10 == 0 else 3})
    ticket = stores.preview(rows, 'PRIVATE', 'sample', latest_confirmed=True, continuity_confirmed=True)
    stores.commit_preview(ticket['preview_id'], 'PRIVATE', 'sample')
    return stores.summary('PRIVATE', 'sample')


def fake_pulls(now=NOW):
    """The accounts of fake_accounts with the pulls and plans of the approved pictures."""
    person = fake_accounts(now)
    def at(month, day, hour=0, minute=0, year=2026):
        return datetime(year, month, day, hour, minute, tzinfo=BEIJING)
    def milliseconds(*parts, **more):
        return int(at(*parts, **more).timestamp() * 1000)
    read = at(12, 23, 20, 34).isoformat()
    def event(name, month, day, count=None, least=None):
        return {'name': name, 'time': f'2026-{month:02}-{day:02} 12:00:00', 'interval': count, 'up': None, **({'least': least} if least else {})}
    def pool(key, total, best, state, count):
        return {'pool': key, 'name': '来源的叫法', 'total': total, 'rarity_distribution': {'5': best, '3': total - best}, 'pity': {'status': state, 'count': count, 'as_of': read}}
    person['kuro']['ledger'] = {'schema_version': 2, 'state': 'available', 'total': 378, 'gold_total': 6, 'coverage': {'imported_at': read}, 'gold': [{'name': name, 'resource_type': '武器' if name == '时和岁稔' else '角色'} for name in ('守岸人', '时和岁稔', '长离', '维里奈', '折枝', '今汐')], 'items': [],
        'pools': [pool('1', 236, 4, 'exact', 12), pool('2', 82, 1, 'lower_bound', 30), pool('3', 60, 1, 'exact', 22)],
        'analytics': {'pools': [{'id': '1', 'events': [event('守岸人', 12, 13, 74), event('长离', 11, 8, 62), event('折枝', 10, 2, 48), event('今汐', 8, 29, least=40)]}, {'id': '2', 'events': [event('时和岁稔', 12, 7, 52)]}, {'id': '3', 'events': [event('维里奈', 10, 30, 38)]}]}}
    imported = at(12, 24, 1, 34).isoformat()
    person['tajiduo']['ledger'] = {'pools': [{'pool_id': 'Lottery_LimitedCharacter', 'total_pulls': 268, 'pity': {'status': 'exact', 'count': 12, 'imported_at': imported}}, {'pool_id': 'Arc_MiracleBox', 'total_pulls': 80, 'pity': {'status': 'lower_bound', 'count': 7, 'imported_at': imported}}]}
    def detail(name, item, pity, month=0, day=0):
        return {'name': name, 'item_id': item, 'pity': pity, 'obtained_at': at(month, day, 12).isoformat() if month else None, 'lucky_type': 0}
    person['tajiduo']['gacha'] = {'schema_version': 1, 'role_id': 'PRIVATE', 'nickname': '示例鉴定师', 'total_draws': 412, 'total_s': 8, 'pools': [
        {'name': '限定卡池', 'total_draws': 268, 's_count': 5, 'average': 53.6, 'guarantee': 90, 'details': [detail('真红', '1076', 62, 12, 15), detail('伊洛伊', '1054', 48, 11, 14), detail('明音', '1063', 88, 10, 14), detail('海月', '1023', 17, 9, 19), detail('浔', '1025', 53, 8, 26)]},
        {'name': '弧盘池', 'total_draws': 80, 's_count': 2, 'average': None, 'guarantee': 60, 'details': [detail('穿过胭红蜃景', 'fork_lunarphase', 35, 12, 16), detail('错误的门', 'fork_door', None)]},
        {'name': '常驻', 'total_draws': 64, 's_count': 1, 'average': 41, 'guarantee': 90, 'details': [detail('娜娜莉', '1010', 41, 7, 27)]}]}
    synced = at(12, 24, 1, 31).isoformat()
    def six(name, month, day, pulls, status='exact'):
        return {'name': name, 'obtained_at': milliseconds(month, day, 12), 'pulls': pulls, 'status': status}
    def group(key, label, kind, total, state, count, *history, **more):
        return {'key': key, 'label': label, 'kind': kind, 'total': total, 'six_star': len(history), 'since_last_six': {'status': state, 'count': count}, 'history': list(history), 'history_total': len(history), 'newest_at': milliseconds(12, 21), 'gaps': 0, 'pending': False, 'gifts': 0, 'unverified_records': 0, 'last_sync_at': synced, **more}
    person['hypergryph']['ledger'] = {'schema_version': 1, 'role_id': 'PRIVATE', 'total': 332, 'complete': None, 'errors': [{'key': 'weapon:2', 'label': '示例武库', 'message': 'PRIVATE'}], 'pools': [
        group('E_CharacterGachaPoolType_Special', '特许寻访', 'character', 212, 'lower_bound', 34, six('伊冯', 12, 20, 62), six('洁尔佩塔', 11, 18, 18), six('莱万汀', 10, 25, 71, 'lower_bound')),
        group('E_CharacterGachaPoolType_Standard', '基础寻访', 'character', 60, 'exact', 17, six('小刻', 11, 2, 43, 'lower_bound')),
        group('weapon:1', '熔铸申领', 'weapon', 60, 'exact', 10, six('破碎君王', 12, 9, 30), unverified_records=3)]}
    person['kuro']['plan'] = {'balances': {'currency': 160 * 60, 'limited': 14, 'standard': 32, 'weapon': 2}, 'pity': {'limited': {'pity': 12}}, 'calibratedAt': milliseconds(12, 23, 20, 34), 'useMoon': False,
        'targets': [{'name': '长离', 'pool': 'limited', 'pulls': 120, 'deadline': milliseconds(1, 14, 11, 59, year=2027)}, {'name': '赫奕流明', 'pool': 'weapon', 'pulls': 40, 'deadline': milliseconds(1, 14, 11, 59, year=2027)}],
        'income': [{'resource': 'currency', 'amount': 4800, 'at': milliseconds(1, 5, 12, year=2027)}]}
    person['tajiduo']['plan'] = {'balances': {'currency': 160 * 40, 'limited': 20, 'standard': 0, 'weapon': 10}, 'pity': {'limited': {'pity': 12}}, 'calibratedAt': milliseconds(12, 24, 1, 34), 'useMoon': False, 'income': [],
        'targets': [{'name': '真红', 'pool': 'limited', 'pulls': 90, 'deadline': milliseconds(1, 7, 5, 59, year=2027)}]}
    person['hypergryph']['plan'] = {'balances': {'currency': 500 * 40, 'limited': 22, 'standard': 2, 'weapon': 3960}, 'calibratedAt': milliseconds(12, 22, 19, 10), 'useMoon': False, 'income': [],
        'targets': [{'name': '洁尔佩塔', 'pool': 'limited', 'pulls': 120, 'deadline': milliseconds(1, 7, 12, year=2027)}]}
    return person


class Rolls:
    """Chosen luck for a trial: these pulls hit, the others only when the rules make them."""
    def __init__(self, *hits, seed=None):
        import random
        self.hits, self.source, self.drawn = hits, random.Random(seed) if seed is not None else None, 0

    def __call__(self):
        self.drawn = 0
        return self

    def random(self):
        self.drawn += 1
        return self.source.random() if self.source else 0.0 if self.drawn in self.hits else .9


def draw_variants(now):
    """{sample name: (command, accounts, luck)} of the pulls, the plan and the trial."""
    full, none = fake_pulls(now), Rolls()
    def changed(change):
        person = fake_pulls(now)
        change(person)
        return person
    def goals(*names, pool='limited', **more):
        def change(person):
            for provider in ('kuro', 'tajiduo', 'hypergryph'):
                plan = person[provider]['plan']
                plan['targets'] = [{**plan['targets'][0], 'name': name, 'pool': pool if index % 2 == 0 else 'weapon', 'pulls': 20 + 10 * index} for index, name in enumerate(names)]
                plan.update(more)
        return change
    def manual(person):
        for provider in ('kuro', 'tajiduo', 'hypergryph'):
            person[provider]['ledger'] = None
            person[provider]['plan']['pity'] = {'limited': {'pity': 33}, 'weapon': {'pity': 20, 'progress': 20} if provider != 'kuro' else {'pity': 20}}
        person['tajiduo']['gacha'] = None
    def least(person):
        person['kuro']['ledger']['pools'][0]['pity'].update(status='lower_bound', count=41)
        person['tajiduo']['ledger']['pools'][0]['pity'].update(status='lower_bound', count=41)
        for provider in ('kuro', 'tajiduo'):
            person[provider]['plan'] = None
    def unknown(person):
        for provider in ('kuro', 'tajiduo', 'hypergryph'):
            person[provider]['plan'] = None
        person['kuro']['ledger']['pools'][0]['pity'] = {'status': 'unknown', 'count': None}
        person['kuro']['ledger']['pools'].append({'pool': '12', 'name': '未知卡池 12', 'total': 7, 'rarity_distribution': {'3': 7}, 'pity': {}})
        person['tajiduo']['ledger'] = None
        person['hypergryph']['ledger']['pools'][0]['since_last_six'] = {'status': 'unknown', 'count': None}
        person['hypergryph']['ledger'].update(complete=False)
        person['hypergryph']['ledger']['pools'][0].update(gaps=2, pending=True, gifts=4)
        del person['hypergryph']['ledger']['pools'][1]
        person['hypergryph']['state'] = 'error'
    def many(person):
        person['kuro']['ledger'] = wuwa_history(2000, now=now)
        for pool in person['tajiduo']['gacha']['pools']:
            pool['details'] = [{**pool['details'][index % len(pool['details'])], 'pity': 10 + index % 60, 'obtained_at': (now - timedelta(days=index * 3)).isoformat()} for index in range(20)]
            pool.update(total_draws=700, s_count=20)
        for pool in person['hypergryph']['ledger']['pools']:
            pool['history'] = [{**pool['history'][0], 'obtained_at': pool['history'][0]['obtained_at'] - index * 7 * 864 * 10**5} for index in range(20)]
            pool.update(total=1400, six_star=26)
    def bare(person):
        for provider in ('kuro', 'tajiduo', 'hypergryph'):
            person[provider].update(ledger=None, plan=None, gacha=None)
    def past(person):
        for provider in ('kuro', 'tajiduo', 'hypergryph'):
            for target in person[provider]['plan']['targets']:
                target['deadline'] = int(now.timestamp() * 1000) - 1000
    def used(person):
        person['hypergryph']['plan']['pity'] = {'limited': {'pity': 30, 'used': True}}
    def edges(person):
        person['kuro']['plan'].update(balances={'currency': 0, 'limited': 1, 'standard': None, 'weapon': 0}, income=[])
        person['kuro']['plan']['targets'] = [{'name': '名字特别长的示例目标', 'pool': 'limited', 'pulls': 1, 'deadline': person['kuro']['plan']['targets'][0]['deadline']}]
        person['kuro']['plan']['pity'] = {'limited': {'pity': 0}}
    def summary_only(person):
        person['kuro']['ledger'] = {'state': 'aggregate_only', 'total': 0, 'pools': [], 'gold': [], 'coverage': {'imported_at': now.isoformat()}, 'aggregates': {'items': [
            {'pool': '1', 'name': '今汐', 'resource_type': '角色', 'source_time': '2026-08-29 10:00:00', 'period_count': 61, 'kind': 'five_star_summary'}, {'pool': '4', 'name': '时和岁稔', 'resource_type': '武器', 'source_time': '1785000000', 'period_count': 20, 'kind': 'five_star_summary'}]}}
        person['kuro']['plan'] = None
    long = ('名字特别长的示例联动角色限定演出形态一二三四五六七八九十', '<b>[CQ:at,qq=1]</b>', '今汐', '示例武器', '赫奕流明', '第六个', '第七个')
    names = {'wuthering_waves': '鸣潮', 'nte': '异环', 'endfield': '终末地'}
    group = {'鸣潮抽卡': ('鸣潮 抽卡', full, none), '异环抽卡': ('异环 抽卡', full, none), '终末地抽卡': ('终末地 抽卡', full, none), '鸣潮抽卡规划': ('鸣潮 抽卡规划', full, none), '终末地抽卡规划': ('终末地 抽卡规划', full, none),
             '鸣潮试抽': ('鸣潮 试抽 120', full, Rolls(107)), '异环试抽': ('异环 试抽 60', full, none), '异环抽卡规划': ('异环 抽卡规划', full, none), '终末地试抽': ('终末地 试抽 60', full, Rolls(20))}
    for name in names.values():
        for label, change in (('手动填写', manual), ('至少', least), ('已垫未知', unknown), ('两千条', many), ('没有记录', bare)):
            group[f'{name}抽卡{label}'] = (f'{name} 抽卡', changed(change), none)
        group.update({f'{name}武器保底': (f'{name} 保底 武器', full, none), f'{name}武器概率': (f'{name} 概率 武器 80', full, none), f'{name}没有规划': (f'{name} 概率 武器 80', changed(bare), none), f'{name}没有目标': (f'{name} 抽卡规划', changed(goals()), none),
                      f'{name}目标很多': (f'{name} 抽卡规划', changed(goals(*long)), none), f'{name}试抽五百': (f'{name} 试抽 500', full, Rolls(seed=7)), f'{name}武器试抽': (f'{name} 试抽 武器 80', full, Rolls(seed=5))})
    group.update({'目标都截止': ('鸣潮 抽卡规划', changed(past), none), '首保失效': ('终末地 抽卡规划', changed(used), none), '常驻目标': ('异环 抽卡规划', changed(goals('示例常驻', pool='standard')), none), '概率很小': ('鸣潮 抽卡规划', changed(edges), none), '概率很大': ('异环 概率 90', changed(edges), none),
                  '五星汇总': ('鸣潮 抽卡', changed(summary_only), none), '常驻试抽': ('鸣潮 试抽 常驻 100', full, Rolls(30)), '没写次数的试抽': ('异环 试抽', full, none)})
    return group


KINDS = {'calendar': '日历', 'overview': '我的', 'help': '帮助'}
KINDS_OF = {text: kind for kind, text in KINDS.items()}
CHARACTER_KINDS = {'guide': lambda text: '攻略' in text, 'roster': lambda text: text.split()[-1] == '角色', 'role': lambda text: True}
DRAW_KINDS = {'trial': lambda text: '试抽' in text, 'plan': lambda text: '规划' in text or '概率' in text, 'pulls': lambda text: True}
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
        self.private = SimpleNamespace(ledger=lambda scope, kind: SimpleNamespace(read=lambda *args, subject=None: self.part(scope).get('ledger') if subject is None else self.history(scope, subject), summary=lambda *args: self.part(scope).get('ledger')),
                                       cached_skland_operator=self.operator)
        self.snapshots = None

    def history(self, scope, subject):
        """The newest separate reading of one character of 鸣潮, as the archive returns it."""
        part = self.part(scope)
        found = (part.get('details') or {}).get(str(subject))
        if found is None:
            return {'items': []}
        found = deepcopy(found)
        seen = found.pop('observed_at', part['read'])
        return {'items': [{'subject': str(subject), 'observed_at': seen, 'payload': {'schema_version': 1, 'role_id': 'PRIVATE', 'server_id': 'PRIVATE', 'character_id': str(subject), 'provenance': {}, 'data': found}}]}

    def operator(self, scope, identity):
        part = self.part(scope)
        found = (part.get('details') or {}).get(identity)
        return None if found is None else {'operator': found, 'fetched_at': part['read'], 'stale': part['state'] != 'ok', 'error': None}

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


SHOWN_ART = frozenset(('nte-card-baicang', 'wuwa-scene-anna', 'nte-card-nx', 'wuwa-card-jinxi', 'nte-card-zaowu', 'wuwa-scene-jinxi', 'wuwa-scene-luokeke', 'nte-card-zhenhong', 'wuwa-scene-shorekeeper', 'nte-card-nanally'))


def prepare_art(directory, source=None):
    """A web-art folder: copies of the given pictures under the names the server gives them, or placeholders."""
    art = WebArt(directory)
    art.directory.mkdir(parents=True, exist_ok=True)
    for index, name in enumerate(NAMES):
        target = art.file(name)
        if source is None:
            if '-full-' in name:
                figure = Image.new('RGBA', (900, 900))
                pen = ImageDraw.Draw(figure)
                pen.ellipse([330, 60, 570, 300], fill='#f2f5f7')
                pen.polygon([(450, 260), (760, 900), (140, 900)], fill='#8a62c4')
                figure.save(target, 'WEBP', quality=60)
            elif name.startswith(('scene-', 'wuwa-smoke-', 'nte-poster-', 'wuwa-card-', 'nte-card-')) or name in SHOWN_ART or name == 'wuwa-scene-changli':
                color = GAMES['nte' if 'nte' in name else 'endfield' if 'endfield' in name else 'wuthering_waves'][2]
                placeholder(index, (510, 700) if 'card' in name else (960, 540), color).save(target, 'WEBP', quality=70)
            continue
        found = next((path for path in (Path(source) / target.name, Path(source) / f'{name}.webp') if path.is_file()), None)
        if found:
            shutil.copyfile(found, target)
    return art.directory


class DrawnCache(PublicAssetCache):
    """Answers every address with a small drawn picture, so that nothing is downloaded."""
    async def prefetch(self, refs, *, budget_seconds=1.5):
        for ref in refs:
            if self.get_png(ref) is None and ref in self._sources:
                output = BytesIO()
                placeholder(int(ref[-2:], 16), (96, 96), '#5be6cc').save(output, 'PNG')
                self._store(ref, output.getvalue())
        return await super().prefetch(refs, budget_seconds=budget_seconds)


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
    invented = events is None and news is None and art is None
    news = news or fake_news(now)
    events = events or {game: {'payload': rows, 'fetched_at': now.isoformat()} for game, rows in fake_events(now).items()}
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    rows = []
    with tempfile.TemporaryDirectory(prefix='qq-samples-') as folder:
        # The local proxy answers the system resolver with invented addresses.
        cache = (DrawnCache if invented else PublicAssetCache)(dns_resolver='cloudflare', cache_entries=256, cache_bytes=32 * 1024 * 1024, prefetch_tasks=192,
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
            quiet = {game: PublicRow([], now.isoformat(), 'ok', None) for game in GAMES}
            for name, (text, person) in character_variants(now).items():
                samples[name] = (next(kind for kind, fits in CHARACTER_KINDS.items() if fits(text)), text, quiet, person, {}, GROUP)
            luck = {}
            for name, (text, person, rolls) in draw_variants(now).items():
                samples[name] = (next(kind for kind, fits in DRAW_KINDS.items() if fits(text)), text, quiet, person, {}, GROUP)
                luck[name] = rolls
            for name, (kind, text, data, person, articles, identity) in samples.items():
                if only and name not in only and kind not in only:
                    continue
                accounts.use(person)
                draw_decisions.SystemRandom = luck.get(name, SystemRandom)
                command, public.rows, public.news = parse_command(text, owned=lambda *_: True), data, articles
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
            draw_decisions.SystemRandom = SystemRandom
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
