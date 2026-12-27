"""Player-facing copy for the QQ image, from evaluated facts only."""

from itertools import groupby

from .presentation import level, points, talent_action
from .steps import CAPS, NUM
from .training import LABELS


def _public(value):
    """Do not put editorial notes from reviewed labels on the image."""
    if not value or any(word in value for word in (
            "待核", "待确认", "核对", "未审", "另核", "并列", "不分先后",
            "未知", "未提供", "未读到", "待审", "冲突", "未确认")):
        return ""
    return " ".join(value.replace("·", "").replace("；", "，").replace(";", "，").split())


def _headline(t):
    if t["status"] != "complete":
        subtotal = t.get("subtotal")
        return None, "", f"已知小计 {points(subtotal)} 分" if subtotal is not None else ""
    state, summary = "", ""
    if t["recommendation"] == "met":
        state = "已练满" if t["remaining"] == 0 else "已达推荐"
    elif t["required"] or t["optional"]:
        state = "还能提升"
        if t["projected"] is not None and t["required_points"]:
            summary = f"升到推荐等级后 {points(t['projected'])} 分"
    return points(t["score"]), state, summary


def _weapon(row, stage):
    start, end = row["current"], row["target"]
    if stage is None or row.get("after_required"):
        return f"武器 {start} 级，目标 {end} 级"
    ceiling = CAPS[stage]
    if end <= ceiling:
        return f"武器 {start} → {end}"
    following = min(end, CAPS[stage + 1])
    if start == ceiling:
        action = f"突破后，武器 {start} → {following}"
    else:
        action = f"武器 {start} → {ceiling}，再突破升至 {following}"
    return action if following == end else action + f"，之后逐阶突破至 {end}"


def _promotion(t, seen):
    """Return the current stage gate only once, before its dependent actions."""
    phase, limit = t["phase"], t["exploration_limit"]
    if phase is None or phase == 4 or "promotion" in seen:
        return ""
    seen.add("promotion")
    current = t["parts"][0]["current"]
    if current is None:
        return ""
    if limit and limit <= CAPS[phase]:
        return _exploration(current, limit, seen)
    promotion = "精" + NUM[phase + 1]
    if phase == 3:
        seen.add("mastery")
    if phase and t["adaptation"] is not True:
        node = "装备适配" + NUM[phase]
        if t["adaptation"] is False:
            action = f"先开启{node}，再升{promotion}"
        else:
            action = f"{node}开启后升{promotion}"
    else:
        action = promotion + "后"
    if current < CAPS[phase] and "operator" not in seen:
        seen.add("operator")
        action = f"干员 {current} → {CAPS[phase]}，" + (
            f"再升{promotion}" if action == promotion + "后" else action)
    return action


def _exploration(start, limit, seen):
    if "exploration" in seen:
        return ""
    seen.add("exploration")
    seen.add("operator")
    if start < limit:
        return f"干员 {start} → 探索上限 {limit} 级"
    return f"先解除 {limit} 级探索限制"


def _operator(t, row, seen):
    start, end = row["current"], row["target"]
    limit, phase = t["exploration_limit"], t["phase"]
    if phase is None or row.get("after_required"):
        return f"干员 {start} 级，目标 {end} 级"
    if limit and limit < end and limit <= CAPS[phase]:
        return _exploration(start, limit, seen) or f"干员目标 {end}"
    if end <= CAPS[phase]:
        if "operator" in seen:
            return ""
        seen.add("operator")
        return f"干员 {start} → {end}"
    gate = _promotion(t, seen)
    if limit and limit < end:
        return "，".join(filter(None, [gate, f"探索上限 {limit} 级，目标 {end}"]))
    action = f"干员目标 {end}" if row["deferred"] else f"干员 {start} → {end}"
    return "，".join(filter(None, [gate, action]))


def _skill(t, row, names, seen):
    start, end = row["current"], row["target"]
    first, goal = level(row["label"], start), level(row["label"], end)
    cap = t["skill_cap"]
    if cap is None or row.get("after_required"):
        current = f"{first} 级" if first.isdecimal() else first
        target = f" {goal} 级" if goal.isdecimal() else goal
        return f"{names} {current}，目标{target}"
    if start < cap < end:
        if cap == 9 and t["phase"] == 3 and "skill_gate" not in seen:
            seen.add("skill_gate")
            return f"{names} {start} → 9，精四后练到{goal}"
        return f"{names} {start} → {cap}，最终练到{goal}"
    if start < 9 < end and end <= cap:
        return f"{names} {start} → 9，再练到{goal}"
    action = f"{names} {first} → {goal}"
    if end <= cap:
        return action
    gate = _promotion(t, seen)
    if "精四" in gate:
        seen.add("skill_gate")
    if row["deferred"]:
        target = level(row["label"], end)
        if end > 9 and "精四" not in gate and t["phase"] != 4 and "mastery" not in seen:
            seen.add("mastery")
            return "。".join(filter(None, [gate, f"精四后，{names}练到{target}"]))
        if gate and gate.endswith("升精四"):
            return f"{gate}，再把{names}练到{target}"
        return "，".join(filter(None, [gate, f"{names}目标 {target}"]))
    return f"{gate}，{action}" if gate else action


def _node(t, row, seen):
    actions = []
    needed = row["needed_phase"]
    if needed and (t["phase"] is None or t["phase"] < needed):
        actions.append(_promotion(t, seen))
        if t["phase"] is None or t["phase"] + 1 < needed:
            actions.append("达到精" + NUM[needed] + "后")
    if row["dependency"]:
        label = row["dependency"]
        actions.append("开启" + label if row["dependency_missing"] else label + "开启后")
    actions.append(talent_action(row["label"]))
    return "，再".join(filter(None, actions)).replace("后，再", "后")


def _mastery_key(t, row):
    """Only combine skills that can reach 9 now and share the same next gate."""
    if (row["label"] in LABELS[2:] and row.get("kind") != "node"
            and t["phase"] == 3 and t["skill_cap"] == 9
            and row["current"] < 9 < row["target"] and row.get("next_target") == 9
            and not row.get("after_required") and row.get("steps") == ["完成精四"]):
        return row.get("priority"), row["target"]


def _action_groups(t, rows):
    # Keep unlike actions in order, then combine only identical progressions.
    for shared, entries in groupby(rows, key=lambda row: _mastery_key(t, row)):
        groups = {}
        for row in entries:
            name = row["label"]
            kind = "技能" if name in LABELS[2:] else name
            key = (row.get("priority"), kind, row["current"], row["target"])
            groups.setdefault(key, []).append(row)
        if shared and len(groups) > 1:
            yield shared, list(groups.values())
        else:
            for group in groups.values():
                yield None, [group]


def _actions(t, rows, seen):
    lines = []
    priority_line = None
    for shared, batch in _action_groups(t, rows):
        if shared:
            priority, target = shared
            levels = ["、".join(r["label"] for r in group) + f" {group[0]['current']} → 9"
                      for group in batch]
            count = sum(map(len, batch))
            number = "两" if count == 2 else NUM[count]
            goal = level(batch[0][0]["label"], target)
            lines.append(("先练" if priority == 0 else "") + "，".join(levels))
            condition = f"以上{number}项精四后可升至{goal}"
            if priority is None and len(lines) >= 3:
                # Keep the condition inside the last visible optional line.
                lines[-1] += "。" + condition
            else:
                lines.append(condition)
            continue
        group = batch[0]
        row = group[0]
        priority = row.get("priority")
        kind = row["label"]
        if row.get("kind") == "node":
            text = _node(t, row, seen)
        elif kind == "干员":
            text = _operator(t, row, seen)
        elif kind == "武器":
            text = _weapon(row, t["weapon_stage"])
        else:
            text = _skill(t, row, "、".join(r["label"] for r in group), seen)
        if not text:
            continue
        if priority == 0 and text.startswith(row["label"]) and not row.get("deferred"):
            if priority_line is not None:
                lines[priority_line] += "、" + text
                continue
            priority_line = len(lines)
            text = "先练" + text
        lines.append(text)
    return lines


def _equipment(e):
    gem = e["gem"]
    gear = "" if gem["coverage"] is None else f"基质匹配 {gem['coverage']}/3"
    lines = []
    for item in gem["categories"]:
        if item["status"] in ("缺项", "不符"):
            change = (item["actual"] + " → ") if item["actual"] else "补上"
            lines.append(f"「{gem['weapon']}」基质{item['kind']}词条 {change}{item['need']}")
    if e["fit"] == "不符":
        # Describe one complete alternative, never mix parts from different plans.
        plans = [p for p in e["plans"] if p.get("changes")
                 and len(p["changes"]) == len(p["differences"])]
        if plans:
            plan = min(plans, key=lambda p: len(p["changes"]))
            for change in plan["changes"]:
                name = f"「{change['model']}」" if change["model"] else change["series"] + "系列"
                verb = "装上" if change["empty"] else "改用"
                lines.append(f"{change['slot']}{verb}{name}")
    elif e["fit"] == "符合":
        plan = next(p for p in e["plans"] if p["status"] == "符合")
        lines.append(f"已完成「{plan['name']}」搭配")
    return gear, lines


def skill_notes(result):
    training = result["training"]
    levels = training.get("display_only", [])
    if not levels or training.get("subtotal") is None:
        return []
    return ["、".join(f"{slot} {level} 级" for slot, level in levels) + "，未计入小计"]


def picture(result):
    """Nine public image fields. Keep audit explanations in present()."""
    t = result["training"]
    score, state, summary = _headline(t)
    seen = set()
    rows = sorted(t["required"], key=lambda r: not r.get("before_groups"))
    required = _actions(t, rows, seen)
    goals = {r["label"] for r in rows}
    optional = _actions(t, [r for r in t["optional"] if r["label"] not in goals], seen)
    gear, equipment = _equipment(result["equipment"])

    def lines(items):
        # Separate priority groups can legitimately end with the same condition.
        return [line for line, _ in groupby(filter(None, map(_public, items)))]

    return dict(play=_public(result["route"]), score=score, state=state, summary=summary,
                required=lines(required), optional=lines(optional)[:3], pending=[],
                gear=gear, equipment=lines(equipment))
