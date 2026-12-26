"""Tajiduo check-ins. Account-wide sign state cannot resolve a role."""
from game_assistant.checkin.platforms import Result, Target, can_write, consistent, present, reward, state

from .endpoints import BASE, COMMUNITY_ID, GAME_ID
from .tajiduo_client import TajiduoClient


async def operate(target: Target, credentials: dict, write: bool) -> Result:
    if not present(credentials, "device_id", "access_token", "center_uid"):
        return Result("unavailable")
    community = target.kind == "community"
    if community:
        path = "/api/signin" if write else "/api/getSignState"
        fields = {"communityId": COMMUNITY_ID}
    else:
        path = "/awapi/sign" if write else "/awapi/signin/state"
        fields = {"gameId": GAME_ID}
        if write:
            fields["roleId"] = target.game_uid
    async with TajiduoClient(credentials["access_token"], credentials["device_id"]) as client:
        if write and not can_write(credentials):
            return Result("unavailable")
        # The general-purpose client accepts missing business codes. Require
        # an explicit code here and keep the original authenticated session.
        response = await client._client.request(
            "POST" if write else "GET", BASE + "/apihub" + path, headers=client._headers(),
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
    if body["code"] != 0 or body.get("success", True) is not True or body.get("ok", True) is not True:
        return Result("unknown")
    data = body.get("data")
    if community and not write:
        return state(data)
    if not isinstance(data, dict):
        return Result("unknown")
    if community:
        if not consistent(data, communityId=COMMUNITY_ID):
            return Result("unknown")
        amounts = [data[k] for k in ("goldCoin", "exp") if k in data]
        if not amounts or any(type(n) is not int or n < 0 for n in amounts):
            return Result("unknown")
        return Result("signed", reward("金币", data.get("goldCoin")) + reward("经验", data.get("exp")))
    if "roleId" not in data or not consistent(data, gameId=GAME_ID, roleId=target.game_uid):
        return Result("unknown")
    if write:
        return Result("signed" if data.get("todaySign", True) is True else "unknown")
    # The usual response, like reward_records, has no roleId. Never
    # infer a per-role result from that or from a list of possible rewards.
    return state(data.get("todaySign"))
