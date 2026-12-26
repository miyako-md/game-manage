"""Skland, restricted to Endfield."""
from game_assistant.checkin.platforms import Result, Target, can_write, consistent, present, reward, state

from .skland_client import SklandClient, SklandError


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
    if community and not present(credentials, "device_id"):
        return Result("verify")
    client = SklandClient()
    cred = credentials["cred"]
    device = credentials.get("device_id", "")
    posting = False
    try:
        token = await client.refresh(cred)
        if write and not can_write(credentials):
            return Result("unavailable")
        posting = write
        if community:
            data = await client.community_checkin(cred, token, device, write=write)
            if not consistent(data, gameId="3"):
                return Result("unknown")
            if write:
                # An empty success envelope cannot confirm the Endfield check-in.
                if "gameId" not in data or data.get("checked") is not True:
                    return Result("unknown")
                return Result("signed")
            rows = data.get("list")
            if not isinstance(rows, list):
                return Result("unknown")
            flags = [r.get("checked") for r in rows
                     if isinstance(r, dict) and str(r.get("gameId")) == "3"]
            return state(flags[0] if len(flags) == 1 else None)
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
