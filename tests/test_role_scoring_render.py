"""Offline acceptance against a built QQ page, with the normal render queue."""
import base64
from io import BytesIO
import os

from PIL import Image
import pytest

from game_assistant.qq.browser_rendering import BrowserRenderer
from game_assistant.qq.rendering import RenderQueue
from game_assistant.role_scoring.catalog import batch_keys
from tests.test_role_scoring_routes import GAMES, SCORES, qq_case, samples


@pytest.mark.parametrize("game", GAMES)
async def test_selected_profile_reaches_built_qq_page(game, monkeypatch):
    executable, font = os.getenv("QQ_RENDER_TEST_EXECUTABLE"), os.getenv("QQ_RENDER_TEST_FONT")
    if not executable or not font:
        pytest.skip("An isolated Chromium and font are required to exercise the actual picture page")
    from playwright.async_api import Page

    original = Page.evaluate
    rendered = []
    async def capture(page, expression, *args, **kwargs):
        result = await original(page, expression, *args, **kwargs)
        if expression == "window.__LONG_RENDER_STATE__":
            rendered.append(await page.locator(".qq-sheet").inner_text())
        return result

    monkeypatch.setattr(Page, "evaluate", capture)
    renderer = BrowserRenderer(executable_path=executable, font_path=font,
                               dist_path=os.environ.get("QQ_RENDER_TEST_DIST", ""))
    _, accounts, service, _ = qq_case(game, batch_keys()["all"])
    service.render_queue = RenderQueue(renderer)
    from tests.test_role_scoring_routes import NAMES
    try:
        async def ask():
            return await service.query_reply(samples.GROUP, "roles", game, role_name=NAMES[game],
                                             image_requested=True, budget_seconds=10)
        reply = await ask()
        assert "image" in reply, (renderer.last_state, reply.get("text", "")[:200])
        with Image.open(BytesIO(base64.b64decode(reply["image"]))) as image:
            assert image.width == 1080 and renderer.last_state["layout_issues"] == 0
        assert SCORES[game] in reply["text"] and SCORES[game] in rendered[-1]
        assert "待核" not in rendered[-1] and "不分先后" not in rendered[-1]
        if game == "wuthering_waves":
            assert rendered[-1].count("ACE") == 6
        if game == "nte":
            assert rendered[-1].count("SSS") == 2 and "小计" in rendered[-1]
        # Same account, same snapshot and same process. Withdrawing a profile
        # must not reuse the previous image or text.
        accounts.role_progress = None
        rollback = await ask()
        assert "image" in rollback and rollback["image"] != reply["image"]
        assert SCORES[game] not in rendered[-1] and SCORES[game] not in rollback["text"]
    finally:
        await service.aclose()
