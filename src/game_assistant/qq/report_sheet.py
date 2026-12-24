"""What the pictures of exploration, challenges, income, property and the like share: their fields, words and official pictures.

wuwa_sheet, nte_sheet and endfield_sheet fill them from the cached payloads, by the rules of the website. Like
draw_sheet, every sentence is written once: the page places it and the text reply repeats it.
"""
from functools import lru_cache
import math

from . import presentation as view
from .draw_sheet import ADDRESS, FIGURE, FLAG, NUMBER, _clean, _names, document
from .pull_sheet import _day, _stamp, _time
from .role_sheet import art_name, face

HERO = {'title': 24, 'label': 24, 'prefix': 8, 'value': 16, 'unit': 24, 'text': 120, 'bar': FLAG, 'now': NUMBER, 'max': NUMBER}
FACE = {'name': 24, 'art': 40, 'icon': ADDRESS}
NOTES = [240, 8]
# A part with its bar; ``now`` None draws the dashed one.
PART = {'name': 24, 'value': 24, 'now': NUMBER, 'max': NUMBER}
TOWER = {'name': 24, 'value': 16, 'unit': 24, 'floors': [{'name': 24, 'stars': NUMBER, 'cap': NUMBER, 'text': 16, 'team': [FACE, 3]}, 8]}
HALF = {'name': 16, 'value': 16, 'team': [FACE, 3], 'text': 16}
SEA = {'name': 24, 'value': 16, 'unit': 24, 'text': 60, 'now': NUMBER, 'max': NUMBER, 'stages': [{'name': 24, 'rank': 8, 'halves': [HALF, 4]}, 8]}
SOURCES = {'rows': [{**PART, 'share': 12}, 8], 'more': 80}
STAGES = {'name': 24, 'stages': [{'name': 12, 'state': 8}, 6], 'value': 12}
BLOCK = {'name': 40, 'value': 16, 'unit': 24, 'groups': [STAGES, 6]}
SHAPES = {
    # 鸣潮
    'lands': {'hero': HERO, 'near': [{**PART, 'region': 24, 'text': 24}, 4],
              'regions': [{**PART, 'text': 80, 'open': [PART, 72], 'folds': [{'name': 24, 'text': 400}, 2], 'more': 60}, 6],
              'small': [{**PART, 'text': 60, 'word': 16}, 8], 'echoes': {'text': 24, 'levels': [{'name': 12, 'value': 12}, 8]}, 'notes': NOTES},
    'combat': {'hero': HERO, 'tower': {'text': 80, 'missing': 60, 'areas': [TOWER, 4]}, 'sea': {'text': 80, 'missing': 60, 'zones': [SEA, 5]},
               'bosses': {'missing': 60, 'rows': [{'name': 24, 'text': 24, 'team': [FACE, 3], 'value': 12}, 10], 'more': 80}, 'notes': NOTES},
    'income': {'hero': HERO, 'star': SOURCES, 'coin': {**SOURCES, 'value': 20, 'text': 40}, 'notes': NOTES},
    # 异环
    'areas': {'hero': HERO, 'rows': [{**PART, 'text': 60, 'state': 8, 'details': [PART, 40], 'more': 40}, 12], 'more': 60, 'notes': NOTES},
    'achievements': {'hero': HERO, 'figures': [FIGURE, 3], 'rows': [{**PART, 'total': 16}, 40], 'more': 60, 'notes': NOTES},
    'houses': {'hero': HERO, 'rows': [{'name': 32, 'big': ADDRESS, 'people': [FACE, 3], 'who': [24, 8], 'also': 24, 'label': 16, 'value': 12, 'total': 12, 'now': NUMBER, 'max': NUMBER, 'text': 200}, 9],
               'more': 60, 'missing': [{'name': 32, 'big': ADDRESS}, 6], 'left': NUMBER, 'left_text': 40, 'notes': NOTES},
    'cars': {'hero': HERO, 'rows': [{'name': 32, 'big': ADDRESS, 'shown': FLAG, 'value': 12, 'unit': 12, 'stats': [PART, 3], 'text': 60}, 11],
             'more': 60, 'missing': [{'name': 32, 'big': ADDRESS, 'text': 40}, 6], 'left': 60, 'notes': NOTES},
    'teams': {'hero': HERO, 'rows': [{'name': 32, 'members': [FACE, 4], 'big': ADDRESS, 'text': 160}, 5], 'small': [{'name': 32, 'members': [FACE, 4], 'text': 60}, 15], 'more': 60, 'notes': NOTES},
    # 终末地
    'regions': {'hero': HERO, 'rows': [{'name': 24, 'level': 8, 'coupon': 40, 'kinds': [16, 6], 'areas': [{'name': 24, 'cells': [8, 6]}, 32], 'sums': [{'value': 12, 'total': 12}, 6], 'more': 60,
                                        'bases': [{'name': 24, 'level': 16, 'people': [FACE, 3], 'who': 80, 'coupon': 32}, 4]}, 4], 'notes': NOTES},
    'challenges': {'hero': HERO, 'war': {'text': 40, 'missing': 60, 'weeks': [BLOCK, 4], 'honors': 120}, 'monument': {'text': 40, 'missing': 60, 'records': [BLOCK, 3]},
                   'crisis': {'text': 40, 'missing': 60, 'figures': [FIGURE, 3], 'rows': [{'name': 40, 'value': 16, 'state': 8, 'text': 16}, 3]}, 'notes': NOTES},
    'ship': {'hero': HERO, 'rooms': [{'name': 24, 'level': 16, 'people': [{'name': 24, 'portrait': ADDRESS, 'icon': ADDRESS, 'value': 12, 'now': NUMBER, 'low': FLAG, 'text': 40}, 12]}, 12],
             'empty': [{'name': 24, 'text': 40}, 12], 'more': 80, 'notes': NOTES},
    'medals': {'hero': HERO, 'kinds': [PART, 9], 'rows': [{'name': 24, 'icon': ADDRESS, 'text': 16, 'plated': FLAG, 'when': 24}, 16], 'more': 60, 'notes': NOTES},
}
FIELDS = frozenset().union(*map(_names, SHAPES.values()))
# (command word, title of the text reply) is the same word.
WORDS = {'lands': '探索', 'combat': '挑战', 'income': '资源', 'areas': '探索', 'achievements': '成就', 'houses': '房产', 'cars': '车辆', 'teams': '配队',
         'regions': '探索', 'challenges': '挑战', 'ship': '帝江号', 'medals': '奖章'}
UNKNOWN = '未知'


def clean(kind, content):
    """The content with known fields only; cleaning a clean one changes nothing, which is how a snapshot is checked."""
    return _clean(content, SHAPES[kind])


# --- numbers

def number(value):
    """What the source counted; None for anything that is no count."""
    return value if type(value) in (int, float) and math.isfinite(value) and value >= 0 else None


def amount(value):
    """1,768, 98.2 and 88 for 88.0; 未知 without one."""
    value = number(value)
    return UNKNOWN if value is None else f'{value:,.2f}'.rstrip('0').rstrip('.') if isinstance(value, float) else f'{value:,}'


def rounded(value):
    """Like the website: 43.5 becomes 44, never the even neighbour."""
    return math.floor(value + .5)


def share(current, total):
    """The whole percent of a count on the way to its goal. What is not reached is never 100%, what is there never 0%."""
    percent = current / total * 100
    return '不到 1%' if 0 < percent < .5 else f'{99 if current < total and percent >= 99.5 else rounded(percent)}%'


def total_of(values):
    """The sum, or None as soon as one of them is unknown."""
    values = [number(value) for value in values]
    return None if not values or None in values else sum(values)


def room_for(counts, total):
    """How many rows every list may show when all of them share ``total``: all rows when they fit."""
    most = max(counts, default=0)
    while most > 1 and sum(min(count, most) for count in counts) > total:
        most -= 1
    return most


# --- words

def fit(text, lines, width):
    """The text cut to what ``lines`` of ``width`` full characters hold; a Latin letter counts for .6."""
    text = ' '.join(str(text).split()) if text and isinstance(text, (str, int, float)) else ''
    room, used = lines * width - lines, 0
    for index, letter in enumerate(text):
        used += .6 if ord(letter) < 0x2e80 else 1
        if used > room:
            return text[:index].rstrip('，。、； ') + '…'
    return text


def listed(names, most, unit):
    """甲、乙等 5 件"""
    names = list(names)
    return '、'.join(names[:most]) + (f'等 {len(names)} {unit}' if len(names) > most else '')


def hero(title='', label='', value='', unit='', text='', *, prefix='', bar=False, now=None, top=None):
    return {'title': title, 'label': label, 'prefix': prefix, 'value': str(value), 'unit': unit, 'text': text, 'bar': bar, 'now': now, 'max': top}


def part(name, value, now=None, top=None, **more):
    return {'name': name, 'value': value, 'now': now, 'max': top, **more}


def failed(source):
    return source.state not in ('ok', 'success') or getattr(source, 'stale', None) is True


def read_note(source, now, what='数据'):
    """When the numbers were read, and that they are old when the last reading failed."""
    when = _stamp(source.fetched_at, now, dated=False)
    if not failed(source):
        return f'{what}更新于 {when}' if when else '没有可用的更新时间'
    return ('授权已过期' if source.state == 'auth_expired' else '最近一次读取失败') + (f'，{what}停在 {when}' if when else '')


def ends(value, now, word):
    """1月12日 重置，还有 19 天; '' without a time."""
    stamp = _time(value)
    if stamp is None:
        return ''
    if stamp <= now:
        return f'已{word}，等待更新'
    days = (stamp.date() - now.astimezone(view.BEIJING).date()).days
    return f"{'今天' if days == 0 else '明天'} {stamp:%H:%M} {word}" if days < 2 else f'{stamp.month}月{stamp.day}日 {word}，还有 {days} 天'


def day(value, now):
    return _day(_time(value), now)


# --- official pictures

@lru_cache(maxsize=4)
def _known_names(game):
    """{number: public name}: the search catalogue, and the guides for whom it leaves out."""
    from game_assistant.character_search import catalog_entries
    from .guides import catalog
    return {**{str(row['id']): row['name'] for row in catalog()['guides'].get(game, [])}, **{row['character_id']: row['canonical_name'] for row in catalog_entries(game)}}


def public_name(game, identity):
    """The public name of a character by its number, '' for an unknown one: a number is never shown."""
    return _known_names(game).get(str(identity), '')


def person(game, name, identity=None, *addresses):
    return {'name': name or '', 'art': art_name(game, name, identity) if name else '', 'icon': face(game, name, identity, *addresses)}


def names_of(people):
    return '、'.join(row['name'] or '未知' for row in people)


def requests(content):
    """(address, cache mode) of every official picture; the scenes and large characters come from web-art/."""
    modes = {'icon': 'icon', 'big': 'event', 'portrait': 'portrait'}
    if isinstance(content, dict):
        for key, child in content.items():
            if key in modes:
                if child:
                    yield child, modes[key]
            else:
                yield from requests(child)
    elif isinstance(content, list):
        for child in content:
            yield from requests(child)


# --- the text reply

def section(title, fields):
    return {'title': title, 'layout': 'rows', 'fields': [{'label': view.text(label, 32), 'value': view.text(value, 160)} for label, value in fields]}


def joined(*parts):
    return '，'.join(part for part in parts if part)


def report_document(game, kind, content, sections):
    return document(game, WORDS[kind], content, sections, kind='list')
