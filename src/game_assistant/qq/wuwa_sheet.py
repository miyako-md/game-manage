"""鸣潮 探索, 挑战 and 资源: what these pictures hold.

The rules are those of the website: wuwa/exploration.js, wuwa/combat.js and wuwa/resources.js.
"""
from datetime import timedelta
import re

from . import presentation as view
from .pull_sheet import _stamp, _time
from .report_sheet import (UNKNOWN, amount, clean, ends, failed, fit, hero, joined, names_of, number, part, person, public_name, read_note,
                           report_document, room_for, rounded, section)

GAME = 'wuthering_waves'
NEAR = 85
# AREAS is shared by all regions: the picture ends at 16000 pixels and 1 MiB.
REGIONS, AREAS, FOLDED, CARDS = 6, 48, 12, 8
ECHOES = ('海啸级', '怒涛级', '巨浪级', '轻波级')
TOWERS, FLOORS, SEAS, STAGES, BOSSES = 4, 8, 5, 12, 10
PERIODS = {'week': '周', 'month': '月', 'version': '版本'}


# --- 探索

def _percent(value):
    return UNKNOWN if value is None else f'{amount(value)}%'


def _region(row):
    """One region like regionView: nearly full first, unknown last; full ones and those at 0 apart."""
    areas = [{'name': str(area.get('name') or '名称未知'), 'progress': number(area.get('progress'))} for area in view.rows(row.get('areas'))]
    progress = number(row.get('progress'))
    done = [area for area in areas if area['progress'] is not None and area['progress'] >= 100]
    fresh = [area for area in areas if area['progress'] == 0]
    unknown = [area for area in areas if area['progress'] is None]
    going = sorted((area for area in areas if area['progress'] and area['progress'] < 100), key=lambda area: -area['progress'])
    return {'name': str(row.get('name') or '名称未知'), 'progress': progress, 'areas': areas, 'done': done, 'fresh': fresh, 'unknown': unknown, 'going': going,
            'finished': progress is not None and progress >= 100 and len(done) == len(areas),
            'untouched': progress == 0 and len(fresh) == len(areas), 'silent': progress is None and not areas}


def _region_text(region):
    if not region['areas']:
        return '全部探索完' if region['finished'] else '来源没有给出各区域的进度'
    if region['finished']:
        return '全部探索完'
    if region['untouched']:
        return f"共 {len(region['areas'])} 个区域"
    return joined(f"共 {len(region['areas'])} 个区域", f"完成 {len(region['done'])} 个", f"{len(region['unknown'])} 个未知" if region['unknown'] else '')


def _fold(name, areas):
    names = [fit(area['name'], 1, 12) for area in areas]
    return {'name': f'{name} {len(names)} 个', 'text': '、'.join(names[:FOLDED]) + (f'，另有 {len(names) - FOLDED} 个' if len(names) > FOLDED else '')}


def land_content(source, now):
    data = view.obj(source.payload)
    regions = [_region(row) for row in view.rows(data.get('country_groups'))]
    if not regions:
        return None
    areas = [area for region in regions for area in region['areas']]
    known = [area for area in areas if area['progress'] is not None]
    near = sorted(({**area, 'region': region['name']} for region in regions for area in region['going'] if area['progress'] >= NEAR), key=lambda area: -area['progress'])
    done, unknown = sum(area['progress'] >= 100 for area in known), len(areas) - len(known)
    text = joined(f'有 {len(near)} 个区域还差 15% 以内' if near else '', f'另有 {unknown} 个区域未知' if unknown else '')
    top = hero(label='探索完', value=done, unit=f'/ {len(known)} 个区域', text=text, bar=True, now=done, top=len(known)) if known \
        else hero(title='探索度', text='来源没有给出各区域的进度')
    small = lambda region: region['finished'] or region['untouched'] or region['silent']
    large = [region for region in regions if not small(region)]
    rest = [*filter(lambda region: region['finished'], regions), *filter(lambda region: region['untouched'] and not region['finished'], regions), *filter(lambda region: region['silent'], regions)]
    room = room_for([len(region['going']) + len(region['unknown']) for region in large[:REGIONS]], AREAS)
    cards = []
    for region in large[:REGIONS]:
        opened = [*region['going'], *region['unknown']]
        cards.append(part(region['name'], _percent(region['progress']), region['progress'], 100, text=_region_text(region),
                          open=[part(area['name'], _percent(area['progress']), area['progress'], 100) for area in opened[:room]],
                          folds=[_fold(name, found) for name, found in (('已完成', region['done']), ('还没开始', region['fresh'])) if found],
                          more=f'另有 {len(opened) - room} 个没有列出' if len(opened) > room else ''))
    little = CARDS - len(cards)
    tiles = [part(region['name'], '' if region['untouched'] or region['silent'] else _percent(region['progress']), region['progress'], 100, text=_region_text(region),
                  word='还没开始' if region['untouched'] else UNKNOWN if region['silent'] else '') for region in rest[:little]]
    found = view.obj(view.obj(data.get('detections')).get('by_level'))
    levels = [name for name in ECHOES if name in found] + sorted(str(name) for name in found if name not in ECHOES)
    total = number(view.obj(data.get('detections')).get('total'))
    hidden = max(0, len(large) - REGIONS) + max(0, len(rest) - little)
    notes = [read_note(source, now) + '。', '地区的探索度由库街区给出，不是各区域的平均。']
    if hidden:
        notes.append(f'另有 {hidden} 个地区没有列出。')
    return clean('lands', {'hero': top, 'near': [part(area['name'], _percent(area['progress']), area['progress'], 100, region=area['region'],
                                                       text=f"还差 {amount(round(100 - area['progress'], 2))}%") for area in near[:4]],
                           'regions': cards, 'small': tiles, 'echoes': {'text': f'共 {amount(total)} 只' if total is not None else '', 'levels': [{'name': name, 'value': amount(found[name])} for name in levels]},
                           'notes': notes})


def land_document(content):
    return report_document(GAME, 'lands', content, [
        section('快探索完的', [(row['name'], f"{row['region']}，{row['value']}，{row['text']}") for row in content['near']]),
        section('各地区', [(row['name'], joined(row['value'], row['text'])) for row in content['regions']] + [(row['name'], joined(row['value'], row['word'], row['text'])) for row in content['small']]),
        *(section(row['name'], [(area['name'], area['value']) for area in row['open']] + [(fold['name'], fold['text']) for fold in row['folds']]) for row in content['regions']),
        section(joined('残象收录', content['echoes']['text']), [(row['name'], row['value']) for row in content['echoes']['levels']])])


# --- 挑战

def _team(entry):
    roles = view.rows(entry.get('role_list')) or view.rows(entry.get('roles'))
    team = []
    for role in roles[:3]:
        identity = role.get('role_id')
        name = role.get('role_name') or role.get('name') or public_name(GAME, identity)
        team.append(person(GAME, str(name or ''), identity, role.get('role_icon_url'), role.get('icon_url')))
    return team


def _stars(areas):
    """(earned, cap): earned from what is known, the cap only when every area states one, like towerTotals."""
    earned = [number(area.get('star')) for area in areas if number(area.get('star')) is not None]
    caps = [number(area.get('max_star')) for area in areas]
    return sum(earned) if earned else None, sum(caps) if caps and None not in caps else None


def _of(value, cap, unit):
    return f'/ {amount(cap)} {unit}' if cap is not None else unit


def _floor(floor, index):
    stars, cap = number(floor.get('star')), number(floor.get('max_star'))
    team = _team(floor)
    named = floor.get('floor') if floor.get('floor') is not None else floor.get('floor_index')
    drawn = stars is not None and cap is not None and cap <= 3 and stars <= cap
    return {'name': f'第 {named if type(named) in (int, str) and named != "" else index + 1} 层', 'stars': stars if drawn else None, 'cap': cap if drawn else None,
            'text': '' if drawn else '星数未知' if stars is None else f'{amount(stars)} 星', 'team': team}


def _source(data, key):
    part_ = view.obj(data.get(key))
    return part_, view.obj(part_.get('data'))


def _missing(source, data, listed, what):
    if data.get('is_unlock') is False:
        return '还没有解锁'
    if listed:
        return ''
    return f'{what}读取失败' if source.get('state') in ('error', 'stale') else f'来源没有给出{what}'


def _reset(source, data):
    """The end of the season: the time of the source, or its countdown from when it was read, as parse_tower does."""
    if data.get('season_end_at'):
        return data['season_end_at']
    left, read = number(data.get('season_end_time')), _time(source.get('fetched_at'))
    return (read + timedelta(milliseconds=left)).isoformat() if read is not None and left and left <= 366 * 86400000 else None


def _clear_time(record):
    """Seconds, or None: the source writes 0 where it has none, like clearTime."""
    value = record.get('pass_time')
    if isinstance(value, str) and re.fullmatch(r'\d+(\.\d+)?', value.strip()):
        value = float(value)
    value = number(value)
    return value or None


def _difficulty(record):
    value = record.get('difficulty')
    try:
        return float(value)
    except (TypeError, ValueError):
        return -1


def _bosses(data):
    """[(name, best record or None, every record)], the bosses with a clear first, each group as the source lists it."""
    groups = {}
    for source, records in view.obj(data.get('challenge_info')).items():
        for record in view.rows(records):
            groups.setdefault(record.get('boss_name') or f'unknown:{source}', []).append(record)
    found = []
    for key, records in groups.items():
        cleared = [record for record in records if _clear_time(record) is not None or _team(record)]
        best = max(cleared, key=_difficulty) if cleared else None
        # A single record whose time is missing, not 0, only leaves its time and team open.
        if best is None and len(records) == 1 and records[0].get('pass_time') in (None, ''):
            best = records[0]
        found.append((records[0].get('boss_name') or '名称未知', best, bool(cleared)))
    return sorted(found, key=lambda row: (row[1] is None, not row[2]))


def combat_content(source, now):
    data = view.obj(source.payload)
    if not any(view.obj(data.get(key)) for key in ('tower', 'slash', 'hologram')):
        return None
    tower, floors = _source(data, 'tower')
    zones = view.rows(floors.get('difficulty_list'))
    deep = next((zone for zone in zones if str(zone.get('difficulty')) == '3'), {})
    areas = view.rows(deep.get('tower_area_list'))
    got, cap = _stars(areas)
    others = []
    for zone in zones:
        if zone is not deep and _stars(view.rows(zone.get('tower_area_list')))[0] is not None:
            earned, most = _stars(view.rows(zone.get('tower_area_list')))
            others.append(f"{zone.get('difficulty_name') or '其他分区'} {amount(earned)}{f' / {amount(most)}' if most is not None else ' 星'}")
    reset = ends(floors.get('season_end_at'), now, '重置')
    missing = _missing(tower, floors, areas, '逆境深塔的数据')
    if got is None:
        top = hero(title='逆境深塔', text=missing or joined('深境区星数未知', reset))
    else:
        top = hero(label='逆境深塔', value=amount(got), unit=_of(got, cap, '星'), text=joined('深境区', reset), bar=cap is not None, now=got, top=cap)
    shown = []
    for index, area in enumerate(areas[:TOWERS]):
        star, most = number(area.get('star')), number(area.get('max_star'))
        shown.append({'name': str(area.get('area_name') or f'第 {index + 1} 座塔'), 'value': amount(star), 'unit': _of(star, most, '星'),
                      'floors': [_floor(floor, place) for place, floor in enumerate(view.rows(area.get('floor_list'))[:FLOORS])]})

    slash, seas = _source(data, 'slash')
    listed = view.rows(seas.get('difficulty_list'))
    seen = []
    room = room_for([len(view.rows(zone.get('challenge_list'))) for zone in listed[:SEAS]], STAGES)
    for zone in listed[:SEAS]:
        score, most = number(zone.get('all_score')), number(zone.get('max_score'))
        stages = []
        for index, stage in enumerate(view.rows(zone.get('challenge_list'))):
            halves = [{'name': str(half.get('half_name') or f'第 {place + 1} 半场'), 'value': '' if number(half.get('score')) is None else amount(half['score']), 'team': (team := _team(half)),
                       'text': '' if team else '没有数据' if number(half.get('score')) is None else '没有阵容'} for place, half in enumerate(view.rows(stage.get('half_list'))[:4])]
            if halves or number(stage.get('score')) is not None or stage.get('rank'):
                stages.append({'name': str(stage.get('challenge_name') or f'第 {index + 1} 关'), 'rank': str(stage.get('rank') or ''), 'halves': halves})
        text = '' if stages and score is not None else joined('得分未知' if score is None else f'得分 {amount(score)}', f'满分 {amount(most)}' if most is not None else '')
        seen.append({'name': str(zone.get('difficulty_name') or '名称未知'), 'value': '' if text else amount(score), 'unit': _of(score, most, '分'), 'text': text, 'now': score, 'max': most, 'stages': stages[:room]})

    hologram, fights = _source(data, 'hologram')
    bosses = _bosses(fights)
    won = [row for row in bosses if row[1] is not None]
    rows = [{'name': str(name), 'text': f"难度 {record.get('difficulty')}" if type(record.get('difficulty')) in (int, str) and record.get('difficulty') != '' else '难度未知', 'team': _team(record),
             'value': '' if _clear_time(record) is None else amount(_clear_time(record))} for name, record, _ in won[:BOSSES]]
    more = '，'.join(text for text in (f'另有 {len(won) - BOSSES} 个首领没有列出' if len(won) > BOSSES else '', f'{len(bosses) - len(won)} 个首领没有通关记录' if len(won) < len(bosses) else '') if text)

    reads = {}
    for name, part_ in (('逆境深塔', tower), ('冥歌海墟', slash), ('战术全息', hologram)):
        when = _stamp(part_.get('fetched_at') or source.fetched_at, now, dated=False)
        bad = part_.get('state') in ('error', 'stale') or failed(source)
        if part_.get('data') is not None:
            reads.setdefault((bad, when), []).append(name)
    notes = []
    for (bad, when), names in sorted(reads.items()):
        subject = '' if len(reads) == 1 else '、'.join(names)
        if bad:
            why = '授权已过期' if source.state == 'auth_expired' else '最近一次读取失败'
            notes.append(f"{f'{subject}：' if subject else ''}{why}{f'，数据停在 {when}' if when else ''}。")
        else:
            notes.append(f"{subject or '数据'}更新于 {when}。" if when else f'{subject}没有可用的更新时间。')
    cut = [(len(areas) - TOWERS, '座塔'), (sum(max(0, len(view.rows(area.get('floor_list'))) - FLOORS) for area in areas[:TOWERS]), '层'), (len(listed) - SEAS, '个海域'),
           (sum(max(0, len(view.rows(zone.get('challenge_list'))) - room) for zone in listed[:SEAS]), '个海域关卡')]
    if any(count > 0 for count, _ in cut):
        notes.append(f"另有 {'、'.join(f'{count} {unit}' for count, unit in cut if count > 0)}没有列出。")
    if len(notes) == 1 and notes[0].startswith('数据更新'):
        notes = [notes[0].rstrip('。')]
    return clean('combat', {'hero': top, 'tower': {'text': '，'.join(others), 'missing': missing, 'areas': shown},
                            'sea': {'text': ends(_reset(slash, seas), now, '重置'), 'missing': _missing(slash, seas, listed, '冥歌海墟的数据'), 'zones': seen},
                            'bosses': {'missing': _missing(hologram, fights, bosses, '战术全息的数据') or ('' if won else '没有通关记录'), 'rows': rows, 'more': more if won else ''}, 'notes': notes})


def combat_document(content):
    def floors(area):
        return '；'.join(f"{row['name']} {f'''{amount(row['stars'])} 星''' if row['stars'] is not None else row['text']} {names_of(row['team']) or '没有阵容'}" for row in area['floors'])
    def stage(row):
        return joined(f"评级 {row['rank']}" if row['rank'] else '', '；'.join(' '.join(word for word in (half['name'], half['value'], names_of(half['team']) or half['text']) if word) for half in row['halves']))
    return report_document(GAME, 'combat', content, [
        section(joined('逆境深塔', content['tower']['text']), [('状态', content['tower']['missing'])] if content['tower']['missing'] else
                [field for row in content['tower']['areas'] for field in ((row['name'], f"{row['value']} {row['unit']}"), *([(row['name'] + '各层', floors(row))] if row['floors'] else []))]),
        section(joined('冥歌海墟', content['sea']['text']), [('状态', content['sea']['missing'])] if content['sea']['missing'] else
                [field for row in content['sea']['zones'] for field in ((row['name'], row['text'] or f"{row['value']} {row['unit']}"), *((part_['name'], stage(part_)) for part_ in row['stages']))]),
        section('战术全息', [('状态', content['bosses']['missing'])] if content['bosses']['missing'] else
                [(row['name'], joined(row['text'], f"{row['value']} 秒" if row['value'] else '用时未知', names_of(row['team']) or '没有阵容')) for row in content['bosses']['rows']]
                + ([('其他', content['bosses']['more'])] if content['bosses']['more'] else []))])


# --- 资源

def period_name(kind, period):
    """Like periodName: a month is written YYYYMM, other periods keep the wording of the source."""
    text = str(period if period is not None else '')
    month = kind == 'month' and re.fullmatch(r'(\d{4})(0[1-9]|1[0-2])', text)
    if month:
        return f'{month[1]} 年 {int(month[2])} 月'
    if kind == 'version' and re.fullmatch(r'\d+\.\d+', text):
        return f'{text} 版本'
    return f"{PERIODS.get(kind, '未知')}周期 {text or '未知'}"


def _last_month(data, current):
    """The month before, when the source's own list has it."""
    found = re.fullmatch(r'(\d{4})(0[1-9]|1[0-2])', str(current.get('period') or ''))
    if current.get('kind') != 'month' or not found:
        return ''
    year, month = (int(found[1]), int(found[2]) - 1) if found[2] != '01' else (int(found[1]) - 1, 12)
    return f'{month} 月' if any(str(row.get('period')) == f'{year}{month:02}' for row in view.rows(view.obj(data.get('periods')).get('month'))) else ''


def _change(value):
    if type(value) in (int, float):
        return f"比上一期 {'+' if value > 0 else ''}{value}"
    return f'比上一期 {value.strip()}' if isinstance(value, str) and value.strip() else ''


def _sources(rows, total):
    parts = [(str(row.get('type') or '未知来源'), number(row.get('num'))) for row in view.rows(rows)]
    parts = sorted((row for row in parts if row[1] is not None), key=lambda row: -row[1]) + [row for row in parts if row[1] is None]
    top = parts[0][1] if parts else None
    def ratio(value):
        if value is None or not total:
            return ''
        return '不到 1%' if 0 < value / total < .005 else f'{rounded(value / total * 100)}%'
    return {'rows': [part(name, amount(value), value, top or 1, share=ratio(value)) for name, value in parts[:8]], 'more': f'另有 {len(parts) - 8} 项没有列出。' if len(parts) > 8 else ''}


def income_content(source, now):
    data = view.obj(source.payload)
    current = view.obj(data.get('current'))
    report = view.obj(current.get('data'))
    if not report:
        return None
    chosen = next((row for row in view.rows(view.obj(data.get('periods')).get(current.get('kind'))) if str(row.get('period')) == str(current.get('period'))), {})
    name = str(chosen.get('title') or period_name(current.get('kind'), current.get('period')))
    star, coin = number(report.get('total_star')), number(report.get('total_coin'))
    text = joined(f'{name}收入', _change(report.get('star_inc')))
    old = current.get('state') == 'stale' or failed(source)
    when = _stamp(current.get('fetched_at') or source.fetched_at, now, dated=False)
    note = f"来自库街区的资源简报，{'授权已过期，数据停在' if source.state == 'auth_expired' else '最近一次读取失败，数据停在' if old else '更新于'} {when}。" if when else '来自库街区的资源简报，没有可用的更新时间。'
    changed = _change(report.get('star_inc')) or _change(report.get('coin_inc'))
    before = _last_month(data, current) if changed else ''
    return clean('income', {'hero': hero(label='星声', value=amount(star), text=text) if star is not None else hero(title='星声未知', text=text), 'star': _sources(report.get('star_list'), star),
                            'coin': {**_sources(report.get('coin_list'), coin), 'value': '' if coin is None else amount(coin), 'text': _change(report.get('coin_inc'))},
                            'notes': [note, *([f'上一期是 {before}。'] if before else [])]})


def income_document(content):
    rows = lambda found: [(row['name'], '数量未知' if row['now'] is None else joined(row['value'], row['share'])) for row in found['rows']] + ([('其他', found['more'])] if found['more'] else [])
    return report_document(GAME, 'income', content, [section('星声来源', rows(content['star'])),
                                                     section('贝币', [('总数', joined(content['coin']['value'] or UNKNOWN, content['coin']['text'])), *rows(content['coin'])])])
