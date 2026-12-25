"""我的 and the picture of one game: one card of facts per game, and the same facts as text.

A card only holds what the picture shows, copied field by field. Unknown stays None: the picture and
the text say so instead of showing a zero.
"""
from datetime import datetime, time, timedelta
import math
import re

from game_assistant.accounts.models import QueryResult
from . import presentation as view
from .commands import GAME_NAMES
from .event_views import day, moment, normalized

# {kind: (its key in the ledger, its published name)}; 我的 shows the first one. The kinds are those of draw_odds.
# Every 武器申领 of 终末地 is a pool of its own, so its key is only the start of theirs.
POOLS = {
    'wuthering_waves': {'limited': ('1', '角色活动唤取'), 'weapon': ('2', '武器活动唤取'), 'standard': ('3', '常驻唤取')},
    'nte': {'limited': ('Lottery_LimitedCharacter', '限定角色棋盘'), 'weapon': ('Arc_MiracleBox', '弧盘研募'), 'standard': ('Lottery_Permanent', '常驻棋盘')},
    'endfield': {'limited': ('E_CharacterGachaPoolType_Special', '特许寻访'), 'weapon': ('weapon:', '武器申领'), 'standard': ('E_CharacterGachaPoolType_Standard', '基础寻访')},
}
RARITY = {'wuthering_waves': '五星', 'nte': 'S', 'endfield': '六星'}
WAR, MONUMENT, CRISIS = '战争回响', '影拓丰碑', '危机合约'
PERIODIC = re.compile(r'逆境深塔|冥歌海墟|终焉矩阵|电台等级|先约电台')
ROGUE = '千道门扉的异想'  # weekly; only the picture of the game has room for it
DRAW_STATES = frozenset(('exact', 'manual', 'lower_bound', 'unknown', 'none', 'no_access', 'failed'))
# Never authorized or no longer; ``here`` where 登录 works in this conversation for that game.
MISSING_REASONS = {'none': '还没有授权，请到网站授权', 'inactive': '已失效，请到网站重新授权', 'here': '还没有授权，发「登录 {}」', 'here_again': '已失效，发「登录 {}」重新登录'}
MAX_ITEMS = 40
NEAR = 6  # activities in the picture of one game
OLDER = timedelta(hours=1)
STAMINA = ('schema_version', 'current', 'maximum', 'expected_full_at', 'city_current', 'city_maximum', 'daily_activity', 'weekly_remaining')
ITEM = ('id', 'name', 'cur', 'total', 'refresh_at')
WAR_FIELDS = ('name', 'stars', 'start_at', 'end_at', 'end_estimated')
MONUMENT_FIELDS = ('name', 'passed', 'total', 'end_at')
DRAW = ('state', 'pool', 'rarity', 'count', 'hard', 'left', 'as_of', 'available', 'uncertain')
ENVELOPE = ('payload', 'fetched_at', 'state', 'complete', 'stale')
CARD = ('game_id', 'account', 'stamina', 'progress', 'challenge', 'monument', 'crisis', 'draw', 'draws', 'portrait_url')
FIELDS = frozenset((*CARD, *ENVELOPE, *STAMINA, *ITEM, *WAR_FIELDS, *MONUMENT_FIELDS, *DRAW, 'highest', 'nickname', 'level', 'items', 'cards', 'missing', 'reason', 'shown'))


def _value(value):
    if isinstance(value, str):
        from .render_snapshot import _clean_text
        return _clean_text(value)[:40].strip() or None
    if type(value) is bool or type(value) is int or type(value) is float and math.isfinite(value):
        return value
    return None


def _pick(value, fields):
    value = view.obj(value)
    return {key: _value(value[key]) for key in fields if key in value}


def _items(value):
    return [_pick(item, ITEM) for item in view.rows(value)[:MAX_ITEMS]]


def _envelope(value, payload):
    source = value['payload']
    return {**{key: value.get(key) if key in ('complete', 'stale') else _value(value.get(key)) for key in ENVELOPE[1:]},
            'payload': None if source is None else payload(source)}


def clean_card(card):
    """The card with known fields only. Cleaning a clean card changes nothing, which is how a snapshot is checked."""
    from .assets import safe_public_url
    output = {'game_id': card['game_id'] if card.get('game_id') in GAME_NAMES else None}
    shapes = {'account': lambda value: _pick(value, ('nickname', 'level')), 'stamina': lambda value: _pick(value, STAMINA),
              'progress': lambda value: _items(value) if isinstance(value, list) else {'schema_version': 1, 'items': _items(view.obj(value).get('items'))},
              'challenge': lambda value: _pick(value, WAR_FIELDS), 'monument': lambda value: _pick(value, MONUMENT_FIELDS),
              'crisis': lambda value: _pick(value, ('highest',))}
    for key, shape in shapes.items():
        if isinstance(card.get(key), dict) and 'payload' in card[key]:
            output[key] = _envelope(card[key], shape)
    def draw(value):
        value = _pick(value, DRAW)
        return value if value.get('state') in DRAW_STATES else {**value, 'state': 'unknown'}
    output['draw'] = draw(card.get('draw'))
    if 'draws' in card:
        output['draws'] = [draw(value) for value in view.rows(card['draws'])[:len(POOLS['nte'])]]
    if card.get('portrait_url'):
        output['portrait_url'] = safe_public_url(card['portrait_url'])
    return output


def clean_missing(rows):
    return [{'game_id': row['game_id'], 'reason': row['reason']} for row in rows if row['game_id'] in GAME_NAMES and row['reason'] in MISSING_REASONS]


# --- one game's facts

def _running(report, now):
    """The newest record that is running, else the newest one."""
    if not report['available'] or not report['records']:
        return None
    def running(record):
        start, end = moment(record.get('start_at')), moment(record.get('end_at'))
        return (start is None or start <= now) and (end is None or end > now)
    newest = sorted(report['records'], key=lambda record: str(record.get('start_at') or ''), reverse=True)
    return dict(next(filter(running, newest), newest[0]))


def monument_record(report, now):
    """How many stages of the running 影拓丰碑 are cleared; None for a number with an unread stage."""
    record = _running(report, now)
    stages = [stage for group in view.rows(record.get('groups')) for stage in view.rows(group.get('stages'))] if record else []
    if not stages:
        return None
    known = all(type(stage.get('passed')) is bool for stage in stages)
    return {'name': record.get('name'), 'passed': sum(stage['passed'] for stage in stages) if known else None, 'total': len(stages), 'end_at': record.get('end_at')}


def war_record(report, events, now):
    """The running season of 战争回响. Its end comes from the record, else from the published activity of the same name."""
    record = _running(report, now)
    if record is None:
        return None
    record['end_estimated'] = False
    name = record.get('name')
    if not record.get('end_at') and isinstance(name, str) and name:
        for item in normalized(events):
            end = moment(item.get('end_at'))
            if str(item['display_title']).startswith(WAR) and name in item['display_title'] and end and end > now:
                record.update(end_at=end.isoformat(), end_estimated=bool(item.get('end_estimated')))
                break
    return record


def _wuwa_count(payload, pool):
    """The pity of a pool whose only gap is that no rule was set for it by hand: the published rule serves as well.

    Follows ArchiveMixin.enhance_read, which leaves the count out in that case."""
    if view.obj(pool.get('pity')).get('missing_requirements') != ['pool_reset_sharing_rule']:
        return None, 'unknown'
    drawn = [item for item in view.rows(payload.get('items')) if item.get('pool') == pool['pool']]
    segments = [item for item in view.rows(view.obj(payload.get('coverage')).get('segments'))
                if item.get('pool') == pool['pool'] and drawn and drawn[0].get('draw_id') in item['draw_ids']]
    if not segments:
        return None, 'unknown'
    known = frozenset(max(segments, key=lambda item: item['imported_at'])['draw_ids'])
    drawn, count = [item for item in drawn if item.get('draw_id') in known], 0
    for item in drawn:
        same = {other['rarity'] == '5' for other in drawn if other['time'] == item['time']}
        if len(same) > 1 or item['rarity'] not in ('3', '4', '5') or item.get('count') not in (None, 1, '1'):
            return None, 'unknown'
        if item['rarity'] == '5':
            return count, 'exact'
        count += 1
    return count, 'lower_bound'


def _pool(game, kind, payload):
    """The ledger's row for one kind of pool. Of the 武器申领, the one that was drawn last."""
    key, rows = POOLS[game][kind][0], view.rows(payload.get('pools'))
    if key.endswith(':'):
        return max((row for row in rows if str(row.get('key')).startswith(key)), key=lambda row: _instant(row.get('newest_at')) or 0, default=None)
    return next((row for row in rows if key in (row.get('pool'), row.get('pool_id'), row.get('key'))), None)


def _instant(value):
    """Milliseconds of a time in a ledger: seconds, milliseconds or text; None when it is unknown."""
    if type(value) in (int, float) and math.isfinite(value) and value > 0:
        return value if value >= 10**11 else value * 1000
    stamp = moment(value)
    return None if stamp is None else stamp.timestamp() * 1000


def _drawn_since(payload, found, calibrated):
    """Whether the pool has pulls that a number entered at ``calibrated`` cannot include. An unknown time cannot prove it does."""
    if found is None:
        return False
    times = [view.obj(found.get('pity')).get('latest_record_at'), found.get('newest_at'),
             *(item.get('time') for item in view.rows(payload.get('items')) if item.get('pool') == found.get('pool'))]
    newest = max((stamp for value in times if (stamp := _instant(value)) is not None), default=None)
    return newest is None or type(calibrated) is not int or newest > calibrated


def draw_facts(game, ledger, plan, now, kind='limited', *, access=True, failed=False):
    """How far a pool is from its guarantee, and how many pulls the saved plan can pay for."""
    from game_assistant.draw_decisions import rulebook
    from game_assistant.draw_plans import summarize_plan
    rule = rulebook(game)[kind]
    facts = dict(state='none', pool=POOLS[game][kind][1], rarity=RARITY[game], count=None, hard=rule['hard'], left=None, as_of=None, available=None, uncertain=False)
    if not access:
        return {**facts, 'state': 'no_access'}
    payload, found = {}, None
    if failed:
        facts['state'] = 'failed'
    elif ledger is not None:
        payload = view.obj(ledger.payload)
        found = _pool(game, kind, payload)
        if found is not None:
            pity = view.obj(found.get('since_last_six') if game == 'endfield' else found.get('pity'))
            count, state = pity.get('count'), pity.get('status')
            if game == 'wuthering_waves' and count is None:
                count, state = _wuwa_count(payload, found)
            known = type(count) is int and state in ('exact', 'lower_bound') and (state == 'lower_bound' or count < facts['hard'])
            facts.update(state=state if known else 'unknown', count=count if known else None,
                         as_of=(found.get('last_sync_at') if game == 'endfield' else pity.get('imported_at')) or ledger.fetched_at)
            if game == 'endfield' and kind == 'weapon' and isinstance(found.get('label'), str) and found['label'].strip():
                facts['pool'] = found['label'].strip()
    if plan is not None:
        pity = view.obj(view.obj(plan.get('pity')).get(kind)).get('pity')
        if facts['state'] != 'exact' and type(pity) is int and 0 <= pity < facts['hard'] and not _drawn_since(payload, found, plan.get('calibratedAt')):
            # Entered by hand on the site. A complete ledger is better, an incomplete one is not, unless it has newer pulls.
            facts.update(state='manual', count=pity, as_of=None)
        summary = summarize_plan(game, plan, int(now.timestamp() * 1000))
        available, uncertain = summary['available'][kind], summary['uncertainPools'][kind]
        if available or not uncertain:
            facts.update(available=available, uncertain=uncertain)
    if facts['state'] in ('exact', 'manual'):
        # Pulls that come in tens reach the guarantee at the end of a ten.
        facts['left'] = facts['hard'] - facts['count'] // rule['step'] * rule['step']
    return facts


# --- events

def boundary(row, side):
    """(moment, whether the time of day is known), read like calendar-sheet.js."""
    value = row.get(side + '_at')
    only_day = row.get(side + '_precision') == 'day' or isinstance(value, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', value)
    exact = None if only_day else moment(value)
    if exact is not None:
        return exact, True
    date = day(row.get(side + '_date') or (value if only_day else None))
    return (None if date is None else datetime.combine(date, time.max if side == 'end' else time(), view.BEIJING)), False


def near_events(rows, now):
    """The activity that starts next, then the one of each game that ends first, by date: (game, side, moment, row)."""
    coming, ending = [], {}
    for game, entries in rows.items():
        for row in entries or []:
            start, end = boundary(row, 'start')[0], boundary(row, 'end')[0]
            if start is not None and end is not None and end <= start:
                end = None
            if start is not None and start > now:
                coming.append((game, 'start', start, row))
            elif end is not None and end > now and (game not in ending or end < ending[game][2]):
                ending[game] = (game, 'end', end, row)
    return sorted(coming, key=lambda item: item[2])[:1] + sorted(ending.values(), key=lambda item: item[2])


def first_ends(rows, now):
    """[(game, side, moment, row)]: the running activities that end first. One that is listed twice counts once."""
    found, seen = [], set()
    for game, entries in rows.items():
        for row in entries or []:
            start, end = boundary(row, 'start')[0], boundary(row, 'end')[0]
            if end is None or end <= now or start is not None and (start > now or end <= start) or (key := (row.get('name'), start, end)) in seen:
                continue
            seen.add(key)
            found.append((game, 'end', end, row))
    return sorted(found, key=lambda item: item[2])[:NEAR]


# --- text

def _when(stamp, now, *, clock=True):
    days = (stamp.astimezone(view.BEIJING).date() - now.astimezone(view.BEIJING).date()).days
    stamp = stamp.astimezone(view.BEIJING)
    return {-1: '昨天', 0: '今天', 1: '明天'}.get(days, f'{stamp.month}月{stamp.day}日') + (stamp.strftime(' %H:%M') if clock else '')


def _amount(value, maximum):
    return f"{'未知' if value is None else value} / {'未知' if maximum is None else maximum}"


def _reset_since(fetched, now, *, hour=4):
    """Whether the daily 04:00 has passed since this reading."""
    read = moment(fetched)
    shift = timedelta(hours=hour)
    return read is None or (read - shift).date() < (now.astimezone(view.BEIJING) - shift).date()


def _week_over(fetched, now):
    """Whether a Monday 04:00 has passed since this reading: the weekly count starts again then."""
    read, shift = moment(fetched), timedelta(hours=4)
    monday = lambda stamp: (stamp - shift).date() - timedelta(days=(stamp - shift).weekday())
    return read is None or monday(read) < monday(now.astimezone(view.BEIJING))


def _failed(envelope):
    return envelope['state'] not in ('ok', 'success')


def _todo_text(card, now, *, full=False):
    fields = []
    def add(name, current, total, *, old, left=''):
        if current is None or not total:
            return
        text = '待更新' if old else '已完成' if current >= total else f'还剩 {total - current} 次' if left == '次' else f'还差 {total - current} 项' if left else f'{current} / {total}'
        fields.append(view.field(name, text))
    stamina, progress = card.get('stamina'), card.get('progress')
    if card['game_id'] == 'nte' and stamina and stamina['payload']:
        data, failed = stamina['payload'], _failed(stamina)
        add('日常活跃', data.get('daily_activity'), 100, old=failed or _reset_since(stamina['fetched_at'], now))
        if data.get('weekly_remaining') is not None:
            fields.append(view.field('周本', '待更新' if failed or _week_over(stamina['fetched_at'], now) else f"还剩 {data['weekly_remaining']} 次" if data['weekly_remaining'] else '已完成'))
        if data.get('city_current') is not None:
            fields.append(view.field('都市活力', '待更新' if failed else _amount(data['city_current'], data.get('city_maximum'))))
    elif progress and progress['payload']:
        payload, failed = progress['payload'], _failed(progress)
        items = payload if isinstance(payload, list) else payload['items']
        for item in sorted(items, key=lambda item: 2 if item.get('name') == '结晶单质' else (item.get('name') or '').startswith('战歌重奏')):
            name, reset = item.get('name') or '', moment(item.get('refresh_at'))
            old = progress['state'] == 'auth_expired' or (reset <= now if reset is not None else failed)
            if card['game_id'] == 'endfield' and item.get('id') in ('daily', 'weekly'):
                daily = item['id'] == 'daily'
                add(name, item.get('cur'), item.get('total'), old=failed or daily and _reset_since(progress['fetched_at'], now), left='' if daily else '项')
            elif card['game_id'] == 'wuthering_waves' and name == '活跃度':
                add(name, item.get('cur'), item.get('total'), old=old)
            elif card['game_id'] == 'wuthering_waves' and name.startswith('战歌重奏'):
                add('战歌重奏', item.get('cur'), item.get('total'), old=old or reset is None and _week_over(progress['fetched_at'], now), left='次')
            elif full and card['game_id'] == 'wuthering_waves' and name == '结晶单质':
                fields.append(view.field(name, '待更新' if failed else _amount(item.get('cur'), item.get('total'))))
    return fields


def _stamina_text(card, now):
    stamina = card.get('stamina')
    if stamina is None:
        return '没有接入森空岛，看不到理智'
    data = stamina['payload'] or {}
    current, maximum = data.get('current'), data.get('maximum')
    if current is None or maximum is None:
        return '授权已过期，需要重新授权' if stamina['state'] == 'auth_expired' else '还没有体力数据'
    text, read, full = _amount(current, maximum), moment(stamina['fetched_at']), moment(data.get('expected_full_at'))
    if stamina['state'] == 'auth_expired':
        return text + '，授权已过期，需要重新授权'
    if _failed(stamina):
        return text + (f'，{_when(read, now)} 的数据，待更新' if read else '，上次的数据，待更新')
    if current >= maximum:
        return text + '，已满'
    if full is None:
        return text + '，回满时间未提供'
    return text + (f'，{_when(full, now)} 回满' if full > now else f'，预计 {_when(full, now)} 已满，待确认')


def _progress_text(cards, now, *, full=False):
    rows = []
    def add(game, name, amount, end, verb, *, estimated=False):
        about = '约 ' if estimated else ''
        note = f"{'来源没有提供' if full else ''}{verb}时间{'' if full else '未提供'}" if end is None else '已重置，等待更新' if end <= now else f"{about}{_when(end, now, clock=False)} {verb}"
        last = datetime.max.replace(tzinfo=view.BEIJING)
        # Like the picture: what runs for weeks by its end, then the weekly one.
        rows.append((last if end is None or name == ROGUE else end, view.field(name if full else f'{GAME_NAMES[game]} {name}', note if end is not None and end <= now else f'{amount}，{note}')))
    for card in cards:
        progress, war = card.get('progress'), card.get('challenge')
        if card['game_id'] == 'wuthering_waves' and progress and isinstance(progress['payload'], list):
            for item in progress['payload']:
                name, total = item.get('name') or '', item.get('total')
                if (PERIODIC.search(name) or full and name == ROGUE) and item.get('cur') is not None and (total or item['cur']):
                    add(card['game_id'], '冥歌海墟' if name.startswith('冥歌海墟') else name.replace('·', ' '), _amount(item['cur'], total) if total else str(item['cur']),
                        moment(item.get('refresh_at')), '结束' if '电台' in name else '重置')
        if war and war['payload']:
            data = war['payload']
            add(card['game_id'], WAR, '星数未知' if data.get('stars') is None else f"{data['stars']} 星", moment(data.get('end_at')), '结束', estimated=data.get('end_estimated'))
        if full and card.get('monument') and card['monument']['payload']:
            data = card['monument']['payload']
            add(card['game_id'], MONUMENT, _amount(data.get('passed'), data.get('total')) + ' 关', moment(data.get('end_at')), '结束')
        if full and card.get('crisis') and view.obj(card['crisis']['payload']).get('highest') is not None:
            rows.append((datetime.max.replace(tzinfo=view.BEIJING), view.field(CRISIS, f"历史最高 {card['crisis']['payload']['highest']}")))
    return [field for _, field in sorted(rows, key=lambda row: row[0])]


def draw_text(facts, *, full=False):
    state, count, rarity = facts['state'], facts['count'], ' S' if facts['rarity'] == 'S' else facts['rarity']
    if state == 'no_access':
        return '没有接入鹰角通行证，看不到寻访记录'
    text = {'exact': f"已垫 {count} 抽，{facts['left']} 抽内必出{rarity}", 'manual': f"已垫 {count} 抽（手动填写），{facts['left']} 抽内必出{rarity}",
            'lower_bound': f'至少已垫 {count} 抽，更早的记录缺失，保底未知', 'unknown': '抽卡记录不完整，保底未知', 'failed': '抽卡记录读取失败', 'none': '没有记录，导入抽卡记录后显示' if full else '没有逐抽记录'}[state]
    if facts['available'] is not None:
        text += f"，现有资源{'至少' if facts['uncertain'] else ''}够抽 {facts['available']} 次"
    return text


def _source_text(events):
    fields = []
    unread = [GAME_NAMES[game] for game, snapshot in events.items() if snapshot.payload is None]
    old = [GAME_NAMES[game] for game, snapshot in events.items() if snapshot.payload is not None and (getattr(snapshot, 'stale', None) if type(getattr(snapshot, 'stale', None)) is bool else _stale(snapshot))]
    if unread:
        fields.append(view.field('没有活动数据', '、'.join(unread)))
    if old:
        fields.append(view.field('活动数据已过期', '、'.join(old)))
    return fields


def overview_document(cards, missing, events, picked, now):
    """The text that stands in for the picture, in the picture's order."""
    # Like the picture: a reading much older than the newest says so itself, the footer speaks for the rest.
    times = {card['game_id']: read for card in cards if card.get('stamina') and not _failed(card['stamina']) and (read := moment(card['stamina']['fetched_at']))}
    late = {game: read for game, read in times.items() if max(times.values()) - read > OLDER}
    rows = []
    for card in cards:
        account = view.obj(view.obj(card.get('account')).get('payload'))
        who = ' '.join(part for part in (account.get('nickname') or '', '' if account.get('level') is None else f"{account['level']} 级") if part)
        rows.append({'title': GAME_NAMES[card['game_id']], 'subtitle': who, 'fields': [view.field('体力', _stamina_text(card, now)), *_todo_text(card, now),
                     *([view.field('体力更新于', _when(late[card['game_id']], now))] if card['game_id'] in late else [])]})
    for row in missing:
        rows.append({'title': GAME_NAMES[row['game_id']], 'fields': [view.field('授权', MISSING_REASONS[row['reason']].format(GAME_NAMES[row['game_id']]))]})
    sections = [{'title': '体力和待办', 'layout': 'rows', 'rows': rows}]
    if progress := _progress_text(cards, now):
        sections.append({'title': '本期进度', 'layout': 'rows', 'fields': progress})
    fields = []
    for game, side, stamp, row in picked:
        about = '约 ' if row.get('end_estimated' if side == 'end' else 'start_estimated') or side == 'end' and row.get('end_precision') == 'estimated' else ''
        fields.append(view.field(GAME_NAMES[game], f"{view.text(row.get('name'), 40)}，{about}{_when(stamp, now, clock=boundary(row, side)[1])} {'截止' if side == 'end' else '开始'}"))
    fields += _source_text(events)
    sections.append({'title': '近期活动', 'layout': 'rows', 'fields': fields or [view.field('活动', '没有进行中或即将开始的活动')]})
    sections.append({'title': '抽卡', 'layout': 'rows', 'fields': [view.field(f"{GAME_NAMES[card['game_id']]} {card['draw']['pool']}", draw_text(card['draw'])) for card in cards]})
    fresh = [read for game, read in times.items() if game not in late]
    return view.document('overview', 'all', '我的', sections=sections, footer='数据更新于 ' + _when(min(fresh), now) if fresh else '没有可用的更新时间')


def summary_document(card, events, picked, now):
    """The picture of one game as text."""
    game, sections = card['game_id'], []
    word = '理智' if game == 'endfield' else '体力'
    account = view.obj(view.obj(card.get('account')).get('payload'))
    who = ' '.join(part for part in (account.get('nickname') or '', '' if account.get('level') is None else f"{account['level']} 级") if part)
    sections.append({'title': word + '和待办', 'layout': 'rows', 'rows': [{'title': who or GAME_NAMES[game], 'fields': [view.field(word, _stamina_text(card, now).replace('体力', word)), *_todo_text(card, now, full=True)]}]})
    if progress := _progress_text([card], now, full=True):
        sections.append({'title': '本期进度', 'layout': 'rows', 'fields': progress})
    fields = []
    for _, _, stamp, row in picked:
        about = '约 ' if row.get('end_estimated') or row.get('end_precision') == 'estimated' else ''
        fields.append(view.field(view.text(row.get('name'), 32), f"{about}{_when(stamp, now, clock=boundary(row, 'end')[1])} 截止"))
    fields += _source_text(events)
    sections.append({'title': '最先截止的活动', 'layout': 'rows', 'fields': fields or [view.field('活动', '没有写明截止时间的活动')]})
    sections.append({'title': '抽卡', 'layout': 'rows', 'fields': [view.field(draw['pool'], draw_text(draw, full=True)) for draw in card['draws']]})
    read = moment(card['stamina']['fetched_at']) if card.get('stamina') else None
    return view.document('summary', game, GAME_NAMES[game], sections=sections, footer=('数据停在 ' if _failed(card['stamina']) else '数据更新于 ') + _when(read, now) if read else '没有可用的更新时间')


def _stale(snapshot):
    return snapshot.state not in ('ok', 'success')


def challenge_result(report, record):
    """One record of a challenge with the time and state of its report."""
    return QueryResult(record, report['fetched_at'], 'error' if report['stale'] else 'ok', None)
