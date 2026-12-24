"""What the pictures of pulls, the plan and the trial share: their fields, their pictures and their words.

The sentences are written here once: the page only places them, and the text reply uses the same ones.
"""
import math

from game_assistant.web_art import MANIFEST
from . import presentation as view
from .commands import GAME_NAMES
from .overview import POOLS, RARITY
from .role_sheet import _icon, art_name

# The published name of the best reward, as a count and after 必出.
TOP = {game: 'S 级' if word == 'S' else word for game, word in RARITY.items()}
SURE = {game: ' S' if word == 'S' else word for game, word in RARITY.items()}
WUWA_WEAPON_POOLS = frozenset(('2', '4', '9', '11'))

# Shapes: a number is the longest text, a list holds (shape, most rows), a dict has exactly these fields.
NUMBER, FLAG, ADDRESS = 'number', 'flag', 'address'
FIGURE = {'label': 24, 'prefix': 8, 'value': 16, 'unit': 8}
PICTURE = {'art': 40, 'icon': ADDRESS, 'big': ADDRESS, 'item': FLAG}
TOPIC = {'title': 40, 'text': 120, **FIGURE}
# More pools than any game has; what would not fit is counted.
MOST_POOLS = 40
SHAPES = {
    'pulls': {
        'art': 40, 'head': {'state': 16, 'count': NUMBER, 'hard': NUMBER, 'text': 80}, 'figures': [FIGURE, 3],
        'pools': [{'name': 32, 'state': 16, 'count': NUMBER, 'hard': NUMBER, 'text': 120}, MOST_POOLS],
        'rows': [{'name': 40, 'text': 60, 'when': 24, 'count': NUMBER, 'least': FLAG, 'hard': NUMBER, **PICTURE}, 15],
        'word': 8, 'more': 80, 'notes': [240, 8],
    },
    'plan': {
        'art': 40, 'hero': TOPIC, 'figures': [FIGURE, 3], 'shared': 120, 'ranked': FLAG,
        'targets': [{'name': 40, 'text': 80, 'figures': [FIGURE, 3], 'advice': 160, **PICTURE}, 5], 'more': 160,
        'odds': {'title': 40, 'start': 40, 'bars': [{'pulls': NUMBER, 'prefix': 8, 'value': 16, 'height': NUMBER, 'hot': FLAG}, 5], 'notes': [160, 3]},
        'notes': [240, 8],
    },
    'trial': {
        'hero': TOPIC, 'figures': [FIGURE, 3], 'cells': NUMBER, 'left': NUMBER, 'tens': FLAG,
        'marks': [{'pull': NUMBER, 'hit': FLAG}, 500], 'events': [{'title': 32, 'text': 40, 'note': 32, 'look': 8}, 8], 'more': 80, 'notes': [240, 8],
    },
}


def _names(shape):
    if isinstance(shape, dict):
        return set(shape).union(*map(_names, shape.values()))
    return _names(shape[0]) if isinstance(shape, list) else set()


FIELDS = frozenset().union(*map(_names, SHAPES.values()))


def _clean(value, shape):
    from .assets import safe_public_url
    from .render_snapshot import _clean_text
    if isinstance(shape, dict):
        return {key: _clean(value[key], part) for key, part in shape.items()}
    if isinstance(shape, list):
        return [_clean(row, shape[0]) for row in value[:shape[1]]]
    if shape == NUMBER:
        return value if type(value) in (int, float) and math.isfinite(value) else None
    if shape == FLAG:
        return value is True
    if shape == ADDRESS:
        return safe_public_url(value)
    text = _clean_text(value or '').replace('\n', ' ')
    return text if len(text) <= shape else text[:shape - 1] + '…'


def clean(kind, content):
    """The content with known fields only; cleaning a clean one changes nothing, which is how a snapshot is checked."""
    return _clean(content, SHAPES[kind])


def figure(label, value, unit, prefix=''):
    return {'label': label, 'prefix': prefix, 'value': str(value), 'unit': unit}


def shorten(text, most):
    return text if len(text) <= most else text[:most - 1] + '…'


def decimal(value):
    """61.3, and 40 for 40.0."""
    return f'{value:.1f}'.removesuffix('.0')


def percent(value):
    """(不足 or 超过, number): what is not certain is never written as 0 or 100."""
    if 0 < value < 0.0001:
        return '不足', '0.01'
    if 0.9999 < value < 1:
        return '超过', '99.99'
    short = decimal(value * 100)
    return '', short if value in (0, 1) or short not in ('0', '100') else f'{value * 100:.2f}'


def percent_text(value):
    prefix, number = percent(value)
    return f"{prefix}{' ' if prefix else ''}{number}%"


def picture(game, name, *, item=None, identity=None, large=False):
    """The official picture of a character or weapon of exactly this name (or public id); without one the page writes the first letter."""
    art = '' if item is True else art_name(game, name, identity)
    icon = None
    if item is not True:
        icon = _icon(game, 'role', identity) if identity else None
        icon = icon or _icon(game, 'role', name)
    if item is not False and not art and not icon:
        icon = (_icon(game, 'weapon', identity) if identity else None) or _icon(game, 'weapon', name)
        item = item or icon is not None
    big = _icon(game, 'portrait', name) if large and game == 'endfield' and item is not True else icon if large and not art else None
    return {'art': art, 'icon': icon, 'big': big, 'item': item is True}


def requests(game, kind, content):
    """(address, cache mode) of every official picture; the large ones of characters come from web-art/."""
    for row in content.get('rows', content.get('targets', ())):
        if row['big']:
            yield row['big'], 'portrait' if game == 'endfield' and not row['item'] and row['big'] != row['icon'] else 'event'
        elif row['icon']:
            yield row['icon'], 'icon'


def names_of(game):
    """The official names a target may be called by."""
    from .public_asset_catalog import CATALOG
    known = CATALOG['games'][game]
    roles = MANIFEST[{'wuthering_waves': 'wuwa'}.get(game, game)]['roles']
    return {name for bucket in ('role', 'weapon') for name in known.get(bucket, {}) if not name.isascii()} | set(roles)


def figure_text(row):
    return f"{row['prefix']}{' ' if row['prefix'] else ''}{row['value']}{'' if row['unit'] == '%' else ' '}{row['unit']}".rstrip()


def _lines(sentences, size=170, most=4):
    """Sentences packed into the few lines a text card may end with."""
    lines = []
    for sentence in sentences:
        if lines and len(lines[-1]) + len(sentence) <= size:
            lines[-1] += sentence
        elif len(lines) < most:
            lines.append(sentence[:size])
    return lines


def plain(sentence):
    from .tips import _plain
    return _plain(sentence)


def document(game, word, content, sections, *, kind='summary'):
    """The text that stands in for a picture."""
    hero = content.get('hero')
    subtitle = '' if hero is None else '，'.join(part for part in (hero['title'] or f"{hero['label']} {figure_text(hero)}", hero['text']) if part)
    return view.document(kind, game, f'{GAME_NAMES[game]} {word}', subtitle=subtitle, sections=[section for section in sections if section.get('fields') or section.get('rows')],
                         notices=_lines([plain(note) for note in content['notes']]))


def topic(label='', value='', unit='', text='', *, prefix='', title=''):
    return {**figure(label, value, unit, prefix), 'title': title, 'text': text}


def pool_name(game, kind):
    return POOLS[game][kind][1]
