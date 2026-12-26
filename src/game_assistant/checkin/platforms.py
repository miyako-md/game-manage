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
    roles = credentials.get("_verified_roles", credentials.get("roles", [credentials]))
    if not isinstance(roles, list):
        return False
    default_server = "official" if target.game == "nte" else ""
    return any(isinstance(role, dict)
               and str(role.get("role_id") or "") == target.game_uid
               and str(role.get("server_id", default_server)) == target.server
               and role.get("channel", credentials.get("channel", "official")) == target.channel
               for role in roles)


def can_write(credentials: dict) -> bool:
    guard = credentials.get("_checkin_guard")
    return guard is None or guard() is True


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
        return await operate(target, credentials, write)
    except httpx.TransportError:
        return Result("unknown" if write else "retryable")
    except (httpx.HTTPError, ValueError, TypeError, KeyError, OverflowError):
        return Result("unknown")


async def probe(target: Target, credentials: dict) -> Result:
    return await _operate(target, credentials, False)


async def submit(target: Target, credentials: dict) -> Result:
    return await _operate(target, credentials, True)
