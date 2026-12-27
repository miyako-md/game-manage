"""Only render reviewed labels and bounded observation facts."""

import re
from decimal import Decimal, ROUND_HALF_UP

from ..display import player_lines


def points(value):
    return str(Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def level(name, value):
    if value is None:
        return "待核"
    if name in ("普攻", "战技", "连携技", "终结技") and value > 9:
        return "专" + "一二三"[value - 10]
    return str(value)


def talent_action(label):
    """Format the rank suffix of a reviewed talent label, without inferring a rank."""
    match = re.fullmatch(r"(.+?)(精[一二三四])档", label)
    if match:
        name, stage = match.groups()
        return f"解锁「{name}」的{stage}效果"
    return f"解锁「{label}」"


def take_steps(row, seen):
    steps = row.get("steps", [row["prerequisite"]])
    fresh = [step for step in steps if step and step not in seen]
    seen.update(fresh)
    return fresh


def _rank(name, value):
    label = level(name, value)
    return f"{label} 级" if label.isdecimal() else label


def _instruction(text):
    # Only normalize the evaluator's level phrases, leaving names and revisions intact.
    text = re.sub(r"(升至|上限|武器|到)(\d+)(?:级|(?=再突破|$))", r"\1 \2 级", text)
    return text.replace("必需天赋与依赖未审", "推荐天赋及其前置要求尚未审核").replace("档档次待核", "档待核")


def bounded_progress(row, names=None):
    name = row["label"]
    names = names or name
    if row.get("kind") == "node":
        return talent_action(names)
    goal = _rank(name, row["target"])
    if row.get("after_required"):
        return f"达标后再核对{names}上限，目标 {goal}"
    start = _rank(name, row["current"])
    step = row["next_target"]
    if name == "武器" and row["prerequisite"].startswith("确认"):
        return f"武器 {start}，上限和突破状态待核，目标 {goal}"
    if name not in ("干员", "武器") and step is not None:
        return f"{names} {start} → {_rank(name, step)}，目标 {goal}"
    if row["steps"] == ["确认技能当前上限"]:
        return f"目标为{names} {start} → {goal}"
    return f"{names} {start}，目标 {goal}"


def progress(row):
    if row.get("deferred"):
        return bounded_progress(row)
    name = row["label"]
    if row.get("kind") == "node":
        return talent_action(name)
    return f"{name} {_rank(name, row['current'])} → {_rank(name, row['target'])}"


def present(result, *, compact=False, player=None):
    t, e = result["training"], result["equipment"]
    title = " · ".join(filter(None, [result["name"] or "终末地", result["route"]]))
    if result["form"] in ("男", "女", "智", "意"):
        title += f"（{result['form']}）"
    if player is not None:
        levels, gear = player_lines(player, t)
        for part in t["parts"]:
            if part["points"] is None:
                continue
            current = _rank(part["label"], part["current"])
            levels.append(f"{part['label']} {current} · {points(part['points'])} / {part['weight']} 分")
        return dict(title=title, lines=levels + gear)
    state = {"met": "已达推荐", "unmet": "未达推荐", "pending": "推荐状态待确认"}
    score = points(t["score"]) + " / 100" if t["score"] is not None else "资料不全，暂不计总分"
    status = state[t["recommendation"]]
    if t["score"] == 100 and any(r.get("kind") == "node" for r in t["required"]):
        status += "，还需解锁天赋"
    lines = [score + " · " + status]
    if result["observed_at"]:
        lines.append("记录于 " + result["observed_at"])
    lines.extend(re.sub(r" (\d+)$", r" \1 级", fact) for fact in t.get("facts", []))
    seen = set()
    lines.extend("先升级 · " + progress(r) for r in t["required"] if r.get("before_groups"))
    for priority in (0, 1):
        group = [r for r in t["required"] if r["priority"] == priority and not r.get("before_groups")]
        if not group:
            continue
        tasks = []
        for row in group:
            steps = take_steps(row, seen)
            if steps:
                linked = "、".join(r["label"] for r in t["required"]
                                  if steps[0] in r.get("steps", [r["prerequisite"]]))
                prefix = "" if steps[0].startswith(linked) else linked + "前提 · "
                lines.append(prefix + _instruction("，再".join(steps)))
            tasks.append(progress(row))
        heading = "优先" if priority == 0 else "还需完成"
        lines.append(heading + " · " + "、".join(tasks))
    unresolved = [p for p in t["pending"] if p not in seen]
    if unresolved:
        lines.append("待核 · " + "，".join(map(_instruction, unresolved)))
    if t["projected"] is not None and t["required_points"]:
        lines.append(f"升到推荐等级后 {points(t['projected'])} 分"
                     f"（还需 {points(t['required_points'])} 分）")
    if t["remaining"] and (not t["optional_points"] or t["required_points"]):
        lines.append(f"距满分 {points(t['remaining'])} 分")
    if t["projected"] is not None and t["optional_points"]:
        lines.append(f"可选项练满可再加 {points(t['optional_points'])} 分")
    if not compact or t["score"] is None:
        for p in t["parts"]:
            name = p["label"]
            raw = p["raw"]
            line = f"{name} {_rank(name, p['current'])}，目标 {_rank(name, p['target'])}"
            if p.get("minimum_met"):
                line += "（最低要求已满足）"
            if not compact and raw.get("level"):
                line += f"（原值 {raw['level']} 级"
                if raw.get("mastery") is not None:
                    line += f"，专精 {raw['mastery']} 级"
                line += "）"
            if not compact and p["points"] is not None:
                line += f" · {points(p['points'])}/{p['weight']} 分"
            lines.append(line)
    if not compact:
        for key, label in (("phase", "精英阶段"), ("weapon_stage", "武器突破阶段")):
            if t.get(key) is not None:
                lines.append(f"{label} · 第 {t[key]} 阶" if t[key] else
                             ("尚未精英化" if key == "phase" else "武器尚未突破"))
        if t["optional"]:
            lines.append("可选 · " + "、".join(map(progress, t["optional"])))
            for row in t["optional"]:
                steps = take_steps(row, seen)
                if steps:
                    lines.append("可选项前提 · " + _instruction("，再".join(steps)))
        if result["source"]:
            lines.append(f"{result['source']} · {result['version']} · "
                         f"培养 {result['training_revision'] or '待核'} · "
                         f"装备 {result['equipment_revision'] or '待核'}")
    lines.append("四槽搭配" + e["fit"] if e["plans"] else "暂无已审搭配")
    if not compact:
        for plan in e["plans"]:
            differences = "、".join(plan["differences"])
            suffix = " " + differences if differences else ""
            lines.append(f"{plan['name']} {plan['status']}{suffix}")
    slots = [s["slot"] + " " + (s.get("model") or s["status"]) for s in e["slots"]
             if not compact or s["status"] != "已确认"]
    if slots:
        lines.append("、".join(slots))
    if e["other"]:
        lines.append(f"另有 {e['other']} 件部位待核")
    for s in e["sets"]:
        suffix = "，已凑齐三件" if s["active"] else ""
        if s["audited"] and s["active"] is None:
            suffix = "，三件条件待核"
        lines.append(f"{s['series']} {s['count']} 件" + suffix)
    gem = e["gem"]
    coverage = gem["status"] if gem["coverage"] is None else str(gem["coverage"]) + "/3"
    weapon = f"「{gem['weapon']}」" if gem.get("weapon") else "当前武器"
    lines.append(weapon + "基质 " + coverage)
    if not gem["categories"] and gem["known"]:
        lines.append("读到 " + "、".join(gem["known"]))
    for c in gem["categories"]:
        if not compact or c["status"] != "符合":
            lines.append(f"{c['kind']}{c['status']}，需要{c['need']}" +
                         ("，当前" + c["actual"] if c["actual"] else ""))
    lines.append(e["forging"] + ("，基质有效等级待核" if gem["status"] != "未装基质" else ""))
    return dict(title=title, lines=lines)
