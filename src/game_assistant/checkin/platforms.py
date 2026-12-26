"""One authorized target per call. Never replay a submission."""
from dataclasses import dataclass
from datetime import date
import re

import httpx


@dataclass(frozen=True)
class Target:
    game: str
    kind: str
    channel: str
    server: str
    game_uid: str
    day: str


@dataclass(frozen=True)
class Result:
    status: str
    rewards: tuple[str, ...] = ()
    rewards_pending: bool = False


def state(flag) -> Result:
    if type(flag) is not bool:
        return Result("unknown")
    return Result("already" if flag else "unsigned")


def present(credentials: dict, *keys: str) -> bool:
    return all(isinstance(credentials.get(k), str) and credentials[k].strip() for k in keys)


def authorized_role(target: Target, credentials: dict) -> bool:
    if target.channel not in ("official", "bilibili") or not target.server or not target.game_uid:
        return False
    if target.game != "endfield" and target.channel != "official":
        return False
    if target.game == "nte" and target.server != "official":
        return False
    if "_parent" in credentials:
        parent = credentials["_parent"]
        if (target.game != "endfield" or not isinstance(parent, dict)
                or parent.get("game_uid") != target.game_uid
                or parent.get("server") != target.server
                or parent.get("channel", "official") != target.channel):
            return False
    roles = credentials.get("_verified_roles", credentials.get("roles", [credentials]))
    if not isinstance(roles, list):
        return False
    default_server = "official" if target.game == "nte" else ""
    channel = credentials.get("channel", None if target.game == "endfield" else "official")
    if (target.game == "endfield" and "channel" not in credentials
            and "_verified_roles" in credentials and target.channel == "official"
            and consistent(credentials, channel_id="official", channel_master_id="1")
            and all(isinstance(r, dict) and "channel" not in r
                    and consistent(r, channel_id="official", channel_master_id="1") for r in roles)):
        # Legacy grants were stored under official. The adapter also checks
        # the live binding before using an identity without channel metadata.
        channel = "official"
    return any(isinstance(role, dict)
               and str(role.get("role_id") or "") == target.game_uid
               and str(role.get("server_id", default_server)) == target.server
               and role.get("channel", channel) == target.channel
               for role in roles)


def can_write(credentials: dict) -> bool:
    guard = credentials.get("_checkin_guard")
    if not callable(guard):
        return False
    try:
        return guard() is True
    except Exception:
        # An unavailable authorization check cannot grant permission to write.
        return False


def consistent(data: dict, **expected: str) -> bool:
    """Reject any conflicting identity echoed by the platform."""
    return all(key not in data or (type(data[key]) in (str, int) and str(data[key]) == value)
               for key, value in expected.items())


def reward(name, count) -> tuple[str, ...]:
    if (isinstance(name, str) and re.fullmatch(r"[一-鿿·（）]{1,24}", name)
            and type(count) is int and 0 < count <= 999999):
        return (f"{name} ×{count}",)
    return ()


async def _operate(target: Target, credentials: dict, write: bool) -> Result:
    if target.kind not in ("community", "game") or not isinstance(credentials, dict):
        return Result("unavailable")
    if target.kind == "game" and not authorized_role(target, credentials):
        return Result("unavailable")
    if target.game == "endfield":
        from game_assistant.adapters.endfield.checkin import operate
    elif target.game == "nte":
        from game_assistant.adapters.neverness.checkin import operate
    elif target.game == "wuthering_waves":
        from game_assistant.adapters.wuthering_waves.checkin import operate
    else:
        return Result("unavailable")
    try:
        if date.fromisoformat(target.day).isoformat() != target.day:
            return Result("unavailable")
    except (TypeError, ValueError):
        return Result("unavailable")
    try:
        return await operate(target, credentials, write)
    except httpx.TransportError:
        return Result("unknown" if write else "retryable")
    except (httpx.HTTPError, ValueError, TypeError, KeyError, OverflowError):
        return Result("unknown")


async def probe(target: Target, credentials: dict) -> Result:
    return await _operate(target, credentials, False)


async def submit(target: Target, credentials: dict) -> Result:
    return await _operate(target, credentials, True)
