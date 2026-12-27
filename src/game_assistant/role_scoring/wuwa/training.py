"""Seven independent linear terms and non-scoring requirements."""
from fractions import Fraction

from .rules import SLOTS, TRAIN, compatible, integer, obj, provenance, rounded, rows


def _interval(target, maximum):
    if target == "按需":
        return 1, maximum
    if integer(target, maximum):
        return target, target
    if (isinstance(target, list) and len(target) == 2
            and all(integer(x, maximum) for x in target) and target[0] <= target[1]):
        return tuple(target)
    return None, None


def _step(obs, slot, level, target, maximum):
    cap = obj(obj(obs.get("caps")).get(slot))
    limit = cap.get("limit")
    if not integer(limit, maximum, level):
        return "突破待核" if maximum == 90 else "升级条件待核"
    if limit >= target:
        return "可继续升级"
    if limit > level:
        return f"先升到 {limit} 级，" + ("突破后继续" if cap.get("breach") is True else "后续条件待核")
    return "先突破再升级" if cap.get("breach") is True else "升级条件待核"


def _order(actions, groups):
    rank = {slot: n for n, group in enumerate(groups) for slot in group}
    actions.sort(key=lambda a: rank.get(a["slot"], len(rank)))
    for a in actions:
        a["priority"] = rank.get(a["slot"])


def training(obs, template):
    levels = obj(obs.get("levels"))
    known = {}
    for slot in SLOTS:
        v = levels.get(slot)
        if (integer(v, 90 if slot in SLOTS[:2] else 10) or slot == "武器" and v == "未装备"
                or slot in SLOTS[2:] and v == "未解锁"):
            known[slot] = v
    required, optional, pending = [], [], list(rows(obs.get("conflicts")))
    out = dict(skill_order=[], detail_skills=[], status="unavailable", score=None, remaining=None, recommendation="pending",
               required=required, optional=optional, pending=pending, levels=known, parts=[],
               known_score=None, required_gain=None, optional_gain=None)
    if not compatible(obs, template, TRAIN):
        pending.append("培养模板未审核或不匹配" if obs else "详情身份或时间待核")
        return out
    t = template
    weights = rows(t.get("weights"))
    levels_only = t.get("levels_only") is True
    if levels_only:
        # No placeholder skill allocation. An unreviewed weight distribution
        # must never produce a complete score, even with five known base levels.
        weights = []
        pending.append("技能分配待核")
    elif (len(weights) != 5 or any(type(w) not in (int, float) or not 0 < w <= 60 for w in weights)
            or sum(Fraction(str(w)) for w in weights) != 60):
        pending.append("技能分配待核")
        return out
    targets = rows(t.get("targets"))
    targets = [t.get("role_target", 90), t.get("weapon_target", 90),
               *(targets if len(targets) == 5 else [None] * 5)]
    if levels_only:
        targets[2:] = [None] * 5
    if obs.get("weapon_conflict") is True:
        targets[1] = None
        known.pop("武器", None)
    elif obs.get("weapon_maximum") == 70:
        out["weapon_maximum"] = 70
    out["rules"] = provenance(t)
    score = need = Fraction()
    missing = Fraction(60 if levels_only else 0)
    states = obj(obs.get("nodes"))
    requirements = t.get("nodes")
    unresolved = not isinstance(requirements, list)
    if unresolved:
        pending.append("必需节点清单待审核")
    links = {}
    for node in rows(requirements):
        if isinstance(node, str) and node:
            links[node] = []
        else:
            unresolved = True
            pending.append("节点标识待核")
    reachable = Fraction(100)
    slots = SLOTS[:2] if levels_only else SLOTS
    for index, (slot, weight, target) in enumerate(zip(slots, [20, 20, *weights], targets[:len(slots)], strict=True)):
        maximum = 90 if index < 2 else 10
        unit = Fraction(str(weight)) / (maximum - 1)
        low, high = _interval(target, maximum)
        # The scoring span stays 1–90 even for a weapon that cannot reach 90.
        ceiling = out.get("weapon_maximum", maximum) if slot == "武器" else maximum
        if ceiling < maximum:
            reachable -= unit * (maximum - ceiling)
            if low is not None:
                low, high = min(low, ceiling), min(high, ceiling)
        value = known.get(slot)
        part = dict(slot=slot, level=value, weight=weight, target=low, upper=high,
                    demand=target == "按需", score=None)
        out["parts"].append(part)
        if low is None:
            unresolved = True
            pending.append(slot + "推荐要求待审核")
        if value is None:
            detail = obj(obs.get("detail_levels")).get(slot)
            if index >= 2 and integer(detail, 10) and low is not None and target != "按需":
                out["detail_skills"].append(dict(slot=slot, level=detail, target=low, upper=high))
            missing += Fraction(str(weight))
            goal = f"，目标 {low} 级" if low and low > 1 else ""
            pending.append(f"{slot}等级待核（{weight} 分{goal}）")
            continue
        blocked = isinstance(value, str)
        level = 1 if blocked else value
        earned = unit * (level - 1)
        score += earned
        part["score"] = rounded(earned)
        if low is None:
            continue
        delta = unit * max(0, low - level)
        need += delta
        part.update(required_gain=rounded(delta), optional_gain=rounded(unit * (ceiling - level) - delta))
        if delta or (blocked and target != "按需"):
            action = "先装备再核对等级" if value == "未装备" else "先解锁再核对等级"
            if not blocked:
                action = _step(obs, slot, level, low, maximum)
            required.append(dict(slot=slot, current=value, target=low, gain=rounded(delta), step=action))
        start = max(level, low)
        if start < ceiling:
            upper = high if high > start else ceiling
            kind = "按需" if target == "按需" else "区间内" if high > start else "练满余量"
            step = "达到前段后再核对" if delta or blocked else _step(obs, slot, start, upper, maximum)
            if blocked and target == "按需":
                step = "先解锁再核对等级"
            optional.append(dict(slot=slot, current=start, target=upper, kind=kind, step=step,
                                 gain=rounded(unit * (upper - start)),
                                 beyond=rounded(unit * (ceiling - upper))))
        for node in rows(obj(t.get("prerequisites")).get(slot)):
            if not isinstance(node, str) or not node or states.get(node) is True:
                continue
            for items in (required, optional):
                for a in items:
                    if a["slot"] == slot:
                        a.setdefault("level_step", a["step"])
                        a["step"] = "前置节点待处理"
                        if items is required or node in links:
                            if slot not in links.setdefault(node, []):
                                links[node].append(slot)
                        else:
                            a["step"] = ("先解锁" if states.get(node) is False else "核对") + node
    for node, linked in links.items():
        if states.get(node) is False:
            required.append(dict(slot=node, step="先解锁", linked=linked, gain=0))
        elif states.get(node) is not True:
            pending.append(node + "解锁状态待核" + ("，关联" + "、".join(linked) if linked else ""))
            unresolved = True

    groups = rows(t.get("priority"))
    flat = [s for group in groups for s in rows(group)]
    if (any(not rows(g) for g in groups) or any(not isinstance(s, str) for s in flat)
            or len(flat) != len(set(flat))):
        groups = []
        pending.append("攻略顺序冲突，待复核")
    # Keep explicit guide groups. No sorting by score, current level or remaining gain.
    detail_levels = obj(obs.get("detail_levels"))
    untargeted = {slot for slot, target in zip(SLOTS[2:], targets[2:], strict=True)
                        if target is None and slot not in known}
    for group in groups:
        displayed = [(slot, detail_levels[slot]) for slot in group
                     if slot in untargeted and integer(detail_levels.get(slot), 9)]
        if displayed:
            out["skill_order"].append(displayed)
    for actions in (required, optional, out["detail_skills"]):
        _order(actions, groups)
    if any(slot in known for slot in slots):
        out.update(known_score=rounded(score), missing_weight=rounded(missing), status="partial")
    if not missing:
        out.update(status="complete", score=rounded(score), remaining=rounded(reachable - score),
                   recommendation="unmet" if required else "pending" if unresolved else "met")
        if not unresolved:
            out.update(required_gain=rounded(need), optional_gain=rounded(reachable - score - need),
                       after_required=rounded(score + need))
    return out
