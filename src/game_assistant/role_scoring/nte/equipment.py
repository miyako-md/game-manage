"""Board coverage, unlocked properties and potential are distinct facts."""

import re
from decimal import Decimal, ROUND_HALF_UP
from math import isfinite

from .adapter import approved, integer, mapping, rows

SUBS = dict(atkadd="攻击力", atkup="攻击力百分比", critbase="暴击率", critdamagebase="暴击伤害",
            damageupgeneralbase="通用伤害增强", defadd="防御力", defup="防御力百分比",
            hpmaxadd="生命值", hpmaxup="生命值百分比", magbase="环合强度", unbalintensitybase="倾陷强度")
FLAT = {"atkadd", "defadd", "hpmaxadd", "magbase", "unbalintensitybase"}
MAIN = {k: v for k, v in SUBS.items() if k not in {"atkadd", "defadd", "hpmaxadd", "damageupgeneralbase"}}
MAIN.update(healup="治疗加成", damageupchaosbase="暗属性异能伤害增强", damageupcosmosbase="光属性异能伤害增强",
            damageupincantationbase="咒属性异能伤害增强", damageuplakshanabase="相属性异能伤害增强",
            damageupnaturebase="灵属性异能伤害增强", damageuppsychebase="魂属性异能伤害增强",
            damageuppsychicallybase="心灵伤害增强")
QUALITY = {"orange": 1, "purple": .8, "blue": .6}
MODELS = {2: "Ⅱ", 3: "Ⅲ", 4: "Ⅳ"}
STYLES = {2: {1, 2}, 3: {1, 2, 3, 4, 5, 6}, 4: {1, 2, 5, 6}}
SHAPES = {f"cell{area}_style{style}" for area, styles in STYLES.items() for style in styles}

# Same bands as the original NTE rating, applied to each new potential maximum.
_BANDS = ((80, "ACE"), (70, "SSS"), (60, "SS"), (50, "S"),
          (40, "A"), (30, "B"), (20, "C"), (0, "D"))


def display_points(value):
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def potential_grade(score, maximum):
    """Grade the displayed value without rounding individual pieces before summing."""
    points = display_points(score) * 100
    return next(label for percent, label in _BANDS if points >= percent * maximum)


def _stat(item, catalog):
    prop = mapping(item)
    key = str(prop.get("id")).lower()
    value = str(prop.get("value")).strip()
    if key not in catalog or prop.get("name") not in (None, "", catalog[key]):
        return None
    if not re.fullmatch(r"[0-9]{1,8}(?:\.[0-9]{1,8})?%?", value):
        return None
    if value.endswith("%") == (key in FLAT):
        return None
    number = float(value.rstrip("%"))
    if number <= 0 or (key not in FLAT and number > 100):
        return None
    return key


def _geometry(item):
    match = re.fullmatch(r"cell([234])_style([1-9]\d?)_\d+_[a-z]+", str(item.get("id")))
    if not match:
        return None, None
    area, style = map(int, match.groups())
    if item.get("area") is not None and integer(item["area"], 2, 4) != area:
        return None, None
    name = str(item.get("name") or "")
    if name and not name.startswith(MODELS[area] + "型"):
        return None, None
    return area, f"cell{area}_style{style}" if style in STYLES[area] else None


def _weights(t):
    weights = mapping(t.get("weights"))
    if set(weights) != set(SUBS) or not all(
        type(w) in (int, float) and 0 <= w <= 1 and isfinite(w) for w in weights.values()
    ):
        return {}
    return weights


def _denominator(t, kind, main, keys):
    weights = _weights(t)
    if not weights:
        return None
    rule = mapping(t.get("combinations")).get(kind)
    if rule == "all":
        return sum(sorted(weights.values(), reverse=True)[:4])
    # Explicit legal sets grouped by cartridge main or the drive wildcard.
    combos = rows(mapping(rule).get(main if kind == "core" else "*"))
    legal = []
    for combo in combos:
        if len(rows(combo)) != 4 or not all(isinstance(k, str) and k in weights for k in combo):
            return None
        if len(set(combo)) != 4:
            return None
        legal.append(set(combo))
    if set(keys) in legal:
        return max(sum(weights[k] for k in group) for group in legal)
    return None


def _affinities(props, keys, weights):
    """Preserve even invalid rows so subsequent tones never shift."""
    peak = max(weights.values(), default=0)
    if not peak or len(props) > 4:
        return [""] * len(props)
    ids = [str(mapping(p).get("id")).lower() for p in props]
    tones = []
    for key in keys:
        if not key or ids.count(key) != 1:
            tones.append("")
        elif not weights[key]:
            tones.append("none")
        else:
            tones.append("high" if weights[key] >= peak / 2 else "low")
    return tones


def _piece(kind, item, t):
    drive = kind == "pie"
    area, shape = _geometry(item) if drive else (None, None)
    source = str(item.get("id") or "")
    # A suffix by itself, a path or multiple colour tags cannot identify a cartridge.
    identifier = (bool(shape) if drive else
                  bool(re.fullmatch(r"[A-Za-z][A-Za-z0-9]*_(orange|purple|blue)", source))
                  and not source.lower().startswith("cell") and item.get("area") is None)
    quality = source.rpartition("_")[2] if identifier else None
    if quality not in QUALITY or item.get("quality") not in (None, quality):
        quality = None
    level = integer(item.get("level"), 0, 20)
    mains = rows(item.get("main_properties"))
    main = _stat(mains[0], MAIN) if not drive and len(mains) == 1 else None
    main_fit = mapping(t.get("main_fit")).get(main) if main else None
    out = dict(kind=kind, area=area, shape=shape, quality=quality, level=level,
               main=MAIN.get(main), main_value=str(mains[0]["value"]).strip() if main else None,
               main_fit=main_fit if main_fit in ("优先", "可选", "不适用") else "待核",
               unlocked=None, active=None, score=None, maximum=None, pending=[])
    if level is not None and kind in rows(t.get("unlock_every_five")):
        out["unlocked"] = level // 5
    if drive and not shape:
        out["pending"].append("驱动型号或形状待核")
    if not drive and not identifier:
        out["pending"].append("卡带身份待核")
    if not quality:
        out["pending"].append("品质待核")
    props = rows(item.get("properties"))
    keys = [_stat(prop, SUBS) for prop in props]
    weights = _weights(t)
    if quality and t:
        out["tones"] = _affinities(props, keys, weights)
    complete = item.get("substats_complete")
    if (len(keys) != 4 or None in keys or len(set(keys)) != 4
            or (complete is not None and complete is not True)):
        out["pending"].append("副项缺失、重复或数值单位待核")
    else:
        out["stats"] = [SUBS[k] for k in keys]
        if kind in rows(t.get("ordered")) and out["unlocked"] is not None:
            out["active"] = out["stats"][:out["unlocked"]]
    if "fixed_substats" in t and not out["pending"]:
        model = f"{kind}:{quality}:{area}" if drive else f"{kind}:{quality}"
        spec = mapping(mapping(t["fixed_substats"]).get(model))
        # _stat already checked the unit and syntax. Ignore insignificant trailing zeros.
        if any(Decimal(str(prop["value"]).strip().rstrip("%")) != spec.get(key)
               for key, prop in zip(keys, props, strict=True)):
            out["pending"].append("副项规格待核")
            out["tones"] = [""] * len(props)
            out["active"] = None
    if not t or out["pending"]:
        return out
    denominator = _denominator(t, kind, main, keys)
    if not denominator:
        out["pending"].append("副项权重或合法组合待核")
        return out
    maximum = 10 * area if drive else 100
    weight = sum(t["weights"][k] for k in keys)
    score = maximum * QUALITY[quality] * weight / denominator
    out.update(weight=weight, denominator=denominator, score=score, maximum=maximum,
               grade=potential_grade(score, maximum),
               per_cell=score / area if drive else None,
               hits=[SUBS[k] for k in keys if t["weights"][k] > 0])
    if mapping(t.get("combinations")).get(kind) == "all":
        # Only unrestricted templates establish which missing stats can occur.
        peak = max(weights.values())
        out["keep"] = [SUBS[k] for k in SUBS if weights[k] == peak]
        if weight < denominator:
            lowest = min(weights[s] for s in keys)
            absent = [k for k in SUBS if weights[k] > lowest and k not in keys]
            if absent:
                best = max(weights[k] for k in absent)
                out["prefer"] = [SUBS[k] for k in absent if weights[k] == best]
        positive = [w for w in t["weights"].values() if w > 0]
        if len(positive) == 3 and len(out["hits"]) == 3:
            out["three_targets"] = True
        if len(positive) > 4:
            cutoff = sorted(positive, reverse=True)[3]
            if positive.count(cutoff) > 4 - sum(w > cutoff for w in positive):
                out["tied_options"] = [SUBS[k] for k, w in t["weights"].items() if w == cutoff]
    return out


def _set_state(rule, shapes, activation, pending):
    needed = integer(rule.get("distinct_shapes"), 1, len(SHAPES))
    allowed = rule.get("allowed_shapes", sorted(SHAPES))
    check_count = rule.get("activation_is_shape_count", False)
    if (not needed or type(check_count) is not bool or not isinstance(allowed, list)
            or len(allowed) < needed or not all(isinstance(k, str) and k in SHAPES for k in allowed)
            or len(set(allowed)) != len(allowed)
            or rule.keys() - {"distinct_shapes", "allowed_shapes", "activation_is_shape_count"}):
        pending.append("套装条件待核")
        return None, None
    matched = len(shapes.intersection(allowed))
    if check_count and activation != matched:
        pending.append("来源激活数与形状待核")
        return None, None
    return matched >= needed, max(0, needed - matched)


def equipment(obs, template):
    t = template if approved(template, obs) else {}
    suit = mapping(obs.get("suit"))
    cores, drives = rows(suit.get("core")), rows(suit.get("pie"))
    pieces = [_piece(kind, mapping(item), t) for kind in ("core", "pie") for item in rows(suit.get(kind))]
    if t and isinstance(suit.get("core"), list):
        for position, piece in enumerate(pieces, 1):
            if piece["quality"]:
                piece["position"] = position
    blocks = pieces[len(cores):]
    read = sum(b["area"] or 0 for b in blocks)
    scored = [p for p in pieces if p["score"] is not None]
    counted = sum(p["area"] or 0 for p in scored)
    shapes = {b["shape"] for b in blocks if b["shape"]}
    model = integer(t.get("preferred_model"), 2, 4)
    empty = integer(obs.get("empty_cells"), 0, 20)
    inconsistent = (len(cores) > 1 or read > 20 or (empty is not None and read + empty != 20))
    covered = (obs.get("board_complete") is True and len(cores) == 1
               and all(b["shape"] for b in blocks) and not inconsistent
               and (read == 20 or empty is not None))
    subtotal = sum(p["score"] for p in scored) if scored and not inconsistent else None
    complete = covered and subtotal is not None and len(scored) == len(pieces)
    pending = []
    if not t:
        pending.append("空幕模板待核对")
    if inconsistent:
        pending.append("卡带数量或驱动面积冲突")
    elif not covered:
        pending.append("整盘资料待确认")
    for piece in pieces:
        pending.extend(piece["pending"])
    activation = integer(suit.get("activation_count"), 0, 100)
    suit_id = suit.get("id")
    rule = mapping(mapping(t.get("sets")).get(suit_id)) if isinstance(suit_id, str) and suit_id else {}
    state = missing_shapes = None
    if covered and rule and all(p["quality"] for p in pieces):
        state, missing_shapes = _set_state(rule, shapes, activation, pending)
    preferred_main = [MAIN[k] for k, fit in mapping(t.get("main_fit")).items() if k in MAIN and fit == "优先"]
    return dict(status="complete" if complete else "partial" if pieces or activation is not None else "unavailable",
                missing_shapes=missing_shapes, preferred_main=preferred_main,
                revision=t.get("revision"), source=t.get("source"), pieces=pieces,
                score=subtotal if complete else None, maximum=300 if complete else None,
                grade=potential_grade(subtotal, 300) if complete else None,
                subtotal=subtotal, cores=len(cores), read_cells=read, counted_cells=counted,
                empty_cells=20 - read if covered else None, shapes=len(shapes),
                preferred_model=model, preferred_count=sum(b["area"] == model for b in blocks) if model else None,
                activation_count=activation, set_met=state, pending=list(dict.fromkeys(pending)))
