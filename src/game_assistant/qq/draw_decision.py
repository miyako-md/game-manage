"""抽卡规划 and 试抽. Every number comes from the website's draw model (draw_decisions, draw_odds)."""
from datetime import datetime
import re

from game_assistant import draw_odds
from game_assistant.draw_decisions import budget, decide
from . import presentation as view
from . import tips
from .commands import GAME_NAMES
from .draw_sheet import SURE, TOP, clean, document, figure, figure_text, names_of, percent, percent_text, picture, pool_name, shorten, topic
from .overview import POOLS

SHOWN = 5
TRIAL_PULLS = 60  # without a plan and a number; every pool can be drawn this often
# After a Latin letter.
SPACE = {'wuthering_waves': '', 'nte': ' ', 'endfield': ''}
CURRENCY = {'wuthering_waves': '星声', 'nte': '环石', 'endfield': '嵌晶玉'}
TICKETS = {'wuthering_waves': {'limited': '张浮金波纹', 'standard': '张唤声涡纹', 'weapon': '张铸潮波纹', 'moon': '月相'},
           'nte': {'limited': '个质实骰子', 'standard': '个捏造骰子', 'weapon': '个三重钥匙'}, 'endfield': {'limited': '张特许寻访凭证', 'standard': '张常驻寻访凭证', 'weapon': '武库配额'}}
SHARED = {'wuthering_waves': '星声三个卡池共用，在一个池里抽了，其他池就会变少。', 'nte': '环石三个卡池共用，在一个池里抽了，其他池就会变少。',
          'endfield': '特许寻访和基础寻访共用嵌晶玉，武器申领用武库配额，单独算。'}
# What the rules of a pool mean for the chart; the full ones are in docs/p4-b-rules.md.
RULES = {
    'wuthering_waves': {'limited': '五星有一半可能不是当期角色，下一个五星必定是。', 'weapon': '武器活动唤取的五星必定是当期武器。', 'standard': '常驻唤取只算出五星的概率，抽不了指定的角色。'},
    'nte': {'limited': '限定角色棋盘的 S 必定是当期角色。', 'weapon': '弧盘研募每次抽 10 次，S 有四分之一是当期弧盘。换期以后已垫抽数继续算。', 'standard': '常驻棋盘只算出 S 的概率，抽不了指定的角色。'},
    'endfield': {'limited': '六星有一半可能不是当期干员。必定抽到只有一次，每期重新算。', 'weapon': '武器申领每次抽 10 次，六星有四分之一是当期武器。必定抽到只有一次，每期重新算。', 'standard': '基础寻访只算出六星的概率，抽不了指定的干员。'},
}
BASIS = {'wuthering_waves': '第 66 抽起概率越来越高，按玩家统计估算，官方没有公布具体数值。', 'nte': '概率按公开整理的规则估算，没有计入棋盘的额外奖励和新手福利。', 'endfield': '概率按公开整理的规则估算，没有计入赠送的寻访。'}
UNCALIBRATED = '你还没有填已垫抽数。垫过的话，实际概率更高。'


def _odds(value):
    prefix, number = percent(value)
    return dict(prefix=prefix, value=number)


def _when(milliseconds):
    return datetime.fromtimestamp(milliseconds / 1000, view.BEIJING)


def _date(stamp, now):
    year = f'{stamp.year}年' if stamp.year != now.astimezone(view.BEIJING).year and abs((stamp - now).days) > 180 else ''
    return f'{year}{stamp.month}月{stamp.day}日'


def _deadline(milliseconds, now):
    """(1月14日 11:59 截止, 还有 21 天)"""
    stamp = _when(milliseconds)
    days = (stamp.date() - now.astimezone(view.BEIJING).date()).days
    if days < 2:
        return f"{('今天', '明天')[max(0, days)]} {stamp:%H:%M} 截止", ''
    return f'{_date(stamp, now)} {stamp:%H:%M} 截止', f'还有 {days} 天'


def target_name(value):
    """A name is what the user typed: plain words, never markup for a chat."""
    name = ''.join(char for char in view.text(value) if char.isprintable())
    return ' '.join(re.sub(r'[][<>@&`]', ' ', name).split()) or '没有名字的目标'


def _wanted(game, kind):
    """What the probability of a pool is about: the current one, or any best reward of a standing pool."""
    return f'出{SURE[game]}' if kind == 'standard' else f'抽到当期{SURE[game]}'


def _start(state, reset=False):
    return f"从已垫 {state['pity']} 抽算起" if state.get('pity') and not reset else '从 0 抽算起'


def _chart(game, plan, kind, pulls, goal, *, calibrated):
    """At most five bars: the usual numbers, what the plan can pay for (or was asked), and where it is certain."""
    state = ((plan or {}).get('pity') or {}).get(kind, {})
    step = draw_odds.rules(game, kind)['step']
    count = lambda pulls: draw_odds.analyze(game, kind, state, pulls)
    base = count(0)
    sure = base['remaining'] if kind == 'standard' else base['targetRemaining']
    usual = [40, 80, 120] if sure is not None else [40, 80, 120, 160]
    bars = {number for number in usual if (sure is None or number <= sure) and (not pulls or abs(number - pulls) >= 10)} | ({pulls} if pulls else set()) | ({sure} if sure is not None else set())
    rows = []
    for number in sorted(bars):
        value = count(number)['probability']
        rows.append({'pulls': number, **_odds(value), 'height': max(4, round(value * 210)), 'hot': number == pulls})
    name = None if goal is None or kind == 'standard' else goal
    notes = ([] if calibrated else [UNCALIBRATED])
    # The approved picture says either that the count is missing or what the rule is; a pool of ten or without a limit needs both.
    if calibrated or step == 10 or kind == 'standard':
        notes.append(RULES[game][kind])
    if sure is None:
        notes.append('这一期已经抽到过当期的，没有必定抽到的抽数。')
    return {'title': f"抽多少次能{f'抽到{shorten(name, 8)}' if name else _wanted(game, kind)}", 'start': _start(state), 'bars': rows, 'notes': notes}


def _advice(game, row, *, noted):
    if row['pool'] == 'standard':
        sure, lead = row['remaining'], f'必定出{SURE[game]}{SPACE[game]}要'
    else:
        sure, lead = row['targetRemaining'], '必定抽到要'
    if sure is None:
        text = '这一期已经抽到过，没有必定抽到的抽数'
    else:
        gap = max(0, sure - row['projected'])
        text = f'{lead} {sure} 抽，' + (f'还差 {gap} 抽' if gap else '够了')
    if row['pool'] == 'standard':
        text += '，抽不了指定的角色'
    if row['reset']:
        text += '。按前面的目标抽到以后，从 0 抽算起'
    elif not row['calibrated'] and not noted:
        text += '。没有填已垫抽数，按 0 算'
    return text


def _income(game, plan, targets, now_ms):
    """What the plan expects before the last deadline, as far as it counts."""
    last = max((row['deadline'] for row in targets), default=0)
    rows = [row for row in plan['income'] if now_ms < row['at'] <= last and (row['resource'] != 'moon' or plan['useMoon'])]
    if not rows:
        return ''
    if len(rows) > 1:
        return f'，算上了截止前会到账的 {len(rows)} 笔资源'
    row, stamp = rows[0], _when(rows[0]['at'])
    return f"，算上了 {stamp.month}月{stamp.day}日 的 {row['amount']} {CURRENCY[game] if row['resource'] == 'currency' else TICKETS[game][row['resource']]}"


def plan_content(game, plan, now, *, pool=None, pulls=None):
    """The picture of the plan; without a saved plan only the odds of the pool that was asked for."""
    now_ms = int(now.timestamp() * 1000)
    result = decide(game, plan, now_ms, pool=pool, pulls=pulls)
    targets, kind, states = result['targets'], result['pool'], (plan or {}).get('pity') or {}
    first = targets[0] if targets else None
    goal = next((row for row in targets if row['pool'] == kind), None)
    odds = _chart(game, plan, kind, result['pulls'], target_name(goal['name']) if goal else None, calibrated=kind in states)
    known, content = names_of(game), {'art': '', 'figures': [], 'shared': '', 'ranked': len(targets) > 1, 'targets': [], 'more': '', 'odds': odds, 'notes': []}
    if plan is None:
        content['hero'] = topic(_wanted(game, kind), text=f"{pool_name(game, kind)}，抽 {result['pulls']} 次，{_start({}).removesuffix('算起')}开始算", unit='%', **_odds(result['selected']['probability']))
        content['notes'] = [BASIS[game], '在网站上填了资源和目标，还能看够抽几次。', f'随机抽一次试试，发 `{GAME_NAMES[game]} 试抽 60`']
        return clean('plan', content)

    available, uncertain, _ = budget(game, plan, now_ms)
    content['figures'] = [figure(pool_name(game, key), available[key], '次', '至少' if uncertain[key] else '') for key in POOLS[game]]
    content['shared'] = SHARED[game] + ('写“至少”的，有余额没有填。' if any(uncertain.values()) else '')
    if first is None:
        shown = pool or 'limited'
        content['hero'] = topic('现在至少够抽' if uncertain[shown] else '现在够抽', available[shown], '次', f"{pool_name(game, shown)}。{'填的目标都截止了' if plan['targets'] else '还没有填目标'}，填了才能算抽到的概率")
    else:
        date, left = _deadline(first['deadline'], now)
        name, number = target_name(first['name']), _odds(first['probability'])
        content['hero'] = topic(f'出{SURE[game]}' if first['pool'] == 'standard' else '抽到' + shorten(name, 5 if number['prefix'] else 7), unit='%', **number,
                                text='，'.join(part for part in (date, left, f"到时{'至少' if first['uncertain'] else ''}够抽 {first['projected']} 次") if part) + ('。常驻卡池只算出最高稀有度的概率' if first['pool'] == 'standard' else ''))
        content['art'] = picture(game, name, item=False)['art'] if name in known else ''
    for row in targets[:SHOWN]:
        name = target_name(row['name'])
        standard = row['pool'] == 'standard'
        art = picture(game, name, large=True) if name in known else {'art': '', 'icon': None, 'big': None, 'item': False}
        content['targets'].append({'name': shorten(name, 16), 'text': f"{pool_name(game, row['pool'])}，{_deadline(row['deadline'], now)[0]}", 'advice': _advice(game, row, noted=row is goal), **art, 'figures': [
            figure('计划抽', row['required'], '次'), figure('到时至少够抽' if row['uncertain'] else '到时够抽', row['projected'], '次'),
            {'label': f'出{SURE[game]}{SPACE[game]}的概率' if standard else '抽到的概率', 'unit': '%', **_odds(row['probability'])}]})
    more = []
    if len(targets) > SHOWN:
        more.append(f'还有 {len(targets) - SHOWN} 个目标没有列出，到网站的抽卡页看。')
    if len(targets) > 1:
        both = {2: '两个', 3: '三个', 4: '四个', 5: '五个'}.get(len(targets), f'{len(targets)} 个')
        more.append('先保证排在前面的目标' + ('。' if result['joint'] is None else f"，{both}都抽到的概率是 {percent_text(result['joint'])}。"))
    if any(row['projected'] > 500 for row in targets):
        more.append('一个目标最多按 500 抽算概率。')
    content['more'] = ''.join(more)
    stamp = _when(plan['calibratedAt']) if plan['calibratedAt'] is not None else None
    filled = '资源和已垫抽数' if states else '资源'
    content['notes'] = [(f"{filled}是 {_date(stamp, now)} {stamp:%H:%M} 在网站上填的" if stamp else f'{filled}是在网站上填的，没有记下时间') + _income(game, plan, targets, now_ms) + '。', BASIS[game]]
    if first is None:
        content['notes'].append(f'填目标：发 `网站` 拿到网址，在{GAME_NAMES[game]}的抽卡页填写。')
    content['notes'].append(f'随机抽一次试试，发 `{GAME_NAMES[game]} 试抽 60`')
    return clean('plan', content)


def plan_document(game, content):
    odds = content['odds']
    sections = [{'title': '现在够抽', 'fields': [view.field(row['label'], figure_text(row)) for row in content['figures']]},
                {'title': '目标' + ('，按优先级排' if content['ranked'] else ''), 'rows': [{'title': row['name'], 'subtitle': row['text'], 'fields': [
                    *(view.field(cell['label'], figure_text(cell)) for cell in row['figures']), view.field('保底', row['advice'])]} for row in content['targets']]},
                {'title': f"{odds['title']}，{odds['start']}", 'fields': [view.field(f"{row['pulls']} 抽", f"{row['prefix']}{' ' if row['prefix'] else ''}{row['value']}%") for row in odds['bars']]}]
    return document(game, '抽卡规划', {**content, 'notes': [note for note in (content['shared'], content['more'], *odds['notes'], *content['notes']) if note]}, sections)


def invalid_pulls(game, word):
    name = GAME_NAMES[game]
    return tips.tip(game, '抽数不对', '这个卡池每次抽 10 次，抽数要是 10 的倍数，最多 500', lines=((f'{name} {word} 武器 80', '80 抽的结果' if word == '试抽' else '80 抽的概率'),))


def trial_content(game, plan, now, *, pool=None, pulls=None):
    """One random run, or None when the plan can pay for none. Without a plan it starts from nothing, by default with 60 pulls."""
    guessed = plan is None and pulls is None
    if guessed:
        pulls = TRIAL_PULLS
    result = decide(game, plan, int(now.timestamp() * 1000), pool=pool, pulls=pulls, simulate=True)
    kind, sim, rule = result['pool'], result['simulation'], result['rules'][result['pool']]
    total, events = sim['pulls'], sim['events']
    if not total:
        return None
    states = (plan or {}).get('pity') or {}
    state, top = states.get(kind, {}), TOP[game]
    # A standing pool has no current reward, so every best one is what was wanted.
    won = lambda event: kind == 'standard' or event['up'] is True
    hits, pity = [event for event in events if won(event)], sim['state']['pity']
    rest = draw_odds.analyze(game, kind, sim['state'], 0)['remaining']
    start = f"从已垫 {state['pity']} 抽开始" if state.get('pity') else '从 0 抽开始'
    name, unit = pool_name(game, kind), {'nte': 'S'}.get(game, top)
    line = f'{name}，模拟 {total} 抽，{start}'
    current = f"当期{SURE[game]}"
    chance = {'label': f'出{SURE[game]}{SPACE[game]}的概率' if kind == 'standard' else '抽到的概率', 'unit': '%', **_odds(result['selected']['probability'])}
    if hits:
        hero = topic('第', hits[0]['pull'], f"抽，{f'出了{SURE[game]}' if kind == 'standard' else f'抽到{current}'}", line)
    elif events:
        hero = topic(title=f'没抽到{current}', text=line)
    else:
        hero = topic(title=f"{total} 抽没出{SURE[game]}", text=f'{name}，{start}')
    if not events:
        figures = [figure('抽完已垫', pity, '抽'), figure(f'必出{SURE[game]}{SPACE[game]}还要', rest, '抽'), chance]
    elif kind == 'standard' or rule['up'] == 1:
        figures = [figure(top, len(events), '个'), figure('抽完已垫', pity, '抽'), chance]
    else:
        figures = [figure(top, len(events), '个'), figure(current + (' 级' if game == 'nte' else ''), len(hits), '个'), chance]
    left = 0 if events else rest
    rows, before = [], None
    for event in events[:8]:
        other = {'limited': '角色' if game != 'endfield' else '干员', 'weapon': '弧盘' if game == 'nte' else '武器'}.get(kind, '')
        rows.append({'title': f"第 {event['pull']} 抽", 'text': (unit if kind == 'standard' else current if event['up'] else f'{unit}，不是当期{other}'),
                     'note': '' if before is None else f"又抽了 {event['pull'] - before} 抽", 'look': 'hit' if won(event) else 'top'})
        before = event['pull']
    if not events:
        rows = [{'title': f'抽了 {total} 次', 'text': f'没有出{SURE[game]}', 'note': '', 'look': 'none'}, {'title': f'再抽 {rest} 次', 'text': f'之内必出{SURE[game]}', 'note': '', 'look': 'top'}]
    notes = ['随机模拟，每次结果都不同。不花资源，也不改你填的已垫抽数。']
    if pulls is None:
        notes.append(f"没有写次数，抽的是{'按目标分到' if any(row['pool'] == kind for row in result['targets']) else '现在够抽'}的 {total} 次。")
    if guessed:
        notes.append(f'没有写次数，抽的是 {total} 次。')
    if plan is not None and kind not in states:
        notes.append('你还没有填已垫抽数。')
    notes.append(f'换卡池或次数，发 `{GAME_NAMES[game]} 试抽 武器 80`')
    return clean('trial', {'hero': hero, 'figures': figures, 'cells': total, 'left': left, 'tens': rule['step'] == 10 and total + left <= 160, 'marks': [{'pull': event['pull'], 'hit': won(event)} for event in events],
                           'events': rows, 'more': f'还有 {len(events) - 8} 个没有列出' if len(events) > 8 else '', 'notes': notes})


def trial_document(game, content):
    sections = [{'title': '', 'fields': [view.field(row['label'], figure_text(row)) for row in content['figures']]},
                {'title': '每一抽', 'fields': [view.field(row['title'], '，'.join(part for part in (row['text'], row['note']) if part)) for row in content['events']]}]
    return document(game, '试抽', {**content, 'notes': [*([content['more'] + '。'] if content['more'] else []), *content['notes']]}, sections)
