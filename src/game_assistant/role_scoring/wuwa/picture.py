"""Short, player-facing QQ copy. Keep evidence and maintenance notes in present()."""
from collections import defaultdict
import re

from .brush import advice
from .rules import GAME, obj

_UNSAFE = re.compile(r"待核|待确认|核对|未审核|另核|并列|不分先后|未知|未提供|待审|待查|待复核|"
                     r"调试|模板|://|[\\<>@]|\d{7,}|[\r\n]")


def _public(text):
    if not isinstance(text, str) or _UNSAFE.search(text):
        return ""
    return text.replace("·", "").replace("；", "，").replace(";", "，").strip()


def _progress(t):
    if t.get("status") != "complete" or t.get("score") is None:
        known = t.get("known_score")
        parts = [p for p in t.get("parts", []) if p["score"] is not None]
        if known is not None and parts and all(p["slot"] in ("角色", "武器") for p in parts):
            name = "和".join(p["slot"] for p in parts)
            return None, "", f"{name} {known:.2f} / {sum(p['weight'] for p in parts)}"
        return None, "", f"已知小计 {known:.2f} 分" if known is not None else ""
    score = f"{t['score']:.2f}"
    required = t["required"]
    if required and all("linked" in a for a in required):
        nodes = "、".join(filter(None, (_public(a["slot"]) for a in required)))
        return score, "还能提升", "还需解锁" + nodes if nodes else ""
    if t["recommendation"] == "met":
        return score, "已练满" if not t["remaining"] else "已达推荐", ""
    if t["recommendation"] == "unmet":
        target = t.get("after_required")
        return score, "还能提升", f"升到推荐等级后 {target:.2f} 分" if t.get("required_gain") else ""
    return score, "", ""


def _step(text):
    if text.startswith("先升到"):
        return text.split("，")[0] + ("，突破后继续" if "突破后继续" in text else "")
    if text.startswith("先装备"):
        return "先装备武器"
    if text.startswith("先解锁再"):
        return "先解锁"
    if text == "先突破再升级":
        return "先突破"
    if text.startswith("先解锁"):
        return _public(text)
    if text == "前置节点待处理":
        return "需解锁前置节点"
    return ""


def _actions(actions):
    groups = defaultdict(list)
    lines = []
    for a in actions:
        if "linked" in a:
            node = _public(a["slot"])
            if node:
                lines.append("先解锁" + node)
        else:
            groups[a["priority"]].append(a)
    for group in groups.values():
        targets = defaultdict(list)
        for a in group:
            steps = [_step(a["step"]), _step(a.get("level_step", ""))]
            key = (a["current"], a["target"], "，".join(dict.fromkeys(filter(None, steps))), a.get("kind"))
            targets[key].append(a["slot"])
        for (start, goal, step, kind), slots in targets.items():
            label = "、".join(slots)
            if isinstance(start, int) and step != "先解锁":
                label += f" {start} → {goal}"
            else:
                label += f"（目标 {goal} 级）"
            if step:
                label += "，" + step
            lines.append(label)
    return lines


def skill_notes(result):
    """Compare displayed levels with guide targets, never infer base levels or gains."""
    training = result["training"]
    if training.get("template_status") != "approved":
        return []
    lines = []
    for skill in training.get("detail_skills", []):
        low, high = skill["target"], skill["upper"]
        if skill["level"] >= high:
            continue
        target = str(low) if low == high else f"{low}–{high}"
        lines.append(f"{skill['slot']} {skill['level']} 级，推荐 {target} 级")
    groups = training.get("skill_order")
    if groups:
        order = " ＞ ".join("、".join(f"{name} {level} 级" for name, level in group) for group in groups)
        lines.append(("面板等级（按攻略排序）" if len(groups) > 1 else "面板等级　") + order)
    return lines


def picture(result):
    """Exactly nine fields. Do not forward a pending reason, panel note or raw observation."""
    if obj(result).get("schema") != "wuwa-progress-v1" or result.get("game") != GAME:
        result = {}
    t, e = obj(result.get("training")), obj(result.get("equipment"))
    if t.get("template_status") != "approved":
        t = {}
    trusted = t or e.get("template_status") == "approved"
    score, state, summary = _progress(t)
    required = t.get("required", [])
    if score is not None and summary and all("linked" in a for a in required):
        required = []  # The only missing nodes are already named in the summary.
    needed = {a["slot"] for a in required if "linked" not in a}
    optional = [a for a in t.get("optional", []) if a["slot"] not in needed]
    gear, tips = advice(result)
    return dict(play=_public(result.get("mode")) if trusted else "", score=score, state=state,
                summary=summary, required=_actions(required), optional=_actions(optional),
                pending=[], gear=gear, equipment=tips)
