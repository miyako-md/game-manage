"""Notices: the conclusion, the reason, and what to do next. One layout for every reply without data of its own.

Words between backticks are a command to send; the picture frames them, the text puts them in 「」.
"""
import re

from . import presentation as view
from .commands import GAME_NAMES

SOURCES = {'kuro': '库街区', 'tajiduo': '塔吉多', 'skland': '森空岛', 'hypergryph': '鹰角通行证'}
LOOKS = frozenset(('', 'expired', 'refresh', 'role'))
MAX_LINES, MAX_STEPS = 12, 3
FIELDS = frozenset(('title', 'reason', 'look', 'steps', 'lines', 'also', 'rows', 'footer', 'portrait_url', 'syntax', 'text', 'status', 'warn'))
SITE, SITE_CLOSED = '发 `网站` 拿到网址，登录', '打开网站，登录'
WITHOUT_BINDING = (('日历', '三款游戏的活动时间'), ('公告', '最近的官方公告'), ('鸣潮 今汐 攻略', '配队、加点、武器和装备'), ('鸣潮 试抽 60', '模拟抽卡，次数自己填'), ('帮助', '全部指令'))


class Tip(dict):
    """A text card that also has the content of its picture."""
    content = None


def _text(value, limit):
    from .render_snapshot import _clean_text
    value = _clean_text(value).replace('\n', ' ')
    return value if len(value) <= limit else value[:limit - 1] + '…'


def _lines(rows):
    return [{'syntax': _text(row['syntax'], 40), 'text': _text(row['text'], 60)} for row in rows[:MAX_LINES]]


def clean(content):
    """The content with known fields only; cleaning a clean one changes nothing."""
    from .assets import safe_public_url
    return {'title': _text(content['title'], 24), 'reason': _text(content['reason'], 80), 'look': content['look'] if content['look'] in LOOKS else '',
            'steps': [_text(step, 80) for step in content['steps'][:MAX_STEPS]], 'lines': _lines(content['lines']), 'also': _lines(content['also']),
            'rows': [{'title': _text(row['title'], 24), 'text': _text(row['text'], 60), 'status': _text(row['status'], 12), 'warn': row['warn'] is True} for row in content['rows'][:4]],
            'footer': _text(content['footer'], 120), 'portrait_url': safe_public_url(content['portrait_url'])}


def _plain(text):
    return re.sub(r"\s*`([^`]*)`\s*", r"「\1」", text)


def tip(game, title, reason, *, look='', steps=(), lines=(), also=(), rows=(), footer=''):
    """``lines`` and ``also`` are (command, what it shows); ``rows`` are (title, text, status, needs attention)."""
    from .public_asset_catalog import CATALOG
    named = lambda pairs: [{'syntax': syntax, 'text': text} for syntax, text in pairs]
    content = clean({'title': title, 'reason': reason, 'look': look, 'steps': list(steps), 'lines': named(lines), 'also': named(also),
                     'rows': [dict(zip(('title', 'text', 'status', 'warn'), row)) for row in rows], 'footer': footer,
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


def steps_without_address(steps):
    return [step.replace(SITE, SITE_CLOSED) for step in steps]


def without_address(card):
    """The same notice for a service that may not send the address of the site: 网站 is then no command that helps."""
    content = card.content
    return _card(card['game'], {**content, 'steps': steps_without_address(content['steps']), 'lines': [line for line in content['lines'] if line['syntax'] != '网站']})


# --- the notices that several commands share

def unbound(scene):
    group = scene == 'group'
    return tip(None, '还没有绑定', '绑定以后才能查自己的数据', steps=('发 `网站` 拿到网址，登录后授权游戏', '在网站的账号页生成绑定码', f"回到{'这个群' if group else '这里'}发 `绑定 绑定码`"),
               also=WITHOUT_BINDING, footer='没有网站账号，要先向管理员要邀请。')


def _names(pairs):
    return '、'.join(f'{GAME_NAMES[game]}的{SOURCES[provider]}' for game, provider in pairs)


def renewal_steps(pairs):
    """How to authorize these (game, provider) again."""
    games = list(dict.fromkeys(game for game, _ in pairs))
    return (SITE, f'在账号页重新登录{_names(pairs)}', '回到这里发 ' + '、'.join(f'`刷新 {GAME_NAMES[game]}`' for game in games))


def expired(game, providers, since=''):
    return tip(game, '授权过期', f'数据停在 {since}' if since else '重新授权以前不能更新', look='expired', steps=renewal_steps([(game, provider) for provider in providers]),
               footer='以前的记录都还在，重新授权后继续更新。')


def needs_grant(game, providers, command, reason=''):
    """Nothing is authorized yet, or not the source this command reads."""
    sources = '或'.join(SOURCES[provider] for provider in providers)
    return tip(game, '还没有授权' if not reason else f'没有接入{sources}', reason or f'授权以后才能查{GAME_NAMES[game]}的数据',
               steps=(SITE, f'在账号页授权{GAME_NAMES[game]}的{sources}', f'回到这里发 `{command}`'))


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
