"""Short QQ copy and positional potential marks, independent of the web view."""

from itertools import groupby

from .adapter import safe_label
from .presentation import _direct_action, _fmt

_MAIN = {"优先": "ok", "可选": "ok", "不适用": "change"}
_INTERNAL = ("待核", "待确认", "核对", "未审核", "另核", "并列", "不分先后", "未知", "未提供", "冲突")


def _label(value):
    value = safe_label(value)
    return "" if any(word in value for word in _INTERNAL) else value.replace("·", "、")


def _state(t):
    if t["score"] is None:
        return ""
    if t["recommendation"] == "met":
        return "已练满" if t["remaining"] == 0 else "已达推荐"
    return "还能提升" if t["remaining"] or t["required"] else ""


def skill_notes(result):
    groups = result["training"].get("skill_display", [])
    if not groups:
        return []
    order = " ＞ ".join("、".join(f"{slot} {level} 级" for slot, level in group) for group in groups)
    return [("面板等级（按攻略排序）" if len(groups) > 1 else "面板等级　") + order]


def _summary(t):
    if t.get("levels_only") and t["segments"]:
        labels = "和".join(s["slot"] for s in t["segments"])
        return f"{labels} {_fmt(t['known'])} / {20 * len(t['segments'])}"
    if t["score"] is None:
        return f"已知小计 {_fmt(t['known'])} 分" if t["known"] is not None else ""
    if t["required_points"] and t.get("projected_score") is not None:
        return f"升到推荐等级后 {_fmt(t['projected_score'])} 分"
    return ""


def _step(a):
    slot = _label(a["slot"])
    if not slot:
        return ""
    direct = _direct_action(a, slot)
    if direct:
        return direct
    if a.get("start") is None:
        return "先装备弧盘" if slot == "弧盘" else "先解锁" + slot
    text = f"{slot} {a['start']} → {a['end']}"
    # Hints are produced by the scorer, never by the role panel.
    hint = a["hint"]
    if "核对" in hint:
        return f"{slot}目标 {a['end']} 级"
    return text + ("，" + hint if hint else "")


def _actions(items):
    lines = [_step(a) for a in items if a["rank"] is None]
    skills = [a for a in items if a["rank"] is not None]
    # Keep equal priorities together and give prerequisites their own line.
    pairable = False
    for _, group in groupby(skills, key=lambda a: a["rank"]):
        steps = list(group)
        text = "、".join(_step(a) for a in steps)
        short = len(steps) == 1 and not steps[0]["hint"]
        if short and pairable:
            lines[-1] += "，" + text
            pairable = False
        else:
            lines.append(text)
            pairable = short
    return list(filter(None, lines))


def _tip(piece, gear):
    if piece["main_fit"] == "不适用":
        choices = gear.get("preferred_main", [])
        return "主属性优先选" + "或".join(choices) if choices else ""
    if piece.get("prefer"):
        return "副词条优先留" + "或".join(piece["prefer"])
    return ""


def _marked_pieces(gear):
    if not gear.get("revision"):
        return
    for p in gear["pieces"]:
        pos = p.get("position")
        if type(pos) is not int or pos < 1:
            continue
        if p["main_fit"] in _MAIN or any(p.get("tones", [])) or p["score"] is not None:
            yield p


def _shared_preference(pieces):
    """A blank tip on even one marked piece rules out a common recommendation."""
    if len(pieces) < 2 or any(p["main_fit"] == "不适用" for p in pieces):
        return []
    first = pieces[0].get("prefer")
    if first and all(p.get("prefer") == first for p in pieces):
        return first
    return []


def marks(result):
    """Use positions assigned before filtering. Tones describe fit, not activation."""
    gear = result["equipment"]
    pieces = list(_marked_pieces(gear))
    shared = _shared_preference(pieces)
    output = []
    for p in pieces:
        mark = dict(position=p["position"], score=_fmt(p["score"]) if p["score"] is not None else None,
                    limit=100 if p["kind"] == "core" else 10 * p["area"],
                    main=_MAIN.get(p["main_fit"], ""), tip="" if shared else _tip(p, gear),
                    tones=list(p.get("tones", [])))
        if p["score"] is not None:
            mark["grade"] = p["grade"]
        output.append(mark)
    return output


def _gear(e):
    if not e.get("revision"):
        return "", []
    metric = ""
    if e["score"] is not None:
        metric = f"空幕词条潜力 {_fmt(e['score'])} / {e['maximum']}（{e['grade']}）"
    elif e["subtotal"] is not None:
        metric = f"空幕词条潜力小计 {_fmt(e['subtotal'])}"
    lines = []
    if e.get("missing_shapes"):
        lines.append(f"套装还差 {e['missing_shapes']} 种符合要求的驱动形状")
    if e["empty_cells"]:
        lines.append(f"空幕还可补 {e['empty_cells']} 格驱动")
    for p in e["pieces"]:
        if p.get("position") and p["kind"] == "core" and e["cores"] == 1:
            if _MAIN.get(p["main_fit"]) == "ok":
                lines.append(f"卡带主属性是{p['main']}，可以保留")
            elif p["main_fit"] == "不适用":
                choices = "或".join(e.get("preferred_main", []))
                lines.append(f"卡带主属性建议从{p['main']}换成{choices}" if choices
                             else "建议换用其他主属性的卡带")
    pieces = list(_marked_pieces(e))
    shared = _shared_preference(pieces)
    keep = next((p["keep"] for p in pieces if p.get("keep")), [])
    if keep and len(keep) <= 4:
        priority = "双暴优先" if set(keep) == {"暴击率", "暴击伤害"} else "副词条优先留" + "、".join(keep)
        if shared and set(shared).isdisjoint(keep):
            priority += "，再看" + "或".join(shared)
        elif shared and set(shared) < set(keep):
            priority += "，补" + "或".join(shared)
        lines.append(priority)
    elif shared:
        lines.append("副词条优先留" + "或".join(shared))
    return metric, lines


def picture(result):
    """Return the nine QQ fields without internal reasons or player identifiers."""
    t, e = result["training"], result["equipment"]
    play = _label(result["identity"]["play"]) if t.get("revision") or e["revision"] else ""
    gear, equipment = _gear(e)
    required = t["required"] if t["recommendation"] != "met" else []
    occupied = {a["slot"] for a in required}
    directions = [a for a in t["directions"] if "核对" not in a["hint"]]
    optional = [a for a in directions + t["optional"] if a["slot"] not in occupied]
    steps = ([f"{a['slot']} {a['start']} 级，目标 {a['end']} 级" for a in required]
             if t.get("levels_only") else _actions(required))
    return dict(play=play, score=_fmt(t["score"]) if t["score"] is not None else None,
                state=_state(t), summary=_summary(t), required=steps,
                optional=_actions(optional), pending=[], equipment=equipment, gear=gear)
