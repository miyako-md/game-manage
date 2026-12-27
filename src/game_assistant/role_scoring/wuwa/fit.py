"""Compare only verified reference conditions. No combat simulation."""
from collections import Counter

from .echo import stat
from ._effects import LEADS, SONATAS
from .rules import integer, obj, rows


def _panel(obs, name):
    numbers = []
    for panel in rows(obs.get("panels")):
        matches = [value for key, value in map(stat, rows(panel)) if key == name]
        if len(matches) > 1:
            return None
        numbers.extend(matches)
    if numbers and all(x == numbers[0] for x in numbers):
        return numbers[0]
    return None


def _fmt(value):
    if 0 < value < 0.001:
        return "不足 0.001"
    return f"{float(value):.10f}".rstrip("0").rstrip(".")


def panel_hints(obs, t):
    ctx = obj(obs.get("panel_context"))
    energy, crit = _panel(obs, "效率"), _panel(obs, "暴击")
    if ctx.get("current_total") is not True:
        energy = crit = None
    chain = obs.get("chain")
    notes = []
    if t.get("no_energy") is True:
        notes.append("本玩法无共鸣能量需求")
    elif cap := obj(t.get("cap")):
        label, limit = cap.get("label"), cap.get("limit")
        if not label or not integer(limit, 1000) or energy is None:
            notes.append("增益上限或总效率待核")
        else:
            gap = limit - energy
            status = f"距上限 {_fmt(gap)} 个百分点" if gap > 0 else "已达到上限参考"
            notes.append(f"{label} · 总效率 {_fmt(energy)}%，上限参考 {limit}%，{status}，循环另核")
    else:
        rule = obj(obj(t.get("energy")).get(ctx.get("rotation"))) if isinstance(ctx.get("rotation"), str) else {}
        limit = rule.get("minimum")
        chains = rule.get("chains")
        if (energy is None or not integer(limit, 1000) or not rule.get("label")
                or chains and (not integer(chain, 6, 0) or not chains[0] <= chain <= chains[1])
                or "chain" in rule and rule["chain"] != chain):
            notes.append(t.get("checkpoint") or "共鸣效率面板或适用循环待核")
        else:
            label = rule["label"]
            delta = limit - energy
            gap = (f"低于参考 {_fmt(delta)} 个百分点" if delta > 0 else
                   "尚未超过参考" if not delta and rule.get("strict") else "达到参考")
            ref = ("约 " if rule.get("approx") else "") + str(limit)
            if rule.get("upper"):
                ref += f"–{rule['upper']}"
                if delta <= 0:
                    gap = "达到参考下限"
            if rule.get("strict"):
                ref = "超过 " + ref
            notes.append(f"{label}，共鸣效率 {_fmt(energy)}%，参考 {ref}%，{gap}")
    policy = obj(t.get("crit"))
    if (crit is None or ctx.get("uncapped") is not True or not policy.get("scope")
            or not integer(chain, 6, 0)):
        return notes + ["暴击原值、共鸣链或适用条件待核"]
    extra = obj(policy.get("bonus"))
    if extra and (not integer(extra.get("chain"), 6, 0) or not integer(extra.get("points"), 1000)
                  or not extra.get("label")):
        return notes + ["暴击增益规则待核"]
    if extra and chain >= extra["chain"] and type(ctx.get("included")) is not bool:
        return notes + ["暴击是否已含触发增益待核"]
    conversion = max((n for c, n in obj(policy.get("conversion")).items()
                      if str(c) in "0123456" and len(str(c)) == 1 and int(c) <= chain
                      and integer(n, 1000, 0)), default=0)

    def describe(value, period):
        over = max(0, value - 100)
        used = min(conversion, over)
        converted = f"可转化 {_fmt(used)} 个百分点，" if used else ""
        remaining = f"溢出 {_fmt(over - used)} 个百分点" if over > used else "未见未转化的超额"
        return f"{policy['scope']} · {period}暴击 {_fmt(value)}%，{converted}{remaining}"

    if extra and chain >= extra["chain"]:
        if ctx["included"]:
            notes.append(describe(crit, extra["label"] + "（已含增益）"))
        else:
            notes.append(describe(crit, "常态"))
            notes.append(describe(crit + extra["points"], extra["label"] + "触发时"))
    else:
        notes.append(describe(crit, "当前"))
    return notes


def main_hints(items, t):
    cost = t.get("cost")
    if cost not in ("43311", "44111") or any(i["cost"] is None for i in items):
        return ["费用缺失或冲突，主项组合待核"]
    if sorted(i["cost"] for i in items) != sorted(map(int, cost)):
        return [f"费用组合偏离参考 {cost}"]
    notes = []
    for fee, choices in zip(dict.fromkeys(map(int, cost)), t["mains"], strict=True):
        group = [i for i in items if i["cost"] == fee]
        known = Counter(i["main"] for i in group if i["main"])
        compatible = any(known <= Counter(option) for option in choices)
        if not compatible:
            allowed = set(x for option in choices for x in option)
            bad = [i for i in group if i["main"] and i["main"] not in allowed]
            prefix = "、".join(f"第 {i['position']} 件{i['main']}" for i in bad) or f"{fee} 费组合"
            notes.append(prefix + "偏离参考 " + " 或 ".join("＋".join(x) for x in choices))
        elif sum(known.values()) == len(group):
            notes.append(f"{fee} 费" + "＋".join(known.elements()) + "符合主项组合")
        if any(not i["main"] for i in group):
            notes.append(f"{fee} 费主项待核")
    return notes


def sonata_hints(items, t, lead):
    kinds = {}
    for item in items:
        if item["sonata"] and item["resource"]:
            kinds.setdefault(item["sonata"], set()).add(item["resource"])
    counts = {k: len(v) for k, v in kinds.items()}
    unknown = sum((not i["sonata"] or not i["resource"]) and i["reason"] != "该位置未装备"
                  for i in items)
    conflict = any(i["sonata"] and i["claimed"] is not None and
                   (not integer(i["claimed"], 5) or
                    not counts.get(i["sonata"], 0) <= i["claimed"] <= counts.get(i["sonata"], 0) + unknown)
                   for i in items)
    first_item = items[lead - 1] if integer(lead, 5) else {}
    first = first_item.get("name")
    pairs = t["pairs"]
    complete = [name for name, needs in pairs if Counter(needs) <= Counter(counts)]
    if conflict:
        return ["合鸣种类与来源件数冲突，首位搭配待核"]
    possible = any(sum(max(0, n - counts.get(s, 0)) for s, n in needs.items()) <= unknown
                   for _, needs in pairs)
    notes = ["合鸣件数已凑齐，触发条件另核" if complete else
             "合鸣种类或归属待核" if possible else "合鸣未凑齐，按同套不同种类计件"]
    for name, count in counts.items():
        if name not in SONATAS:
            notes.append("合鸣名称与件数规则待核")
            continue
        _, thresholds = SONATAS[name]
        notes.append(f"{name} {count}/{max(thresholds)} 种")
        for n, effect in thresholds.items():
            if count >= n:
                notes.append(f"{name} {n} 件已齐 · 效果条件为{effect}")
    if not first:
        notes.append("首位待核，参考 " + t["lead_note"])
    elif first in (complete or [name for name, _ in pairs]):
        if first not in LEADS or first_item.get("cost") != LEADS[first][0]:
            notes.append("首位费用待核")
        else:
            notes.append(f"第 {lead} 格首位符合参考 · {first} · {LEADS[first][2]}")
    else:
        notes.append(f"第 {lead} 格首位与参考不符，参考 " + t["lead_note"])
    return notes


def fit_hints(obs, t, items):
    if not t.get("fit_version"):
        return ["主项、首位及合鸣资料待审核"]
    pairs, mains = rows(t.get("pairs")), rows(t.get("mains"))
    if (not pairs or any(not isinstance(pair, list) or len(pair) != 2
                         or not isinstance(pair[0], str) or not obj(pair[1])
                         or not all(integer(n, 5) for n in pair[1].values())
                         or sum(pair[1].values()) != 5 for pair in pairs)
            or not isinstance(t.get("lead_note"), str)
            or len(mains) != (2 if t.get("cost") == "44111" else 3)
            or any(not rows(opts) or any(not rows(o) or not all(isinstance(k, str) for k in o)
                                        for o in opts) for opts in mains)):
        return ["主项或合鸣规则不完整"]
    hints = main_hints(items, t) + sonata_hints(items, t, obs.get("lead"))
    if t.get("conditional"):
        hints.append("仅核对组合，另核适用条件 · " + t["conditional"])
    return hints
