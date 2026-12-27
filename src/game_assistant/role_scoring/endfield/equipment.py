"""Match one whole plan at a time. No gear points or inferred etching levels."""

from collections import Counter
from itertools import permutations

from .observation import obj, rows

SLOTS = ("bodyEquip", "armEquip", "firstAccessory", "secondAccessory")
NAMES = ("护甲", "护手", "配件一", "配件二")
KINDS = ("基础", "附加", "技能")


def identifier(value):
    return value if isinstance(value, str) and value else None


def read_slots(data, catalog):
    items = rows(data.get("equipment"))
    instances = Counter(identifier(x.get("instance_id")) for x in items)
    slots = []
    for i, slot in enumerate(SLOTS):
        found = [x for x in items if x.get("slot") == slot]
        row = found[0] if found else {}
        instance = identifier(row.get("instance_id"))
        definition = identifier(row.get("id"))
        gear = obj(catalog.get(definition))
        if gear.get("status", "approved") != "approved":
            gear = {}
        entry = dict(slot=NAMES[i], status="未读到")
        if len(found) > 1 or (instance and instances[instance] > 1):
            entry["status"] = "冲突"
        elif row.get("empty") is True:
            entry["status"] = "冲突" if definition or instance else "空置"
        elif row:
            if gear.get("slot") != ("配件" if i >= 2 else NAMES[i]):
                entry["status"] = "部位冲突" if gear else "定义待核"
            else:
                entry.update(status="已确认", model=gear.get("model"), series=gear.get("series"))
        slots.append(entry)
    return slots


def compare(slot, rule):
    position = "配件" if slot["slot"] in NAMES[2:] else slot["slot"]
    if rule.get("slot", position) != position:
        return False
    if slot["status"] == "空置":
        return False
    if slot["status"] != "已确认":
        return None
    unknown = False
    for key, wanted in rule.items():
        if key == "slot":
            continue
        if not slot.get(key) or not wanted:
            unknown = True
        elif slot[key] != wanted:
            return False
    return None if unknown else True


def match(slots, plan):
    rules = plan.get("items")
    if not isinstance(rules, list) or len(rules) != 4 or not all(isinstance(x, dict) for x in rules):
        return dict(name=plan["name"], status="待核", differences=[])
    # Permute requirements, never reuse a slot. Slot-specific constraints stay
    # attached to each rule. A possible completion beats every contradiction.
    def attempt(order):
        checks = [compare(slot, rule) for slot, rule in zip(slots, order)]
        return (checks.count(False), checks.count(None), checks)

    attempts = [(attempt(order), order) for order in permutations(rules)]
    (bad, unknown, checks), _ = min(attempts, key=lambda v: v[0][:2])
    # A mismatch in one arbitrary accessory permutation is not a definite fix.
    # Retain a replacement only if every equally good assignment agrees on it.
    changes = []
    if bad and not unknown:
        best = [(states, order) for (b, u, states), order in attempts if (b, u) == (bad, unknown)]
        for i, state in enumerate(checks):
            if state is not False:
                continue
            rule = best[0][1][i]
            position = NAMES[i] if i < 2 else "配件"
            if (rule.get("slot", position) == position
                    and all(flags[i] is False and order[i] == rule for flags, order in best)
                    and (rule.get("model") or rule.get("series"))):
                changes.append(dict(slot=NAMES[i], model=rule.get("model"), series=rule.get("series"),
                                    empty=slots[i]["status"] == "空置"))
    return dict(name=plan["name"], status="不符" if bad else "待核" if unknown else "符合",
                changes=changes, differences=[NAMES[i] for i, value in enumerate(checks) if value is False])


def gem_result(weapon, template):
    gem = obj(weapon.get("gem"))
    terms = rows(gem.get("terms"))
    ref = obj(obj(template.get("weapons")).get(identifier(weapon.get("id"))))
    needs = ref.get("terms") or []
    aliases = obj(template.get("aliases"))
    known = [x.get("name") for x in terms if identifier(x.get("name")) in aliases]
    result = dict(status="待核", coverage=None, categories=[], known=known)
    if (ref.get("status", "approved") != "approved" or not ref.get("name")
            or len(needs) != 3 or not all(needs) or not ref.get("revision")):
        return result
    result.update(weapon=ref["name"], revision=ref["revision"])
    if (gem.get("weapon_id", weapon.get("id")) != weapon.get("id")
            or gem.get("weapon_instance_id", weapon.get("instance_id")) != weapon.get("instance_id")):
        result.update(status="绑定冲突", known=[])
        return result
    if weapon.get("gem_empty") is True:
        result["status"] = "冲突" if gem else "未装基质"
        return result
    groups = {kind: [] for kind in KINDS}
    unknown = len(terms) != len(gem.get("terms") or []) if isinstance(gem.get("terms"), list) else True
    for term in terms:
        alias = aliases.get(identifier(term.get("name")))
        if not alias or alias[0] not in groups:
            unknown = True
        else:
            groups[alias[0]].append(alias[1])
    for kind, need in zip(KINDS, needs):
        values = groups[kind]
        actual = values[0] if len(values) == 1 else None
        if actual:
            state = "符合" if actual == need else "不符"
        elif values:
            state = "冲突"
        else:
            state = "缺项" if gem.get("complete") is True and not unknown else "待核"
        result["categories"].append(dict(kind=kind, need=need, actual=actual, status=state))
    states = [x["status"] for x in result["categories"]]
    if not unknown and "冲突" not in states and "待核" not in states:
        result.update(coverage=states.count("符合"), status="已核")
    return result


def equipment(data, template):
    slots = read_slots(data, obj(template.get("catalog")))
    plans = [match(slots, plan) for plan in rows(template.get("plans"))
             if plan.get("status", "approved") == "approved"]
    outcomes = {p["status"] for p in plans}
    fit = ("符合" if "符合" in outcomes else "不符" if outcomes == {"不符"} else "待核")
    series = Counter(s["series"] for s in slots if s.get("series"))
    uncertain = sum(not s.get("series") and s["status"] != "空置" for s in slots)
    sets = []
    for name, count in series.items():
        audited = name in template.get("three_piece", [])
        active = None
        if audited and (count >= 3 or count + uncertain < 3):
            active = count >= 3
        sets.append(dict(series=name, count=count, active=active, audited=audited))
    gem = gem_result(obj(data.get("weapon")), template)
    status = "partial" if data.get("weapon") or data.get("equipment") else "unavailable"
    if (fit != "待核" and gem["status"] in ("已核", "未装基质")
            and all(s["status"] in ("已确认", "空置") for s in slots)):
        status = "complete"
    return dict(status=status, slots=slots, sets=sets, fit=fit, plans=plans, gem=gem,
                other=sum(x.get("slot") not in SLOTS for x in rows(data.get("equipment"))),
                forging="未提供精锻详情")
