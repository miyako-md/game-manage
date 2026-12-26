from dataclasses import replace
from urllib.parse import parse_qs

import httpx
import pytest

from game_assistant.checkin.platforms import Target, probe, submit


GAME = Target("endfield", "game", "official", "1", "22", "2026-12-26")
COMMUNITY = replace(GAME, kind="community", game_uid="")
SKLAND = dict(cred="test", user_id="9", role_id="22", server_id="1", channel="official", device_id="dev",
              _checkin_guard=lambda: True)


@pytest.fixture
def upstream(monkeypatch):
    calls, replies = [], []

    async def send(request):
        calls.append(request)
        if request.url.path == "/api/v1/auth/refresh":
            return httpx.Response(200, json={"code": 0, "data": {"token": "test"}})
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply if isinstance(reply, httpx.Response) else httpx.Response(200, json=reply)

    original = httpx.AsyncClient

    def client(**kwargs):
        kwargs["transport"] = httpx.MockTransport(send)
        return original(**kwargs)

    monkeypatch.setattr(httpx, "AsyncClient", client)
    return calls, replies


async def test_strict_states(upstream):
    calls, replies = upstream
    replies.extend([{"code": 0, "data": {"hasToday": "false"}}, httpx.ReadTimeout("secret")])
    bad_shape = await probe(GAME, SKLAND)
    timeout_after_post = await submit(GAME, SKLAND)
    writes = sum(r.method == "POST" for r in calls)
    assert bad_shape.status == "unknown"
    assert timeout_after_post.status == "unknown"
    assert writes == 1


NTE = replace(GAME, game="nte", server="official")
APP = replace(NTE, kind="community", game_uid="")
TAJIDUO = dict(device_id="dev", access_token="test", center_uid="9", _checkin_guard=lambda: True,
               _verified_roles=[dict(role_id=r, server_id="official") for r in ("22", "33")])
WUWA = replace(GAME, game="wuthering_waves")
BBS = replace(WUWA, kind="community", game_uid="")
KURO = dict(user_id="9", token="test", token_source="ios", did="dev", dev_code="web",
            role_id="22", server_id="1", _checkin_guard=lambda: True)
ROLE = dict(gameId=3, roleId=22, serverId=1, userId=9)


def ok(data, code=0):
    return {"code": code, "data": data}


def form(request):
    return parse_qs(request.content.decode())


async def test_endfield_scope(upstream):
    calls, replies = upstream
    for target in (GAME, COMMUNITY):
        assert (await submit(target, {"hg_token": "test"})).status == "unavailable"
    assert (await submit(COMMUNITY, dict(SKLAND, device_id=""))).status == "verify"
    derived = dict(SKLAND, _parent=dict(game_uid="33", server="1", channel="official"))
    assert (await submit(GAME, derived)).status == "unavailable"
    assert (await submit(replace(GAME, channel="bilibili"), SKLAND)).status == "unavailable"
    assert not calls
    other = dict(gameId=1, checked=True)
    row = dict(gameId=3, checked=False)
    for rows, expected in [([other], "unknown"), ([other, row], "unsigned"),
                           ([row, row], "unknown"), ([dict(row, checked=True)], "already")]:
        replies.append(ok({"list": rows}))
        assert (await probe(COMMUNITY, SKLAND)).status == expected
        assert calls[-1].url.path == "/api/v1/score/ischeckin"
    replies.append(ok(dict(gameId=3, checked=True)))
    assert (await submit(COMMUNITY, SKLAND)).status == "signed"
    assert calls[-1].url.path == "/api/v1/score/checkin"
    assert calls[-1].content == b'{"gameId":3}'


@pytest.mark.parametrize("data", [None, {}, {"gameId": 3}, {"checked": True},
                                  {"gameId": 1, "checked": True}, {"gameId": 3, "checked": 1},
                                  {"gameId": 3, "checked": False}])
async def test_skland_unconfirmed_receipt(upstream, data):
    calls, replies = upstream
    replies.append(ok(data))
    assert (await submit(COMMUNITY, SKLAND)).status == "unknown"
    assert [r.method for r in calls] == ["GET", "POST"]


async def test_endfield_game(upstream):
    calls, replies = upstream
    creds = dict(SKLAND, device_id="", channel="bilibili")
    target = replace(GAME, channel="bilibili")
    replies.extend([ok({"hasToday": False}),
                    ok({"awardIds": [{"id": "a"}], "resourceInfoMap": {"a": {"name": "道具", "count": 2}}})])
    assert (await probe(target, creds)).status == "unsigned"
    result = await submit(target, creds)
    assert result.status == "signed" and result.rewards == ("道具 ×2",)
    assert calls[-1].url.path == "/web/v1/game/endfield/attendance"
    assert calls[-1].headers["sk-game-role"] == "3_22_1" and not calls[-1].content
    for data in ({"awards": [{}]}, {"awardIds": [{}]}, {"hasToday": False}):
        replies.append(ok(data))
        assert (await submit(target, creds)).status == "unknown"


async def test_nte_scope(upstream):
    calls, replies = upstream
    for flag in (True, False):
        for uid in ("22", "33"):
            replies.append(ok(dict(gameId=1289, todaySign=flag)))
            assert (await probe(replace(NTE, game_uid=uid), TAJIDUO)).status == "unknown"
            assert calls[-1].url.path == "/apihub/awapi/signin/state"
            assert dict(calls[-1].url.params) == {"gameId": "1289"}
    for role, flag, expected in [(33, True, "unknown"), (22, False, "unsigned"), (22, True, "already")]:
        replies.append(ok(dict(roleId=role, todaySign=flag)))
        assert (await probe(NTE, TAJIDUO)).status == expected
    for data, expected in [({}, "unknown"), ({"roleId": 33}, "unknown"),
                           ({"roleId": 22, "gameId": 1}, "unknown"), ({"roleId": 22}, "signed")]:
        replies.append(ok(data))
        assert (await submit(NTE, TAJIDUO)).status == expected
        assert calls[-1].url.path == "/apihub/awapi/sign"
        assert form(calls[-1]) == {"gameId": ["1289"], "roleId": ["22"]}


async def test_tajiduo_community(upstream):
    calls, replies = upstream
    for data, expected in [(False, "unsigned"), (True, "already"), (1, "unknown")]:
        replies.append(ok(data))
        assert (await probe(APP, TAJIDUO)).status == expected
        assert calls[-1].url.path == "/apihub/api/getSignState"
        assert dict(calls[-1].url.params) == {"communityId": "2"}
    for data in ({}, {"communityId": 1, "exp": 1}, {"goldCoin": True}):
        replies.append(ok(data))
        assert (await submit(APP, TAJIDUO)).status == "unknown"
    replies.append(ok({"goldCoin": 3, "exp": 2}))
    result = await submit(APP, TAJIDUO)
    assert result.status == "signed" and result.rewards == ("金币 ×3", "经验 ×2")
    assert calls[-1].url.path == "/apihub/api/signin"
    assert form(calls[-1]) == {"communityId": ["2"]}


async def test_kuro_identity(upstream):
    calls, replies = upstream
    for roles, user in [([ROLE], "22"), ([ROLE, ROLE], "9"), ([dict(ROLE, userId=None)], "9"),
                        ([dict(ROLE, serverId=2)], "9"), ([dict(ROLE, gameId=2)], "9"),
                        ([dict(ROLE, userId=8)], "9"), ([dict(ROLE, userId=22)], "22")]:
        replies.append(ok(roles, 200))
        assert (await submit(WUWA, dict(KURO, user_id=user))).status == "verify"
    assert (await submit(WUWA, dict(KURO, token_source="other"))).status == "unavailable"
    assert (await submit(BBS, KURO)).status == "unavailable"
    replies.append(ok({"hasSignIn": False}, 200))
    assert (await probe(BBS, KURO)).status == "unsigned"
    assert calls[-1].url.path == "/user/signIn/info" and form(calls[-1]) == {"gameId": ["2"]}
    assert all(r.url.path in ("/user/signIn/info", "/gamer/role/list") for r in calls)


async def test_kuro_game(upstream):
    calls, replies = upstream
    for flag, expected in [(False, "unsigned"), ("false", "unknown"), (True, "already")]:
        replies.extend([ok([ROLE], 200), ok({"isSigIn": flag}, 200)])
        if flag is True:
            replies.append(httpx.ReadTimeout("private"))
        assert (await probe(WUWA, KURO)).status == expected
    for payload, expected in [({"code": 1511}, "already"), ({"code": 1513}, "verify"),
                              (ok(False, 200), "unknown"), (ok({"roleId": 33}, 200), "unknown"),
                              (ok({"serverId": 2}, 200), "unknown"), (ok(True, 200), "signed")]:
        replies.extend([ok([ROLE], 200), payload])
        assert (await submit(WUWA, KURO)).status == expected
        assert calls[-1].url.path == "/encourage/signIn/v2"
        assert form(calls[-1]) == {"roleId": ["22"], "serverId": ["1"], "gameId": ["3"],
                                   "userId": ["9"], "reqMonth": ["12"]}


def failed_guard():
    raise RuntimeError("private")


@pytest.mark.parametrize("target,creds", [(GAME, SKLAND), (COMMUNITY, SKLAND), (APP, TAJIDUO),
                                           (NTE, TAJIDUO), (WUWA, KURO)])
@pytest.mark.parametrize("guard", [None, True, failed_guard, lambda: 1, lambda: None],
                         ids=["missing", "noncallable", "exception", "truthy", "none"])
async def test_guard_required(upstream, target, creds, guard):
    calls, replies = upstream
    credentials = creds.copy()
    if guard is None:
        del credentials["_checkin_guard"]
    else:
        credentials["_checkin_guard"] = guard
    if target == WUWA:
        replies.append(ok([ROLE], 200))
    replies.append(ok({}))
    result = await submit(target, credentials)
    assert all(r.url.path in ("/api/v1/auth/refresh", "/gamer/role/list") for r in calls)
    assert result.status == "unavailable"


@pytest.mark.parametrize("target,creds", [(GAME, SKLAND), (COMMUNITY, SKLAND), (APP, TAJIDUO),
                                           (NTE, TAJIDUO), (WUWA, KURO)])
async def test_revoked_at_write_boundary(upstream, target, creds):
    calls, replies = upstream
    seen = []
    if target == WUWA:
        replies.append(ok([ROLE], 200))

    def guard():
        seen.append(len(calls))
        return False

    assert (await submit(target, dict(creds, _checkin_guard=guard))).status == "unavailable"
    assert seen == [len(calls)] == [0 if target.game == "nte" else 1]


@pytest.mark.parametrize("target,creds", [(GAME, SKLAND), (COMMUNITY, SKLAND), (APP, TAJIDUO),
                                           (NTE, TAJIDUO), (WUWA, KURO)])
async def test_errors_and_no_replay(upstream, target, creds):
    calls, replies = upstream
    for reply, expected in [(httpx.ReadTimeout("private"), "unknown"), (httpx.Response(503), "unknown"),
                            (httpx.Response(403), "verify"), (httpx.Response(401), "expired"),
                            (httpx.Response(200, content=b"private"), "unknown"),
                            ({"code": False, "data": {}}, "unknown"),
                            ({"code": 0, "success": False, "data": {"roleId": 22}}, "unknown"),
                            ({"code": 10001, "message": "private"}, "unknown")]:
        calls.clear()
        if target == WUWA:
            replies.append(ok([ROLE], 200))
        replies.append(reply)
        result = await submit(target, creds)
        assert result.status == expected and not result.rewards
        assert len(calls) == (1 if target.game == "nte" else 2)
    replies.append(httpx.ReadTimeout("private"))
    assert (await probe(target, creds)).status == "retryable"


@pytest.mark.parametrize("target,creds,code,expected", [
    (GAME, SKLAND, 10001, "verify"), (GAME, SKLAND, 220, "expired"),
    (COMMUNITY, SKLAND, 10002, "expired"), (APP, TAJIDUO, 402, "expired"),
    (NTE, TAJIDUO, 403, "verify"), (WUWA, KURO, 102, "verify"),
    (BBS, KURO, 220, "expired"), (WUWA, KURO, 10901, "expired"),
    (BBS, KURO, 1511, "unknown"),
])
async def test_probe_codes(upstream, target, creds, code, expected):
    _, replies = upstream
    replies.append({"code": code, "message": "private"})
    assert (await probe(target, creds)).status == expected


async def test_kuro_fallback_and_records(upstream):
    calls, replies = upstream
    # A legacy login may have used a different role as the community ID.
    replies.append(ok([dict(ROLE, userId=33), dict(ROLE, roleId=33, userId=33)], 200))
    assert (await submit(WUWA, dict(KURO, user_id="33"))).status == "verify"
    assert len(calls) == 1
    row = dict(sendState=True, sigInDate="2026-12-26 12:34:56", goodsName="星声", goodsNum=5)
    replies.extend([ok([ROLE], 200), ok({"isSigIn": True}, 200),
                    ok([row, dict(row, roleId=33), dict(row, goodsNum=True),
                        dict(row, sigInDate="2026-12-25 12:34:56"), dict(row, sendState=False),
                        dict(row, goodsName="private")], 200)])
    result = await probe(WUWA, KURO)
    assert result.status == "already" and result.rewards == ("星声 ×5",)
    assert calls[-1].url.path == "/encourage/signIn/queryRecordV2"


async def test_bad_scope_and_envelope(upstream):
    calls, replies = upstream
    for target in (replace(NTE, day="2026-02-31"), replace(NTE, channel="bilibili"),
                   replace(NTE, server="other"), replace(NTE, game_uid="44")):
        assert (await submit(target, TAJIDUO)).status == "unavailable"
    assert (await submit(APP, dict(TAJIDUO, _checkin_guard=None))).status == "unavailable"
    assert not calls
    for body in (dict(ok(False), ok=False), {"data": False}, ok(False, "0"), ok(False, False)):
        replies.append(body)
        assert (await probe(APP, TAJIDUO)).status == "unknown"
