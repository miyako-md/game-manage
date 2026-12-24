"""Read-only QQ projections of the website draw model."""

from game_assistant.draw_decisions import decide
from .commands import DRAW_COMMANDS, GAME_NAMES
from . import tips
from .presentation import document, field


def _percent(value):
    if 0 < value < 0.0001:
        return '不足 0.01%'
    if 0.9999 < value < 1:
        return '超过 99.99%'
    return f'{value:.2%}'


def _targets(game, title, result):
    targets = result['targets']
    if not targets:
        name = GAME_NAMES[game]
        return tips.tip(game, '没有抽卡目标', '没有填写目标，或者目标都已截止',
                        steps=(tips.SITE, f'在{name}的抽卡页填写目标', f'回到这里发 `{name} 决策`'))
    notices = ['按优先级分配预计可用抽数，假设各目标分期抽取，成功后同池进度归零，结余不转用。']
    if any(t['uncertain'] for t in targets):
        notices.append('部分余额未知，按已知资源估算。')
    if any(not t['calibrated'] and not t['reset'] for t in targets):
        notices.append('未校准的池按初始进度估算。')
    if any(t['projected'] > 500 for t in targets):
        notices.append('单个目标最多计算 500 抽的成功率。')
    if len(targets) > 5:
        notices.append(f'共 {len(targets)} 个有效目标，前 5 项如下，完整决策请看网站。')
    sections = []
    if result['joint'] is not None:
        sections.append({'title':'固定预算估算', 'fields':[
            field('全部成功率', _percent(result['joint']))]})
    for row in targets[:5]:
        label = result['rules'][row['pool']]['label']
        fields = [
            field('预计分配 / 预算', f"{row['projected']} / {row['required']} 抽"),
            field('命中率' if row['pool'] != 'standard' else '最高稀有率', _percent(row['probability'])),
            field('建议', row['advice']),
        ]
        if row['guaranteeGap'] is not None:
            fields.append(field('距保底还缺', f"{row['guaranteeGap']} 抽"))
        # Refer to saved priority numbers without echoing user-authored chat markup.
        sections.append({'title':f"目标 {row['index']+1} · {label}", 'fields':fields})
    return document('summary', game, title, sections=sections, notices=notices)


def decision_card(game, command, plan, now_ms, pool, pulls):
    title = GAME_NAMES[game] + ' · 抽卡' + DRAW_COMMANDS[command]
    try:
        result = decide(game, plan, now_ms, pool=pool, pulls=pulls, simulate=command=='draw_sim')
    except ValueError as exc:
        if str(exc) != 'invalid pulls':
            raise
        name, word = GAME_NAMES[game], '概率' if command == 'draw_odds' else '试抽'
        return tips.tip(game, '抽数不对', '这个卡池每次抽 10 次，抽数要是 10 的倍数，最多 500',
                        lines=((f'{name} {word} 武器 80', '80 抽的结果' if word == '试抽' else '80 抽的概率'),))
    if command == 'draw_decision':
        return _targets(game, title, result)
    rule = result['rules'][result['pool']]
    selected = result['selected']
    standard = result['pool'] == 'standard'
    notices = [rule['note']]
    if not selected['calibrated']:
        notices.append('未校准保底，按初始进度估算。可到网站抽卡页校准。')
    fields = [field('距最高稀有保底', f"最多 {selected['remaining']} 抽")]
    sections = [{'title':rule['label'], 'fields':fields}]
    if not standard:
        remaining = selected['targetRemaining']
        fields.append(field('距目标保底', f'最多 {remaining} 抽' if remaining is not None else '暂无确定上限'))
    if command == 'draw_pity':
        fields.extend([field('基础概率', _percent(rule['base'])),
                       field('最高稀有硬保底', f"{rule['hard']} 抽")])
    else:
        count = selected['pulls']
        fields.extend([field('计算预算', f'{count} 抽'),
                       field('至少一次最高稀有' if standard else '至少一次目标 UP', _percent(selected['probability']))])
        if pulls is None:
            notices.append('按该池首个有效目标的预计分配计算，无目标时按已知可抽数，最多 500 抽。')
            if selected['uncertain']:
                notices.append('部分余额未知，按已知资源估算。')
        if not count:
            notices.append('可指定抽数试算，例如「'+GAME_NAMES[game]+' 概率 武器 80」。')
    unit = '下一组' if rule['step']==10 else '下一抽'
    fields.append(field(unit + ('最高稀有率' if standard else '命中率'), _percent(selected['next'])))
    sim = result['simulation']
    if sim:
        events = sim['events']
        hits = [event for event in events if standard or event['up']]
        sample = [field('最高稀有', f'{len(events)} 次'),
                  field('首次命中', f"第 {hits[0]['pull']} 抽" if hits else '未命中')]
        if not standard:
            sample.append(field('目标 UP', f'{len(hits)} 次'))
        if events:
            sample.append(field('最高稀有抽位', '、'.join(str(e['pull']) for e in events[:8])+
                                (' 等' if len(events)>8 else '')))
        sections.append({'title':f"随机模拟 · {sim['pulls']} 抽", 'fields':sample})
        notices.append('仅本次虚拟试抽，不消耗资源，不修改保底。')
    return document('summary', game, title, sections=sections, notices=notices)
