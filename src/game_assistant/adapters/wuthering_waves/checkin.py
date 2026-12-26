"""KuroBBS. Only game attendance may be submitted, never coin tasks."""
from datetime import datetime

import httpx

from game_assistant.checkin.platforms import Result, Target, can_write, consistent, present, reward, state

from .endpoints import BASE, ROLE_LIST
from .kuro_client import AUTH_EXPIRED_CODES
from .rolebox_client import USER_AGENT


async def _form(client, url, fields, *, writing=False, headers=None):
    response = await client.post(url, data=fields, headers=headers)
    if response.status_code == 403:
        return Result("verify")
    if response.status_code in (401, 402):
        return Result("expired")
    if response.status_code != 200:
        return Result("retryable" if not writing and response.status_code >= 500 else "unknown")
    body = response.json()
    if not isinstance(body, dict) or type(body.get("code")) is not int:
        return Result("unknown")
    code = body["code"]
    if code in (102, 1513, 403):
        return Result("verify")
    if code in AUTH_EXPIRED_CODES:
        return Result("expired")
    if code == 1511 and writing:
        return Result("already")
    if (code != 200 or body.get("success", True) is not True
            or body.get("ok", True) is not True or "data" not in body):
        return Result("unknown")
    return body["data"]


async def operate(target: Target, credentials: dict, write: bool) -> Result:
    community = target.kind == "community"
    if community and write:
        return Result("unavailable")
    if not present(credentials, "user_id", "token", "did", "dev_code") or credentials.get("token_source") != "ios":
        return Result("unavailable")
    headers = {"User-Agent": USER_AGENT, "source": "ios", "token": credentials["token"],
               "did": credentials["did"], "devCode": credentials["did"],
               "Origin": "https://web-static.kurobbs.com"}
    async with httpx.AsyncClient(headers=headers, timeout=12, follow_redirects=False) as client:
        if community:
            info = await _form(client, BASE + "/user/signIn/info", {"gameId": "2"})
            if isinstance(info, Result):
                return info
            if not isinstance(info, dict) or not consistent(info, gameId="2", userId=credentials["user_id"]):
                return Result("unknown")
            return state(info.get("hasSignIn"))
        roles = await _form(client, ROLE_LIST, {"gameId": "3"})
        if isinstance(roles, Result):
            return roles
        if not isinstance(roles, list):
            return Result("unknown")
        matches = [row for row in roles if isinstance(row, dict)
                   and str(row.get("gameId")) == "3"
                   and str(row.get("roleId")) == target.game_uid
                   and str(row.get("serverId")) == target.server]
        user = credentials["user_id"]
        if (len(matches) != 1 or user in ("0", target.game_uid, str(credentials.get("role_id")))
                or any(isinstance(row, dict) and str(row.get("roleId")) == user for row in roles)
                or str(matches[0].get("userId") or "") != user):
            return Result("verify")
        fields = {"roleId": target.game_uid, "serverId": target.server, "gameId": "3", "userId": user}
        web = {"devCode": credentials["dev_code"], "Referer": "https://web-static.kurobbs.com/"}
        base = BASE + "/encourage/signIn/"
        confirmed = False
        if write:
            if not can_write(credentials):
                return Result("unavailable")
            receipt = await _form(client, base + "v2", {**fields, "reqMonth": target.day[5:7]},
                                  writing=True, headers=web)
            if isinstance(receipt, Result):
                return receipt
            if receipt is True:
                confirmed = True
            elif isinstance(receipt, dict) and consistent(receipt, **fields):
                if receipt.get("isSigIn", True) is not True:
                    return Result("unknown")
                confirmed = "isSigIn" in receipt
            else:
                return Result("unknown")
        # One status lookup and at most one record lookup, never another v2.
        fallback = Result("signed" if confirmed else "unknown")
        try:
            info = await _form(client, base + "initSignInV2", fields, headers=web)
        except (httpx.HTTPError, ValueError):
            if not write:
                raise
            return fallback
        if isinstance(info, Result):
            return fallback if write else info
        if not isinstance(info, dict) or not consistent(info, **fields):
            return Result("unknown")
        result = state(info.get("isSigIn"))
        if result.status != "already":
            return fallback if write else result
        if write:
            result = Result("signed")
        # Records only enrich a confirmed sign-in. A record lookup failure
        # must never cause a second attempt or discard the confirmed state.
        try:
            records = await _form(client, base + "queryRecordV2", fields, headers=web)
        except (httpx.HTTPError, ValueError):
            return result
        if not isinstance(records, list):
            return result
        rewards = []
        pending = False
        for row in records:
            if not isinstance(row, dict) or not consistent(row, **fields):
                continue
            if "type" in row and (type(row["type"]) is not int or row["type"] not in (0, 3)):
                continue
            try:
                day = datetime.strptime(row.get("sigInDate"), "%Y-%m-%d %H:%M:%S").date()
            except (ValueError, TypeError):
                continue
            if day.isoformat() != target.day:
                continue
            if row.get("sendState") is False:
                pending = True
            elif row.get("sendState") is True:
                rewards.extend(reward(row.get("goodsName"), row.get("goodsNum")))
        return Result(result.status, tuple(rewards[:8]), rewards_pending=pending)
