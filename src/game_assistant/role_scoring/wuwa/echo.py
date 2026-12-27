"""Gold echo rolls. Work in tenths and exact fractions until item rounding."""
from fractions import Fraction
import re

from .rules import STATS, TIERS, integer, obj, rounded, rows

_COMMON = (64, 71, 79, 86, 94, 101, 109, 116)
ROLLS = dict.fromkeys(STATS, _COMMON)
ROLLS.update(暴击=tuple(range(63, 106, 6)), 暴伤=tuple(range(126, 211, 12)),
             防御=(81, 90, 100, 109, 118, 128, 138, 147),
             固定攻击=(300, 400, 500, 600), 固定防御=(400, 500, 600, 700),
             固定生命=(3200, 3600, 3900, 4300, 4700, 5100, 5400, 5800),
             效率=tuple(range(68, 125, 8)))
ALIASES = {"暴击率": "暴击", "暴击伤害": "暴伤", "共鸣效率": "效率", "攻击力": "攻击",
           "生命值": "生命", "防御力": "防御", "治疗效果加成": "治疗",
           "共鸣技能伤害加成": "技能", "共鸣解放伤害加成": "解放",
           "普攻伤害加成": "普攻", "重击伤害加成": "重击",
           **{k + "伤害加成": k for k in ("热熔", "冷凝", "导电", "气动", "衍射", "湮灭")}}
MAIN = {"治疗", "热熔", "冷凝", "导电", "气动", "衍射", "湮灭", *STATS}

# Freeze the existing WuWa bands for this display, with ACE above SSS.
# These apply only to completed substat scores, never partial contributions.
_BANDS = ((90, "ACE"), (84, "SSS"), (78, "SS"), (70, "S"), (60, "A"), (48, "B"), (0, "C"))


def quality_grade(score, limit):
    """Use the same hundredths that appear on the card for both item and set."""
    points = round(score * 100)
    return next(label for percent, label in _BANDS if points >= percent * limit)


def denominator(t):
    w = obj(t.get("weights"))
    if (t.get("tiers") != TIERS or set(w) != set(STATS)
            or any(type(v) is not int or v < 0 for v in w.values())):
        return None
    d = sum(sorted(w.values())[-5:])
    return d if d > 0 and t.get("denominator", d) == d else None


def stat(row):
    """Local display values use unsuffixed flat attack/health/defense only."""
    row = obj(row)
    if ("attribute_value" in row and "value" in row and row["attribute_value"] != row["value"]
            or "attribute_name" in row and "name" in row and row["attribute_name"] != row["name"]):
        return None, None
    key = row.get("attribute_name", row.get("name"))
    if not isinstance(key, str):
        return None, None
    key = ALIASES.get(key, key)
    if key not in MAIN:
        return None, None
    raw = str(row.get("attribute_value", row.get("value"))).strip().replace("％", "%")
    unit = row.get("unit")
    if len(raw) > 25 or not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?%?", raw):
        return key, None
    if raw.endswith("%"):
        if unit not in (None, "percent_points"):
            return key, None
        unit = "percent_points"
    if key in ("攻击", "生命", "防御") and unit in (None, "flat"):
        key = "固定" + key
    if key.startswith("固定"):
        if unit not in (None, "flat"):
            return key, None
    elif unit not in ("ratio", "percent_points"):
        return key, None
    return key, Fraction(raw.rstrip("%")) * (100 if unit == "ratio" else 1)


def _text(value):
    return value if isinstance(value, str) and value.strip() else None


def _id(value):
    return str(value) if integer(value, 10**20) else _text(value)


def piece(raw, pos, obs, t, d):
    item = obj(raw)
    prop, group = obj(item.get("phantom_prop")), obj(item.get("fetter_detail"))
    costs = [v for v in (item.get("cost"), prop.get("cost")) if v is not None]
    cost = costs[0] if costs and all(type(x) is int and x in (1, 3, 4) and x == costs[0] for x in costs) else None
    mains = [stat(x) for x in rows(item.get("main_props"))]
    variable = [k for k, v in mains if v and not k.startswith("固定")]
    if any(v is None or not v for _, v in mains) or len(mains) > 2:
        variable = []
    q, lv = item.get("quality"), item.get("level")
    sub = rows(item.get("sub_props"))
    opened = obj(obs.get("tuning")).get(str(pos))
    result = dict(position=pos, resource=_id(prop.get("phantom_id")), instance=_id(item.get("instance_id")),
                  name=_text(prop.get("name")), sonata=_text(group.get("name")), claimed=group.get("num"),
                  cost=cost, main=variable[0] if len(variable) == 1 else None,
                  quality=q if integer(q, 5) else None, level=lv if integer(lv, 25, 0) else None,
                  opened=opened, received=len(sub), contributions=[], score=None, subtotal=None, reason=None)
    def stop(reason):
        result["reason"] = reason
        return result

    if pos in rows(obs.get("empty")):
        return stop("空槽与实装冲突" if item else "该位置未装备")
    if not item:
        return stop("该位置资料未提供")
    if not result["resource"]:
        return stop("声骸归属待核")
    if opened is not None and (not integer(opened, 5, 0) or opened != len(sub)):
        return stop("调谐条数冲突")
    if not isinstance(item.get("sub_props"), list) and opened != 0:
        return stop("副项未提供")
    if q is not None and not integer(q, 5, 1):
        return stop("品质待核")
    if (len(sub) > 5 or q and len(sub) > q or lv is not None and
            (not integer(lv, (q or 5) * 5, 0) or len(sub) > lv // 5)):
        return stop("品质、等级与条数冲突")
    if q and q != 5:
        return stop("非金色，暂不计分")
    if not sub:
        return stop("未调谐" if opened == 0 else "副项未提供")
    if not d:
        return stop("品质模板待核")

    # Preserve original row indices even when one bad roll prevents an item score.
    # Duplicate aliases invalidate both entries, not just the second one.
    parsed = [stat(row) for row in sub]
    keys = [key for key, _ in parsed]
    result["roll_keys"] = [
        key if key in ROLLS and v is not None and v * 10 in ROLLS[key] and keys.count(key) == 1 else None
        for key, v in parsed
    ]
    seen, total = set(), Fraction()
    for index, (key, v) in enumerate(parsed):
        if key not in ROLLS or v is None or v * 10 not in ROLLS[key]:
            return stop(f"副项 {index + 1} 属性、单位或档位待核")
        if key in seen:
            return stop(f"副项 {index + 1} 属性重复")
        seen.add(key)
        maximum = ROLLS[key][-1]
        weight = t["weights"][key]
        gain = 500 * v * weight / (maximum * d)
        total += gain
        result["contributions"].append(dict(index=index, stat=key, value=float(v), weight=weight,
            unit="flat" if key.startswith("固定") else "percent_points", maximum=maximum / 10,
            tier=ROLLS[key].index(v * 10) + 1, gain=rounded(gain)))
    if len(sub) < 5:
        if opened is not None and q == 5:
            result["subtotal"] = rounded(total)
            return stop(f"已开 {opened}/5，当前贡献 {result['subtotal']:.2f}")
        return stop(f"收到 {len(sub)} 条，调谐状态待核")
    if q is None or lv is None:
        result["inferred"] = "以当前装备五条完整副项为据"
    result["score"] = rounded(total)
    result["grade"] = quality_grade(result["score"], 50)
    return result
