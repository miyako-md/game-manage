"""Adapt one scoped, retained local role-detail envelope. Never merge list readings."""
from datetime import datetime

from ...wuwa_role_detail import matches_rover_attribute, role_detail_data
from .rules import GAME, SKILLS, integer, obj, rows


# Exhaustive reviewed ID list, not a rarity or suffix rule. See role-scoring-wuwa-fields.md.
_WEAPON_70 = {
    "21010011": 1, "21010012": 2, "21020011": 1, "21020012": 2,
    "21030011": 1, "21030012": 2, "21040011": 1, "21040012": 2,
    "21050011": 1, "21050012": 2,
}


def _id(value):
    return str(value) if type(value) in (str, int) and str(value).strip() else None


def _chain(data):
    raw = data["role"].get("chain_unlock_num")
    chain = rows(data.get("chain_list"))
    if chain:
        if len(chain) != 6 or any(not integer(obj(x).get("order"), 6)
                                  or type(x.get("unlocked")) is not bool for x in chain):
            return None
        count = sum(x["unlocked"] for x in chain)
        if sorted(x["order"] for x in chain) != list(range(1, 7)):
            return None
        if any(x["unlocked"] != (x["order"] <= count) for x in chain):
            return None
        if raw is None:
            return count
        if count != raw:
            return None
    return raw if integer(raw, 6, 0) else None


def adapt_detail(payload, *, account_id, server_id, character_id, observed_at,
                 game_version, mode, evidence=None):
    """evidence belongs to the trusted caller, never copy it from a player payload."""
    data = role_detail_data(payload, character_id)
    if (not data or "data" not in payload or not _id(character_id)
            or _id(payload.get("role_id")) != _id(account_id)
            or _id(payload.get("server_id")) != _id(server_id)
            or not isinstance(mode, str) or not isinstance(game_version, str)):
        return {}
    try:
        stamp = datetime.fromisoformat(observed_at) if isinstance(observed_at, str) else observed_at
        if not isinstance(stamp, datetime) or stamp.utcoffset() is None:
            return {}
    except ValueError:
        return {}

    facts = obj(evidence)
    role = data["role"]
    if not matches_rover_attribute(character_id, role):
        return {}
    values = [v for v in (role.get("level"), data.get("level")) if v is not None]
    level = values[0] if values and all(integer(v, 90) and v == values[0] for v in values) else None
    weapon = obj(data.get("weapon_data"))
    item = obj(weapon.get("weapon"))
    equipped = _id(item.get("weapon_id"))
    if equipped and (not equipped.isascii() or not equipped.isdecimal() or equipped.startswith("0")):
        equipped = None
    levels = {"角色": level, "武器": weapon.get("level") if equipped else None}
    conflicts = []
    if len(values) > 1 and level is None:
        conflicts.append("角色等级冲突")
    extra = {}
    if (weapon.get("weapon_id") is not None and _id(weapon["weapon_id"]) != equipped):
        levels["武器"] = None
        conflicts.append("武器编号冲突")
        extra["weapon_conflict"] = True
    elif equipped in _WEAPON_70:
        star = item.get("weapon_star_level")
        limit = obj(obj(facts.get("caps")).get("武器")).get("limit")
        if ((star is not None and (type(star) is not int or star != _WEAPON_70[equipped]))
                or (limit is not None and not integer(limit, 70))
                or (weapon.get("level") is not None and not integer(weapon["level"], 70))
                or (integer(limit, 70) and integer(weapon.get("level"), 70) and limit < weapon["level"])):
            extra["weapon_conflict"] = True
            levels["武器"] = None
            conflicts.append("武器资料冲突")
        elif facts.get("unarmed") is not True:
            extra["weapon_maximum"] = 70
    if facts.get("unarmed") is True:
        if equipped or weapon.get("level") is not None:
            levels["武器"] = None
            extra["weapon_conflict"] = True
            conflicts.append("武器装备状态冲突")
        else:
            levels["武器"] = "未装备"
    detail_levels = {}
    skills = rows(data.get("skill_list"))
    ids = [_id(obj(obj(x).get("skill")).get("id")) for x in skills]
    ordinary_alias = any(obj(obj(x).get("skill")).get("type") == "普通攻击" for x in skills)
    for key in SKILLS:
        matching = [x for x in skills
                    if obj(obj(x).get("skill")).get("type") == key]
        if len(matching) > 1:
            conflicts.append(key + "重复")
        value = matching[0].get("level") if len(matching) == 1 else None
        skill_id = _id(matching[0]["skill"].get("id")) if len(matching) == 1 else None
        if key == "常态攻击" and matching and ordinary_alias:
            conflicts.append(key + "类型冲突")
            levels[key] = None
            continue
        if skill_id and ids.count(skill_id) > 1:
            conflicts.append(key + "编号冲突")
            levels[key] = None
            continue
        if key in rows(facts.get("locked")):
            value = "未解锁" if value is None and len(matching) <= 1 else None
        elif facts.get("base_levels") is not True and key not in rows(facts.get("base_levels")):
            # A display reading is not evidence of an upgradeable base level.
            if integer(value, 10):
                detail_levels[key] = value
            value = None
        levels[key] = value

    # normalize() preserves every list index (including null). This proves
    # archive order only, never the active lead, tuning count or empty slots.
    source = payload["provenance"]
    raw_positions = (facts.get("raw_detail_positions") is True
                     and source.get("source") == "https://api.kurobbs.com"
                     and source.get("endpoint") == "getRoleDetail")
    phantom = obj(data.get("phantom_data"))
    return dict(game=GAME, form=str(character_id), mode=mode, game_version=game_version,
                observed_at=stamp.isoformat(), chain=_chain(data), levels=levels, conflicts=conflicts,
                detail_levels=detail_levels, **extra,
                caps=obj(facts.get("caps")), nodes=obj(facts.get("nodes")),
                echoes=phantom.get("equip_phantom_list"), positions=raw_positions or facts.get("positions") is True,
                lead=facts.get("lead"), tuning=obj(facts.get("tuning")),
                empty=rows(facts.get("empty")), panel_context=obj(facts.get("panel_context")),
                panels=[rows(x.get("role_attribute_list")) for x in (data, role)])
