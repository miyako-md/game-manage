"""Real Chromium: the picture of a 鸣潮 character carries the built-in default score (synthetic echoes)."""
import pytest
from game_assistant.assessment_projection import with_assessment
from game_assistant.qq.render_snapshot import character_snapshot
from game_assistant.qq.role_sheet import meta, role_content
from game_assistant.wuwa_role_detail import role_detail_data
from tests.test_assessment_routes import detail_snapshot
from tests.test_qq_browser_rendering import NOW, SCOPE, browser, envelope


@pytest.mark.parametrize('character,scored', [('1205', True), ('c1', False)])
async def test_wuwa_role_image_embeds_the_default_score_only_when_scored(character, scored, monkeypatch):
    from playwright.async_api import Page
    original, observed = Page.evaluate, {}
    async def evaluate(page, expression, *args, **options):
        value = await original(page, expression, *args, **options)
        if expression == 'window.__LONG_RENDER_STATE__':
            observed['score'] = ' '.join(await page.locator('.qq-sheet .sc').all_inner_texts())
        return value
    monkeypatch.setattr(Page, 'evaluate', evaluate)
    renderer, row = browser(), detail_snapshot(character)
    detail = role_detail_data(with_assessment(row, None, SCOPE, 'wuthering_waves').payload, character, allow_flat_missing_identity=True)
    content = role_content('wuthering_waves', {'role_id': character, 'name': '长离', 'level': 90}, meta(row), detail=detail, observed=meta(row))
    try:
        await renderer.render_summary_async(SCOPE, envelope(character_snapshot('wuthering_waves', content, NOW, command='鸣潮 长离')), budget_seconds=10)
        assert renderer.last_state['state'] == 'ready'
        # 168.16 is the golden total of tests.test_assessment_defaults.
        assert ('168.16' in observed['score']) is scored, observed
    finally:
        await renderer.aclose()
