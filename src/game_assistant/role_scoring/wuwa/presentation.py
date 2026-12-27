"""Render an allowlisted, account-free view for web and QQ."""
import re

from ..display import player_lines
from ._priority import GUIDES
from .brush import _names
from .rules import GAME, obj


# Public labels for the six weight methods. Never render the reference or its
# free-text suffix, which are retained in rules for review only.
_METHODS = {
    "[循环]": "Maygi 公开循环换算",
    "[预设]": "游戏管家旧系数与 EVC 预设各占一半",
    "[双样本]": "游戏管家双样本试算",
    "[分段]": "游戏管家招式分段试算",
    "[单招]": "游戏管家单招试算",
    "[辅助]": "游戏管家治疗或护盾换算",
}


def _version(value):
    if not isinstance(value, str):
        return ""
    # Keep dated releases legible and distinct from long account identifiers.
    value = re.sub(r"(?<!\d)(20\d\d)(\d\d)(\d\d)(?!\d)", r"\1-\2-\3", value)
    if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,47}", value) and not re.search(
            r"\d{7}|www\.|\.\.|debug|traceback|\.(?:md|py|json|log)$", value, re.I):
        return value
    return ""


def _notes(result):
    training = result["training"].get("rules", {})
    equipment = result["equipment"].get("rules", {})
    for label, rules in (("培养", training), ("声骸", equipment)):
        versions = [_version(rules.get(k)) for k in ("formula", "version", "tiers", "fit_version")]
        if any(versions):
            yield label + "版本 · " + " · ".join(dict.fromkeys(filter(None, versions)))
    post = training.get("guide_post")
    if post and post == GUIDES.get(result.get("form"), (None,))[0]:
        yield "技能来源 · 库街区 " + post
    basis = equipment.get("basis")
    if isinstance(basis, str):
        method = _METHODS.get(basis.partition("(")[0])
        if method:
            yield "声骸权重依据 · " + method
    if version := _version(result.get("game_version")):
        yield "适用版本 " + version


def _actions(actions, compact, *, web):
    ranked = sorted({a["priority"] for a in actions if a["priority"] is not None})
    for rank in [*ranked, None]:
        group = [a for a in actions if a["priority"] == rank]
        if not group:
            continue
        shared_step = (web and rank is not None and len(group) > 1 and
                       all(a["step"] == "升级条件待核" and not a.get("level_step")
                           and "linked" not in a for a in group))
        texts = []
        for a in group:
            label = a["slot"]
            if "linked" in a:
                label = a["step"] + label
                if a["linked"]:
                    label += "（关联" + "、".join(a["linked"]) + "）"
            else:
                if a.get("kind") and (not web or a["kind"] == "按需"):
                    label += "（" + a["kind"] + "）"
                if isinstance(a["current"], int):
                    label += f" {a['current']} → {a['target']}"
                if not compact:
                    label += f"（+{a['gain']:.2f} 分）"
                steps = [] if shared_step else [a["step"]]
                if a.get("level_step") and a["level_step"] != "可继续升级":
                    steps.append(a["level_step"])
                if steps:
                    label += "，" + "，".join(dict.fromkeys(steps))
                if not compact and a.get("beyond"):
                    label += f"。超过推荐上限后还可加 {a['beyond']:.2f} 分"
            texts.append(label)
        # One line per explicit rank. Unranked actions have no implied grouping.
        if rank is None:
            yield from texts
        else:
            yield "。".join(texts) + ("。本组升级条件待核" if shared_step else "")


def _training(t, compact, *, web):
    state = {"met": "已达推荐", "unmet": "未达推荐", "pending": "推荐状态待确认"}[t["recommendation"]]
    if t["score"] is not None:
        headline = f"练度 {t['score']:.2f} / 100 · {state}"
        if not web:
            headline += f" · 还可练 {t['remaining']:.2f}"
        elif t["remaining"]:
            headline += f" · 距满分 {t['remaining']:.2f} 分"
        yield headline
        if t["required_gain"]:
            yield f"升到推荐等级后 {t['after_required']:.2f} 分（+{t['required_gain']:.2f}）"
        if not t["remaining"]:
            yield "计分项已满"
    elif t["known_score"] is not None:
        yield f"已知小计 {t['known_score']:.2f} · {state}"
    else:
        yield "练度待核对 · " + state
        if t["levels"]:
            yield " · ".join(f"{k} {v}" for k, v in t["levels"].items())
    yield from _actions(t["required"], compact, web=web)
    yield from t["pending"]
    if t["optional"]:
        heading = "可选" if t["recommendation"] == "met" else "达标后可选"
        if web:
            heading = "可选目标"
            if t["optional_gain"] is not None and t["score"] is not None:
                heading = f"可选项练满可再加 {t['optional_gain']:.2f} 分"
        elif t["optional_gain"] is not None:
            heading += f" · 全练满另余 {t['optional_gain']:.2f}"
        yield heading
        yield from _actions(t["optional"], compact, web=web)
    if not compact:
        for p in t["parts"]:
            goal = "按需" if p["demand"] else str(p["target"] or "待核")
            if not p["demand"] and p["upper"] != p["target"]:
                goal += f"–{p['upper']}"
            score = "待核" if p["score"] is None else f"{p['score']:.2f}"
            yield f"{p['slot']} {p['level'] or '未知'} · 推荐 {goal} · {score} / {p['weight']}"


def _equipment(e, compact):
    if e["score"] is not None:
        yield f"声骸副项品质 {e['score']:.2f} / 250（{e['grade']}）"
    else:
        total = "/5" if e.get("positions_verified") else " 件"
        yield f"声骸品质待核 · 可评 {e['scored_count']}{total}"
    if compact:
        # Successful set details and substat breakdowns stay in the expanded view.
        hints = [line for line in e["hints"] if " 件已齐 · " not in line and not line.endswith(" 种")]
        for start in range(0, len(hints), 2):
            yield "。".join(hints[start:start + 2])
    else:
        yield from e["hints"]
    yield from e["pending"]
    if not compact and "energy_substats" in e:
        yield f"副项共鸣效率 +{e['energy_substats']:g} 个百分点"
    for i in e["items"]:
        prefix = f"第 {i['position']} 件"
        if i["reason"]:
            yield prefix + " · " + i["reason"]
        if compact:
            continue
        score = "" if i["score"] is None else f" · {i['score']:.2f} / 50（{i['grade']}）"
        yield (f"{prefix} · {i['cost'] or '未知'} 费 · {i['main'] or '主项待核'}"
               f" · 品质 {i['quality'] or '未知'} · 等级 {i['level'] if i['level'] is not None else '未知'}{score}")
        if i.get("inferred"):
            yield i["inferred"]
        for c in i["contributions"]:
            unit = "%" if c["unit"] == "percent_points" else ""
            gain = f"约 +{c['gain']:.2f}" if c["weight"] else "本玩法不计分"
            yield f"副项 {c['index'] + 1} · {c['stat']} {c['value']:g}{unit} · {gain}"


def _player_echoes(e, marks):
    for mark in marks:
        pos = mark["position"]
        item = e["items"][pos - 1]
        label = f"第 {pos} 件"
        if item["cost"]:
            label += f"（{item['cost']} 费）"
        if item["main"]:
            label += " · " + _names([item["main"]])
        if mark["score"] is not None:
            label += f" · {mark['score']} / 50（{mark['grade']}）"
        yield label
        if mark["tip"]:
            yield mark["tip"]
        for tone, name in (("high", "高权重"), ("low", "低权重")):
            hits = []
            for stat in item["contributions"]:
                if mark["tones"][stat["index"]] == tone:
                    unit = "" if stat["unit"] == "flat" else "%"
                    hits.append(f"{_names([stat['stat']])} {stat['value']:g}{unit}")
            if hits:
                yield name + " · " + "、".join(hits)


def _player_view(result, title, player):
    t, e = result["training"], result["equipment"]
    levels, gear = player_lines(player, t)
    parts = [f"{p['slot']} {p['level']} 级 · {p['score']:.2f} / {p['weight']} 分"
             for p in t["parts"] if p["score"] is not None]
    echoes = list(_player_echoes(e, player.get("marks", [])))
    sections = [dict(heading="培养进度", summary=levels, details=parts),
                dict(heading="声骸", summary=gear, details=echoes)]
    notes = [line.replace("适用版本 ", "攻略基准 ") for line in _notes(result)]
    return dict(title=title, schema="wuwa-progress-v1", sections=sections, notes=notes,
                lines=[*levels, *parts, *gear, *echoes, *notes])


def present(result, *, compact=False, player=None):
    if obj(result).get("schema") != "wuwa-progress-v1" or result.get("game") != GAME:
        return {"title": "", "lines": []}
    title = f"{result['name']} · {result['mode']}" if result["name"] else "鸣潮 · 资料待核"
    if player is not None:
        return _player_view(result, title, player)
    tr, eq = result["training"], result["equipment"]
    training_lines = list(_training(tr, compact, web=not compact))
    equipment_lines = list(_equipment(eq, compact))
    lines = training_lines + equipment_lines
    sections = []
    if not compact:
        for heading, summary, full in (
            ("培养进度", list(_training(tr, True, web=True)), training_lines),
            ("声骸品质与适配", list(_equipment(eq, True)), equipment_lines),
        ):
            sections.append(dict(heading=heading, summary=summary, details=full))
        lines.append("当前共鸣链 " + str(result["chain"] if result["chain"] is not None else "待核"))
        lines.extend(_notes(result))
    lines.append("非官方 · 游戏管家推荐 · " + (result["observed_at"] or "观测时间待核"))
    view = {"title": title, "lines": lines}
    if not compact:
        view.update(schema="wuwa-progress-v1", sections=sections,
                    notes=lines[len(training_lines) + len(equipment_lines):])
    return view
