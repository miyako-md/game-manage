"""Read-only QQ echo annotations derived from evaluated, position-bound facts."""
from collections import Counter
from itertools import permutations

from .echo import stat
from .rules import GAME, STATS, integer, obj, rows

_BASE = {"生命", "攻击", "防御"}
_ELEMENT = {"冷凝", "热熔", "导电", "气动", "衍射", "湮灭"}
_LEGAL = {1: _BASE, 3: _BASE | _ELEMENT | {"效率"}, 4: _BASE | {"暴击", "暴伤", "治疗"}}
_NAMES = {**{k: k + "百分比" for k in _BASE}, **{k: k + "伤害" for k in _ELEMENT},
          "效率": "共鸣效率", "治疗": "治疗加成", "技能": "共鸣技能伤害",
          "解放": "共鸣解放伤害", "普攻": "普攻伤害", "重击": "重击伤害"}


def _names(keys):
    labels = [_NAMES.get(k, k) for k in keys]
    if "暴击" in labels and "暴伤" in labels:
        labels.remove("暴击")
        labels.remove("暴伤")
        labels.insert(0, "双暴")
    return ("和" if len(labels) == 2 else "、").join(labels)


def _match(items, cost, options):
    """Consider every assignment with the fewest changes; ties are not slot errors."""
    group = [i for i in items if i["cost"] == cost]
    if not rows(options) or any(not rows(opt) or len(opt) != len(group)
                               or any(not isinstance(k, str) or k not in _LEGAL[cost] for k in opt)
                               for opt in options):
        return {}, ""
    actual = [i["main"] if i["resource"] and i["main"] in _LEGAL[cost] else None for i in group]
    layouts = {p for opt in options for p in permutations(opt)}
    changes = {p: sum(a is not None and a != b for a, b in zip(actual, p)) for p in layouts}
    least = min(changes.values())
    best = [p for p in layouts if changes[p] == least]
    decisions = {}
    for n, (item, main) in enumerate(zip(group, actual)):
        if not main:
            continue
        choices = {p[n] for p in best}
        if choices == {main} and (None not in actual or all(main in opt and len(set(opt)) == 1 for opt in options)):
            decisions[item["position"]] = ("ok", "")
        elif main not in choices:
            target = "或".join(_NAMES.get(k, k) for k in sorted(choices))
            decisions[item["position"]] = ("change", target)
    # A tied slot choice or coupled alternatives must be described as a group.
    if least and (sum(v[0] == "change" for v in decisions.values()) < least
                  or least > 1 and len(best) > 1):
        combos = ["＋".join(_NAMES.get(k, k) for k in option) for option in options]
        if least > 1 and len(best) > 1:
            # Individual alternatives are coupled. Avoid implying two copies
            # of an attribute are permitted merely because either slot can hold it.
            decisions = {pos: (state, "" if "或" in target else target)
                         for pos, (state, target) in decisions.items()}
        return decisions, f"{cost} 费主属性可凑" + "或".join(combos)
    return decisions, ""


def _mains(e):
    items, layout, options = e["items"], e.get("layout"), rows(e.get("main_options"))
    if layout not in ("43311", "44111") or any(i["cost"] not in _LEGAL for i in items):
        return {}, []
    costs = list(map(int, layout))
    fees = list(dict.fromkeys(costs))
    if len(options) != len(fees):
        return {}, []
    if Counter(costs) != Counter(i["cost"] for i in items):
        return {}, ["声骸费用可按 " + "＋".join(layout) + " 搭配"]
    decisions, hints = {}, []
    for fee, opts in zip(fees, options):
        if fee == e.get("conditional_cost") or (fee == 3 and e.get("unknown_three_cost")):
            continue
        matches, hint = _match(items, fee, opts)
        decisions.update(matches)
        if hint:
            hints.append(hint)
    return decisions, hints


def main_only_hints(e, echoes):
    """Use the same cost-group decisions on web and QQ, without effect rules."""
    items = e["items"]
    expected = {4: ("固定攻击", 150), 3: ("固定攻击", 100), 1: ("固定生命", 2280)}
    for item, raw in zip(items, echoes, strict=True):
        cost = item["cost"]
        if not item["resource"] or item["main"] not in _LEGAL.get(cost, ()):
            item["main"] = None
            continue
        # The fixed secondary stat must agree when present. Its full value
        # applies only at gold level 25, never to an unlevelled echo.
        for prop in rows(obj(raw).get("main_props")):
            key, value = stat(prop)
            if key and key.startswith("固定"):
                fixed, maximum = expected[cost]
                if key != fixed or (item["quality"] == 5 and item["level"] == 25 and value != maximum):
                    item["main"] = None
    if any(i["cost"] == 3 and not i["main"] for i in items):
        e["unknown_three_cost"] = True
    decisions, hints = _mains(e)
    for i in items:
        state, target = decisions.get(i["position"], ("", ""))
        if state == "change" and target:
            verb = "换" if i["score"] not in (None, 50) else "主属性可选"
            hints.append(f"第 {i['position']} 件（{i['cost']} 费）{verb}{target}")
    if len(decisions) == 5:
        correct = sum(state == "ok" for state, _ in decisions.values())
        hints.insert(0, f"主属性匹配 {correct}/5")
    elif not hints or any(not i["main"] for i in items):
        hints.append("主属性组合资料不足")
    return hints


def _roll_tips(item, weights, maximum, main_target):
    """Short slot label and separate farming instruction, from the same targets."""
    held = item["roll_keys"]
    ranked = sorted(weights, key=weights.get, reverse=True)
    keep = [k for k in ranked if k in held and 2 * weights[k] >= maximum]
    # A tied fifth choice is already as valuable at the same roll quality.
    weakest = min(weights[k] for k in held)
    missing = [k for k in ranked if k not in held and weights[k] > weakest]
    focus = [k for k in missing if 2 * weights[k] >= maximum]
    if not focus and missing and weights[missing[0]] >= weights[ranked[4]]:
        focus = missing[:1]
    retained = "保留" + _names(keep) + "，" if keep else ""
    if not focus:
        lower = [c for c in item["contributions"] if c["weight"] and c["value"] < c["maximum"]]
        if lower:
            c = max(lower, key=lambda x: (x["weight"], -x["tier"]))
            unit = "" if c["unit"] == "flat" else "%"
            target = f"{_names([c['stat']])}要高于 {c['value']:g}{unit}"
            return retained + target, retained + target
        focus = missing[:1]
    if focus:
        focus = focus[:2]
        want = "再追" + _names(focus) if keep else "副词条优先" + _names(focus)
        detail = retained + want
        crit = {"暴击", "暴伤"}
        if crit <= set(keep + focus) and not crit <= set(keep):
            other = [k for k in keep if k not in crit]
            extra = [k for k in focus if k not in crit]
            plan = ("保留" + _names(other) + "，" if other else "") + "副词条优先双暴"
            # Every target stays in the slot detail. Shorten only a lower-weight
            # roll already named by this double-crit summary's main target.
            repeated = (len(extra) == 1 and _names(extra) == main_target
                        and weights[extra[0]] < min(weights[k] for k in crit))
            if extra and not repeated:
                plan += "，再看" + _names(extra)
        else:
            plan = detail
        return detail, plan
    return "", ""


def _annotations(result):
    if obj(result).get("schema") != "wuwa-progress-v1" or result.get("game") != GAME:
        return [], []
    e = obj(result.get("equipment"))
    weights, items = obj(e.get("weights")), rows(e.get("items"))
    if (e.get("template_status") != "approved" or e.get("positions_verified") is not True
            or len(items) != 5 or any(obj(i).get("position") != n for n, i in enumerate(items, 1))
            or set(weights) != set(STATS) or any(type(v) is not int or v < 0 for v in weights.values())
            or not max(weights.values())):
        return [], []
    maximum = max(weights.values())
    decisions, hints = _mains(e)
    marks = []
    for item in items:
        pos, count = item["position"], item["received"]
        if not item["resource"] or not integer(count, 5, 0):
            continue
        main, target = decisions.get(pos, ("", ""))
        keys = rows(item.get("roll_keys"))
        tones = [""] * count
        if len(keys) == count:
            tones = ["" if key not in weights else "none" if not weights[key] else
                     "high" if 2 * weights[key] >= maximum else "low" for key in keys]
        score = item["score"]
        if not main and not any(tones) and score is None:
            continue
        tip = plan = ""
        if main == "change" and target:
            if score == 50:
                tip = f"副词条满分，建议保留。主属性可选{target}"
            else:
                tip = f"主属性选{target}"
        if score is not None and score < 50 and len(keys) == 5 and all(tones):
            roll, plan = _roll_tips(item, weights, maximum, target)
            tip = "，".join(filter(None, (tip, roll)))
        mark = dict(position=pos, score=f"{score:.2f}" if score is not None else None,
                    limit=50, main=main, tip=tip, tones=tones)
        if score is not None:
            mark["grade"] = item["grade"]
        marks.append((mark, target, plan))
    return marks, hints


def marks(result):
    """Slot marks in original order, with no account data or resource identifiers."""
    return [mark for mark, _, _ in _annotations(result)[0]]


def advice(result):
    annotations, lines = _annotations(result)
    if not annotations:
        return "", []
    e = result["equipment"]
    gear = ""
    if e["score"] is not None:
        gear = f"声骸品质 {e['score']:.2f} / 250（{e['grade']}）"
    elif e["known_score"] is not None:
        gear = f"声骸已评 {e['scored_count']} 件，小计 {e['known_score']:.2f} 分"
    correct = [a["position"] for a, _, _ in annotations if a["main"] == "ok"]
    certain = len(annotations) == 5 and all(a["main"] for a, _, _ in annotations)
    overview = f"主属性匹配 {len(correct)}/5" if certain else ""
    # Never send a player to replace a perfect roll or choose a disputed slot.
    ranked = sorted(annotations, key=lambda row: (
        row[0]["main"] != "change", float(row[0]["score"] or 50)))
    if overview:
        lines.insert(0, overview)

    shown = 0
    for a, target, plan in ranked:
        if len(lines) >= 4 or shown >= 2:
            break
        if a["score"] == "50.00" or not a["main"]:
            continue
        pos = a["position"]
        cost = e["items"][pos - 1]["cost"]
        if a["main"] == "change" and target:
            verb = "换" if a["score"] is not None else "主属性可选"
            line = f"第 {pos} 件（{cost} 费）{verb}{target}"
            lines.append(line + ("，" + plan if plan else ""))
        elif a["main"] == "ok" and plan:
            lines.append(f"第 {pos} 件" + plan)
        else:
            continue
        shown += 1
    if gear and all(a["score"] == "50.00" for a, _, _ in annotations):
        if len(lines) < 4:
            lines.append("已评分的声骸副词条都已满分")
    if len(lines) < 2 and not certain and correct:
        positions = "、".join(map(str, correct))
        lines.append(f"第 {positions} 件主属性合适")
    if len(lines) < 2 and any(a["score"] != "50.00" for a, _, _ in annotations):
        weights = e["weights"]
        best = sorted(weights, key=weights.get, reverse=True)
        focus = [k for k in best if 2 * weights[k] >= weights[best[0]]]
        lines.append("副词条优先" + _names(focus))
    return gear, lines
