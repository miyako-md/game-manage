"""Draw the QQ pictures from invented data, through the same service and renderer as the server.

  python scripts/qq_samples.py --out DIR                       invented events, drawn placeholder pictures
  python scripts/qq_samples.py --out DIR --events events.json  public events as /api/public/games/{game}/events answers,
                                                               {game: answer}; their official pictures are downloaded
  python scripts/qq_samples.py --out DIR 日历 异环日历          only these samples
  python scripts/qq_samples.py --out DIR overview help          all samples of a kind (calendar, overview, help, summary, news, account, tip, login,
                                                               role, roster, guide, pulls, plan, trial, and the kinds of qq/report_sheet.py)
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
from game_assistant.qq import login, replies, web_login  # noqa: E402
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


def login_variants(now):
    """{sample name: (command, notice)} of signing in and binding. The scan identity is invented: its code leads nowhere."""
    def pending(**more):
        return login._Pending('sample', None, (now + timedelta(minutes=3)).timestamp(), 'SAMPLE', 'hypergryph://scan_login?scanId=SAMPLEsample0000SAMPLEsample0000', **more)
    waiting = pending()
    expires = (now + timedelta(seconds=web_login.LINK_SECONDS)).timestamp()
    return {
        **{f'登录{name}链接{status}': (f'登录 {name}', web_login.login_link(game, 'https://example.invalid/#/qq-login/sample', expires, new, 'group').instructions)
           for game, name in [('wuthering_waves', '鸣潮'), ('nte', '异环')] for new, status in [(True, '新用户'), (False, '已绑定')]},
        '登录': ('登录', login.choices('none', tuple(GAMES), True)), '登录已绑定': ('登录', login.choices('linked', tuple(GAMES), True)), '登录只能在网站': ('登录', login.choices('none', (), True)),
        '登录只有终末地': ('登录', login.choices('none', ('endfield',), True)),
        '登录二维码新用户': ('登录 终末地', login.code(waiting, True)), '登录二维码已绑定': ('登录 终末地', login.code(waiting, False)),
        '登录成功新用户': ('完成', login.success('示例管理员', 'official', 'connected', new=True, ready=False)), '登录成功已绑定': ('完成', login.success('示例管理员', 'bilibili', 'connecting', new=False, ready=False)),
        '登录成功森空岛没连上': ('完成', login.success('示例管理员' * 6, 'official', 'failed', new=True, ready=False)),
        '还没有扫码': ('完成', login.unfinished(waiting, 'waiting', now.timestamp() + 50)), '还没有确认': ('完成', login.unfinished(waiting, 'scanned', now.timestamp() + 140)),
        '二维码过期': ('完成', login.expired()), '没有正在进行的登录': ('完成', login.nothing()), '没有终末地角色': ('完成', login.no_character(None)), '没有B服角色': ('完成', login.no_character('bilibili')),
        '登录服务连不上': ('完成', login.trouble('完成')), '登录没有保存': ('完成', login.not_saved(True)), '自动账号满了': ('登录 终末地', login.full(30)), '没有开放自动账号': ('登录 终末地', login.full(0)),
        '账号停用': ('登录 终末地', web_login.disabled()), '登录请求太多': ('登录 终末地', login.too_many()), '不要发手机号': ('登录', login.phone(tuple(GAMES), 'group')), '私聊不要发手机号': ('登录', login.phone((), 'c2c')),
        '登录鸣潮没绑定': ('登录 鸣潮', login.website('wuthering_waves', False)), '登录异环已绑定': ('登录 异环', login.website('nte', True)), '私聊登录': ('登录 终末地', login.group_only()),
        '私聊登录鸣潮': ('登录 鸣潮', login.group_only('wuthering_waves')), '登录鸣潮请求太多': ('登录 鸣潮', login.too_many('wuthering_waves')), '登录异环账号满了': ('登录 异环', login.full(30, 'nte')),
        '怎么登录网站': ('登录网站', web_login.how()), '已登录网站': ('登录网站', web_login.approved()), '短码不能用': ('登录网站', web_login.wrong_code()), '短码试太多': ('登录网站', web_login.too_many_codes()),
        '管理员登录网站': ('登录网站', web_login.password_only()), '登录网站没绑定': ('登录网站', web_login.account_first(tuple(GAMES))), '登录网站没绑定私聊': ('登录网站', web_login.account_first(())),
        '退出网站': ('退出网站', web_login.left(2)), '退出网站没有登录': ('退出网站', web_login.left(0)),
        '绑定成功': ('绑定 绑定码', replies.binding_notice()), **{f'绑定失败{code}': ('绑定 绑定码', replies.binding_notice(code)) for code in replies.BINDING_ERRORS},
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
            'phantom_data': {'cost': 12, 'equip_phantom_list': [{'level': level, 'cost': cost, 'quality': 5, 'phantom_prop': {'phantom_id': 390080005 + index, 'name': echo}, 'fetter_detail': {'name': '浮星祛暗', 'num': 5},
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
        return self.source.random() if self.source else 0.0 if self.drawn in self.hits else .95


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


def fake_reports(now=NOW):
    """The accounts of fake_accounts with everything the pictures of step 5 show, as in the approved ones. Names of
    houses, cars, areas and medals are partly invented; every number is."""
    from game_assistant.qq.guides import catalog
    from game_assistant.qq.public_asset_catalog import CATALOG
    person = fake_accounts(now)
    wuwa = {row['name']: row['id'] for row in catalog()['guides']['wuthering_waves']}
    nte = CATALOG['games']['nte']['role']
    resident = lambda name: next(key for key, url in nte.items() if key.isdigit() and url == nte[name])
    team = lambda *names: [{'role_id': int(wuwa[name])} for name in names]
    at = lambda days, clock='04:00': f"{(now + timedelta(days=days)).date().isoformat()}T{clock}:00+08:00"
    def region(name, progress, **areas):
        return {'name': name, 'progress': progress, 'areas': [{'name': key, 'progress': value} for key, value in areas.items()]}
    def same(names, value):
        return dict.fromkeys(names.split(), value)
    person['kuro']['exploration'] = {'detections': {'total': 205, 'by_level': {'轻波级': 96, '巨浪级': 67, '怒涛级': 30, '海啸级': 12}}, 'country_groups': [
        region('瑝珑', 66.56, **same('今州 中曲台地 荒石高地 归墟港市 怨鸟泽', 100.0), 云陵谷=98.2, 虎口山脉=91.75, 乘霄山=88.0, 无光之森=74.3, 矿坑深处=62.0, 玄方城=41.6, 玄幽东岳=27.9, 方擎西峰=12.4, **same('落渊南丘 梦枢天罗', 0.0)),
        region('罗伊冰原', 57.66, **same('冰原地表 星炬学院 研究院', 100.0), 浮光林=96.5, 黯原=89.1, 雪岭=81.0, 冻湖=72.8, 裂隙=66.0, 断崖=53.2, 前哨=44.0, 矿井=31.7, **same('冰层一 冰层二 冰层三 冰层四', 0.0)),
        region('黎那汐塔', 49.86, **same('拉古那 黎乔利群岛 七丘 巨石原 分界山 三王峰', 100.0), 悲叹墓岛=85.0, 拂风水畔=77.7, 阿维纽林神学院=64.0, 护生半岛=58.1, 贝奥海域=40.4, 里奥利海域=None, **same('隐海试验场 巡游天国 卡庇托山麓', 0.0)),
        region('黑海岸', 100.0, 黑海岸群岛=100.0), region('新联邦', 0.0, **same('区域一 区域二 区域三 区域四 区域五 区域六 区域七', 0.0))]}
    one, two, three, four, five = team('长离', '布兰特', '露帕'), team('椿', '散华', '守岸人'), team('今汐', '折枝', '维里奈'), team('弗洛洛', '坎特蕾拉', '守岸人'), team('赞妮', '菲比', '守岸人')
    def tower(name, star, *floors):
        return {'area_name': name, 'star': star, 'max_star': 12, 'floor_list': [{'floor': index + 1, 'star': stars, 'max_star': 3, 'role_list': roles} for index, (stars, roles) in enumerate(floors)]}
    zone = lambda number, name, star, most: {'difficulty': number, 'difficulty_name': name, 'tower_area_list': [{'area_name': name, 'star': star, 'max_star': most, 'floor_list': []}]}
    half = lambda name, score, roles: {'half_name': name, 'score': score, 'role_list': roles}
    read = person['kuro']['read']
    live = lambda data: {'state': 'ok', 'fetched_at': read, 'data': data}
    person['kuro']['combat'] = {
        'tower': live({'is_unlock': True, 'season_end_at': at(19), 'difficulty_list': [zone(1, '稳定区', 12, 12), zone(2, '实验区', 20, 24), {'difficulty': 3, 'difficulty_name': '深境区', 'tower_area_list': [
            tower('残响之塔', 12, (3, one), (3, two), (3, three), (3, one)), tower('深境之塔', 6, (3, four), (3, three), (0, []), (0, [])), tower('回音之塔', 12, (3, three), (3, five), (3, four), (3, two))]}]}),
        'slash': live({'is_unlock': True, 'season_end_at': at(11), 'difficulty_list': [
            {'difficulty': 2, 'difficulty_name': '再生海域·湍渊', 'all_score': 9200, 'max_score': 12000, 'challenge_list': [
                {'challenge_name': '海隙第一关', 'score': 4800, 'rank': 'S', 'half_list': [half('上半场', 2600, three), half('下半场', 2200, one)]},
                {'challenge_name': '海隙第二关', 'score': 4400, 'rank': 'SS', 'half_list': [half('上半场', 4400, four), half('下半场', None, None)]}]},
            {'difficulty': 1, 'difficulty_name': '禁忌海域', 'all_score': None, 'max_score': 6000, 'challenge_list': []}]}),
        'hologram': live({'is_unlock': True, 'challenge_info': {
            '1': [{'boss_name': '角', 'difficulty': number, 'pass_time': seconds, 'roles': three if seconds else None} for number, seconds in ((5, 142), (6, 208))],
            '2': [{'boss_name': '无归的谬误', 'difficulty': number, 'pass_time': 142 if number == 5 else 0, 'roles': two if number == 5 else None} for number in (4, 5, 6)],
            '3': [{'boss_name': '鸣钟之龟', 'difficulty': 3, 'pass_time': None, 'roles': None}]}})}
    counted = lambda **rows: [{'type': name, 'num': value} for name, value in rows.items()]
    person['kuro']['resources'] = {'periods': {'week': [], 'month': [{'period': '202612', 'title': None}, {'period': '202611', 'title': None}], 'version': []}, 'error': None, 'current': {
        'kind': 'month', 'period': '202612', 'state': 'ok', 'fetched_at': read, 'data': {'total_star': 5480, 'star_inc': '+12%', 'total_coin': 1843200, 'coin_inc': '-15%',
            'star_list': counted(活动=2400, 逆境深塔=800, 每日活跃=1800, 版本补偿=None), 'coin_list': counted(日常任务=640000, 活动=520000, 讨伐=410000, 探索=98000, 商店=90000, 其他=85200)}}}

    count = lambda name, current, total, **more: {'id': name, 'name': name, 'current': current, 'total': total, **more}
    person['tajiduo']['exploration'] = {'schema_version': 1, 'areas': [
        count('新赫兰', 1768, 1500, details=[count('支线', 14, 13), count('宝箱', 212, 240), count('壁画', None, 30)]), count('旧城区', 640, 1200, details=[count('支线', 6, 12), count('宝箱', 80, 160)]),
        count('港湾', 0, 800, details=[count('宝箱', 0, 90)]), count('桥间地', 25, None, details=[])]}
    person['tajiduo']['progress'] = {'schema_version': 1, 'completed': 286, 'total': 520, 'gold': 14, 'silver': 87, 'bronze': 185, 'categories': [
        count('主线', 60, 60), count('战斗', 47, 128), count('引力', 61, 53), count('世界探索', 30, 69), count('收藏', None, 90), count('都市见闻', 88, 120)]}
    def house(identity, name, owned, people=(), furniture=(), have=0):
        return {'id': identity, 'name': name, 'owned': owned, 'resident_ids': [resident(who) for who in people],
                'furniture': [{'id': f'have-{index}', 'name': f'家具 {index + 1}', 'owned': True} for index in range(have)] + [{'id': word, 'name': word, 'owned': False} for word in furniture]}
    person['tajiduo']['realestate'] = {'schema_version': 1, 'owned_count': 3, 'total': 8, 'entries': [
        house('bigword_ll_2', '海景公寓', True, ('早雾', '娜娜莉', '真红'), ('唱片机', '书架', '落地窗帘'), 9), house('bigword_ll_1', '水族工作室', False), house('bigword_l_1', '旧城阁楼', True, ('明音',), ('单人床',), 5),
        house('bigword_l_2', '街角木屋', True), house('bigword_ll_3', '山间别墅', False)]}
    def car(identity, name, owned, speed, stats=(), models=()):
        return {'id': identity, 'name': name, 'owned': owned, 'base': [{'name': '极速', 'value': speed}], 'advanced': [{'name': word, 'value': str(value), 'maximum': '100'} for word, value in zip(('加速', '操控', '制动'), stats)],
                'models': [{'id': 'PRIVATE', 'type': kind} for kind in models]}
    person['tajiduo']['vehicles'] = {'schema_version': 1, 'owned_count': 5, 'total': 16, 'show_id': 'vehicle008', 'show_name': '街道之星', 'entries': [
        car('vehicle018', '夜航', True, '212 km/h', (84, 66, 58)), car('vehicle016', '超跑', False, '267 km/h'), car('vehicle008', '街道之星', True, '146 km/h', (62, 71, 40), ('evmt_tyre', 'paint')), car('vehicle015', '小踏板', True, '72 km/h', (28, 80, 45)),
        car('vehicle003', '荒野越野车', True, '118 km/h', (35, 48, 61)), car('vehicle024', '红色闪电', True, '198 km/h', (91, 74, 52), ('paint',)), car('vehicle013', '花篮自行车', False, '24 km/h'), car('vehicle007', '老红旗', False, '131 km/h'),
        car('vehicle010', '街头机车', False, '198 km/h'), car('vehicle017', '银翼', False, '251 km/h'), car('vehicle020', '黑骑士', False, '203 km/h')]}

    facts = {name: f'op-{index}' for index, name in enumerate('伊冯 洁尔佩塔 佩丽卡 弧光 秋栗 小刻 阿列什 安塔尔 陈千语'.split())}
    account = person['skland']['account']
    account['operators'] = [{'id': identity, 'name': name, 'level': 80, 'rarity': 6} for name, identity in facts.items()]
    pair = lambda value: {'count': None if value is None else value[0], 'total': None if value is None else value[1]}
    kinds = ('chests', 'puzzles', 'blackboxes', 'equipment_chests', 'pieces')
    level = lambda name, *values: {'id': name, 'name': name, **dict(zip(kinds, map(pair, values)))}
    base = lambda name, number, money, most, *who: {'id': name, 'name': name, 'level': number, 'money': money, 'money_max': most, 'officer_char_ids': [facts[person_] for person_ in who]}
    account['regions'] = [
        {'id': '1', 'name': '四号谷地', 'level': 12, 'money': {'count': 4200, 'total': 6000}, 'settlements': [base('难民暂居处', 5, 320, 400, '秋栗'), base('基建前站', 4, 180, 300, '弧光'), base('重建指挥部', 4, 240, 300)], 'levels': [
            level('枢纽区', (5, 5), (6, 10), (1, 1), (1, 1), (2, 3)), level('谷地通道', (7, 10), (6, 14), (1, 2), (1, 1), (2, 4)), level('阿伯莉采石场', (5, 12), (6, 17), (1, 3), (0, 1), (2, 5)),
            level('源石研究园', (6, 12), (7, 16), (1, 2), (0, 1), (2, 4)), level('矿脉源区', (5, 13), (6, 13), (0, 2), (1, 1), (1, 4)), level('供能高地', (5, 11), (6, 12), (1, 2), (0, 1), (1, 3))]},
        {'id': '2', 'name': '武陵', 'level': 5, 'money': {'count': 900, 'total': None}, 'settlements': [base('天王坪援建点', 3, None, None, '陈千语')], 'levels': [
            level('景玉谷', (1, 5), (2, 9), None, None, None), level('武陵城', (1, 7), (2, 7), (1, 3), (0, 1), (1, 3)), level('清波寨', (1, 4), (1, 6), (1, 2), (1, 1), (0, 3))]}]
    staff = lambda name, mood, trust: {'charId': facts[name], 'physicalStrength': mood, 'favorability': trust}
    account['ship'] = [{'id': '1', 'name': '总控中枢', 'level': 4, 'operators': [staff('伊冯', 8200, 1500), staff('洁尔佩塔', 4310, 760), staff('佩丽卡', None, None)]},
                       {'id': '2', 'name': '制造舱', 'level': 3, 'operators': [staff('弧光', 0, 120), staff('秋栗', 6400, 300)]},
                       {'id': '3', 'name': '制造舱二号', 'level': 3, 'operators': [staff('小刻', 1250, 640), staff('阿列什', 9980, 90), staff('安塔尔', 5600, 1100)]},
                       {'id': '4', 'name': '培育舱', 'level': 2, 'operators_available': True, 'operators': []}, {'id': '5', 'name': '会客室', 'level': None, 'operators': []}]
    named = [('远行者', 1, 12, 22, 3), ('四号谷地勘测', 0, 12, 15, 2), ('初次交锋', 0, 11, 24, 1), ('产线搭建者', 1, 11, 13, 2), ('采石场的回声', 0, 11, 9, 1), ('万里同风', 1, 11, 2, 3), ('整备就绪', 0, 10, 30, 2), ('深谷来信', 0, 10, 26, 1),
             ('拾荒者', 1, 10, 21, 3), ('源石研究员', 0, 10, 18, 2), ('第一条产线', 0, 10, 12, 1), ('并肩作战', 1, 10, 8, 3), ('据点守护者', 0, 10, 3, 2), ('矿脉深处', 0, 9, 28, 1), ('满载而归', 0, 9, 21, 2), ('启程', 0, 9, 16, 1)]
    named += [(f'早期奖章 {index + 1}', int(index < 12), 8, 28 - index % 27, index % 3 + 1) for index in range(38)]
    kinds_of = [name for name, times in (('探索', 14), ('战斗', 13), ('建设', 10), ('收藏', 9), ('剧情', 7), (None, 1)) for _ in range(times)]
    account['achievements'] = {'count': 54, 'medals': [{'level': stars, 'isPlated': bool(plated), 'obtainTs': int(datetime(2026, month, day, 12, tzinfo=BEIJING).timestamp()), 'achievementData': {'id': f'medal-{index}', 'name': name, 'cateName': kinds_of[index]}}
                                                       for index, (name, plated, month, day, stars) in enumerate(named)]}
    def group(name, stars, *passed):
        return {'name': name, 'star': stars, **{key: {'name': '示例关', **({} if value is None else {'isPass': bool(value)})} for key, value in zip(('normalDungeon', 'hardDungeon', 'cruelDungeon'), passed)}}
    season = lambda number, name, days, **more: {'id': str(number), 'name': name, 'stars': 21, 'start_at': at(days, '12:00'), **more}
    seen = person['skland']['read'] = (now - timedelta(minutes=3)).isoformat()
    person['skland']['combat'] = {'schema_version': 1, 'reports': [
        build_challenge_report({'kind': 'war', 'fetched_at': seen, 'supported': True, 'records': [season(4, '第四赛季', -20, weeks=[
            {'name': '第一周', 'stars': 12, 'groups': [group('前锋', 6, 1, 1, 0), group('侧翼', 6, 1, 1, None)]}, {'name': '第二周', 'stars': 9, 'groups': [group('防线', 3, 1, 0, 0), group('后卫', 6, 1, 1, 0)]}]),
            *(season(number, f'第{word}赛季', -60 * (4 - number), end_at=at(-60 * (4 - number) + 42)) for number, word in ((3, '三'), (2, '二'), (1, '一')))]}),
        build_challenge_report({'kind': 'monument', 'fetched_at': at(-3, '19:10'), 'supported': True, 'records': [{'id': '1', 'name': '石阶与塔心', 'start_at': at(-30), 'groups': [group('石阶', 3, 1, 1, 1), group('塔心', None, None, 1, 0)]}]}),
        build_challenge_report({'kind': 'crisis', 'fetched_at': seen, 'supported': True, 'summary': {'highest': 900, 'challenge_count': 12}, 'records': [
            {'id': '1', 'name': '第一轮', 'start_at': at(-60), 'score': 400}, {'id': '2', 'name': '第二轮', 'start_at': at(-40), 'score': 700, 'isPass': False}, {'id': '3', 'name': '第三轮', 'start_at': at(-20), 'score': 900, 'isPass': True}]})]}
    return person


def fake_teams(count=4):
    """The official teams in the approved words. A single character counts between marks only, as on the website."""
    words = [('早雾配队', '咒属性队伍。早雾提供增益，残虹主要输出，「浔」补充护盾。'), ('娜娜莉配队', '灵属性队伍，围绕娜娜莉的普通攻击，九原和灵可在后台补充伤害。'), ('真红配队', '光属性队伍，围绕变轨技能。白藏负责聚怪。'), ('主角·零配队', '光属性队伍，说明里没有写其他队员。')]
    return {'schema_version': 1, 'entries': [{'id': str(index), 'name': words[index % 4][0] + (f' {index // 4 + 1}' if index > 3 else ''), 'description': words[index % 4][1], 'icon_url': None, 'image_urls': []} for index in range(count)]}


REPORTS = {'鸣潮探索': '鸣潮 探索', '鸣潮挑战': '鸣潮 挑战', '鸣潮资源': '鸣潮 资源', '异环探索': '异环 探索', '异环成就': '异环 成就', '异环房产': '异环 房产', '异环车辆': '异环 车辆', '异环配队': '异环 配队',
           '终末地探索': '终末地 探索', '终末地挑战': '终末地 挑战', '终末地帝江号': '终末地 帝江号', '终末地奖章': '终末地 奖章'}

REPORT_KINDS = dict(zip(REPORTS.values(), ('lands', 'combat', 'income', 'areas', 'achievements', 'houses', 'cars', 'teams', 'regions', 'challenges', 'ship', 'medals')))


def without_numbers(value, step):
    """The same payload with every other number taken out: a source that leaves much open."""
    if isinstance(value, dict):
        return {key: without_numbers(child, step) for key, child in value.items()}
    if isinstance(value, list):
        return [without_numbers(child, step) for child in value]
    if type(value) in (int, float) and not isinstance(value, bool):
        step[0] += 1
        return value if step[0] % 2 else None
    return value


def crowded_reports(now):
    """Far more of everything than a player has, with long names."""
    person, long = fake_reports(now), '名字特别长的示例'
    kuro, nte, account = person['kuro'], person['tajiduo'], person['skland']['account']
    kuro['exploration']['country_groups'] = [{'name': f'{long}地区{index}', 'progress': 33.33, 'areas': [{'name': f'{long}区域一二三四五{number}', 'progress': float(number * 7 % 101) if number % 9 else None} for number in range(60)]} for index in range(12)] \
        + [{'name': f'没去过的地区{index}', 'progress': 0.0, 'areas': [{'name': '一', 'progress': 0.0}]} for index in range(12)]
    kuro['exploration']['detections']['by_level'].update({f'等级{index}': index for index in range(6)})
    combat = kuro['combat']
    for row in combat['tower']['data']['difficulty_list'][2]['tower_area_list']:
        row['area_name'] = f'{long}之塔一二三四五六七八九十'
        row['floor_list'] = row['floor_list'] * 4
    combat['tower']['data']['difficulty_list'][2]['tower_area_list'] *= 3
    zone = combat['slash']['data']['difficulty_list'][0]
    zone.update(difficulty_name=f'{long}海域一二三四五六七八九', challenge_list=[{**row, 'challenge_name': f'{long}关卡一二三四五六七八九'} for row in zone['challenge_list']] * 6)
    combat['slash']['data']['difficulty_list'] = [zone] * 8
    best = combat['hologram']['data']['challenge_info']['1']
    combat['hologram']['data']['challenge_info'] = {str(index): [{**row, 'boss_name': f'{long}首领·梦魇形态第{index}号'} for row in best] for index in range(40)}
    for key in ('star_list', 'coin_list'):
        kuro['resources']['current']['data'][key] = [{'type': f'{long}来源一二三{index}', 'num': 98765432 * (index + 1)} for index in range(40)]
    kuro['resources']['current']['data'].update(total_star=987654321, total_coin=98765432100)
    nte['exploration']['areas'] = [{'id': str(index), 'name': f'{long}城区一二三四五六七八九十{index}', 'current': 12345 * (index % 3), 'total': 99999, 'details': [{'id': str(number), 'name': f'{long}收集{number}', 'current': number * 1234, 'total': 9999} for number in range(20)]} for index in range(40)]
    nte['progress']['categories'] = [{'id': str(index), 'name': f'{long}分类一二三四五六{index}', 'current': index * 17, 'total': 300} for index in range(100)]
    homes = nte['realestate']['entries']
    nte['realestate'].update(owned_count=60, total=120, entries=[{**homes[0], 'name': f'{long}公寓一二三四五六七八九十甲乙{index}', 'owned': index < 60, 'resident_ids': [*homes[0]['resident_ids'] * 3, '9999'],
                             'furniture': [{'id': str(number), 'name': f'{long}家具{number}', 'owned': bool(number % 2)} for number in range(60)]} for index in range(100)])
    cars = nte['vehicles']['entries']
    nte['vehicles'].update(owned_count=60, total=120, entries=[{**cars[2], 'id': f'vehicle{index % 24:03}' if index else 'vehicle008', 'name': f'{long}双门轿跑限定涂装纪念版一二三{index}', 'owned': index < 60,
                            'advanced': [{'name': f'{long}属性', 'value': '88.8', 'maximum': '120'}] * 6} for index in range(100)])
    region = account['regions'][0]
    account['regions'] = [{**region, 'name': f'{long}谷地一二三四五{index}', 'levels': [{**region['levels'][number % 6], 'id': f'area-{number}', 'name': f'{long}矿区一二三四{number}'} for number in range(30)],
                           'settlements': [{**region['settlements'][0], 'name': f'{long}据点一二三四五六{number}', 'officer_char_ids': [row['id'] for row in account['operators'][:8]]} for number in range(20)]} for index in range(8)]
    account['ship'] = [{**account['ship'][0], 'name': f'{long}舱室一二三四五六{index}', 'operators': [{'charId': row['id'], 'physicalStrength': 1000 * number, 'favorability': 900} for number, row in enumerate(account['operators'])] * 2} for index in range(20)]
    account['operators'] = [{**row, 'name': row['name'] if index % 2 else f'{long}干员'} for index, row in enumerate(account['operators'])]
    medal = account['achievements']['medals'][0]
    account['achievements'] = {'count': 900, 'medals': [{**medal, 'obtainTs': medal['obtainTs'] - index * 3600, 'achievementData': {'id': f'medal-{index}', 'name': f'{long}奖章一二三四五六{index}', 'cateName': f'{long}分类{index % 30}'}} for index in range(600)]}
    group = {'name': f'{long}关卡组', 'star': 6, 'normalDungeon': {'name': '一', 'isPass': True}, 'hardDungeon': {'name': '二', 'isPass': False}, 'cruelDungeon': {'name': '三'}}
    records = lambda **more: [{'id': str(index), 'name': f'{long}记录一二三四五六{index}', 'start_at': (now - timedelta(days=30 * index + 2)).isoformat(), 'stars': 99, 'score': 123456, **more} for index in range(30)]
    build = lambda kind, **more: build_challenge_report({'kind': kind, 'fetched_at': now.isoformat(), 'supported': True, **more})
    person['skland']['combat']['reports'] = [build('war', records=records(weeks=[{'name': f'{long}周次一二三{index}', 'stars': 12, 'groups': [group] * 12} for index in range(12)]),
                                                   summary={'honors': [{'name': f'{long}荣誉{index}', 'star': 3, 'first_pass_at': now.isoformat()} for index in range(40)]}),
                                             build('monument', records=records(groups=[group] * 12)), build('crisis', records=records(), summary={'highest': 987654, 'challenge_count': 123456})]
    return person


def report_variants(now):
    """{sample name: (command, accounts, official teams)} of exploration, challenges, income, property and the like."""
    full, many, old = fake_reports(now), crowded_reports(now), (now - timedelta(days=4)).isoformat()
    bare = fake_reports(now)
    for provider, keys in (('kuro', ('exploration', 'combat', 'resources')), ('tajiduo', ('exploration', 'progress', 'realestate', 'vehicles')), ('skland', ('account', 'combat'))):
        for key in keys:
            bare[provider][key] = without_numbers(bare[provider][key], [0])
        bare[provider].update(read=old, state='error')
    combat = bare['kuro']['combat']
    combat['hologram'].update(state='error', data=None)
    combat['slash'].update(state='stale', fetched_at=old)
    for entry in bare['tajiduo']['realestate']['entries']:
        entry['resident_ids'] = [*entry['resident_ids'], '9999']
        entry['furniture'] = [{**item, 'owned': None if index % 3 == 0 else item['owned']} for index, item in enumerate(entry['furniture'])]
        entry['owned'] = None if entry['name'] == '山间别墅' else entry['owned']
    for entry in bare['tajiduo']['vehicles']['entries'][::3]:
        entry.update(id='unlisted', base=[{'name': '极速', 'value': '-1'}])
        entry['advanced'] = [{'name': '加速', 'value': None, 'maximum': None}]
    for medal in bare['skland']['account']['achievements']['medals'][::4]:
        medal.update(isPlated=None, obtainTs=None)
        medal['achievementData']['name'] = None
    teams, crowd = fake_teams(), fake_teams(60)
    for entry in crowd['entries']:
        entry.update(name='名字特别长的示例' + entry['name'] + '·限定演出形态', description=entry['description'] * 9)
    nobody = {'schema_version': 1, 'entries': [{'id': '1', 'name': '示例配队', 'description': None, 'image_urls': ['https://webstatic.tajiduo.com/bbs/pic/peidui_01.png']}, *fake_teams()['entries'][:1]]}
    rows = {}
    for name, command in REPORTS.items():
        rows[name] = (command, None if name == '异环配队' else full, teams)
        rows[name + '缺数据'] = (command, None if name == '异环配队' else bare, nobody)
        rows[name + '特别多'] = (command, None if name == '异环配队' else many, crowd)
    owner = fake_reports(now)
    owner['tajiduo']['roles'] = {'schema_version': 1, 'entries': [{'id': '1003', 'name': '早雾', 'level': 80}]}
    rows['异环配队按已有角色'] = ('异环 配队', owner, teams)
    good = fake_reports(now)
    for row in good['skland']['account']['ship']:
        for resident in row['operators']:
            resident['physicalStrength'] = 9000
    rows['终末地帝江号都正常'] = ('终末地 帝江号', good, teams)
    return rows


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
            elif name.startswith(('scene-', 'wuwa-smoke-', 'nte-poster-', 'wuwa-card-', 'nte-card-')) or name in SHOWN_ART or name in ('wuwa-scene-changli', 'wuwa-scene-jiyan'):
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
        renderer = BrowserRenderer(font_path=font, executable_path=browser, dist_path=dist, asset_cache=cache,
                                   art_directory=prepare_art(Path(folder) / 'web-art', art))
        # The calendar and 我的 keep the answers they were approved with: no articles beside the events.
        public = SimpleNamespace(rows={}, news={}, teams=None, read=lambda game, capability: public.rows[game] if capability == 'events' else public.teams if capability == 'teams' and public.teams else public.news.get(game) or QueryResult(None, None, 'never', None))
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
            notices = {}
            for name, (text, card) in login_variants(now).items():
                samples[name], notices[name] = ('login', text, quiet, None, {}, GROUP), card
            official = {}
            for name, (text, person, teams) in report_variants(now).items():
                samples[name] = (REPORT_KINDS[text], text, {**quiet, 'endfield': PublicRow([{'name': '战争回响：第四赛季', 'category': '玩法更新', 'end_at': (now + timedelta(days=14)).replace(hour=4, minute=0).isoformat(), 'end_estimated': True, 'end_basis': '示例'}], now.isoformat(), 'ok', None)}, person, {}, GROUP)
                official[name] = PublicRow(teams, (now - timedelta(minutes=3)).isoformat(), 'ok', None)
            for name, (kind, text, data, person, articles, identity) in samples.items():
                if only and name not in only and kind not in only:
                    continue
                accounts.use(person)
                public.teams = official.get(name)
                draw_decisions.SystemRandom = luck.get(name, SystemRandom)
                command, public.rows, public.news = parse_command(text, owned=lambda *_: True), data, articles
                for attempt in range(1 if invented else attempts):
                    renderer.cache.clear()
                    started = time.monotonic()
                    reply = await service.notice_reply(identity, notices[name], text, image_requested=True, budget_seconds=10) if name in notices else await service.query_reply(identity, command.command, command.game, image_requested=True, budget_seconds=10, role_name=command.role_name,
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
