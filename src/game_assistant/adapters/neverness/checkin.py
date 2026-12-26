"""Tajiduo. Account state applies only to a verified single role on the target day."""
from datetime import date, datetime, timedelta, timezone

import httpx

from game_assistant.checkin.platforms import Result, Target, can_write, consistent, present, reward, state

from .endpoints import BASE, COMMUNITY_ID, GAME_ID, GET_GAME_ROLES
from .tajiduo_client import TajiduoClient


HUB = BASE + "/apihub"
SHANGHAI = timezone(timedelta(hours=8))


async def _request(client, url, fields, *, write=False):
    # Check-in requires an explicit integer code, unlike the generic read client.
    response = await client._client.request(
        "POST" if write else "GET", url, headers=client._headers(),
        params=None if write else fields, data=fields if write else None,
    )
    if response.status_code in (401, 402, 403):
        return Result("expired" if response.status_code != 403 else "verify")
    if response.status_code != 200:
        return Result("retryable" if not write and response.status_code >= 500 else "unknown")
    body = response.json()
    if not isinstance(body, dict) or type(body.get("code")) is not int:
        return Result("unknown")
    if body["code"] in (401, 402, 403):
        return Result("expired" if body["code"] != 403 else "verify")
    if (body["code"] != 0 or body.get("success", True) is not True
            or body.get("ok", True) is not True or "data" not in body):
        return Result("unknown")
    return body["data"]


async def _community(client, credentials, write):
    if write and not can_write(credentials):
        return Result("unavailable")
    url = HUB + ("/api/signin" if write else "/api/getSignState")
    data = await _request(client, url, {"communityId": COMMUNITY_ID}, write=write)
    if isinstance(data, Result):
        return data
    if not write:
        return state(data)
    if not isinstance(data, dict) or not consistent(data, communityId=COMMUNITY_ID):
        return Result("unknown")
    amounts = [data[k] for k in ("goldCoin", "exp") if k in data]
    if not amounts or any(type(n) is not int or n < 0 for n in amounts):
        return Result("unknown")
    return Result("signed", reward("金币", data.get("goldCoin")) + reward("经验", data.get("exp")))


def _matches_day(data, target):
    day = date.fromisoformat(target.day)
    return all(type(data.get(k)) is int and data[k] == v
               for k, v in (("month", day.month), ("day", day.day), ("year", day.year))
               if k != "year" or k in data)


async def _unique(client, target, credentials):
    saved = credentials.get("_verified_roles", credentials.get("roles", [credentials]))
    if len(saved) != 1 or not consistent(credentials, role_id=target.game_uid):
        return False
    data = await _request(client, GET_GAME_ROLES, {"gameId": GAME_ID})
    if isinstance(data, Result):
        return data
    if isinstance(data, dict):
        if (not consistent(data, gameId=GAME_ID, centerUid=credentials["center_uid"])
                or ("bindRole" in data and str(data["bindRole"]) not in ("0", target.game_uid))):
            return False
        data = data.get("roles")
    if not isinstance(data, list) or len(data) != 1 or not isinstance(data[0], dict):
        return False
    role = data[0]
    return ("gameId" in role and "roleId" in role and target.game_uid.isascii()
            and target.game_uid.isdigit() and int(target.game_uid) > 0
            and consistent(role, gameId=GAME_ID, roleId=target.game_uid, centerUid=credentials["center_uid"]))


async def _rewards(client, target, credentials):
    try:
        records = await _request(client, HUB + "/awapi/sign/reward_records", {"gameId": GAME_ID})
    except (httpx.HTTPError, ValueError):
        return ()
    if not isinstance(records, list):
        return ()
    rewards = []
    for row in records:
        if not isinstance(row, dict) or not consistent(
                row, gameId=GAME_ID, roleId=target.game_uid, centerUid=credentials["center_uid"]):
            continue
        ts = row.get("createTime")
        if type(ts) is not int:
            continue
        try:
            day = datetime.fromtimestamp(ts // 1000 if ts >= 10**12 else ts, SHANGHAI).date()
        except (OSError, ValueError, OverflowError):
            continue
        if day.isoformat() == target.day:
            rewards.extend(reward(row.get("name"), row.get("num")))
    return tuple(rewards[:8])


async def _confirmed(client, target, credentials, status):
    # A role-specific receipt confirms the sign-in, but account-wide rewards
    # still require a single role. Enrichment failure cannot undo confirmation.
    try:
        if await _unique(client, target, credentials) is True:
            return Result(status, await _rewards(client, target, credentials))
    except (httpx.HTTPError, ValueError):
        pass
    return Result(status)


async def _status(client, target, credentials):
    data = await _request(client, HUB + "/awapi/signin/state", {"gameId": GAME_ID})
    if isinstance(data, Result):
        return data
    if (not isinstance(data, dict) or type(data.get("todaySign")) is not bool
            or not consistent(data, gameId=GAME_ID, roleId=target.game_uid, centerUid=credentials["center_uid"])):
        return Result("unknown")
    if "roleId" not in data or any(key in data for key in ("month", "day", "year")):
        if not _matches_day(data, target):
            return Result("unknown")
    if "roleId" in data:
        if data["todaySign"]:
            return await _confirmed(client, target, credentials, "already")
        return Result("unsigned")
    unique = await _unique(client, target, credentials)
    if isinstance(unique, Result):
        return unique
    if not unique:
        return Result("unknown")
    if data["todaySign"]:
        return Result("already", await _rewards(client, target, credentials))
    return Result("unsigned")


async def operate(target: Target, credentials: dict, write: bool) -> Result:
    if not present(credentials, "device_id", "access_token", "center_uid"):
        return Result("unavailable")
    async with TajiduoClient(credentials["access_token"], credentials["device_id"]) as client:
        if target.kind == "community":
            return await _community(client, credentials, write)
        before = await _status(client, target, credentials)
        if not write or before.status != "unsigned":
            return before
        if not can_write(credentials):
            return Result("unavailable")
        data = await _request(client, HUB + "/awapi/sign", {"gameId": GAME_ID, "roleId": target.game_uid},
                              write=True)
        if isinstance(data, Result):
            return data
        if data is not None and data is not True:
            if (not isinstance(data, dict) or not consistent(data, gameId=GAME_ID, roleId=target.game_uid,
                                                              centerUid=credentials["center_uid"])
                    or data.get("todaySign", True) is not True):
                return Result("unknown")
            if any(k in data for k in ("year", "month", "day")) and not _matches_day(data, target):
                return Result("unknown")
            if "roleId" in data:
                return await _confirmed(client, target, credentials, "signed")
        after = await _status(client, target, credentials)
        return Result("signed", after.rewards) if after.status == "already" else Result("unknown")
