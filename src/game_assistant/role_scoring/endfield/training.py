"""Six independent progress components and separately reviewed requirements."""

from fractions import Fraction

from .observation import integer, obj, rows
from .steps import CAPS, NUM, operator_steps, plan_level, plan_optional

LABELS = ("干员", "武器", "普攻", "战技", "连携技", "终结技")


def skill_value(row, mode):
    level, mastery = row.get("level"), row.get("mastery")
    if not integer(level, 1, 12):
        return None, "等级未读到或越界"
    if mastery is not None and integer(mastery, 0, 3) is None:
        return None, "专精越界"
    if mode == "total":
        if mastery is not None and mastery != max(level - 9, 0):
            return None, "合计与专精冲突"
        return level, ""
    if mode not in (None, "unknown", "split"):
        return None, "技能口径未审"
    if level < 9:
        return (None, "基础未满却有专精") if mastery else (level, "")
    if mode == "split" and level > 9:
        return None, "基础等级越界"
    if level == 9 and mode == "split" and mastery is not None:
        return 9 + mastery, ""
    return None, "至少9级，专精待核" if level == 9 else "专精口径待核"


def check_nodes(data, template, phase, steps, required, pending):
    if template.get("nodes_reviewed") is not True or not isinstance(template.get("nodes"), list):
        pending.append("必需天赋与依赖未审")
        return
    ranks = obj(data.get("talents"))
    for node in template["nodes"]:
        if (not isinstance(node, dict) or not node.get("id") or not node.get("label")
                or node.get("status", "approved") != "approved"
                or (node.get("requires") and not node.get("requires_label"))):
            pending.append("必需天赋与依赖未审")
            continue
        key = node["id"]
        maximum = integer(node.get("max_rank", 99), 1, 99)
        actual = integer(ranks.get(key), 0, maximum or 0)
        dependency = node.get("requires")
        prior = integer(ranks.get(dependency), 0, 99)
        minimum = integer(node.get("rank"), 1, maximum or 0)
        label = node["label"]
        needed_phase = integer(node.get("phase", 0), 0, 4)
        if minimum is None or needed_phase is None:
            pending.append(label + "档次或阶段要求待核")
            continue
        if actual is not None and actual >= minimum:
            if phase is not None and phase < needed_phase:
                pending.append(label + "与精英阶段冲突")
            if dependency and prior == 0:
                pending.append(label + "与前置冲突")
            continue
        actions = []
        if needed_phase and (phase is None or phase < needed_phase):
            actions.extend(steps)
            if phase is None or needed_phase > phase + 1:
                actions.append(f"{label}需要精{NUM[needed_phase]}，逐阶核对")
        if dependency and not prior:
            actions.append(("确认" if prior is None else "开启") + node["requires_label"])
        if actual is None:
            pending.append(label + "档次待核")
            if actions:
                pending.append(label + "前提待核，" + "，再".join(actions))
            continue
        required.append(dict(label=label, current=actual, target=minimum,
                             prerequisite=next(iter(actions), ""), steps=actions,
                             deferred=bool(actions), priority=1, kind="node",
                             needed_phase=needed_phase,
                             dependency=node.get("requires_label") if dependency and not prior else None,
                             dependency_missing=prior == 0))


def training(data, template):
    weapon = obj(data.get("weapon"))
    level = integer(data.get("level"), 1, 90)
    wlevel = integer(weapon.get("level"), 1, 90)
    pending, required, optional, parts = [], [], [], []
    result = dict(status="partial" if level or wlevel else "unavailable",
                  score=None, remaining=None, recommendation="pending",
                  required=required, optional=optional, pending=pending, parts=parts,
                  projected=None, required_points=None, optional_points=None)
    if not template:
        pending.append("培养模板未审或身份、形态、版本、玩法不符")
        result["facts"] = [f"{name} {v}" for name, v in zip(LABELS, (level, wlevel)) if v]
        return result
    weights = template.get("weights") or []
    if len(weights) != 4 or not all(integer(w, 1, 60) for w in weights) or sum(weights) != 60:
        pending.append("技能分值待核")
        return result
    phases = obj(template.get("phases"))
    def phase_of(key, raw, current, label):
        value = integer(raw, 0, 4)
        p = integer(obj(phases.get(key)).get(str(value)), 0, 4) if value is not None else None
        if p is not None and current and not (CAPS[p-1] if p else 1) <= current <= CAPS[p]:
            pending.append(label + "等级与阶段冲突")
            return None, None
        return p, current

    phase, level = phase_of("operator", data.get("evolve_phase"), level, "干员")
    stage, wlevel = phase_of("weapon", weapon.get("breakthrough_level"), wlevel, "武器")
    result.update(phase=phase, weapon_stage=stage)
    ceiling, steps = operator_steps(level, phase, data)
    skill_ids = template.get("skill_ids") or []
    if (len(skill_ids) != 4 or not all(isinstance(k, str) and k for k in skill_ids)
            or len(set(skill_ids)) != 4):
        skill_ids = [None] * 4
    # A repeated group under two different IDs is still a duplicate.
    alternate = template.get("alternate_ids")
    if (not isinstance(alternate, list) or len(alternate) != 4 or not all(skill_ids)
            or not all(isinstance(k, str) and k for k in alternate)
            or len(set(skill_ids).union(alternate)) != 8):
        alternate = [None] * 4
    values = [level, wlevel]
    if data.get("skills"):
        result["status"] = "partial"
    raw = [{}, {}]
    result["display_only"] = []
    lower_bounds = set()
    caps = obj(template.get("skill_caps"))
    cap = integer(caps.get(str(phase)), 1, 12) if phase is not None else None
    for label, key, alias in zip(LABELS[2:], skill_ids, alternate):
        matches = [s for s in rows(data.get("skills")) if key and s.get("id")
                   and s["id"] in (key, alias)]
        row = matches[0] if len(matches) == 1 else {}
        value, reason = skill_value(row, template.get("mode"))
        if not key:
            reason = "编号待核"
        elif len(matches) > 1:
            reason = "重复技能"
        if value and ((phase is not None and phase < 4 and value > 9) or (cap and value > cap)):
            value, reason = None, "等级与精英阶段冲突"
        if reason.startswith("至少"):
            lower_bounds.add(label)
        if (reason in ("至少9级，专精待核", "专精口径待核")
                and (phase is None or phase == 4 or row["level"] == 9)):
            result["display_only"].append((label, row["level"]))
        if reason:
            pending.append(label + reason)
        raw.append(dict(level=integer(row.get("level"), 1, 12),
                        mastery=integer(row.get("mastery"), 0, 3)))
        values.append(value)

    goals = template.get("targets") or []
    if len(goals) != 6:
        goals = [None] * 6
    score = gap = extra = Fraction()
    for i, (name, current, target, weight) in enumerate(zip(LABELS, values, goals, [20,20,*weights])):
        top = 90 if i < 2 else 12
        unit = Fraction(weight, top - 1)
        target = integer(target, 1, top)
        part = dict(label=name, current=current, target=target, raw=raw[i],
                    weight=weight, points=None)
        if name in lower_bounds and target and target <= 9:
            part["minimum_met"] = True
        parts.append(part)
        if not target:
            pending.append(name + "目标待核")
        if current is None:
            if i < 2:
                pending.append(name + "等级待核")
            continue
        score += unit * (current - 1)
        part["points"] = float(unit * (current - 1))
        if not target:
            continue
        gap += unit * max(0, target-current)
        extra += unit * (top-max(current,target))
        if max(current, target) < top:
            row = dict(label=name, current=max(current, target), target=top)
            optional.append(plan_optional(row, i, phase, stage, ceiling, steps, cap, current))
        if current < target:
            priority = 0 if i >= 2 and i-2 in template.get("priority", []) else 1
            row = dict(label=name, current=current, target=target, priority=priority, kind="level")
            required.append(plan_level(row, i, phase, stage, ceiling, steps, cap))
    check_nodes(data, template, phase, steps, required, pending)
    # A later exploration ceiling can fall inside the next unlocked stage.
    limit = integer(data.get("exploration_limit"), 1, 90)
    if ceiling and limit and ceiling < limit:
        for row in required + optional:
            if row["label"] == "干员" and row["target"] > limit:
                row["steps"] = [*row["steps"], f"确认探索上限{limit}级，解除限制后再核对"]
                row["deferred"] = True
    # A displayed operator step already reaches this gate. Mention the threshold
    # once, without presenting the promotion as a parallel, independent action.
    if len(steps) > 1 and steps[0].startswith("干员先升至"):
        operator = next((r for r in required if r["label"] == "干员"
                         and r["next_target"] == ceiling and not r["deferred"]), None)
        if operator and any(steps[0] in r["steps"] for r in required):
            operator["before_groups"] = True
            for row in required + optional:
                if row["steps"] and row["steps"][0] == steps[0]:
                    row["steps"] = [f"到{ceiling}级后" + row["steps"][1], *row["steps"][2:]]
                    row["prerequisite"] = row["steps"][0]
    for row in required:
        for action in row["steps"]:
            if (action.startswith("确认") or "级后确认" in action) and action not in pending:
                pending.append(action)
    required.sort(key=lambda item: item["priority"])
    adaptation = obj(data.get("adaptation")).get(str(phase))
    result.update(exploration_limit=limit, ceiling=ceiling, skill_cap=cap,
                  adaptation=adaptation if type(adaptation) is bool else None,
                  subtotal=float(score) if any(v is not None for v in values) else None)
    if None not in values:
        result.update(status="complete", score=float(score), remaining=float(100-score))
        if not pending:
            result.update(projected=float(score+gap), required_points=float(gap),
                          optional_points=float(extra))
    if required:
        result["recommendation"] = "unmet"
    elif not pending:
        result["recommendation"] = "met"
    return result
