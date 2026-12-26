from dataclasses import replace

import httpx
import pytest

from game_assistant.checkin.platforms import Target, probe, submit


GAME = Target("endfield", "game", "official", "1", "22", "2026-12-26")
COMMUNITY = replace(GAME, kind="community", game_uid="")
SKLAND = dict(cred="test", user_id="9", role_id="22", server_id="1", channel="official", device_id="dev")


@pytest.fixture
def upstream(monkeypatch):
    calls, replies = [], []

    async def send(client, request, **kwargs):
        calls.append(request)
        if request.url.path == "/api/v1/auth/refresh":
            return httpx.Response(200, json={"code": 0, "data": {"token": "test"}})
        reply = replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return httpx.Response(200, json=reply)

    monkeypatch.setattr(httpx.AsyncClient, "send", send)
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
