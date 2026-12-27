"""Render only approved labels and normalized facts. Never return raw source fields."""

import re
from itertools import groupby

from ..display import player_lines
from .adapter import safe_label
from .equipment import MODELS, display_points


def _fmt(value):
    return str(display_points(value))


def _direct_action(a, slot):
    """Short wording for confirmed prerequisites shared by the web and QQ."""
    if a.get("start") is None and a["rank"] is None and slot != "弧盘":
        return f"解锁被动「{slot}」"
    if slot == "弧盘" and a.get("start") is not None:
        match = re.fullmatch(r"弧盘先突破到第([1-6])阶，再练到(\d+)", a["hint"])
        if match and int(match[2]) == a["end"]:
            return f"弧盘 {a['start']} 级，突破到第 {match[1]} 阶后升到 {a['end']} 级"
    return ""


def _action(a):
    direct = _direct_action(a, a["slot"])
    if direct:
        return direct
    if a.get("start") is None:
        return a["hint"]
    text = f"{a['slot']} {a['start']} → {a['end']}"
    if a["hint"]:
        text += f"（{a['hint']}）"
    return text


def _skill_context(items):
    """Show a shared check once, without dropping per-skill goals or priorities."""
    skills = [a for a in items if a["rank"] is not None]
    if skills and all(a["hint"] == skills[0]["hint"] for a in skills):
        hint = skills[0]["hint"]
        if "核对" in hint:
            return hint, [dict(a, hint="") for a in skills]
    return "", skills


def _actions(items, label, compact):
    independent = [_action(a) for a in items if a["rank"] is None]
    check, ranked = _skill_context(items)
    groups = []
    for _, group in groupby(ranked, key=lambda a: a["rank"]):
        members = list(group)
        text = "、".join(_action(a) for a in members)
        if not compact and all(a.get("gain") is not None for a in members):
            text += " +" + _fmt(sum(a["gain"] for a in members))
        groups.append(text)
    if independent:
        yield label + " · " + "，".join(independent)
    if groups:
        prefix = check + "，战技目标为" if check else ""
        yield label + " · " + prefix + "，".join(groups)


def _training(t, compact):
    recommendation = {"met": "已达推荐", "unmet": "未达推荐", "pending": "推荐待确认"}
    if t["score"] is not None:
        headline = f"练度 {_fmt(t['score'])} / 100 · {recommendation[t['recommendation']]}"
        # When only optional levels remain, show that amount once beside the actions.
        if t["remaining"] and (t["required_points"] or not t["optional_points"]):
            headline += f"，距满分 {_fmt(t['remaining'])} 分"
        yield headline
    elif t["known"] is not None:
        yield f"已知小计 {_fmt(t['known'])} 分"
    if not compact or not t["segments"]:
        facts = [f"{k} {v}" for k, v in t["levels"].items() if v is not None]
        if t["upgrades"] is not None:
            facts.append(f"战技已升 {t['upgrades']} / 36 次")
        if facts:
            yield "，".join(facts)
    for s in t["segments"]:
        if s["display"] and s["display"] != s["base"]:
            yield f"{s['slot']}显示 {s['display']}，基础 {s['base'] or '待核'}"
        if not compact:
            yield f"{s['slot']} {_fmt(s['points']) if s['points'] is not None else '待核'} / {s['weight']} 分"
    yield from _actions(t["required"], "优先", compact)
    if t["score"] is not None and t["required_points"] and t.get("projected_score") is not None:
        yield f"升到推荐等级后预计 {_fmt(t['projected_score'])} 分"
    if t["pending"]:
        yield "，".join(t["pending"])
    label = "升级条件" if any("核对" in a["hint"] for a in t["directions"]) else "升级建议"
    yield from _actions(t["directions"], label, compact)
    if not compact:
        yield from _actions(t["optional"], "可选", compact)
    if t["score"] is not None and t["optional_points"]:
        yield f"可选项练满可再加 {_fmt(t['optional_points'])} 分"


def _equipment(e, compact):
    if not e["pieces"] and e["activation_count"] is None:
        yield "空幕 · 卡带与驱动待核" + ("，模板待核对" if not e["revision"] else "")
        return
    yield f"空幕 · 已读卡带 {e['cores']} 张，驱动已读 {e['read_cells']} 格，已计 {e['counted_cells']} 格"
    for p in e["pieces"]:
        if p["kind"] == "core":
            yield f"卡带主项 {p['main'] or '待核'} {p['main_value'] or ''} · {p['main_fit']}"
    state = {None: "待核", True: "已满足", False: "未满足"}[e["set_met"]]
    count = e["activation_count"]
    yield "套装形状条件" + state + (f"，来源激活数 {count}" if count is not None else "")
    if e["preferred_model"]:
        yield f"已读到特性偏好{MODELS[e['preferred_model']]}型 {e['preferred_count']} 块，已识别 {e['shapes']} 种形状"
    if e["empty_cells"]:
        yield f"未装满，确认空位 {e['empty_cells']} 格"
    if e["pending"]:
        yield "，".join(e["pending"])
    if e["score"] is not None:
        yield f"副项潜力 {_fmt(e['score'])} / {e['maximum']}（{e['grade']}）"
    elif e["subtotal"] is not None:
        yield f"副项潜力小计 {_fmt(e['subtotal'])}"
    for group in dict.fromkeys(tuple(p["tied_options"]) for p in e["pieces"] if p.get("tied_options")):
        yield "副项同档可选 · " + "、".join(group)
    for p in e["pieces"]:
        if compact and p["kind"] != "core":
            continue
        name = "卡带" if p["kind"] == "core" else MODELS.get(p["area"], "未知") + "型驱动"
        name = {"orange": "橙", "purple": "紫", "blue": "蓝"}.get(p["quality"], "") + name
        if p["shape"]:
            name += " · 形状 " + p["shape"].split("style")[1]
        detail = [name + (f" Lv.{p['level']}" if p["level"] is not None else "等级待核")]
        if p["score"] is not None:
            if p.get("position"):
                detail[0] = f"第 {p['position']} 件 · " + detail[0]
            detail.append(f"潜力 {_fmt(p['score'])} / {p['maximum']}（{p['grade']}）")
            if p.get("three_targets"):
                detail.append("三项目标已齐")
            if p["per_cell"] is not None:
                detail.append(f"每格 {_fmt(p['per_cell'])}")
            if not compact:
                detail.append("命中 " + ("、".join(p["hits"]) or "无"))
        if p["unlocked"] is not None:
            detail.append(f"已解锁 {p['unlocked']}/4")
        if p["active"] is None:
            detail.append("生效条目待核")
        else:
            detail.append("已生效 " + ("、".join(p["active"]) or "无"))
        yield "，".join(detail + p["pending"])


def _player_pieces(e, marks):
    by_position = {m["position"]: m for m in marks}
    for p in e["pieces"]:
        mark = by_position.get(p.get("position"))
        if not mark or mark["score"] is None:
            continue
        kind = "卡带" if p["kind"] == "core" else MODELS[p["area"]] + "型驱动"
        line = f"第 {mark['position']} 件 · {kind} {mark['score']} / {mark['limit']}（{mark['grade']}）"
        if p["unlocked"] is not None:
            line += f"，已解锁 {p['unlocked']}/4"
        yield line
        for tone, label in (("high", "高权重"), ("low", "低权重")):
            hits = [name for name, weight in zip(p["stats"], mark["tones"], strict=True) if weight == tone]
            if hits:
                yield label + " · " + "、".join(hits)
        if mark["tip"]:
            yield mark["tip"]


def present(result, *, compact=False, player=None):
    t, e = result["training"], result["equipment"]
    title = ["异环", result["name"]]
    if t.get("revision") or e.get("revision"):
        title.append(safe_label(result["identity"].get("play")))
    if player is not None:
        levels, gear = player_lines(player, t)
        return dict(title=" · ".join(filter(None, title)),
                    lines=[*levels, *gear, *_player_pieces(e, player.get("marks", []))])
    date = result.get("observed_at")
    if isinstance(date, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", date):
        title.append("数据日期 " + date)
    return dict(title=" · ".join(filter(None, title)),
                lines=[*_training(t, compact), *_equipment(e, compact)])
