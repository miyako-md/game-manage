"""One character and the list of characters: what these two pictures hold.

Only public game facts and this person's readings, copied by name from the fields below. The page judges
the score with the website's own functions (assessment-display.js), so the assessment travels along.
"""
import re
from decimal import Decimal

from game_assistant.role_order import overview_roles
from game_assistant.role_scoring.display import MARK_FIELDS, PICTURE_FIELDS, clean_report
from game_assistant.web_art import MANIFEST
from . import presentation as view

META = ('fetched_at', 'state', 'stale')
CHARACTER = frozenset('''name role_name level attribute attribute_name weapon_type_name star_level chain breach quality element awaken_level mix_level
rarity potential evolve_phase profession property obtained_at value key icon_url avatar_url weapon weapon_data weapon_name weapon_icon reson_level refine_level breakthrough_level
properties main_prop_list attribute_value gem terms cost skills city_skills skill_list skill type mastery chain_list unlocked role
suit core pie main_properties activation_count phantom_data equip_phantom_list phantom_prop phantom_id fetter_detail num main_props sub_props
role_attribute_list equip_phantom_attribute_list equip_phantom_add_prop_list equipment slot slot_name slot_label tactical_item active_effect passive_effect
assessment status reason origin unofficial attribution partial partial_known_total max_value grade model_version item_results item_id contributions contribution_id observation_id effective'''.split())
ROW = ('name', 'form', 'art', 'level', 'grade', 'rank', 'phase', 'icon_url', 'big_url')
FIELDS = CHARACTER | frozenset(('id', 'entry', 'detail', 'source', 'observed', 'guide', 'art', 'form', 'fallback_url', 'entries', 'command', *ROW, *META))
FIELDS |= PICTURE_FIELDS | MARK_FIELDS | frozenset(('role_progress', 'title', 'lines', 'picture', 'marks', 'skill_notes'))
LARGE = 6  # characters the list shows as a large tile
# The basic skills of 鸣潮, by the name of their icon.
ROVERS = {'1309': '男', '1501': '男', '1604': '男', '1406': '男', '1310': '女', '1502': '女', '1605': '女', '1408': '女'}
ZEROS = {'1046': '零-男', '1051': '零-女'}


# What a score calls a worn piece: its place and the game's own number of that kind of piece, the same for
# everyone. Echo numbers have nine digits, which the cleaning of texts would hide as a private number.
PIECE = re.compile(r'(?:echo|core|pie):\d{1,2}:[A-Za-z0-9_-]{1,64}')


def _plain(text):
    return re.sub(r'[·：:\s「」『』]', '', str(text or ''))


def _icon(game, bucket, name):
    """The catalogue's picture of this exact name; for 异环 also when only the marks around it differ."""
    from .public_asset_catalog import CATALOG
    entries = CATALOG['games'][game].get(bucket, {})
    found = entries.get(str(name))
    if not found and game == 'nte' and name:
        same = {url for label, url in entries.items() if _plain(label) == _plain(name)}
        found = next(iter(same)) if len(same) == 1 else None
    return found


def art_name(game, name, identity=None):
    """The name of a character's official pictures in web_art.json, '' without any."""
    roles = MANIFEST[{'wuthering_waves': 'wuwa'}.get(game, game)]['roles']
    name = str(name or '')
    if name in roles:
        return name
    if game == 'wuthering_waves' and name.startswith('漂泊者') and str(identity) in ROVERS:
        return '漂泊者-' + ROVERS[str(identity)]
    if game == 'nte':
        return ZEROS.get(str(identity)) or next((key for key, role in roles.items() if name in role.get('aliases', ())), '')
    return ''


def _copy(value, *, inside=False, depth=0):
    """Known fields only. IDs stay solely inside a set of 异环, where they carry the shape of a piece."""
    from .render_snapshot import display_text
    from .assets import safe_public_url
    if depth > 14:
        return None
    if isinstance(value, dict):
        out = {}
        for key, child in value.items():
            if key == 'id' and inside and isinstance(child, str) and re.fullmatch(r'[A-Za-z0-9_-]{1,64}', child):
                out[key] = child
            elif key == 'item_id' and isinstance(child, str) and PIECE.fullmatch(child):
                out[key] = child
            elif key == 'phantom_id' and isinstance(child, str) and re.fullmatch(r'\d{1,12}', child):
                out[key] = child
            elif key in CHARACTER:
                out[key] = safe_public_url(child) if key.endswith(('_url', '_icon')) else _copy(child, inside=inside or key == 'suit', depth=depth + 1)
        return out
    if isinstance(value, list):
        return [_copy(item, inside=inside, depth=depth + 1) for item in value]
    if isinstance(value, str):
        return display_text(value)
    return value if value is None or type(value) in (bool, int, float) else None


def _meta(value):
    return None if value is None else {'fetched_at': value['fetched_at'] if isinstance(value['fetched_at'], str) else None, 'state': str(value['state']), 'stale': value['stale'] is True}


def meta(result, stale=None):
    if result is None:
        return None
    state = result.state if stale is None else 'error' if stale else 'ok'
    known = getattr(result, 'stale', None)
    return {'fetched_at': result.fetched_at, 'state': state, 'stale': known if type(known) is bool and stale is None else state not in ('ok', 'success')}


def _word(value, limit):
    from .render_snapshot import _clean_text
    return _clean_text(value or '').replace('\n', ' ')[:limit]


def clean(content):
    """Cleaning a clean content changes nothing, which is how a snapshot is checked."""
    from .assets import safe_public_url
    data = {'entry': _copy(content['entry']), 'detail': _copy(content['detail']), 'source': _meta(content['source']), 'observed': _meta(content['observed']),
            'form': _word(content['form'], 24), 'art': _word(content['art'], 40), 'guide': _word(content['guide'], 64), 'fallback_url': safe_public_url(content['fallback_url'])}
    if report := clean_report(content.get('role_progress')):
        data['role_progress'] = report
    return data


def _number(value):
    return value if type(value) in (int, float) else None


def _row(row):
    from .assets import safe_public_url
    grade = row['grade']
    return {'name': _word(row['name'], 64), 'form': _word(row['form'], 24), 'art': _word(row['art'], 40), 'grade': grade if grade in ('S', 'A', 'B') else _number(grade),
            **{key: _number(row[key]) for key in ('level', 'rank', 'phase')}, 'icon_url': safe_public_url(row['icon_url']), 'big_url': safe_public_url(row['big_url'])}


def clean_roster(content):
    return {'entries': [_row(row) for row in content['entries']], 'source': _meta(content['source']), 'command': _word(content['command'], 80)}


def _with_icons(game, entry, detail, identity):
    """Fill in the catalogue's icon wherever the source gave no usable one."""
    from .assets import safe_public_url
    def fill(item, key, bucket, *names):
        if isinstance(item, dict) and not safe_public_url(item.get(key)):
            item[key] = next((url for name in names if name and (url := _icon(game, bucket, name))), None)
    if game == 'wuthering_waves' and detail:
        for row in view.rows(detail.get('role_attribute_list')):
            fill(row, 'icon_url', 'stat', row.get('attribute_name'))
        weapon = view.obj(view.obj(detail.get('weapon_data')).get('weapon'))
        fill(weapon, 'weapon_icon', 'weapon', weapon.get('weapon_name'))
        for row in view.rows(detail.get('skill_list')):
            skill = view.obj(row.get('skill'))
            fill(skill, 'icon_url', 'skill', f"{identity}::{skill.get('type')}", f"{identity}::{skill.get('name')}")
        for row in view.rows(view.obj(detail.get('phantom_data')).get('equip_phantom_list')):
            echo, group = view.obj(row.get('phantom_prop')), view.obj(row.get('fetter_detail'))
            fill(echo, 'icon_url', 'echo', echo.get('name'))
            fill(group, 'icon_url', 'set', group.get('name'))
    elif game == 'nte':
        weapon, suit = view.obj(entry.get('weapon')), view.obj(entry.get('suit'))
        fill(weapon, 'icon_url', 'weapon', weapon.get('name'))
        fill(suit, 'icon_url', 'set', suit.get('name'))
        for row in (*view.rows(entry.get('skills')), *view.rows(entry.get('city_skills'))):
            fill(row, 'icon_url', 'skill', f"{identity}::{row.get('name')}")
    elif game == 'endfield':
        weapon = view.obj(entry.get('weapon'))
        fill(weapon, 'icon_url', 'weapon', view.obj(weapon).get('name'))


def face(game, name, identity, *urls):
    """The official portrait of a character: the source's own, then the catalogue's."""
    from .assets import safe_public_url
    return next((safe for url in (*urls, _icon(game, 'role', identity), _icon(game, 'role', name)) if (safe := safe_public_url(url))), None)


def form_of(game, entry):
    """What tells the forms of one name apart; 异环 writes it into the name."""
    return str(entry.get('attribute') or entry.get('attribute_name') or '') if game == 'wuthering_waves' and entry.get('name') == '漂泊者' else ''


def training_levels(game, detail):
    """Only the authorized detail can supply the level beside a training score."""
    data = view.obj(detail)
    if game not in ("wuthering_waves", "endfield"):
        return {}
    values = [data.get("level")]
    if game == "wuthering_waves":
        values.append(view.obj(data.get("role")).get("level"))
    values = [value for value in values if value is not None]
    valid = values and all(type(v) is int and 1 <= v <= 90 and v == values[0] for v in values)
    result = {"level": values[0] if valid else None}
    if game == "endfield":
        phase = data.get("evolve_phase")
        result["evolve_phase"] = phase if type(phase) is int and 0 <= phase <= 4 else None
    return result


def _echo_units(detail):
    """Keep an explicit percent unit on the display copy before raw metadata is removed."""
    slots = view.obj(view.obj(detail).get("phantom_data")).get("equip_phantom_list")
    for slot in slots if isinstance(slots, list) else ():
        for key in ("main_props", "sub_props"):
            stats = view.obj(slot).get(key)
            for row in stats if isinstance(stats, list) else ():
                unit = view.obj(row).get("unit")
                if unit not in ("ratio", "percent_points"):
                    continue
                for field in ("attribute_value", "value"):
                    raw = str(row.get(field)).strip()
                    if len(raw) <= 25 and re.fullmatch(r"[0-9]+(?:\.[0-9]+)?", raw):
                        value = Decimal(raw) * (100 if unit == "ratio" else 1)
                        row[field] = f"{value.normalize():f}%"


def role_content(game, entry, source, *, detail=None, observed=None, guide='', progress=None):
    """``entry`` is the row of the list (for 终末地 with the operator's own reading over it), ``detail`` the separate reading of 鸣潮."""
    from copy import deepcopy
    from ..character_search import character_id
    identity = character_id(entry)
    entry, detail = deepcopy(entry), deepcopy(detail)
    if game == "wuthering_waves" and (clean_report(progress) or {}).get("picture"):
        entry.update(training_levels(game, detail))
        _echo_units(detail)
    _with_icons(game, entry, detail, identity)
    role = view.obj(view.obj(detail).get('role'))
    portrait = _icon(game, 'portrait', entry.get('name')) if game == 'endfield' else None
    return clean({'entry': entry, 'detail': detail, 'source': source, 'observed': observed, 'form': form_of(game, entry), 'art': art_name(game, entry.get('name'), identity), 'guide': guide, 'role_progress': progress,
                  'fallback_url': portrait or face(game, entry.get('name'), identity, entry.get('icon_url'), entry.get('avatar_url'), role.get('role_icon_url'))})


def with_progress(card, report, *, detail=None):
    """One complete section for text-only replies and renderer fallbacks."""
    safe = clean_report(report)
    if not safe or "picture" not in safe or not isinstance(card, dict) or card.get("kind") != "detail":
        return card
    plan = safe["picture"]
    training = plan["score"] is not None or plan["summary"] or plan["required"] or plan["optional"] or safe.get("skill_notes")
    title = plan["play"] or ("培养进度" if training else "配装建议")
    fields = []
    if plan["score"] is not None:
        rating = plan["score"] + " / 100"
        if plan["state"] in ("已达推荐", "已练满"):
            rating += "　" + plan["state"]
        fields.append({"label": "当前练度", "value": rating})
    if plan["summary"]:
        fields.append({"label": "目标" if plan["score"] is not None else "当前练度", "value": plan["summary"]})
    levels = training_levels(card.get("game"), detail)
    if training and levels.get("level"):
        basis = f"详情 {levels['level']} 级"
        if levels.get("evolve_phase") is not None:
            basis += f"，精英阶段 {levels['evolve_phase']}"
        title += f"（{basis}）"
    for key, label in (("required", "优先"), ("skill_notes", "技能"), ("optional", "可选"),
                       ("gear", "装备"), ("equipment", "配装")):
        lines = safe.get(key, []) if key == "skill_notes" else [plan[key]] if key == "gear" else plan[key]
        fields.extend({"label": label, "value": line} for line in lines if line)
        if key == "gear" and card.get("game") in ("wuthering_waves", "nte"):
            grades = [f"第 {m['position']} 件 {m['grade']}" for m in safe.get("marks", []) if "grade" in m]
            if grades:
                fields.append({"label": "单件评级", "value": "　".join(grades)})
    if not fields:
        return card
    if len(fields) > 48:
        fields = [{"label": "提醒", "value": "完整培养和配装建议见角色详情页。"}]
    section = {"title": title, "fields": fields, "rows": [], "category": "role_progress"}
    # A roster reading and the observed detail can have different timestamps.
    # Show the scored reading once. Keep the original, unscored card untouched.
    sections = [section]
    for existing in card.get("sections", []):
        if training and levels.get("level") and existing.get("title") in ("角色资料", "干员资料"):
            omit = {"等级"}
            if levels.get("evolve_phase") is not None:
                omit.add("精英阶段")
            existing = {**existing, "fields": [f for f in existing["fields"] if f["label"] not in omit]}
            if not existing["fields"] and not existing.get("rows"):
                continue
        sections.append(existing)
    return {**card, "sections": sections}


def roster_content(game, entries, source):
    """Every character, highest level first; equal levels keep the order of the website."""
    from ..character_search import character_id
    from game_assistant.web_art import NAMES
    ordered = sorted((entry for entry in overview_roles(game, entries) if isinstance(entry, dict)), key=lambda entry: -(_number(entry.get('level')) if _number(entry.get('level')) is not None else -1))
    keys = {'wuthering_waves': ('star_level', 'chain'), 'nte': ('quality', 'awaken_level'), 'endfield': ('rarity', 'potential')}[game]
    rows = []
    for entry in ordered:
        name, identity = entry.get('name'), character_id(entry)
        art = art_name(game, name, identity)
        icon = face(game, name, identity, entry.get('icon_url'), entry.get('avatar_url'))
        big = None
        if len(rows) < LARGE:
            if game == 'endfield':
                big = _icon(game, 'portrait', name)
            elif not art:
                big = icon
        phase = {'nte': 'mix_level', 'endfield': 'evolve_phase'}.get(game)
        rows.append({'name': name or '名字未知', 'form': form_of(game, entry), 'art': art, 'level': entry.get('level'), 'grade': entry.get(keys[0]), 'rank': entry.get(keys[1]),
                     'phase': entry.get(phase) if phase and len(rows) < LARGE else None, 'icon_url': icon, 'big_url': big})
    first = next((row for row in rows if row['name'] != '名字未知'), None)
    command = view.GAME_NAMES[game] + ' ' + (first['name'] + ('·' + first['form'] if first['form'] else '') if first else '角色')
    return clean_roster({'entries': rows, 'source': source, 'command': command})


def role_requests(game, content):
    """(address, cache mode) of every picture of one character. The large ones come from web-art/."""
    if content['fallback_url']:
        yield content['fallback_url'], 'portrait' if game == 'endfield' and content['fallback_url'] == _icon(game, 'portrait', content['entry'].get('name')) else 'event'
    def icons(value, key=''):
        if isinstance(value, dict):
            # The character's own portrait is the fallback above; the figure needs no second one.
            for name, child in value.items():
                if name.endswith(('_url', '_icon')):
                    if child and name != 'avatar_url' and not (key == '' and name == 'icon_url'):
                        yield child, 'icon'
                else:
                    yield from icons(child, name)
        elif isinstance(value, list):
            for child in value:
                yield from icons(child, key or 'list')
    yield from icons(content['entry'])
    yield from icons(content['detail'])


def roster_requests(game, content):
    for index, row in enumerate(content['entries']):
        if row['icon_url']:
            yield row['icon_url'], 'icon'
        if row['big_url']:
            yield row['big_url'], 'portrait' if game == 'endfield' else 'event'
