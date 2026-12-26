"""Skland, restricted to Endfield."""
from dataclasses import replace

from game_assistant.checkin.platforms import (
    Result, Target, authorized_role, can_write, consistent, present, reward, state,
)

from .skland_client import SklandClient, SklandError
from .skland_parse import parse_roles


async def _verified(client, target, credentials, token, device):
    # Community targets identify the account. Use an existing authorized role
    # in its channel and server, never add one discovered by the live lookup.
    saved = credentials.get("_verified_roles", credentials.get("roles", [credentials]))
    if not isinstance(saved, list):
        return False
    uid = target.game_uid or str(credentials.get("role_id") or "")
    if not authorized_role(replace(target, game_uid=uid), credentials):
        return False
    candidates = [r for r in saved if isinstance(r, dict)
                  and str(r.get("role_id")) == uid and str(r.get("server_id")) == target.server]
    if len(candidates) != 1:
        return False
    role = candidates[0]
    cred = credentials["cred"]
    user = (await client.user(cred, token, device)).get("user")
    if (not isinstance(user, dict) or "id" not in user
            or not consistent(user, id=credentials["user_id"])):
        return False
    bindings = parse_roles(await client.binding(cred, token, device))
    matches = [r for r in bindings if r["role_id"] == str(role["role_id"])
               and r["server_id"] == target.server]
    if len(matches) != 1 or matches[0]["channel"] != target.channel:
        return False
    subject = credentials.get("_parent", {}).get("subject")
    upstream_uid = matches[0]["uid"]
    return (not upstream_uid or not subject or str(subject) == upstream_uid) and (
        not role.get("uid") or str(role["uid"]) == upstream_uid)


def _checked(flag):
    if type(flag) is int and flag in (0, 1):
        return bool(flag)
    return flag if type(flag) is bool else None


def _community_state(data):
    rows = data.get("list")
    if not isinstance(rows, list) or not consistent(data, gameId="3"):
        return None
    flags = [r.get("checked") for r in rows if isinstance(r, dict) and str(r.get("gameId")) == "3"]
    return _checked(flags[0]) if len(flags) == 1 else None


def _receipt(data: dict) -> Result:
    # The display parser coerces quantities and keeps empty rows. Only trust
    # explicit attendance IDs or a named resource with an integer quantity.
    resources = data.get("resourceInfoMap", {})
    rewards = []
    confirmed = False
    for key in ("awardIds", "awards"):
        rows = data.get(key)
        if not isinstance(rows, list):
            continue
        for row in rows:
            if not isinstance(row, dict):
                continue
            if key == "awardIds":
                ident = row.get("id")
                if type(ident) not in (str, int) or not str(ident).strip():
                    continue
                confirmed = True
                item = resources.get(str(ident)) if isinstance(resources, dict) else None
                if isinstance(item, dict):
                    rewards.extend(reward(item.get("name"), item.get("count")))
            else:
                item = row.get("resource")
                if isinstance(item, dict):
                    rewards.extend(reward(item.get("name"), row.get("count")))
    return Result("signed", tuple(rewards[:8])) if confirmed or rewards else Result("unknown")


async def operate(target: Target, credentials: dict, write: bool) -> Result:
    if not present(credentials, "cred", "user_id"):
        return Result("unavailable")
    community = target.kind == "community"
    client = SklandClient()
    cred = credentials["cred"]
    device = credentials["device_id"] if present(credentials, "device_id") else ""
    legacy = "channel" not in credentials and not any(
        isinstance(r, dict) and "channel" in r for r in credentials.get("_verified_roles", []))
    posting = False
    try:
        token = await client.refresh(cred)
        if (community and not device) or legacy:
            if not await _verified(client, target, credentials, token, device):
                return Result("verify")
        if write and not can_write(credentials):
            return Result("unavailable")
        posting = write
        if community:
            data = await client.community_checkin(cred, token, device, write=write)
            if not consistent(data, gameId="3"):
                return Result("unknown")
            if not write:
                return state(_community_state(data))
            if not data:
                try:
                    status = await client.community_checkin(cred, token, device, write=False)
                except SklandError:
                    return Result("unknown")
                confirmed = _community_state(status)
            else:
                confirmed = "gameId" in data and _checked(data.get("checked"))
            return Result("signed" if confirmed is True else "unknown")
        args = (cred, token, target.game_uid, target.server, device)
        data = await (client.attendance(*args) if write else client.attendance_calendar(*args))
        if not consistent(data, roleId=target.game_uid, serverId=target.server, gameId="3"):
            return Result("unknown")
        if not write:
            return state(data.get("hasToday"))
        return _receipt(data) if data.get("hasToday", True) is True else Result("unknown")
    except SklandError as error:
        if error.status == 403 or error.code == "10001" and not posting:
            return Result("verify")
        if error.expired:
            return Result("expired")
        if not posting and ((error.code or "").startswith("transport:") or error.status in (429, 502, 503, 504)):
            return Result("retryable")
        return Result("unknown")
