"""异环 探索, 成就, 房产, 车辆 and 配队: what these pictures hold.

The rules are those of the website: nte-charts.js, nte/assets.js, nte-artwork.js and nte-display.js.
"""
import re

from game_assistant.web_art import MANIFEST
from . import presentation as view
from .draw_sheet import figure
from .report_sheet import (UNKNOWN, amount, clean, fit, hero, joined, listed, names_of, number, part, person, public_name, read_note, report_document,
                           room_for, section, share)

GAME = 'nte'
ART = 'https://webstatic.tajiduo.com/bbs/yh-game-records-web-source/'
HOUSES, CARS, UNOWNED = 9, 11, 6
AREAS, DETAILS, KINDS = 12, 60, 40  # DETAILS is shared by all areas
TEAMS, SMALL_TEAMS = 5, 15
MODS = {'evmt_tyre': '轮胎'}
TEAM_PICTURE = re.compile(r'peidui|2team_rec', re.I)


def _text(value):
    """Like displayNteText: the source's markup and written-out line breaks are no words."""
    text = value if isinstance(value, str) else ''
    if re.search(r'\{\d+\}', text) or re.fullmatch(r'Effect\d+', text.strip(), re.I):
        return ''
    text = re.sub(r'\\r\\n|\\n|\\r', '\n', text)
    return re.sub(r'</>|</?(?:Color|RichText|Font|b|i)(?:\s[^>]*)?>', '', text, flags=re.I)


def _name(row, none='名称未知'):
    name = row.get('name')
    return name.strip() if isinstance(name, str) and name.strip() else none


# --- 探索

def _detail(row):
    current, total = number(row.get('current')), number(row.get('total'))
    known = current is not None and total
    return part(_name(row), f"{UNKNOWN if current is None else amount(current)}{f' / {amount(total)}' if total else ''}", current if known else None, total or None)


def area_content(source, now):
    areas = view.rows(view.obj(source.payload).get('areas'))
    if not areas:
        return None
    rows, near, reached = [], [], 0
    room = room_for([len(view.rows(area.get('details'))) for area in areas[:AREAS]], DETAILS)
    for area in areas:
        current, total = number(area.get('current')), number(area.get('total'))
        known = current is not None and bool(total)
        if known and current >= total:
            reached += 1
        elif known:
            near.append((total - current, _name(area)))
        state = 'unknown' if not known else 'done' if current >= total else 'open' if current else 'new'
        text = f"{amount(current)} / {amount(total)}" if total else '来源没有给出进度' if current is None else f'已有 {amount(current)}，没有给出目标'
        details = [_detail(row) for row in view.rows(area.get('details'))]
        rows.append(part(_name(area), share(current, total) if state == 'open' else {'done': '已达成', 'new': '还没开始', 'unknown': '进度未知'}[state], current if known else None, total or None,
                         text=text, state=state, details=details[:room], more=f'另有 {len(details) - room} 项没有列出' if len(details) > room else ''))
    left, name = min(near, key=lambda row: row[0]) if near else (None, '')
    text = f'离达成最近的是{fit(name, 1, 16)}，还差 {amount(left)}' if near else '全部达成' if reached == len(areas) else ''
    return clean('areas', {'hero': hero(label='达成', value=reached, unit=f'/ {len(areas)} 个区域', text=text, bar=True, now=reached, top=len(areas)), 'rows': rows,
                           'more': f'另有 {len(rows) - AREAS} 个区域没有列出。' if len(rows) > AREAS else '', 'notes': [read_note(source, now)]})


def area_document(content):
    return report_document(GAME, 'areas', content, [section('各区域', [(row['name'], joined(row['value'] if row['state'] != 'unknown' else '', row['text'], *(f"{item['name']} {item['value']}" for item in row['details']), row['more']))
                                                                     for row in content['rows']] + ([('其他', content['more'])] if content['more'] else []))])


# --- 成就

def achievement_content(source, now):
    data = view.obj(source.payload)
    done, total = number(data.get('completed')), number(data.get('total'))
    groups = {'open': [], 'done': [], 'unknown': []}
    over = []
    for row in view.rows(data.get('categories')):
        current, most, name = number(row.get('current')), number(row.get('total')), _name(row)
        known = current is not None and bool(most)
        groups['unknown' if not known else 'done' if current >= most else 'open'].append(part(name, amount(current), current if known else None, most or None, total=f'/ {amount(most)}' if most is not None else ''))
        if known and current > most:
            over.append(name)
    rows = [*groups['open'], *groups['done'], *groups['unknown']]
    medals = [(name, number(data.get(key))) for name, key in (('金奖章', 'gold'), ('银奖章', 'silver'), ('铜奖章', 'bronze'))]
    if done is None and total is None and not rows and all(value is None for _, value in medals):
        return None
    if done is None:
        top = hero(title='成就数未知', text=f'一共 {amount(total)} 个' if total else '')
    else:
        top = hero(label='成就', value=amount(done), unit=f'/ {amount(total)}' if total else '个', text=f'完成了 {share(done, total)}' if total else '没有给出总数', bar=True, now=done if total else None, top=total or None)
    note = read_note(source, now)
    if over:
        note += f"。{listed((fit(name, 1, 16) for name in over), 3, '类')}的完成数比目标多，按塔吉多给出的数字显示。"
    return clean('achievements', {'hero': top, 'figures': [figure(name, amount(value), '枚' if value is not None else '') for name, value in medals], 'rows': rows,
                                  'more': f'另有 {len(rows) - KINDS} 类没有列出。' if len(rows) > KINDS else '', 'notes': [note]})


def achievement_document(content):
    return report_document(GAME, 'achievements', content, [section('奖章', [(row['label'], joined(' '.join(filter(None, (row['value'], row['unit']))))) for row in content['figures']]),
                                                            section('各分类', [(row['name'], f"{row['value']} {row['total']}".strip()) for row in content['rows']] + ([('其他', content['more'])] if content['more'] else []))])


# --- 房产, 车辆

def _split(data):
    entries = view.rows(data.get('entries'))
    return [row for row in entries if row.get('owned') is True], [row for row in entries if row.get('owned') is False], [row for row in entries if type(row.get('owned')) is not bool]


def _counts(data, own, unowned, unknown):
    """(owned, all): the counts of the source, else what its complete list says."""
    owned, total = number(data.get('owned_count')), number(data.get('total'))
    return owned if owned is not None else len(own) if (own or unowned) and not unknown else None, total


def _left(total, owned, shown, unknown):
    """How many of those not owned the picture leaves out; None when the source gives no total."""
    return None if total is None or owned is None else max(0, int(total - owned) - shown - unknown)


def _top(word, unit, owned, total, text):
    if owned is None:
        return hero(title=f'{word}数未知', text=text)
    return hero(label=word, value=amount(owned), unit=f'/ {amount(total)} {unit}' if total else unit, text=text, bar=bool(total), now=owned if total else None, top=total or None)


def _status_note(unknown, unit):
    return [f"{listed((fit(_name(row), 1, 16) for row in unknown), 3, unit)}没有写明是否拥有，没有算进去。"] if unknown else []


def _house(entry, names):
    ids = [str(value) for value in entry.get('resident_ids') or [] if type(value) in (str, int)]
    known = [person(GAME, names.get(value) or public_name(GAME, value), value) for value in ids if names.get(value) or public_name(GAME, value)]
    strange = len(ids) - len(known)
    furniture = view.rows(entry.get('furniture'))
    have, lacking = sum(item.get('owned') is True for item in furniture), [item for item in furniture if item.get('owned') is False]
    open_ = len(furniture) - have - len(lacking)
    if not furniture:
        text = '没有家具数据'
    else:
        text = joined(f"还缺 {listed((fit(_name(item), 1, 12) for item in lacking), 6, '件')}" if lacking else '', f'{open_} 件状态未知' if open_ else '') or '家具齐了'
    shown = [row['name'] for row in known]
    hidden = strange + max(0, len(shown) - 4)
    return {'name': _name(entry), 'big': _picture('realestate/detail/', r'bigword_[a-z]+_\d+', entry.get('id')), 'people': known[:3], 'who': shown[:4],
            'also': (f'另有 {hidden} 人' if shown else f'住了 {hidden} 人，名字未知') if hidden else '', 'label': '' if not furniture else '家具至少' if open_ else '家具',
            'value': str(have) if furniture else '', 'total': str(len(furniture)) if furniture else '', 'now': have if furniture else None, 'max': len(furniture) or None, 'text': text}


def _picture(folder, pattern, identity):
    """Exact public path contracts shared with nte-artwork.js."""
    from .assets import safe_public_url
    return safe_public_url(f'{ART}{folder}{identity}.png') if isinstance(identity, str) and re.fullmatch(pattern, identity) else None


def house_content(source, now, *, roles=()):
    """``roles``: the reader's own characters, whose names may be newer than the catalogue."""
    data = view.obj(source.payload)
    own, unowned, unknown = _split(data)
    owned, total = _counts(data, own, unowned, unknown)
    if owned is None and total is None and not data.get('entries'):
        return None
    names = {str(row['id']): str(row['name']) for row in roles if row.get('id') is not None and row.get('name')}
    residents = {str(value) for entry in own for value in entry.get('resident_ids') or []}
    furniture = [item for entry in own for item in view.rows(entry.get('furniture'))]
    lacking, open_ = sum(item.get('owned') is False for item in furniture), any(type(item.get('owned')) is not bool for item in furniture)
    text = joined(f'住了 {len(residents)} 个人' if residents else '没有人入住' if own else '', '' if not furniture else f"家具{'至少' if open_ else ''}还缺 {lacking} 件" if lacking or open_ else '家具都齐了')
    left = _left(total, owned, len(unowned[:UNOWNED]), len(unknown))
    named = max(0, len(unowned) - UNOWNED)
    notes = [read_note(source, now) + '。', *_status_note(unknown, '处')]
    if owned is not None and owned > len(own):
        notes.append(f'另有 {amount(owned - len(own))} 处已拥有的没有明细。')
    if len(notes) == 1:
        notes = [notes[0].rstrip('。')]
    left = named if left is None else left
    return clean('houses', {'hero': _top('房产', '处', owned, total, text), 'rows': [_house(entry, names) for entry in own[:HOUSES]], 'more': f'另有 {len(own) - HOUSES} 处没有列出。' if len(own) > HOUSES else '',
                            'missing': [{'name': _name(entry), 'big': _picture('realestate/detail/', r'bigword_[a-z]+_\d+', entry.get('id'))} for entry in unowned[:UNOWNED]], 'left': left or None,
                            'left_text': '没有列出' if named else '没有名称和图片', 'notes': notes})


def house_document(content):
    return report_document(GAME, 'houses', content, [
        section('已拥有', [(row['name'], joined('、'.join(row['who']) or ('' if row['also'] else '没有人入住'), row['also'], f"{row['label']} {row['value']} / {row['total']}" if row['value'] else '', row['text']))
                         for row in content['rows']] + ([('其他', content['more'])] if content['more'] else [])),
        section('还没有', ([('名称', '、'.join(row['name'] for row in content['missing']))] if content['missing'] else []) + ([('其他', f"另有 {content['left']} 处{content['left_text']}")] if content['left'] else []))])


def _speed(entry):
    """(number as written, unit) like topSpeed; None for no number or a placeholder below zero."""
    stat = next((row for row in view.rows(entry.get('base')) if re.search('极速|时速', str(row.get('name') or ''))), {})
    found = re.fullmatch(r'\s*(\d+(?:\.\d+)?)\s*(.*?)\s*', str(stat.get('value') if stat.get('value') is not None else ''))
    return (found[1], found[2]) if found else None


def _measure(value):
    """A stat is written as text; below zero the source has none."""
    if isinstance(value, str) and re.fullmatch(r'\s*\d+(\.\d+)?\s*', value):
        value = float(value)
        value = int(value) if value.is_integer() else value
    return number(value)


def _stat(row):
    value = _measure(row.get('value'))
    written = str(row.get('value') if row.get('value') is not None else '').strip()
    # Another notation, such as a percentage, is repeated as it is; it only has no bar.
    return part(_name(row, '属性'), amount(value) if value is not None or written.startswith('-') or not written else written, value, _measure(row.get('maximum')) or None)


def _mods(entry):
    return list(dict.fromkeys(MODS.get(str(row.get('type') or '').strip(), '装饰') for row in view.rows(entry.get('models'))))


def car_content(source, now):
    data = view.obj(source.payload)
    own, unowned, unknown = _split(data)
    owned, total = _counts(data, own, unowned, unknown)
    if owned is None and total is None and not data.get('entries'):
        return None
    pace = lambda entry: float(_speed(entry)[0]) if _speed(entry) else -1
    on_show = lambda entry: data.get('show_id') is not None and str(entry.get('id')) == str(data['show_id'])
    own.sort(key=lambda entry: (not on_show(entry), -pace(entry)))
    unowned.sort(key=lambda entry: -pace(entry))
    fastest = max(own, key=pace, default=None)
    known = '' if all(_speed(entry) for entry in own) else '已知'
    text = f"{known}最快的是{fit(_name(fastest), 1, 14)}，极速 {' '.join(filter(None, _speed(fastest)))}" if fastest and _speed(fastest) else ''
    picture = lambda entry: _picture('verhicle/wide/', r'vehicle\d{3}', entry.get('id'))
    rows = []
    for entry in own[:CARS]:
        speed = _speed(entry)
        rows.append({'name': _name(entry), 'big': picture(entry), 'shown': on_show(entry), 'value': speed[0] if speed else '', 'unit': speed[1] if speed else '', 'stats': [_stat(row) for row in view.rows(entry.get('advanced'))[:3]],
                     'text': f"改过 {'、'.join(_mods(entry))}" if _mods(entry) else ''})
    left = _left(total, owned, len(unowned[:UNOWNED]), len(unknown))
    left = max(0, len(unowned) - UNOWNED) if left is None else left
    notes = [read_note(source, now) + '。', *_status_note(unknown, '辆')]
    if owned is not None and owned > len(own):
        notes.append(f'另有 {amount(owned - len(own))} 辆已拥有的没有明细。')
    if len(notes) == 1:
        notes = [notes[0].rstrip('。')]
    return clean('cars', {'hero': _top('车辆', '辆', owned, total, text), 'rows': rows, 'more': f'另有 {len(own) - CARS} 辆没有列出。' if len(own) > CARS else '',
                          'missing': [{'name': _name(entry), 'big': picture(entry), 'text': f"极速 {' '.join(filter(None, _speed(entry)))}" if _speed(entry) else '极速未知'} for entry in unowned[:UNOWNED]],
                          'left': f'另有 {left} 辆没有列出。' if left else '', 'notes': notes})


def car_document(content):
    return report_document(GAME, 'cars', content, [
        section('已拥有', [(row['name'], joined('展示中' if row['shown'] else '', f"极速 {row['value']} {row['unit']}".strip() if row['value'] else '极速未知', *(f"{stat['name']} {stat['value']}" for stat in row['stats']), row['text']))
                         for row in content['rows']] + ([('其他', content['more'])] if content['more'] else [])),
        section('还没有', [(row['name'], row['text']) for row in content['missing']] + ([('其他', content['left'])] if content['left'] else []))])


# --- 配队

ROLES = {name: (key, role) for key, role in MANIFEST['nte']['roles'].items() for name in (key, *(role.get('aliases') or ()))}


def _named(text, name):
    """A name of one character is an ordinary word, so it only counts between marks."""
    return text.find(name) if len(name) > 1 else match.start() + 1 if (match := re.search(rf'[「：:·【]{re.escape(name)}(?:[」】，、\s]|$)', text)) else -1


def _members(entry):
    """The characters a team's title and text name, as they appear; no claim of being complete. Like membersOf."""
    text = f"{entry.get('name') or ''}\n{_text(entry.get('description'))}"
    found = {}
    for name, (key, _) in ROLES.items():
        at = _named(text, name)
        if at >= 0 and at < found.get(key, (len(text), ''))[0]:
            found[key] = (at, name)
    if '零-男' not in found and '零-女' not in found and (at := text.find('主角·零')) >= 0:
        found['零-男'] = (at, '主角·零')
    people = []
    for key, (_, name) in sorted(found.items(), key=lambda row: row[1][0])[:4]:
        people.append({**person(GAME, name), 'art': key})
    return people


def public_teams(entries, owned):
    """Each official team once; with a roster only those whose title names one of its characters, or none at all. Like imageTeams."""
    from .public_asset_catalog import CATALOG
    known = {name for name in CATALOG['games'][GAME]['role'] if not name.isascii()} | set(owned)
    seen, teams = set(), []
    for entry in entries:
        name = str(entry.get('name') or '')
        if name and name in seen:
            continue
        seen.add(name)
        teams.append(entry)
    if not owned:
        return teams, teams
    return [entry for entry in teams if any(word in str(entry.get('name') or '') for word in owned) or not any(word in str(entry.get('name') or '') for word in known)], teams


def team_content(source, now, *, guides=None):
    from .assets import safe_public_url
    from .guides import guide_name
    data = view.obj(source.payload)
    owned = [str(name) for name in data.get('owned_role_names') or [] if name]
    teams, every = public_teams(view.rows(data.get('entries')), owned)
    if not every:
        return None
    if len(teams) < len(every):
        text = f'塔吉多的官方推荐，共 {len(every)} 队。只列你有对应角色的 {len(teams)} 队'
    else:
        text = f'塔吉多的官方推荐，共 {len(teams)} 队'
    rows, small, first = [], [], ''
    for entry in teams[:TEAMS + SMALL_TEAMS]:
        people, words = _members(entry), _text(entry.get('description'))
        first = first or next((word for row in people if (word := guide_name(GAME, {'name': row['name']}, guides))), '')
        if len(rows) < TEAMS:
            pictures = [safe for url in entry.get('image_urls') or [] if isinstance(url, str) and TEAM_PICTURE.search(url) and (safe := safe_public_url(url))]
            rows.append({'name': _name(entry), 'members': people, 'big': pictures[0] if pictures and not people else None, 'text': fit(words, 4, 29) or '来源没有给出说明'})
        else:
            small.append({'name': _name(entry), 'members': people, 'text': names_of(people) or '说明里没有写队员'})
    notes = ['角色按说明里提到的列出，可能不全。', read_note(source, now, '') + '。']
    if first:
        notes.append(f'看单个角色的加点和弧盘，发 `异环 {first} 攻略`')
    return clean('teams', {'hero': hero(title='官方配队', text=text), 'rows': rows, 'small': small, 'more': f'另有 {len(teams) - TEAMS - SMALL_TEAMS} 队没有列出。' if len(teams) > TEAMS + SMALL_TEAMS else '', 'notes': notes})


def team_document(content):
    return report_document(GAME, 'teams', content, [section('', [(row['name'], joined(names_of(row['members']), row['text'])) for row in content['rows']] + [(row['name'], row['text']) for row in content['small']]
                                                            + ([('其他', content['more'])] if content['more'] else []))])
