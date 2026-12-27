"""Normalize one isolated NteRole. Provenance flags come from the caller only."""

import re
from datetime import date

SKILLS = ("普攻", "变轨", "终结", "援护")
SLOTS = ("角色", "弧盘", *SKILLS)
IDENTITY = ("role_id", "form", "version", "play")


def mapping(value):
    return value if isinstance(value, dict) else {}


def rows(value):
    return value if isinstance(value, list) else []


def integer(value, low, high):
    return value if type(value) is int and low <= value <= high else None


def approved(template, observation):
    return (isinstance(template, dict) and template.get("status") == "approved"
            and all(isinstance(observation.get(k), str) and observation[k]
                    and template.get(k) == observation[k] for k in IDENTITY)
            and all(isinstance(template.get(k), str) and template[k].strip()
                    for k in ("revision", "source")))


def _skills(raw, ids, aliases, kinds, bonuses):
    found = {key: set() for key in SKILLS}
    conflicts = set()
    for item in rows(raw):
        item = mapping(item)
        by_id = ids.get(str(item.get("id", "")))
        by_name = aliases.get((str(item.get("type", "")), str(item.get("name", ""))))
        if by_id and by_name and by_id != by_name:
            conflicts.update((by_id, by_name))
        elif (key := by_id or by_name) in found:
            found[key].add(integer(item.get("level"), 1, 11))
    result = {}
    for key, values in found.items():
        conflict = key in conflicts or len(values) > 1
        level = next(iter(values)) if values and not conflict else None
        kind = kinds.get(key)
        bonus = integer(bonuses.get(key), 0, 1)
        base = None
        if kind == "base" or (kind is None and bonus == 0):
            base = level
        elif kind == "display" and level and bonus is not None:
            base = level - bonus
        result[key] = dict(base=integer(base, 1, 10), read=level,
                           display=level if kind == "display" else None,
                           conflict=conflict)
    return result


def adapt_role(role, *, form, version, play, observed_at=None, skill_ids=None,
               aliases=None, level_kinds=None, bonuses=None, role_stage=None,
               passives=None, weapon_empty=False, locked=(), board_complete=False,
               empty_cells=None):
    """Accept a parsed NteRole or its model_dump. Never merge raw metadata into policy."""
    raw = mapping(role.model_dump() if hasattr(role, "model_dump") else role)
    weapon = mapping(raw.get("weapon"))
    suit = mapping(raw.get("suit"))
    stamp = None
    try:
        stamp = date.fromisoformat(str(observed_at)[:10]).isoformat()
    except ValueError:
        pass
    return dict(
        role_id=str(raw.get("id") or ""), form=form, version=version, play=play,
        observed_at=stamp, role_level=raw.get("level"), weapon_level=weapon.get("level"),
        weapon_empty=weapon_empty is True and raw.get("weapon") is None,
        role_stage=role_stage, weapon_stage=weapon.get("breakthrough_level"),
        passives=mapping(passives), locked=[k for k in SKILLS if k in locked],
        # Keep duplicate IDs visible to the display-only guide. Never derive
        # a base level from these observations or use city/passive slots.
        skill_rows=[{key: item.get(key) for key in ("id", "name", "type", "level")}
                    for item in rows(raw.get("skills")) if isinstance(item, dict)],
        skills=_skills(raw.get("skills"), mapping(skill_ids), mapping(aliases),
                       mapping(level_kinds), mapping(bonuses)),
        board_complete=board_complete is True and all(
            isinstance(suit.get(k), list) for k in ("core", "pie")),
        empty_cells=integer(empty_cells, 0, 20),
        suit={key: suit.get(key) for key in ("core", "pie", "activation_count", "id")},
    )


def safe_label(value):
    if isinstance(value, str) and re.fullmatch(r"[\u4e00-\u9fffA-Za-z0-9·ⅠⅡⅢⅣ、！]{1,24}", value):
        return value
    return ""
