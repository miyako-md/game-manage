"""抽卡: how far every pool is, and what came out of it.

The count of a pool follows overview.draw_facts, so 我的 and this picture never disagree. 异环 has two
sources: the community counts the pulls and lists every S, the imported ledger alone knows the pity.
They are shown side by side and never added up.
"""
from datetime import datetime
import re

from game_assistant.draw_decisions import rulebook
from . import overview
from . import presentation as view
from .commands import GAME_NAMES
from .draw_sheet import MOST_POOLS, SURE, TOP, WUWA_WEAPON_POOLS, clean, decimal, document, figure, picture, pool_name
from .event_views import moment
from .overview import POOLS

LARGE, SMALL = 3, 12
# The other cards keep the order of the approved pictures.
ORDER = {'wuthering_waves': ('limited', 'weapon', 'standard'), 'nte': ('limited', 'weapon', 'standard'), 'endfield': ('limited', 'standard', 'weapon')}
KNOWN = ('exact', 'manual', 'lower_bound')
VAGUE = re.compile(r'^角色/弧盘|fork_|^CHARACTER_|^char_', re.I)


def _count(value):
    return value if type(value) is int and value >= 0 else None


def _time(value):
    """Beijing time of a record; the ledgers write text, seconds or milliseconds. None when it is unknown."""
    if type(value) in (int, float) and value > 0:
        try:
            return datetime.fromtimestamp(value / 1000 if value >= 10**11 else value, view.BEIJING)
        except (ValueError, OverflowError, OSError):
            return None
    if isinstance(value, str) and re.fullmatch(r'\d{9,13}', value):
        return _time(int(value))
    return moment(value)


def _day(stamp, now):
    return '时间未知' if stamp is None else (f'{stamp.year}年' if stamp.year != now.astimezone(view.BEIJING).year else '') + f'{stamp.month}月{stamp.day}日'


def _stamp(value, now, *, dated=True):
    stamp = _time(value)
    if stamp is None:
        return ''
    return f'{stamp:%H:%M}' if not dated and stamp.date() == now.astimezone(view.BEIJING).date() else f'{_day(stamp, now)} {stamp:%H:%M}'


def _pool(name, kind=None, *, total=None, tops=None, average=None, rows=(), pity=None, hard=None, unknown=False, apart=False):
    """One pool as its source tells it. ``rows`` are its best rewards, newest first. ``apart``: only the second source has it."""
    return dict(name=name, kind=kind, total=_count(total), tops=_count(tops), average=average if type(average) in (int, float) and average > 0 else None,
                rows=list(rows), pity=pity, hard=hard, unknown=unknown, apart=apart)


def _row(name, stamp, count=None, *, least=False, item=False, identity=None, seen=None):
    name = str(name or '')
    return dict(name='名称未知' if not name or VAGUE.search(name) else name, time=stamp, count=count, least=least, item=item, identity=identity, seen=seen)


def _average(rows):
    """Like periodStats and poolPace: only what is counted exactly, a lower bound never."""
    exact = [row['count'] for row in rows if row['count'] and not row['least']]
    return sum(exact) / len(exact) if exact else None


def _kind(game, key):
    return next((kind for kind, (own, _) in POOLS[game].items() if own == key), None)


# --- what each source holds

def _wuwa(payload):
    types = {row.get('name'): row.get('resource_type') for row in view.rows(payload.get('gold'))}
    found = {str(pool.get('id')): view.rows(pool.get('events')) for pool in view.rows(view.obj(payload.get('analytics')).get('pools'))}
    pools = []
    def row(name, key, stamp, count, least=False, type_=None, identity=None):
        kind = type_ or types.get(name)
        return _row(name, _time(stamp), count, least=least, item=kind == '武器' if kind in ('角色', '武器') else key in WUWA_WEAPON_POOLS, identity=identity)
    for pool in view.rows(payload.get('pools')):
        key, kind = str(pool.get('pool')), _kind('wuthering_waves', str(pool.get('pool')))
        # Without the statistics only the names and times are known.
        rows = [row(event.get('name'), key, event.get('time'), _count(event.get('interval')) or _count(event.get('least')), not event.get('interval') and bool(event.get('least'))) for event in found.get(key, ())] \
            or [row(item.get('name'), key, item.get('time'), None) for item in view.rows(payload.get('gold')) if str(item.get('pool')) == key]
        name = pool_name('wuthering_waves', kind) if kind else str(pool.get('name') or '')
        pools.append(_pool(name, kind, total=pool.get('total'), tops=view.obj(pool.get('rarity_distribution')).get('5', 0 if pool.get('rarity_distribution') else None), average=_average(rows), rows=rows,
                           pity=pool, unknown=not name or name.startswith('未知卡池'), hard=None if key != '4' else rulebook('wuthering_waves')['standard']['hard']))
    if not payload.get('total'):
        # A third party's summary of five-stars has no single pulls: nothing in it tells the pity.
        groups = {}
        for item in view.rows(view.obj(payload.get('aggregates')).get('items')):
            if item.get('name') and item.get('kind') != 'current_count':
                groups.setdefault(str(item.get('pool')), []).append(row(item['name'], str(item.get('pool')), item.get('source_time'), _count(item.get('period_count')) or None, type_=item.get('resource_type'), identity=item.get('resource_id')))
        from game_assistant.wuwa_gacha import POOL_NAMES
        for key, rows in groups.items():
            kind = _kind('wuthering_waves', key)
            name = pool_name('wuthering_waves', kind) if kind else POOL_NAMES.get(key, '')
            pools.append(_pool(name or '没有归类的卡池', kind, tops=len(rows), rows=rows, unknown=not name))
    return pools


def _community(payload):
    pools = []
    for pool in view.rows(payload.get('pools')):
        name = str(pool.get('name') or '')
        kind = 'weapon' if '弧盘' in name else 'standard' if '常驻' in name else 'limited' if '限定' in name else None
        rows = [_row(item.get('name'), _time(item.get('obtained_at')), _count(item.get('pity')), item=str(item.get('item_id') or '').startswith('fork_') or kind == 'weapon', identity=item.get('item_id'))
                for item in view.rows(pool.get('details'))]
        pools.append(_pool(pool_name('nte', kind) if kind else name or '未命名卡池', kind, total=pool.get('total_draws'), tops=pool.get('s_count'), average=pool.get('average'), rows=rows, hard=_count(pool.get('guarantee')) or None))
    return pools


def _imported(payload):
    labels = {'Gashapon_MysteryBox': '神秘盲盒'}
    stats = {pool.get('id'): pool for pool in view.rows(view.obj(payload.get('analytics')).get('pools'))}
    pools = []
    for pool in view.rows(payload.get('pools')):
        key, kind = pool.get('pool_id'), _kind('nte', pool.get('pool_id'))
        events = view.rows(view.obj(stats.get(key)).get('events'))
        rows = [_row(event.get('name'), _time(event.get('time')), _count(event.get('interval')) or None, item=kind == 'weapon') for event in events]
        name = pool_name('nte', kind) if kind else labels.get(key, '')
        pools.append(_pool(name or '没有归类的卡池', kind, total=pool.get('total_pulls') if 'total_pulls' in pool else pool.get('total_records'), tops=len(rows) if key in stats and kind else None, average=_average(rows), rows=rows, pity=pool, unknown=not name))
    return pools


def _endfield(payload):
    pools, weapons = [], []
    for pool in view.rows(payload.get('pools')):
        weapon = pool.get('kind') == 'weapon' or str(pool.get('key')).startswith('weapon:')
        rows = [_row(item.get('name'), _time(item.get('obtained_at')), _count(item.get('pulls')) or None, least=item.get('status') != 'exact', item=weapon) for item in view.rows(pool.get('history'))]
        found = _pool(str(pool.get('label') or '没有归类的卡池'), 'weapon' if weapon else _kind('endfield', pool.get('key')), total=pool.get('total'), tops=pool.get('six_star'), average=_average(rows), rows=rows, pity=pool)
        (weapons if weapon else pools).append(found)
    if weapons:
        # Every 武器申领 counts for itself; the card tells the pity of the newest and the pulls of all.
        total = lambda key: sum(pool[key] for pool in weapons) if all(pool[key] is not None for pool in weapons) else None
        rows = [row for pool in weapons for row in pool['rows']]
        pools.append(_pool(pool_name('endfield', 'weapon'), 'weapon', total=total('total'), tops=total('tops'), average=_average(rows), rows=rows))
    return pools


# --- the picture

def _totals(pool, game, *, average=False):
    if pool is None:
        return ''
    parts = [f"共 {pool['total']} 抽" if pool['total'] is not None else '', f"{TOP[game]} {pool['tops']} 个" if pool['tops'] is not None else '',
             f"平均 {decimal(pool['average'])} 抽" if average and pool['average'] else '', '按导入的记录' if pool['apart'] else '']
    return '，'.join(part for part in parts if part)


def _state(facts):
    return facts['state'] if facts['state'] in KNOWN else 'unknown'


def _other_facts(game, pool):
    """The count of a pool the plan has no rule for, read like the others."""
    pity = view.obj(view.obj(pool['pity']).get('since_last_six' if game == 'endfield' else 'pity'))
    known = pity.get('status') in ('exact', 'lower_bound') and _count(pity.get('count')) is not None
    return {'state': pity['status'] if known else 'unknown', 'count': pity['count'] if known else None, 'hard': pool['hard']}


def _head_text(game, kind, facts, pool, source):
    name, sure = facts['pool'], SURE[game]
    each = '，每期重新算' if game == 'endfield' and kind == 'weapon' else ''
    if facts['state'] in ('exact', 'manual'):
        return f"{name}，{facts['left']} 抽内必出{sure}{each}" + ('。已垫抽数是手动填的' if facts['state'] == 'manual' else '')
    if facts['state'] == 'lower_bound':
        return f'{name}，更早的记录缺失，保底未知{each}'
    if facts['state'] == 'none':
        return f'{name}，' + ('只有五星汇总，没有逐抽记录' if source == 'summary' else '没有导入抽卡记录，保底未知' if pool is not None else '没有抽卡记录')
    return f'{name}，抽卡记录不完整，保底未知{each}'


def pull_content(game, now, *, ledger=None, community=None, plan=None, kind='limited'):
    """The picture of one game's pulls with ``kind`` at the top, or None when there is nothing at all to tell.

    ``ledger`` and ``community`` are the QueryResults the overview and the site read."""
    own, told = view.obj(ledger.payload if ledger is not None else None), view.obj(community.payload if community is not None else None)
    if game == 'nte':
        pools, imported = _community(told), _imported(own)
        shared = any(pool['total'] is not None or pool['rows'] or pool['tops'] is not None for pool in pools)
        if not shared:
            pools = imported
        else:
            # A pool only the ledger knows says so, and stays out of the community's list.
            pools += [{**pool, 'rows': [], 'apart': True} for pool in imported if pool['kind'] is None or all(pool['kind'] != other['kind'] for other in pools)]
    else:
        shared, pools = False, _wuwa(own) if game == 'wuthering_waves' else _endfield(own)
    pools = [pool for pool in pools if pool['total'] or pool['rows'] or pool['tops']]
    facts = {key: overview.draw_facts(game, ledger, plan, now, key) for key in POOLS[game]}
    if not pools and all(row['state'] not in KNOWN for row in facts.values()):
        return None
    by_kind = {pool['kind']: pool for pool in reversed(pools) if pool['kind']}
    source = 'summary' if game == 'wuthering_waves' and not own.get('total') and pools else ''
    head, found = facts[kind], by_kind.get(kind)
    figures = [figure(*row) for row in (('共抽', found['total'], '抽'), (TOP[game], found['tops'], '个'), ('平均出一个', decimal(found['average']) if found['average'] else None, '抽')) if row[1] is not None] if found else []

    others, missing = [], []
    for key in ORDER[game]:
        if key == kind:
            continue
        pool, fact = by_kind.get(key), facts[key]
        if pool is None and fact['state'] not in KNOWN:
            missing.append(pool_name(game, key))
            continue
        state = _state(fact)
        text = _totals(pool, game, average=state == 'unknown') or '没有抽卡记录'
        if game == 'endfield' and key == 'weapon':
            text = (f"{fact['pool']}，" if fact['pool'] != pool_name(game, key) else '') + f'每期重新算。{text}'
        others.append({'name': pool_name(game, key), 'state': state, 'count': fact['count'], 'hard': fact['hard'], 'text': text + ('。已垫抽数是手动填的' if state == 'manual' else '')})
    for pool in pools:
        if pool['kind'] is None and not pool['unknown']:
            fact = _other_facts(game, pool)
            others.append({'name': pool['name'], **fact, 'text': _totals(pool, game, average=fact['state'] == 'unknown')})

    hidden = len(others) - MOST_POOLS
    rules, everything = rulebook(game), []
    for pool in pools:
        hard = rules[pool['kind']]['hard'] if pool['kind'] else pool['hard']
        everything += [{**row, 'pool': pool['name'], 'hard': hard, 'kind': pool['kind']} for row in pool['rows']]
    everything.sort(key=lambda row: (row['time'] is None, -row['time'].timestamp() if row['time'] else 0))
    rows = []
    for index, row in enumerate(everything[:LARGE + SMALL]):
        when = _day(row['time'], now)
        rows.append({'name': row['name'], 'text': f"{row['pool']}，{when}", 'when': when, 'count': row['count'], 'least': bool(row['count'] and row['least']), 'hard': row['hard'],
                     **picture(game, row['name'], item=row['item'], identity=row['identity'], large=index < LARGE)})
    cut = len(everything) - len(rows)
    unlisted = sum(max(0, pool['tops'] - len(pool['rows'])) for pool in pools if pool['tops'] is not None and not pool['apart'])
    if game == 'endfield':
        # The record keeps the newest 50 of a pool, so what it leaves out is older.
        cut, unlisted = cut + unlisted, 0
    more = '，'.join(part for part in (f'更早的 {cut} 个没有列出' if cut else '', f'另有 {unlisted} 个没有明细' if unlisted else '') if part)
    art = next((picture(game, row['name'], item=False, identity=row['identity'])['art'] for row in everything if row['kind'] == 'limited' and not row['item'] and row['name'] != '名称未知'), '')
    notes = _notes(game, now, ledger, community, shared, own, source)
    if missing:
        notes.append(f"{'、'.join(missing)}没有抽卡记录。")
    if hidden > 0:
        notes.append(f'另有 {hidden} 个卡池没有列出。')
    lost = [pool for pool in pools if pool['unknown']]
    if lost:
        count = sum(pool['total'] or 0 for pool in lost)
        notes.append(f'另有 {count} 抽的卡池没有认出来，没有归类。' if count else f"另有 {sum(pool['tops'] or 0 for pool in lost)} 个{TOP[game]}的卡池没有认出来，没有归类。")
    notes.append(f'看资源够抽几次，发 `{GAME_NAMES[game]} 抽卡规划`')
    return clean('pulls', {'art': art, 'head': {'state': _state(head), 'count': head['count'], 'hard': head['hard'], 'text': _head_text(game, kind, head, found, source)}, 'figures': figures, 'pools': others,
                           'rows': rows, 'word': TOP[game], 'more': more, 'notes': notes})


def _notes(game, now, ledger, community, shared, own, source):
    if game == 'endfield':
        return _endfield_notes(now, ledger, own)
    if source:
        return ['按导入的五星汇总列出，抽数是汇总里写的。没有逐抽记录，算不出已垫多少抽。']
    pools = view.rows(own.get('pools'))
    read = ledger.fetched_at if ledger is not None else None
    if game == 'nte' and not read:
        read = max((stamp for pool in pools if isinstance(stamp := view.obj(pool.get('pity')).get('imported_at'), str) and stamp), default=None) or view.obj(own.get('analytics')).get('updated_at')
    when = _stamp(read, now)
    if not shared:
        return [f"按导入的抽卡记录计算{f'，导入于 {when}' if when else ''}，之后抽的没有算进去。"] if pools else ['没有抽卡记录，已垫抽数是在网站上手动填的。']
    told = _stamp(community.fetched_at, now, dated=False)
    failed = community.state not in ('ok', 'success')
    notes = ['S 级记录和总抽数来自塔吉多的统计' + (f"，{'停在' if failed else '更新于'} {told}" if told else '') + ('，最近一次读取失败。' if failed else '。')]
    notes.append(f"已垫抽数按导入的记录计算{f'，导入于 {when}' if when else ''}。" if pools else '没有导入抽卡记录，塔吉多不提供已垫多少抽。')
    return notes


def _endfield_notes(now, ledger, own):
    when = _stamp(ledger.fetched_at, now) if ledger is not None else ''
    pools = view.rows(own.get('pools'))
    if not pools:
        return ['没有寻访记录，已垫抽数是在网站上手动填的。']
    first = f'记录更新于 {when}。' if when else '没有可用的更新时间。'
    if ledger.state == 'auth_expired':
        first = f"授权已过期，记录停在 {when}。" if when else '授权已过期。'
    elif ledger.state == 'error':
        first = f'最近一次读取失败，记录停在 {when}。' if when else '最近一次读取失败。'
    notes = [first]
    failed = [('武器寻访' if str(row.get('key')).startswith('weapon:') else '') + f"“{row.get('label') or '没有名字的卡池'}”" for row in view.rows(own.get('errors'))]
    left = sum(_count(pool.get('unverified_records')) or 0 for pool in pools)
    parts = [f"{'、'.join(failed[:3])}{f'等 {len(failed)} 个卡池' if len(failed) > 3 else ''}这次没有读到" if failed else '', f'另有 {left} 条武器记录还没有读完' if left else '']
    if any(parts):
        notes.append('，'.join(part for part in parts if part) + '。')
    if own.get('complete') is False or any(pool.get('pending') is True for pool in pools):
        notes.append('还有记录没有同步完，实际抽数可能更多。')
    if gaps := sum(_count(pool.get('gaps')) or 0 for pool in pools):
        notes.append(f'记录中间有 {gaps} 处缺口。')
    if gifts := sum(_count(pool.get('gifts')) or 0 for pool in pools):
        notes.append(f'另有 {gifts} 份赠送的奖励没有算进去。')
    return notes


def _pity(state, count, hard):
    return '已垫未知' if state == 'unknown' else f"{'至少' if state == 'lower_bound' else ''}已垫 {count}{f' / {hard}' if hard and state != 'lower_bound' else ''} 抽"


def pull_document(game, content):
    head = content['head']
    pulls = lambda row: '抽数未知' if row['count'] is None else f"{'至少 ' if row['least'] else ''}{row['count']} 抽"
    sections = [{'title': '', 'fields': [view.field(row['label'], f"{row['value']} {row['unit']}") for row in content['figures']]},
                {'title': '其他卡池', 'fields': [view.field(pool['name'], f"{_pity(pool['state'], pool['count'], pool['hard'])}，{pool['text']}") for pool in content['pools']]},
                {'title': f"{content['word']}记录，从新到旧", 'fields': [view.field(row['name'], f"{pulls(row)}，{row['text']}") for row in content['rows']]}]
    notes = [*([content['more'] + '。'] if content['more'] else []), *content['notes']]
    card = document(game, '抽卡', {**content, 'notes': notes}, sections, kind='list')
    card['subtitle'] = view.text(f"{_pity(head['state'], head['count'], head['hard'])}，{head['text']}", 170)
    return card
