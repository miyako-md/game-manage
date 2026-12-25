"""NTE overview versus selected detail, using a production-sized synthetic roster."""
from datetime import datetime
from io import BytesIO
import os

from PIL import Image
import pytest

from game_assistant.accounts.models import AccountScope, QueryResult
from game_assistant.qq.browser_rendering import BrowserRenderer
from game_assistant.qq.rendering import RenderingUnavailable

NOW = datetime.fromisoformat('2026-10-15T12:00:00+08:00')
SCOPE = AccountScope('fixture-user', 'fixture-account', 'fixture-role')


def rich_roster():
    properties = [{'id': str(i), 'name': f'属性{i}', 'value': '1234'} for i in range(10)]
    equipment = [{'id': str(i), 'name': '合成装备', 'level': 0,
        'main_properties': properties[:2], 'properties': properties[:4]} for i in range(6)]
    entries = [{'id': str(9001 + n), 'name': f'合成角色{n}', 'quality': 'S', 'level': 0, 'awaken_level': None,
        'weapon': {'id': '1', 'name': '合成弧盘', 'level': 50, 'description': '资料' * 200,
            'buff_description': '效果' * 200, 'properties': properties},
        'suit': {'name': '合成套装', 'description_two': '二件' * 80, 'description_four': '四件' * 80,
            'core': equipment[:4], 'pie': equipment[4:]},
        'skills': [{'id': str(i), 'name': f'技能{i}', 'level': 4,
            'items': [{'title': '说明', 'desc': '连续伤害与技能描述。' * 59}]} for i in range(6)],
        'properties': properties,
        'city_skills': [{'id': str(i), 'name': '城区技能', 'level': None,
            'items': [{'title': '说明', 'desc': '城区描述' * 30}]} for i in range(3)]} for n in range(21)]
    return QueryResult({'schema_version': 1, 'entries': entries}, NOW.isoformat(), 'ok', False)


@pytest.mark.parametrize('selected', [False, True])
def test_query_routes_preserve_roster_and_selected_character_semantics(selected):
    from tests.test_qq_unified_queries import CachedQuery, IDENTITY, service
    query = CachedQuery()
    query.add('nte', 'tajiduo', 'fixture-role', {'roles': rich_roster().payload})
    context = {}
    reply = service(query).query(IDENTITY, 'roles', 'nte', role_name='9008' if selected else None, image_context=context)
    data = context['render_snapshot']['display_data']
    assert context['render_snapshot']['kind'] == ('role' if selected else 'roster')
    if selected:
        assert data['entry']['weapon'] and data['entry']['skills'] and data['entry']['assessment']
        assert data['entry']['name'] == '合成角色7' and data['entry']['level'] == 0 and data['entry']['awaken_level'] is None
        assert context['render_snapshot']['next_command'] == '异环 角色 9008'
    else:
        assert len(data['entries']) == 21 and all('weapon' not in entry and 'skills' not in entry and 'assessment' not in entry for entry in data['entries'])
    assert reply['text']


@pytest.mark.parametrize('code', ['qq_image_pixel_limit', 'qq_image_size_limit'])
async def test_query_reply_explains_image_limits_without_showing_internal_codes(code):
    from types import SimpleNamespace
    from game_assistant.qq.models import QqIdentity
    from game_assistant.qq.query_routes import QqQueryService
    class Queue:
        async def render(self, *args, **kwargs):
            return RenderingUnavailable(code)
    row=QueryResult([],NOW.isoformat(),'ok',False)
    service=QqQueryService(None,None,SimpleNamespace(read=lambda game,cap:row),render_queue=Queue(),clock=lambda:NOW)
    reply=await service.query_reply(QqIdentity('fixture-app','group','fixture-group','fixture-sender'),
        'calendar','nte',image_requested=True,budget_seconds=10)
    assert 'image' not in reply and '未截断' in reply['text'] and '到网站查看' in reply['text'] and '看板' not in reply['text']
    assert code not in reply['text']


@pytest.mark.parametrize('selected', [False, True])
async def test_real_production_sized_nte_roster_and_selected_detail(selected, tmp_path, monkeypatch):
    import base64
    from playwright.async_api import Page
    from game_assistant.qq.rendering import RenderQueue
    from tests.test_qq_unified_queries import CachedQuery, IDENTITY, service
    executable, font = os.environ.get('QQ_RENDER_TEST_EXECUTABLE'), os.environ.get('QQ_RENDER_TEST_FONT')
    if not executable or not font:
        pytest.skip('Explicit isolated Chromium/font required')
    texts, original = [], Page.evaluate
    async def evaluate(page, expression, *args, **options):
        value = await original(page, expression, *args, **options)
        if expression == 'window.__LONG_RENDER_STATE__':
            texts.append(await page.locator('.qq-sheet').inner_text())
        return value
    monkeypatch.setattr(Page, 'evaluate', evaluate)
    renderer = BrowserRenderer(executable_path=executable, font_path=font, dist_path=os.environ.get('QQ_RENDER_TEST_DIST', ''))
    query = CachedQuery()
    query.add('nte', 'tajiduo', 'fixture-role', {'roles': rich_roster().payload})
    api = service(query, queue=RenderQueue(renderer))
    try:
        reply = await api.query_reply(IDENTITY, 'roles', 'nte', role_name='9008' if selected else None, image_requested=True, budget_seconds=10)
        assert 'image' in reply, renderer.last_state
        png = base64.b64decode(reply['image'])
        assert Image.open(BytesIO(png)).width == 1080 and renderer.last_state['layout_issues'] == 0
        expected = ('合成角色7', '合成弧盘', '属性0', '技能0', '合成套装') if selected else [f'合成角色{index}' for index in range(21)]
        assert all(text in texts[-1] for text in expected), texts[-1]
        # Skill, city skill, 弧盘 and suit effect texts are never part of the image.
        for text in ('连续伤害与技能描述。', '城区描述', '资料资料', '效果效果', '二件二件', '四件四件'):
            assert text not in texts[-1]
        (tmp_path / ('selected.png' if selected else 'roster.png')).write_bytes(png)
    finally:
        await api.aclose()
