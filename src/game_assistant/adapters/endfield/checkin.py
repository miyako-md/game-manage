"""Skland, restricted to Endfield."""
from game_assistant.checkin.platforms import Result, Target, can_write, present, reward, state

from .skland_client import SklandClient, SklandError
from .skland_parse import parse_attendance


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
            if write:
                return Result("signed")
            rows = data.get("list")
            if not isinstance(rows, list):
                return Result("unknown")
            flags = [r.get("checked") for r in rows
                     if isinstance(r, dict) and str(r.get("gameId")) == "3"]
            return state(flags[0] if len(flags) == 1 else None)
        args = (cred, token, target.game_uid, target.server, device)
        if not write:
            return state((await client.attendance_calendar(*args)).get("hasToday"))
        data = await client.attendance(*args)
    except SklandError as error:
        if error.status == 403 or error.code == "10001" and not posting:
            return Result("verify")
        if error.expired:
            return Result("expired")
        if not posting and ((error.code or "").startswith("transport:") or error.status in (429, 502, 503, 504)):
            return Result("retryable")
        return Result("unknown")

    try:
        awards = parse_attendance(data)["awards"]
    except (ValueError, TypeError, OverflowError, OSError):
        return Result("unknown")
    if not awards:
        return Result("unknown")
    return Result("signed", tuple(text for item in awards[:8]
                                  for text in reward(item["name"], item["count"])))
