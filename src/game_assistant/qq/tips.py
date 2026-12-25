"""Notices: the conclusion, the reason, and what to do next. One layout for every reply without data of its own.

Words between backticks are a command to send; the picture frames them, the text puts them in 「」.
"""
import re

from . import presentation as view
from .commands import GAME_NAMES

SOURCES = {'kuro': '库街区', 'tajiduo': '塔吉多', 'skland': '森空岛', 'hypergryph': '鹰角通行证'}
LOOKS = frozenset(('', 'expired', 'refresh', 'role'))
MAX_LINES, MAX_STEPS = 12, 3
FIELDS = frozenset(('title', 'reason', 'look', 'steps', 'lines', 'also', 'rows', 'footer', 'portrait_url', 'syntax', 'text', 'status', 'warn', 'qr'))
SITE, SITE_CLOSED = '发 `网站` 拿到网址，登录', '打开网站，登录'
SITE_QQ, SITE_QQ_CLOSED = '发 `网站` 拿到网址，在登录框选', '打开网站，在登录框选'
SCAN = '发 `登录 终末地`，用森空岛扫码'
WITHOUT_BINDING = (('日历', '三款游戏的活动时间'), ('公告', '最近的官方公告'), ('鸣潮 今汐 攻略', '配队、加点、武器和装备'), ('鸣潮 试抽 60', '模拟抽卡，次数自己填'), ('帮助', '全部指令'))


class Tip(dict):
    """A text card that also has the content of its picture.

    ``here`` takes the games that can be signed in to in the conversation, and gives what that changes."""
    content = here = None


def _text(value, limit):
    from .render_snapshot import _clean_text
    value = _clean_text(value).replace('\n', ' ')
    return value if len(value) <= limit else value[:limit - 1] + '…'


def _lines(rows):
    return [{'syntax': _text(row['syntax'], 40), 'text': _text(row['text'], 60)} for row in rows[:MAX_LINES]]


def _qr(rows):
    """The modules of a QR code as rows of 0 and 1, or nothing. Versions 1 to 10, which stay large enough to scan."""
    if rows and not (isinstance(rows, list) and len(rows) in range(21, 58, 4) and all(isinstance(row, str) and len(row) == len(rows) and not set(row) - {'0', '1'} for row in rows)):
        raise ValueError('invalid qr')
    return list(rows)


def clean(content):
    """The content with known fields only; cleaning a clean one changes nothing."""
    from .assets import safe_public_url
    return {'title': _text(content['title'], 24), 'reason': _text(content['reason'], 80), 'look': content['look'] if content['look'] in LOOKS else '',
            'steps': [_text(step, 80) for step in content['steps'][:MAX_STEPS]], 'lines': _lines(content['lines']), 'also': _lines(content['also']),
            'rows': [{'title': _text(row['title'], 24), 'text': _text(row['text'], 60), 'status': _text(row['status'], 12), 'warn': row['warn'] is True} for row in content['rows'][:4]],
            'footer': _text(content['footer'], 160), 'qr': _qr(content['qr']), 'portrait_url': safe_public_url(content['portrait_url'])}


def _plain(text):
    return re.sub(r"\s*`([^`]*)`\s*", r"「\1」", text)


def tip(game, title, reason, *, look='', steps=(), lines=(), also=(), rows=(), footer='', qr=()):
    """``lines`` and ``also`` are (command, what it shows); ``rows`` are (title, text, status, needs attention).

    ``qr`` is only in the picture: the text of the card does not have what it says."""
    from .public_asset_catalog import CATALOG
    named = lambda pairs: [{'syntax': syntax, 'text': text} for syntax, text in pairs]
    content = clean({'title': title, 'reason': _plain(reason),  # drawn without the boxes of commands
                     'look': look, 'steps': list(steps), 'lines': named(lines), 'also': named(also),
                     'rows': [dict(zip(('title', 'text', 'status', 'warn'), row)) for row in rows], 'footer': footer, 'qr': list(qr),
                     'portrait_url': None if game in GAME_NAMES else CATALOG['games']['endfield']['portrait'].get('洁尔佩塔')})
    return _card(game, content)


def _card(game, content):
    sections = []
    if content['steps']:
        sections.append({'title': '', 'fields': [view.field(str(index), _plain(step)) for index, step in enumerate(content['steps'], 1)]})
    if content['rows']:
        sections.append({'title': '', 'fields': [view.field(row['title'], '，'.join(part for part in (row['status'], row['text']) if part)) for row in content['rows']]})
    if content['lines']:
        sections.append({'title': '', 'fields': [view.field(row['syntax'], row['text'] or '可以查') for row in content['lines']]})
    if content['also']:
        sections.append({'title': '不绑定也能查', 'fields': [view.field(row['syntax'], row['text']) for row in content['also']]})
    prefix = GAME_NAMES[game] + '：' if game in GAME_NAMES and GAME_NAMES[game] not in content['title'] else ''
    card = Tip(view.document('status', game, prefix + content['title'], sections=sections, subtitle=_plain(content['reason']), footer=_plain(content['footer'])))
    card.content = content
    return card


def _closed(text):
    return text.replace(SITE, SITE_CLOSED).replace(SITE_QQ, SITE_QQ_CLOSED).replace('发 `网站` 登录', '打开网站登录')


def steps_without_address(steps):
    return [_closed(step) for step in steps]


def signed_in_here(card, games):
    """The same notice for a conversation in which these games can be signed in to."""
    changes = card.here(games) if card.here is not None and games else None
    return _card(card['game'], clean({**card.content, **changes})) if changes else card


def either(card, here):
    card.here = here
    return card


def without_address(card):
    """The same notice for a service that may not send the address of the site: 网站 is then no command that helps."""
    content = card.content
    return _card(card['game'], {**content, 'steps': steps_without_address(content['steps']), 'footer': _closed(content['footer']), 'lines': [line for line in content['lines'] if line['syntax'] != '网站']})


# --- the notices that several commands share

def way(game):
    """How a game is signed in to from a conversation."""
    return SCAN if game == 'endfield' else f'发 `登录 {GAME_NAMES[game]}`，打开机器人给的链接登录'


def ways(games):
    """The same for several games, in at most two steps."""
    links = [GAME_NAMES[game] for game in games if game != 'endfield']
    return (*((f'终末地：{SCAN}',) if 'endfield' in games else ()),
            *((f"{'、'.join(links)}：发 {' 或 '.join(f'`登录 {name}`' for name in links)}，打开机器人给的链接登录",) if links else ()))


def others(games):
    """The games that are not among these, by name."""
    return '和'.join(name for game, name in GAME_NAMES.items() if game not in games)


def unbound(scene, here=()):
    """``here``: the games this person can sign in to here, and get an account by that."""
    if here:
        rest = others(here)
        return tip(None, '还没有绑定', '登录一次游戏，就会自动建好账号并绑定这个 QQ', steps=(*ways(here), '已经有网站账号的，发 `网站` 登录，在账号页生成绑定码，再回来发 `绑定 绑定码`'),
                   also=WITHOUT_BINDING, footer=f'{rest}要在网站登录，没有网站账号的先向管理员要邀请。' if rest else '')
    group = scene == 'group'
    return tip(None, '还没有绑定', '绑定以后才能查自己的数据', steps=('发 `网站` 拿到网址，登录后授权游戏', '在网站的账号页生成绑定码', f"回到{'这个群' if group else '这里'}发 `绑定 绑定码`"),
               also=WITHOUT_BINDING, footer='没有网站账号，要先向管理员要邀请。')


def _names(pairs):
    return '、'.join(f'{GAME_NAMES[game]}的{SOURCES[provider]}' for game, provider in pairs)


def renewal_steps(pairs, here=()):
    """How to authorize these (game, provider) again, ``here`` as far as that works in the conversation.

    One sign-in renews both sources of 终末地."""
    near = list(dict.fromkeys(game for game, _ in pairs if game in here))
    if near:
        rest = [pair for pair in pairs if pair[0] not in here]
        if rest:
            return (*ways(near), f'{SITE}后在账号页重新登录{_names(rest)}',
                    '回到这里发 ' + '、'.join(f'`刷新 {GAME_NAMES[game]}`' for game in dict.fromkeys(game for game, _ in rest)))
        return (way(near[0]), f'也可以{SITE}后在账号页重新登录{_names(pairs)}') if len(near) == 1 else ways(near)
    games = list(dict.fromkeys(game for game, _ in pairs))
    return (SITE, f'在账号页重新登录{_names(pairs)}', '回到这里发 ' + '、'.join(f'`刷新 {GAME_NAMES[game]}`' for game in games))


def expired(game, providers, since=''):
    pairs = [(game, provider) for provider in providers]
    return either(tip(game, '授权过期', f'数据停在 {since}' if since else '重新授权以前不能更新', look='expired', steps=renewal_steps(pairs),
                       footer='以前的记录都还在，重新授权后继续更新。'), lambda here: {'steps': renewal_steps(pairs, here)} if game in here else {})


def needs_grant(game, providers, command, reason=''):
    """Nothing is authorized yet, or not the source this command reads."""
    sources = '或'.join(SOURCES[provider] for provider in providers)
    card = tip(game, '还没有授权' if not reason else f'没有接入{sources}', reason or f'授权以后才能查{GAME_NAMES[game]}的数据',
               steps=(SITE, f'在账号页授权{GAME_NAMES[game]}的{sources}', f'回到这里发 `{command}`'))
    return either(card, lambda here: {'steps': (way(game), f'登录好以后发 `{command}`', f'也可以{SITE}后在账号页授权{GAME_NAMES[game]}的{sources}')} if game in here else {})


def no_grants(command, *, lost=False):
    """Nothing of any game can be read: never authorized, or ``lost``."""
    word = '重新登录' if lost else '授权'
    card = tip(None, '授权都用不了' if lost else '还没有授权', '原来的授权已取消或读不出来' if lost else '授权以后才能查自己的数据', look='expired' if lost else '',
               steps=(SITE, f'在账号页{word}要查的游戏', f'回到这里发 `{command}`'))
    return either(card, lambda here: {'steps': (*ways(here), *((f'{others(here)}：{SITE}后在账号页{word}',) if others(here) else ()), f'回到这里发 `{command}`')})


def unavailable(game, title='暂时查不了', reason='读取数据时出错'):
    return tip(game, title, reason, lines=(('账号', '看授权是不是过期了'), ('网站', '到网站上看')))


def retired(game, replacement):
    return tip(game, '这个指令停用了', '内容并到了别的指令里' if replacement != '帮助' else '发 `帮助` 看现在能用的指令',
               lines=((replacement, {'终末地 角色': '全部干员和等级', '终末地 探索': '各地区的探索度', '帮助': '全部指令'}[replacement]),))


def no_role(game, name, read, *, command='角色'):
    short = name if len(name) <= 8 else ''
    word = GAME_NAMES[game]
    return tip(game, f'没有{short}' if short else '没有这个角色', f"{f'{read} ' if read else ''}读到的角色里没有{name}", look='role',
               lines=((f'{word} 角色', '看已有的全部角色'), (f'刷新 {word}', '重新读取，再查一次'), (f'{word} {name} 攻略' if short else f'{word} 日历', '没有这个角色也能看' if short else '这款游戏的活动')))


def candidates(game, labels, total, same):
    """Several characters fit the word."""
    word = GAME_NAMES[game]
    if same:
        return tip(game, '有同名的角色', '从名字分不出是哪一个', look='role', lines=[(label, note) for label, note in labels], footer='到网站的角色页查看这几个角色。')
    return tip(game, f'有 {total} 个相近的角色', f"发 {word} 加下面的全名" + (f'，这里列出前 {MAX_LINES} 个' if total > MAX_LINES else ''), look='role',
               lines=[(f'{word} {label}', note) for label, note in labels])
