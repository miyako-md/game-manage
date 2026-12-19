"""Role-local forecasts. No network, draw history writes or balance mutations."""
from math import prod
from random import SystemRandom

from . import draw_odds

POOLS = ('limited', 'standard', 'weapon')


def rulebook(game):
    return {pool: draw_odds.rules(game, pool) for pool in POOLS}


def _allocator(wallet, receipts, price, quota):
    # Fix higher priorities before admitting a new commitment. Replaying by
    # date lets a future receipt release today's funds for an earlier deadline.
    commitments = []

    def feasible():
        funds = wallet.copy()
        i = 0
        for goal in commitments:
            while i < len(receipts) and receipts[i][0] <= goal['deadline']:
                _, key, amount = receipts[i]
                funds[key] += amount
                i += 1
            pool, count = goal['pool'], goal['count']
            if quota and pool == 'weapon':
                funds[pool] -= count // 10 * 1980
                if funds[pool] < 0:
                    return False
            else:
                tickets = min(funds[pool], count)
                funds[pool] -= tickets
                funds['currency'] -= (count - tickets) * price
                if funds['currency'] < 0:
                    return False
        return True

    def reserve(pool, deadline, required, step):
        goal = dict(pool=pool, deadline=deadline, count=required)
        commitments.append(goal)
        commitments.sort(key=lambda item: item['deadline'])
        if feasible():
            return required
        low, high = 0, required // step
        while low + 1 < high:
            mid = (low + high) // 2
            goal['count'] = mid * step
            if feasible():
                low = mid
            else:
                high = mid
        goal['count'] = low * step
        return goal['count']

    return reserve


def budget(game, plan, now_ms):
    rules = rulebook(game)
    balances = plan['balances']
    quota = game == 'endfield'
    price = 500 if quota else 160
    moon = game == 'wuthering_waves' and plan['useMoon']
    wallet = {key: balances.get(key) or 0 for key in (*POOLS, 'currency')}
    if moon:
        wallet['currency'] += balances.get('moon') or 0
    unknown = balances['currency'] is None or (moon and balances.get('moon') is None)
    available, uncertain = {}, {}
    for pool in POOLS:
        separate = quota and pool == 'weapon'
        step = rules[pool]['step']
        count = wallet[pool] // 1980 * 10 if separate else wallet[pool] + wallet['currency'] // price
        available[pool] = count // step * step
        uncertain[pool] = balances[pool] is None or (unknown and not separate)

    receipts = []
    for row in plan['income']:
        key = 'currency' if moon and row['resource'] == 'moon' else row['resource']
        if key in wallet and row['at'] > now_ms:
            receipts.append((row['at'], key, row['amount']))
    stock = _allocator(wallet, [], price, quota)
    forecast = _allocator(wallet, sorted(receipts), price, quota)
    targets = []
    for index, goal in enumerate(plan['targets']):
        pool, deadline = goal['pool'], goal['deadline']
        if deadline <= now_ms:
            continue
        step = rules[pool]['step']
        required = (goal['pulls'] + step - 1) // step * step
        current = stock(pool, deadline, required, step)
        projected = forecast(pool, deadline, required, step)
        separate = quota and pool == 'weapon'
        targets.append(dict(index=index, name=goal['name'], pool=pool, deadline=deadline,
                            required=required, current=current, projected=projected,
                            gap=required - projected, uncertain=uncertain[pool] or (unknown and not separate)))
        if not separate and balances[pool] is None:
            unknown = True
    return available, uncertain, targets


def _advice(row):
    if row['uncertain']:
        return '先补齐资源余额，再确认缺口'
    if row['pool'] == 'standard':
        return '仅估算最高稀有度，无法保证指定目标'
    if not row['calibrated'] and not row['reset']:
        return '先校准保底，当前按新池估算'
    if row['guaranteeGap'] is None:
        return '无指定目标硬保底，建议设停抽上限'
    if not row['guaranteeGap']:
        return '预算可覆盖保底，出货即停可留给后续目标'
    if row['required'] < row['targetRemaining']:
        return f"保底还差 {row['guaranteeGap']} 抽，需提高预算或接受风险"
    return f"保底还差 {row['guaranteeGap']} 抽，可补充资源或调整优先级"


def decide(game, plan, now_ms, *, pool=None, pulls=None, simulate=False):
    rules = rulebook(game)
    plan = plan or dict(balances=dict.fromkeys((*POOLS, 'currency')), useMoon=False, targets=[], income=[])
    available, uncertain, targets = budget(game, plan, now_ms)
    states = plan.get('pity') or {}
    seen = set()

    def analyze(kind, count, reset=False):
        state = {} if reset else states.get(kind, {})
        result = draw_odds.analyze(game, kind, state, min(count, 500))
        return dict(result, calibrated=not reset and kind in states)

    for row in targets:
        kind = row['pool']
        reset = kind in seen
        row.update(analyze(kind, row['projected'], reset), reset=reset)
        remaining = row['targetRemaining']
        row['guaranteeGap'] = None if remaining is None else max(0, remaining - row['projected'])
        row['advice'] = _advice(row)
        seen.add(kind)
    pool = pool or (targets[0]['pool'] if targets else 'limited')
    if pool not in POOLS:
        raise ValueError('invalid pool')
    goal = next((row for row in targets if row['pool'] == pool), None)
    if pulls is None:
        pulls = min(500, goal['projected'] if goal else available[pool])
    elif type(pulls) is not int or not 1 <= pulls <= 500 or pulls % rules[pool]['step']:
        raise ValueError('invalid pulls')
    selected = analyze(pool, pulls)
    selected['uncertain'] = goal['uncertain'] if goal else uncertain[pool]
    simulation = None
    if simulate:
        simulation = draw_odds.simulate(game, pool, states.get(pool, {}), pulls, SystemRandom())
    joint = None
    if targets and all(row['pool'] != 'standard' for row in targets):
        joint = prod(row['probability'] for row in targets)
    return dict(rules=rules, pool=pool, pulls=pulls, selected=selected, targets=targets,
                simulation=simulation, joint=joint)
