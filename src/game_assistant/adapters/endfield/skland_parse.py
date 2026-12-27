"""森空岛响应转为界面能展示的安全、固定字段。"""
from datetime import datetime, timezone
from math import isfinite
import re
from urllib.parse import unquote, urlsplit, urlunsplit

from game_assistant.adapters.endfield.channels import binding_channel, channel_master_id


def obj(value):
    if value is None:
        return {}
    if not isinstance(value, dict):
        raise ValueError('expected object')
    return value


def rows(value):
    if value is None:
        return []
    if not isinstance(value, list) or any(item is not None and not isinstance(item, dict) for item in value):
        raise ValueError('expected object list')
    return [item for item in value if item is not None]


def number(value):
    if value is None or value == '':
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError('expected number')
    parsed = int(value)
    if isinstance(value, float) and value != parsed:
        raise ValueError('expected integer')
    return parsed


def flag(value):
    if value is None:
        return None
    if not isinstance(value, bool):
        raise ValueError('expected boolean')
    return value


def value(value):
    if isinstance(value, dict):
        return value.get("value") if value.get("value") is not None else value.get("key")
    return value


def _utc_ts(value):
    val = number(value)
    if val is None or val <= 0:
        return None
    try:
        return datetime.fromtimestamp(val / (1000 if val > 10**11 else 1), timezone.utc).isoformat()
    except (OverflowError, ValueError, OSError):
        return None


def _optional_utc_ts(value):
    # Optional metadata must not invalidate the rest of an observed operator.
    try:
        return _utc_ts(value)
    except (OverflowError, TypeError, ValueError):
        return None


def parse_roles(data: dict) -> list[dict]:
    found = []
    for app in rows(data.get("list")):
        if app.get("appCode") != "endfield":
            continue
        for binding in rows(app.get("bindingList")):
            if binding.get("isDelete") or binding.get("isDeleted") or binding.get("isBanned"):
                continue
            roles = rows(binding.get("roles"))
            for role in roles:
                if role.get("isBanned") or role.get("isDelete") or role.get("isDeleted"):
                    continue
                role_id, server_id = role.get("roleId"), role.get("serverId")
                if role_id is None or server_id is None:
                    continue
                channel = binding_channel(binding)
                uid = binding.get("uid")
                found.append({"role_id": str(role_id), "server_id": str(server_id),
                              "uid": str(uid) if isinstance(uid, (str, int)) and not isinstance(uid, bool) else "",
                              "channel_id": channel, "channel": channel,
                              "channel_name": binding.get("channelName"),
                              "channel_master_id": channel_master_id(channel),
                              "nickname": str(role.get("nickname") or binding.get("nickName") or "终末地角色")})
    return found


def parse_user_id(data: dict) -> str:
    user_id = obj(data.get("user")).get("id")
    return str(user_id) if user_id is not None and str(user_id) else ""


def _equipment(char: dict) -> list[dict]:
    out = []
    labels = {'bodyEquip': '护甲', 'armEquip': '护手', 'firstAccessory': '配件一', 'secondAccessory': '配件二'}
    for slot in ("bodyEquip", "armEquip", "firstAccessory", "secondAccessory"):
        equipped = obj(char.get(slot))
        if not equipped:
            continue
        item = obj(equipped.get("equipData"))
        out.append({"slot": slot, "slot_name": labels[slot], "slot_label": labels[slot],
                    "id": str(equipped.get("equipId") or item.get("id") or ""),
                    "name": item.get("name"), "rarity": value(item.get("rarity")),
                    "level": value(item.get("level")), "icon_url": item.get("iconUrl")})
    return out


def _text(raw):
    return raw.strip() or None if isinstance(raw, str) else None


def _tactical_icon(raw):
    """Only anonymous Endfield CDN raster images; this does not fetch anything."""
    if (not isinstance(raw, str) or not 1 <= len(raw) <= 1024 or not raw.isascii()
            or any(ord(char) <= 32 or ord(char) >= 127 for char in raw) or '\\' in raw):
        return None
    try:
        url = urlsplit(raw)
        path = unquote(url.path)
        if (url.scheme != 'https' or url.hostname not in ('bbs.hycdn.cn', 'web.hycdn.cn')
                or url.username or url.password or url.port not in (None, 443)
                or '?' in raw or '#' in raw or not path.startswith('/')
                or any(ord(char) <= 32 or ord(char) >= 127 for char in path)
                or '\\' in path or '%' in path or any(part in ('.', '..') for part in path.split('/'))
                or not re.search(r'\.(?:png|jpe?g|webp)\Z', path, re.I)):
            return None
        return urlunsplit(('https', url.hostname, url.path, '', ''))
    except (ValueError, UnicodeError):
        return None


def _tactical_item(raw):
    # Public /card/char documents both direct data and tacticalItemData wrapping.
    # Optional malformed data must not erase otherwise usable operator details.
    if not isinstance(raw, dict):
        return None
    data = raw.get('tacticalItemData')
    data = data if isinstance(data, dict) else raw
    rarity = value(data.get('rarity'))
    if isinstance(rarity, str):
        rarity = _text(rarity)
    elif isinstance(rarity, bool) or not isinstance(rarity, (int, float)):
        rarity = None
    else:
        try:
            if not isfinite(rarity) or rarity < 0:
                rarity = None
        except OverflowError:
            rarity = None
    item = {'name': _text(data.get('name')), 'rarity': rarity,
            'icon_url': _tactical_icon(data.get('iconUrl')) or _tactical_icon(data.get('icon_url')),
            'active_effect': _text(data.get('activeEffect')),
            'passive_effect': _text(data.get('passiveEffect'))}
    # Effects stay as observed templates: no speculative parameter substitution.
    return item if any(field is not None for field in item.values()) else None


def parse_operator(char: dict) -> dict:
    char = obj(char)
    info = obj(char.get("charData"))
    weapon = obj(char.get("weapon"))
    weapon_data = obj(weapon.get("weaponData"))
    gem = obj(weapon.get('gem'))
    gem_data = obj(gem.get('gemData'))
    user_skills = obj(char.get("userSkills"))
    skills = []
    for skill in rows(info.get("skills")):
        skill_id = str(skill.get("id") or "")
        user_skill = obj(user_skills.get(skill_id))
        matches = skill_id and user_skill.get("skillId") in (None, "", skill_id)
        skills.append({"id": skill_id, "name": skill.get("name"),
                       "level": number(user_skill.get("level")) if matches else None,
                       "icon_url": skill.get("iconUrl")})
    # Some responses repeat the instance ID in charId, others the definition.
    # Preserve a third, conflicting identity as a flag, never as a second ID.
    alternate = char.get("charId")
    conflict = (alternate not in (None, "") and info.get("id") and
                str(alternate) not in (str(char.get("id") or ""), str(info["id"])))
    return {**({"identity_conflict": True} if conflict else {}),
            "id": str(char.get("id") or info.get("id") or ""),
            "char_id": str(info.get("id") or char.get("charId") or char.get("id") or ""), "name": info.get("name"),
            "obtained_at": _optional_utc_ts(char.get("ownTs")),
            "level": number(char.get("level")), "rarity": value(info.get("rarity")),
            "potential": number(char.get("potentialLevel")), "evolve_phase": number(char.get("evolvePhase")),
            "profession": value(info.get("profession")), "property": value(info.get("property")),
            "avatar_url": info.get("avatarSqUrl") or info.get("avatarRtUrl"),
            "weapon": {"id": weapon_data.get("id"), "name": weapon_data.get("name"),
                       "level": number(weapon.get("level")), "refine_level": number(weapon.get("refineLevel")),
                       "breakthrough_level": number(weapon.get('breakthroughLevel')),
                       "rarity": value(weapon_data.get("rarity")), "icon_url": weapon_data.get("iconUrl"),
                       "gem": {'name': gem_data.get('name'), 'icon_url': gem_data.get('icon'),
                               'terms': [{'name': term.get('name'), 'cost': number(term.get('cost'))}
                                         for term in rows(gem.get('terms'))]} if gem else None}
                      if weapon_data else None,
            "equipment": _equipment(char), "skills": skills,
            'tactical_item': _tactical_item(char.get('tacticalItem'))}


def parse_card(detail: dict, *, fetched_at: str) -> dict:
    base = obj(detail.get("base"))
    dungeon = obj(detail.get("dungeon"))
    daily = obj(detail.get("dailyMission"))
    weekly = obj(detail.get("weeklyMission"))
    bp = obj(detail.get("bpSystem"))
    stamina = {"current": number(dungeon.get("curStamina")), "maximum": number(dungeon.get("maxStamina")),
               "expected_full_at": _utc_ts(dungeon.get("maxTs")), "updated_at": _utc_ts(detail.get("currentTs")) or fetched_at}
    progress = [
        {"id": "daily", "name": "每日活跃", "cur": number(daily.get("dailyActivation")), "total": number(daily.get("maxDailyActivation"))},
        {"id": "weekly", "name": "每周任务", "cur": number(weekly.get("score")), "total": number(weekly.get("total"))},
        {"id": "battle_pass", "name": "通行证", "cur": number(bp.get("curLevel")), "total": number(bp.get("maxLevel"))},
    ]
    regions = []
    for domain in rows(detail.get("domain")):
        collections = [{"level_id": entry.get("levelId"),
                        "name": entry.get("name"),
                        "puzzle_count": number(entry.get("puzzleCount")),
                        "chest_count": number(entry.get("trchestCount")),
                        "equipment_chest_count": number(entry.get("equipTrchestCount")),
                        "piece_count": number(entry.get("pieceCount")),
                        "blackbox_count": number(entry.get("blackboxCount"))}
                       for entry in rows(domain.get("collections"))]
        levels = []
        for level in rows(domain.get("levels")):
            levels.append({"id": level.get("levelId"), "name": level.get("name"),
                           "puzzles": obj(level.get("puzzleCount")),
                           "chests": obj(level.get("trchestCount")),
                           "equipment_chests": obj(level.get("equipTrchestCount")),
                           "pieces": obj(level.get("pieceCount")),
                           "blackboxes": obj(level.get("blackboxCount"))})
        settlements = []
        for item in rows(domain.get("settlements")):
            officers = item.get('officerCharIds')
            if isinstance(officers, (str, int)) and not isinstance(officers, bool):
                officers = [officers]
            if officers is not None and (not isinstance(officers, list) or any(
                    isinstance(identity, bool) or not isinstance(identity, (str, int)) for identity in officers)):
                raise ValueError('expected officer ids')
            settlements.append({"id": item.get("id"), "name": item.get("name"),
                                "level": number(item.get("level")), "money": number(item.get("remainMoney")),
                                "money_max": number(item.get("moneyMax")),
                                "officer_char_ids": [str(identity) for identity in officers] if officers is not None else None})
        regions.append({"id": domain.get("domainId"), "name": domain.get("name"),
                        "level": number(domain.get("level")), "collections": collections,
                        "levels": levels, "settlements": settlements,
                        "settlements_available": isinstance(domain.get("settlements"), list),
                        "money": obj(domain.get("moneyMgr"))})
    room_types = {0: '总控中枢', 1: '制造', 2: '种植', 3: '会客室', 4: '指挥', 5: '接待', 999997: '未解锁'}
    ship = [{"id": room.get("id"), "type": room.get("type"),
             'name': room.get('name') or room_types.get(room.get('type'), '舱室'), "level": number(room.get("level")),
             "operators_available": isinstance(room.get("chars"), list),
             "operators": room.get("chars") if isinstance(room.get("chars"), list) else []}
            for room in rows(obj(detail.get("spaceShip")).get("rooms"))]
    achieve = obj(detail.get("achieve"))
    payload = {"base": {"role_id": str(base.get("roleId") or ""), "name": base.get("name"),
                     "server_name": base.get("serverName"), "level": number(base.get("level")),
                     "world_level": number(base.get("worldLevel")), "avatar_url": base.get("avatarUrl"),
                     "main_mission": obj(base.get("mainMission")).get("description"),
                     "char_count": number(base.get("charNum")), "weapon_count": number(base.get("weaponNum")),
                     "doc_count": number(base.get("docNum"))},
            "observed_at": _utc_ts(detail.get("currentTs")),
            "availability": {"operators": isinstance(detail.get("chars"), list),
                             "regions": isinstance(detail.get("domain"), list),
                             "honor": isinstance(achieve.get("achieveMedals"), list),
                             "ship": isinstance(obj(detail.get("spaceShip")).get("rooms"), list)},
            "stamina": stamina, "progress": progress,
            "operators": [parse_operator(char) for char in rows(detail.get("chars"))],
            "regions": regions, "ship": ship,
            "achievements": {"count": number(achieve.get("count")),
                             "medals": rows(achieve.get("achieveMedals"))}}
    from game_assistant.endfield_reports import build_endfield_report
    payload['report'] = build_endfield_report(payload, fetched_at=fetched_at)
    return payload


def parse_attendance(data: dict) -> dict:
    awards = []
    for item in rows(data.get("awards")):
        res = obj(item.get("resource"))
        awards.append({"id": res.get("id"), "name": res.get("name"), "count": number(item.get("count")),
                       "icon_url": res.get("icon")})
    resource_map = obj(data.get("resourceInfoMap"))
    for award in rows(data.get("awardIds")):
        res = obj(resource_map.get(str(award.get("id"))))
        awards.append({"id": award.get("id"), "name": res.get("name"), "count": number(res.get("count")),
                       "icon_url": res.get("icon")})
    return {"supported": True, "status": "signed", "awards": awards,
            "signed_at": _utc_ts(data.get("ts")), "error": None}


def _attendance_award(item: dict, resources: dict, *, day: int | None = None) -> dict:
    award_id = str(item.get("awardId") or item.get("id") or "")
    info = obj(resources.get(award_id))
    result = {"id": award_id, "name": info.get("name"), "count": number(info.get("count")),
              "icon_url": info.get("icon"), "done": flag(item.get("done")),
              "available": flag(item.get("available"))}
    if day is not None:
        result["day"] = day
    if "ts" in item:
        result["signed_at"] = _utc_ts(item.get("ts"))
    return result


def parse_attendance_calendar(calendar_data: dict, record_data: dict) -> dict:
    calendar_data, record_data = obj(calendar_data), obj(record_data)
    resources = obj(calendar_data.get("resourceInfoMap"))
    record_resources = obj(record_data.get("resourceInfoMap"))
    calendar = [_attendance_award(item, resources, day=index)
                for index, item in enumerate(rows(calendar_data.get("calendar")), 1)]
    records = [_attendance_award(item, record_resources)
               for item in rows(record_data.get("records"))]
    activity = obj(calendar_data.get("activity"))
    activity_data = {"name": activity.get("name"), "description": activity.get("desc"),
                     "start_at": _utc_ts(activity.get("startTs")), "end_at": _utc_ts(activity.get("endTs")),
                     "calendar": [_attendance_award(item, resources)
                                  for item in rows(activity.get("calendar"))]} if activity else None
    signed = flag(calendar_data.get("hasToday"))
    done_count = sum(bool(item["done"]) for item in calendar)
    today_award = calendar[done_count - 1] if signed and done_count else (
        calendar[done_count] if done_count < len(calendar) else None)
    return {"supported": True, "status": "unknown" if signed is None else "signed" if signed else "unsigned",
            "awards": [item for item in calendar if item["done"]], "signed_at": None,
            "calendar": calendar, "today_award": today_award, "records": records, "first": [_attendance_award(item, resources)
            for item in rows(calendar_data.get("first"))], "activity": activity_data,
            "updated_at": _utc_ts(calendar_data.get("currentTs")), "error": None}


def parse_challenge(kind: str, data: dict) -> dict:
    data = obj(data)
    if kind == "war":
        seasons = rows(data.get("seasons"))
        records = [{"id": s.get("id"), "name": s.get("name"), "stars": number(s.get("stars")),
                    "start_at": _utc_ts(s.get("startTs")), "end_at": _utc_ts(s.get("endTs")),
                    "weeks": [{"id": w.get("id"), "name": w.get("name"), "stars": number(w.get("stars")),
                               "groups": rows(w.get("dungeonGroups"))} for w in rows(s.get("weeks"))]}
                   for s in seasons]
        summary = {"honors": [{"name": a.get("name"), "star": number(a.get("star")),
                                "first_pass_at": _utc_ts(a.get("firstPassTs"))} for a in rows(data.get("achieves"))]}
    elif kind == "monument":
        records = [{"id": g.get("id"), "name": g.get("name"),
                    "start_at": _utc_ts(g.get("activityStartTs")), "end_at": _utc_ts(g.get("activityEndTs")),
                    "groups": rows(g.get("dungeonGroups")), "medal": obj(g.get("achieve"))}
                   for g in rows(data.get("indieHardGroups"))]
        summary = {"count": len(records)}
    else:
        status = obj(data.get("status"))
        history = obj(data.get("history"))
        records = rows(history.get("records"))
        if not records and "id" in data and "chars" in data:
            records = [data]  # explicit recordDetail payload
        summary = {"id": status.get("id"), "name": status.get("name"),
                   "highest": number(status.get("highest")), "challenge_count": number(status.get("challengeCount")),
                   "best_record": obj(history.get("bestRecord")),
                   "weekly_mission": obj(status.get("weeklyMission")),
                   "indicator_mission": obj(status.get("indicatorMission")),
                   "stage_mission": obj(status.get("stageMission")),
                   "indicators": rows(data.get("indicators")), "dungeon": obj(data.get("dungeon"))}
    return {"supported": True, "kind": kind, "records": records, "summary": summary, "error": None}
