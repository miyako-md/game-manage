"""账号: every authorization with what it can be asked, whether it works, and how old its data is."""
from . import presentation as view
from .commands import GAME_NAMES, accepts
from .event_views import moment
from .overview import _when
from .tips import SOURCES, renewal_steps

GAME_SOURCES = {'wuthering_waves': ('kuro',), 'nte': ('tajiduo',), 'endfield': ('skland', 'hypergryph')}
# In the order they are named; a capability counts when a command answers it.
WORDS = {'stamina': '体力', 'roles': '角色', 'gacha': '抽卡', 'exploration': '探索', 'combat': '挑战', 'resources': '资源', 'progress': '成就', 'realestate': '房产', 'vehicles': '车辆', 'ship': '帝江号', 'honor': '奖章'}
ENDFIELD_WORDS = {**WORDS, 'stamina': '理智', 'roles': '干员', 'gacha': '寻访记录'}
# One reading of 森空岛 holds all of these.
SKLAND_ACCOUNT = ('stamina', 'roles', 'exploration', 'ship', 'honor')
GRANT = ('game_id', 'source', 'is_default', 'who', 'text', 'status', 'when', 'warn')
FIELDS = frozenset((*GRANT, 'grants', 'steps', 'reason', 'footer'))
FINE, EXPIRED, UNREADABLE, CANCELLED, FAILED, NONE = '正常', '授权过期', '凭据不可用', '已取消授权', '读取失败', '没有授权'
RENEW = frozenset((EXPIRED, UNREADABLE, CANCELLED))


def words(game, provider, capabilities):
    """What this authorization can be asked in QQ, from its real capabilities."""
    known = set(capabilities)
    if provider == 'skland' and 'account' in known:
        known |= set(SKLAND_ACCOUNT)
    if provider == 'kuro' and known:
        known.add('gacha')  # pulls are imported, not read with the grant
    if provider == 'hypergryph':
        known &= {'gacha'}
    names = ENDFIELD_WORDS if game == 'endfield' else WORDS
    return [word for capability, word in names.items() if capability in known and (capability == 'stamina' or accepts(capability, game))
            and not (capability == 'progress' and game != 'nte')]


def grant(game, provider, *, status, capabilities=(), account=None, read=None, default=False, now):
    """One row. ``account`` holds a nickname and level already shown by 我的; ``read`` is the time of the newest data."""
    account, stamp = view.obj(account), moment(read)
    who = ' '.join(part for part in (view.text(account['nickname'], 24) if account.get('nickname') else '', '' if account.get('level') is None else f"{account['level']} 级") if part)
    when = '还没有读取过' if stamp is None and status in (FINE, FAILED) else '' if stamp is None else \
        ('更新于 ' if status == FINE else '停在 ') + (f'{stamp:%H:%M}' if status == FINE and stamp.date() == now.astimezone(view.BEIJING).date() else _when(stamp, now).replace('今天 ', ''))
    return {'game_id': game, 'source': SOURCES[provider], 'is_default': default, 'who': who, 'text': '、'.join(words(game, provider, capabilities)), 'status': status, 'when': when,
            'warn': status != FINE}


def content(rows, providers, scene, here=()):
    """``rows`` are the grants there are, ``providers`` their (game, provider) in the same order.
    ``here``: the games that can be signed in to in this conversation."""
    due = list(dict.fromkeys(pair for pair, row in zip(providers, rows) if row['status'] in RENEW))
    count = sum(row['status'] in RENEW for row in rows)
    present = {row['game_id'] for row in rows}
    missing = [{'game_id': game, 'source': '、'.join(SOURCES[name] for name in names), 'is_default': False, 'who': '', 'text': '', 'status': NONE, 'when': f'发 登录 {GAME_NAMES[game]}' if game in here else '到网站的账号页授权', 'warn': False}
               for game, names in GAME_SOURCES.items() if game not in present]
    order = list(GAME_SOURCES)
    reason = '还没有授权' if not rows else f'{len(rows)} 个授权，' + (f'{count} 个要重新授权' if count else '有的读取失败' if any(row['status'] == FAILED for row in rows) else '都正常')
    return {'grants': sorted((*rows, *missing), key=lambda row: order.index(row['game_id'])), 'reason': reason, 'steps': list(renewal_steps(due, here)) if due else [],
            'footer': f"这个 QQ 在{'本群' if scene == 'group' else '私聊里'}已经绑定网站账号。" + ('旧数据还在，重新授权后继续更新。' if due else '')}


def clean(value):
    from .render_snapshot import _clean_text
    text = lambda item, limit: _clean_text(item)[:limit]
    return {'grants': [{'game_id': row['game_id'] if row['game_id'] in GAME_NAMES else None, 'source': text(row['source'], 24), 'is_default': row['is_default'] is True, 'who': text(row['who'], 40),
                        'text': text(row['text'], 80), 'status': text(row['status'], 12), 'when': text(row['when'], 40), 'warn': row['warn'] is True} for row in value['grants'][:32]],
            'reason': text(value['reason'], 40), 'steps': [text(step, 160) for step in value['steps'][:3]], 'footer': text(value['footer'], 80)}


def document(value):
    from .tips import _plain
    rows = [{'title': f"{GAME_NAMES[row['game_id']]} {row['source']}" + ('（默认）' if row['is_default'] else '') + ('，' if row['who'] else '') + row['who'],
             'fields': [view.field('状态', '，'.join(part for part in (row['status'], row['when']) if part)), *([view.field('能查', row['text'])] if row['text'] else [])]} for row in value['grants']]
    sections = [{'title': '授权', 'layout': 'rows', 'rows': rows}]
    if value['steps']:
        sections.append({'title': '重新授权', 'fields': [view.field(str(index), _plain(step)) for index, step in enumerate(value['steps'], 1)]})
    return view.document('status', 'all', '账号', subtitle=value['reason'], sections=sections, footer=value['footer'])
