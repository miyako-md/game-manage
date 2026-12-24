"""终末地 探索, 挑战, 帝江号 and 奖章: what these pictures hold.

Everything comes from the report the website shares (endfield_reports, endfield_challenges); the rules are those of
endfield/profile.js, endfield/challenges.js and endfield/ship.js.
"""
import math
import re

from game_assistant.endfield_reports import build_endfield_report
from . import overview
from . import presentation as view
from .draw_sheet import figure
from .pull_sheet import _stamp, _time
from .report_sheet import (UNKNOWN, amount, clean, day, failed, fit, hero, joined, listed, number, part, person, read_note, report_document, room_for,
                           section, total_of)
from .role_sheet import _icon

GAME = 'endfield'
LOW_MOOD = 20
# AREAS is shared by all regions, ROWS (of three operators) by all rooms.
REGIONS, AREAS, BASES, ROOMS, ROWS = 4, 28, 4, 12, 13
WEEKS, GROUPS = 4, 6
MEDALS, KINDS = 16, 8
WORDS = {1: '', 2: '两个', 3: '三个', 4: '四个', 5: '五个'}


def _report(source):
    return build_endfield_report(view.obj(source.payload), fetched_at=source.fetched_at)


def _pair(value):
    """4,200 / 6,000; what the source leaves out is named."""
    current, total = number(value.get('current')), number(value.get('total'))
    if current is None:
        return UNKNOWN if total is None else f'{UNKNOWN}，上限 {amount(total)}'
    return f'{amount(current)} / {amount(total)}' if total is not None else f'{amount(current)}，上限未知'


# --- 探索

def _officers(base):
    people = [person(GAME, row.get('name') or '', row.get('char_id') or row.get('id'), row.get('avatar_url')) for row in view.rows(base.get('officers'))]
    who = listed((fit(row['name'] or '未知干员', 1, 8) for row in people), 3, '人') if people else '没有派驻' if base.get('officers_available') is True else '派驻未知'
    return people[:3], who


def _area(name):
    # The report names an unfamiliar area by its number, which no picture shows.
    return '名称未知' if not name or re.fullmatch(r'map\d+_\w+', str(name)) else fit(name, 2, 7)


def _region(region, room):
    areas = view.rows(region.get('areas'))
    kinds = {}
    for area in areas:
        for item in view.rows(area.get('collections')):
            kinds.setdefault(item.get('key'), str(item.get('label') or '未知'))
    kinds = dict(list(kinds.items())[:6])
    cells = [{item.get('key'): item for item in view.rows(area.get('collections'))} for area in areas]
    def missing(item):
        left = number(view.obj(item).get('remaining'))
        return UNKNOWN if left is None else '收齐' if left == 0 else amount(left)
    sums = []
    for key in kinds:
        current, total = (total_of(view.obj(row.get(key)).get(side) for row in cells) for side in ('current', 'total'))
        sums.append({'value': '' if current is None or not total else amount(current), 'total': '' if current is None or not total else f'/ {amount(total)}'})
    bases = []
    for base in view.rows(region.get('settlements'))[:BASES]:
        people, who = _officers(base)
        coupon = _pair(view.obj(base.get('coupon')))
        bases.append({'name': fit(base.get('name') or '名称未知', 1, 11), 'level': '等级未知' if number(base.get('level')) is None else f"{amount(base['level'])} 级", 'people': people, 'who': who,
                      'coupon': '' if coupon == UNKNOWN else coupon})
    left = [f'{len(areas) - room} 个区域' if len(areas) > room else '', f"{len(view.rows(region.get('settlements'))) - BASES} 个据点" if len(view.rows(region.get('settlements'))) > BASES else '']
    return {'name': str(region.get('name') or '名称未知'), 'level': '' if number(region.get('level')) is None else amount(region['level']), 'coupon': _pair(view.obj(region.get('money'))), 'kinds': list(kinds.values()),
            'areas': [{'name': _area(area.get('name')), 'cells': [missing(row.get(key)) for key in kinds]}
                      for area, row in zip(areas[:room], cells)], 'sums': sums, 'more': f"另有 {'、'.join(filter(None, left))}没有列出。" if any(left) else '', 'bases': bases}


def region_content(source, now):
    regions = _report(source)['regions']['items']
    if not regions:
        return None
    chests = [view.obj(next((item for item in view.rows(area.get('collections')) if item.get('key') == 'chests'), None)) for region in regions for area in view.rows(region.get('areas'))]
    known = [row for row in chests if number(row.get('current')) is not None and number(row.get('total'))]
    if known:
        got, total, left = (sum(row[key] for row in known) for key in ('current', 'total', 'remaining'))
        least = len(known) < len(chests)
        where = f"{WORDS.get(len(regions), f'{len(regions)} 个')}地区一共" if len(regions) > 1 else ''
        text = f'只算有数据的 {len(known)} 个区域，至少还差 {amount(left)} 个' if least else f'{where}还差 {amount(left)} 个' if left else f'{where}收齐了'
        top = hero(label='宝箱', prefix='至少' if least else '', value=amount(got), unit=f'/ {amount(total)} 个', text=text, bar=True, now=None if least else got, top=total)
    else:
        top = hero(title='宝箱数未知', text='来源没有给出各区域的宝箱')
    room = room_for([len(view.rows(region.get('areas'))) for region in regions[:REGIONS]], AREAS)
    rows = [_region(region, room) for region in regions[:REGIONS]]
    note = read_note(source, now)
    if any(not cell['value'] for row in rows for cell in row['sums']):
        note += '。有区域没给数量时，这一类的合计写未知。'
    return clean('regions', {'hero': top, 'rows': rows, 'notes': [note, *([f'{"" if note.endswith("。") else "。"}另有 {len(regions) - REGIONS} 个地区没有列出。'] if len(regions) > REGIONS else [])]})


def region_document(content):
    sections = []
    for row in content['rows']:
        fields = [('等级和调度券', joined(f"{row['level']} 级" if row['level'] else '等级未知', f"地区调度券 {row['coupon']}"))]
        if row['areas']:
            fields += [(area['name'], '还差 ' + '，'.join(f'{kind} {cell}' for kind, cell in zip(row['kinds'], area['cells']))) for area in row['areas']]
            fields.append(('已收集', '，'.join(f"{kind} {cell['value']} {cell['total']}" if cell['value'] else f'{kind} 未知' for kind, cell in zip(row['kinds'], row['sums']))))
        fields += [(base['name'], joined(base['level'], base['who'], f"调度券 {base['coupon']}" if base['coupon'] else '调度券未知')) for base in row['bases']]
        sections.append(section(row['name'], fields + ([('其他', row['more'])] if row['more'] else [])))
    return report_document(GAME, 'regions', content, sections)


# --- 挑战

def _state(value):
    return 'done' if value is True else 'open' if value is False else 'unknown'


def _groups(rows):
    return [{'name': fit(group.get('name') or '名称未知', 2, 6), 'stages': [{'name': str(stage.get('difficulty') or stage.get('name') or '未知'), 'state': _state(stage.get('passed'))} for stage in view.rows(group.get('stages'))[:6]],
             'value': '' if number(group.get('stars')) is None else amount(group['stars'])} for group in view.rows(rows)[:GROUPS]]


def _read(report, now, word=''):
    """数据更新于 20:27 today, else the day it is from."""
    stamp = _time(report['fetched_at'])
    if stamp is None:
        return ''
    if stamp.date() == now.astimezone(view.BEIJING).date() and not report['stale']:
        return f'{word}更新于 {stamp:%H:%M}'
    return f"{_stamp(stamp, now, dated=False) if report['stale'] else day(stamp.isoformat(), now)} 的数据"


def _absent(report, word):
    if report['supported'] is False:
        return f'来源不提供{word}的数据'
    if not report['available']:
        return f'{word}读取失败' if report['stale'] else f'还没有读到{word}的数据'
    return ''


def _newest(records):
    """The newest first; those without a time keep their place behind."""
    return sorted(records, key=lambda record: -(_time(record.get('start_at')).timestamp()) if _time(record.get('start_at')) else float('inf'))


def challenge_content(reports, now, *, events=None, expired=False):
    """``events``: the public activities, which know the end of a season the record leaves out."""
    from .endfield_presentation import challenge_image_reports
    if not any(report['available'] for report in reports):
        return None
    shown = {report['kind']: report for report in challenge_image_reports(reports)[0]}
    war, monument, crisis = shown['war'], shown['monument'], shown['crisis']
    every = {report['kind']: report for report in reports}
    season = overview.war_record(every['war'], events, now)
    missing = _absent(war, '战争回响') or ('' if season else '没有战争回响的记录')
    if season is None:
        top = hero(title='战争回响', text=missing)
    else:
        end = _time(season.get('end_at'))
        about = '约 ' if season.get('end_estimated') else ''
        days = (end.date() - now.astimezone(view.BEIJING).date()).days if end else None
        when = '' if end is None else '已经结束' if end <= now else f"{about}{'今天' if days == 0 else f'{end.month}月{end.day}日'} 结束" + (f'，{about}{days} 天后' if days else '')
        text = joined(fit(season.get('name') or '', 1, 20), when)
        stars = number(season.get('stars'))
        top = hero(label='战争回响', value=amount(stars), unit='星', text=text) if stars is not None else hero(title='星数未知', text=joined('战争回响', text))
    weeks = [{'name': str(week.get('name') or f'第 {index + 1} 周'), 'value': '' if number(week.get('stars')) is None else amount(week['stars']), 'unit': '星' if number(week.get('stars')) is not None else '星数未知',
              'groups': _groups(week.get('groups'))} for index, week in enumerate(view.rows(view.obj(season).get('weeks'))[:WEEKS])]
    honors = every['war']['honors']
    newest = sorted(honors, key=lambda row: str(row.get('first_pass_at') or ''), reverse=True)[:3]
    praise = '、'.join(fit(row.get('name') or '名称未知', 1, 12) + (f" {amount(row['stars'])} 星" if number(row.get('stars')) is not None else '') for row in newest)
    records = []
    for record in _newest(monument['records'])[:3]:
        stages = [stage.get('passed') for group in view.rows(record.get('groups')) for stage in view.rows(group.get('stages'))]
        passed = sum(value is True for value in stages)
        unit = '没有关卡明细' if not stages else f"{'至少' if any(type(value) is not bool for value in stages) else '共'}通关 {passed} 关"
        records.append({'name': str(record.get('name') or '名称未知'), 'value': '', 'unit': unit, 'groups': _groups(record.get('groups'))})
    summary = every['crisis']['summary']
    figures = [figure(name, amount(value), unit if number(value) is not None else '') for name, value, unit in (('历史最高', summary.get('highest'), ''), ('挑战次数', summary.get('challenge_count'), '次'), ('记录', summary.get('listed_count'), '条'))]
    runs = [{'name': str(record.get('name') or '名称未知'), 'value': UNKNOWN if record.get('result') is None else str(record['result']) if isinstance(record['result'], str) else amount(record['result']),
             'state': _state(record.get('passed')), 'text': {'done': '已通关', 'open': '未通关', 'unknown': '状态未知'}[_state(record.get('passed'))]} for record in _newest(crisis['records'])[:3]]
    notes = []
    for report, word, most, unit in ((every['war'], '战争回响', 1, '个赛季'), (every['monument'], '影拓丰碑', 3, '期'), (every['crisis'], '危机合约', 3, '轮')):
        left = len(report['records']) - most
        if left > 0:
            notes.append(f'只列{word}最近{"一" if most == 1 else f" {most} "}{unit}，更早的 {left} {unit}在网站上看。')
    every_week = view.rows(view.obj(season).get('weeks'))
    blocks = [row.get('groups') for row in (*every_week[:WEEKS], *_newest(monument['records'])[:3])]
    cut = [(len(every_week) - WEEKS, '周'), (sum(max(0, len(view.rows(rows)) - GROUPS) for rows in blocks), '组关卡')]
    if any(count > 0 for count, _ in cut):
        notes.append(f"另有 {'、'.join(f'{count} {unit}' for count, unit in cut if count > 0)}没有列出。")
    if expired:
        notes.append('授权已过期，显示的是旧数据。')
    late = [] if expired else [word for report, word in ((every['war'], '战争回响'), (every['monument'], '影拓丰碑'), (every['crisis'], '危机合约')) if report['available'] and report['stale']]
    if late:
        notes.append(f"{'、'.join(late)}最近一次读取失败，显示的是旧数据。")
    return clean('challenges', {'hero': top, 'war': {'text': _read(war, now, '赛季') if season else '', 'missing': missing if not season else '' if weeks else '来源没有给出各周的明细', 'weeks': weeks,
                                                     'honors': f"{praise}{f'，共 {len(honors)} 项' if len(honors) > 3 else ''}" if honors else ''},
                                'monument': {'text': _read(monument, now) if records else '', 'missing': _absent(monument, '影拓丰碑') or ('' if records else '没有影拓丰碑的记录'), 'records': records},
                                'crisis': {'text': '' if _absent(crisis, '危机合约') else _read(crisis, now), 'missing': _absent(crisis, '危机合约'), 'figures': [] if _absent(crisis, '危机合约') else figures, 'rows': runs}, 'notes': notes or ['三类数据分开读取，更新时间各写各的。']})


def challenge_document(content):
    marks = {'done': '已通关', 'open': '未通关', 'unknown': '未知'}
    def groups(row):
        return '；'.join(joined(group['name'] + ' ' + (f"{group['value']} 星" if group['value'] else '星数未知'), ' '.join(f"{stage['name']}{marks[stage['state']]}" for stage in group['stages'])) for group in row['groups']) or '没有关卡明细'
    block = lambda rows: [(f"{row['name']} {row['value']} {row['unit']}".replace('  ', ' '), groups(row)) for row in rows]
    war, monument, crisis = content['war'], content['monument'], content['crisis']
    state = lambda part_: [('状态', part_['missing'])] if part_['missing'] else []
    # The three short summaries come first: a long season never pushes the others out of the text.
    return report_document(GAME, 'challenges', content, [
        section(joined('危机合约', crisis['text']), state(crisis) + [(row['label'], f"{row['value']} {row['unit']}".strip()) for row in crisis['figures']] + [(row['name'], joined(row['value'], row['text'])) for row in crisis['rows']]),
        section(joined('影拓丰碑', monument['text']), state(monument) + block(monument['records'])),
        section(joined('战争回响', war['text']), state(war) + block(war['weeks']) + ([('荣誉', war['honors'])] if war['honors'] else []))])


# --- 帝江号

def _mood(value):
    """One decimal, half up, like the report and the website."""
    return f'{math.floor(value * 10 + .5) / 10:g}%'


def ship_content(source, now):
    ship = _report(source)['ship']
    if not ship['rooms']:
        return None
    rooms, empty, everyone, cut, height = [], [], [], 0, 0
    for room in ship['rooms']:
        name, level = str(room.get('name') or '名称未知'), number(room.get('level'))
        staff = view.rows(room.get('operators'))
        everyone += staff
        if not staff:
            known = room.get('operators_available') is True
            text = '等级和干员未知' if level is None and not known else joined('等级未知' if level is None else f'{amount(level)} 级', '没有安排干员' if known else '干员未知')
            empty.append({'name': name, 'text': text})
            continue
        rows = (min(len(staff), 12) + 2) // 3
        if len(rooms) == ROOMS or height + rows > ROWS:
            cut += 1
            continue
        height += rows
        people = []
        for row in staff[:12]:
            mood, trust = number(row.get('mood_percent')), number(row.get('trust_percent'))
            word = str(row.get('name') or '名字未知')
            people.append({'name': word, 'portrait': _icon(GAME, 'portrait', word), 'icon': person(GAME, word, row.get('id'), row.get('avatar_url'))['icon'], 'value': '' if mood is None else _mood(mood), 'now': mood,
                           'low': mood is not None and mood < LOW_MOOD, 'text': '信赖未知' if trust is None else joined(f'信赖 {amount(trust)}%', str(row.get('trust_level_name') or ''))})
        rooms.append({'name': name, 'level': '' if level is None else amount(level), 'people': people})
    moods = [number(row.get('mood_percent')) for row in everyone]
    low = [(str(row.get('name') or '名字未知'), mood) for row, mood in zip(everyone, moods) if mood is not None and mood < LOW_MOOD]
    unknown = moods.count(None)
    if low:
        text = '，'.join(f'{fit(name, 1, 10)} {_mood(mood)}' for name, mood in low[:3]) + (f'，另有 {len(low) - 3} 人' if len(low) > 3 else '')
        top = hero(label='心情偏低', value=len(low), unit='人', text=text)
    else:
        text = '来源没有给出干员' if not everyone else f'{unknown} 人的心情未知' + ('，其余都不低于 20%' if unknown < len(everyone) else '') if unknown else '心情都不低于 20%'
        top = hero(label='进驻', value=len(everyone), unit='人', text=text)
    note = read_note(source, now) + ('，心情会继续变化' if not failed(source) else '')
    more = joined(f'另有 {cut} 间舱室没有列出' if cut else '', f"另有 {sum(max(0, len(view.rows(room.get('operators'))) - 12) for room in ship['rooms'])} 名干员没有列出" if any(len(view.rows(room.get('operators'))) > 12 for room in ship['rooms']) else '')
    return clean('ship', {'hero': top, 'rooms': rooms, 'empty': empty, 'more': more, 'notes': [f'{note}。百分比按公开的非官方模型换算，低于 20% 标红。']})


def ship_document(content):
    sections = [section(joined(room['name'], f"{room['level']} 级" if room['level'] else '等级未知'), [(row['name'], joined(f"心情 {row['value']}" + ('，偏低' if row['low'] else '') if row['value'] else '心情未知', row['text'])) for row in room['people']])
                for room in content['rooms']]
    others = [(row['name'], row['text']) for row in content['empty']] + ([('其他', content['more'])] if content['more'] else [])
    return report_document(GAME, 'ship', content, sections + ([section('其余舱室', others)] if others else []))


# --- 奖章

def medal_content(source, now):
    honor = _report(source)['honor']
    items, declared = honor['items'], number(honor['summary'].get('declared_count'))
    if not items and declared is None and honor['available'] is not True:
        return None
    times = [(_time(item.get('obtained_at')), index, item) for index, item in enumerate(items)]
    newest = [(stamp, item) for stamp, _, item in sorted(times, key=lambda row: (row[0] is None, -row[0].timestamp() if row[0] else 0, row[1]))]
    count = len(items) if items or declared is None else declared
    plated = sum(item['is_plated'] is True for item in items) if items and all(type(item['is_plated']) is bool for item in items) else None
    first = f"{'' if newest[-1][0] else '已知'}最近一枚是 {day(newest[0][0].isoformat(), now)} 的{fit(newest[0][1].get('name') or '奖章', 1, 14)}" if newest and newest[0][0] else ''
    text = joined(f'{plated} 枚已镀层' if plated is not None else '', first) if items else '来源没有给出奖章的明细' if declared else '还没有奖章'
    kinds = {}
    for item in items:
        kinds[item.get('category') or ''] = kinds.get(item.get('category') or '', 0) + 1
    ordered = sorted(((name, value) for name, value in kinds.items() if name), key=lambda row: -row[1])
    rest = ordered[KINDS:]
    ordered = ordered[:KINDS]
    if rest or '' in kinds:
        ordered.append(('其余分类' if rest else '未分类', sum(value for _, value in rest) + kinds.get('', 0)))
    top = max((value for _, value in ordered), default=1)
    notes = [read_note(source, now)]
    if items and declared is not None and declared != len(items):
        notes = [notes[0] + '。', f'档案写的是 {amount(declared)} 枚，这里按读到的 {len(items)} 枚列出。']
    return clean('medals', {'hero': hero(label='奖章', value=amount(count), unit='枚', text=text), 'kinds': [part(name, amount(value), value, top) for name, value in ordered],
                            'rows': [{'name': str(item.get('name') or '名称未知'), 'icon': item.get('icon_url'), 'text': '等级未知' if number(item.get('level')) is None else f"{amount(item['level'])} 级", 'plated': item['is_plated'] is True,
                                      'when': day(stamp.isoformat(), now) if stamp else '时间未知'} for stamp, item in newest[:MEDALS]],
                            'more': f"{'更早的' if newest[-1][0] else '其余'} {len(items) - MEDALS} 枚没有列出。" if len(items) > MEDALS else '', 'notes': notes})


def medal_document(content):
    return report_document(GAME, 'medals', content, [section('各分类', [(row['name'], f"{row['value']} 枚") for row in content['kinds']]),
                                                     section('最近获得，从新到旧', [(row['name'], joined(row['text'], '已镀层' if row['plated'] else '', row['when'])) for row in content['rows']] + ([('其他', content['more'])] if content['more'] else []))])
