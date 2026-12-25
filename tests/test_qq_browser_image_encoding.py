"""The renderer's limits, cache ownership and page reports, with a stand-in page and real screenshot bytes."""
import base64
from datetime import datetime
from io import BytesIO
from types import SimpleNamespace

from PIL import Image
import pytest

from game_assistant.accounts.models import AccountScope, QueryResult
from game_assistant.qq.browser_rendering import BrowserRenderer
from game_assistant.qq.render_snapshot import calendar_snapshot
from game_assistant.qq.rendering import RenderingUnavailable, RenderingPageUnavailable

SCOPE = AccountScope('u', 'a', 'r')


def screenshot(dimensions, *, noise=False):
    output = BytesIO()
    (Image.effect_noise(dimensions, 80) if noise else Image.new('RGB', dimensions, '#f5f5f5')).save(output, 'PNG')
    return output.getvalue()


def renderer_boundary(monkeypatch, tmp_path, *, size=(1080, 900), captured=None, noise=False, hard_kib=1024):
    """``size`` is what the page reports, ``captured`` what the browser really returns."""
    (tmp_path / 'render-b.html').write_text('<!doctype html>')
    renderer = BrowserRenderer(cache_entries=0, max_bytes=hard_kib * 1024, dist_path=str(tmp_path))
    raw, captures, asked = screenshot(captured or size, noise=noise), [], {}

    class Page:
        closed = False
        def is_closed(self):
            return self.closed
        async def close(self):
            self.closed = True
        async def evaluate(self, script, value=None):
            if value:
                asked.update(value)
            return {'state': 'ready', 'width': size[0], 'height': size[1], 'min_font': 26, 'job_id': asked.get('job_id'), 'input_fingerprint': asked.get('input_fingerprint')}
        def locator(self, selector):
            async def bounding_box():
                return {'x': 0, 'y': 0}
            return SimpleNamespace(bounding_box=bounding_box)

    async def send(method, options):
        captures.append(options['clip'])
        return {'data': base64.b64encode(raw).decode()}
    async def ready():
        renderer._a_page, renderer._a_session, renderer._a_drawn = renderer.page, SimpleNamespace(send=send), 0
    renderer.page, renderer._a_ready = Page(), ready
    monkeypatch.setattr(renderer, '_font', lambda: None)
    now = datetime.fromisoformat('2026-10-15T12:00:00+08:00')
    snapshot = calendar_snapshot({'nte': QueryResult([], now.isoformat(), 'ok', True)}, now)
    return renderer, QueryResult({'text': '同一份数据', 'render_snapshot': snapshot}, now.isoformat(), 'ok', True), captures


async def test_a_large_picture_keeps_its_size_and_fits_the_limit(monkeypatch, tmp_path):
    renderer, result, captures = renderer_boundary(monkeypatch, tmp_path, noise=True)
    image = await renderer.render_summary_async(SCOPE, result, budget_seconds=10)
    assert (image.page, image.total_pages) == (1, 1) and len(image) <= renderer.max_bytes
    with Image.open(BytesIO(image)) as decoded:
        assert decoded.size == (1080, 900) and decoded.format == 'JPEG'
    assert captures == [{'x': 0, 'y': 0, 'width': 1080, 'height': 900, 'scale': 1}] and not renderer.page.closed


async def test_the_byte_limit_is_never_relaxed(monkeypatch, tmp_path):
    renderer, result, captures = renderer_boundary(monkeypatch, tmp_path, noise=True, hard_kib=60)
    with pytest.raises(RenderingUnavailable, match='^qq_image_size_limit$'):
        await renderer.render_summary_async(SCOPE, result, budget_seconds=10)
    assert len(captures) == 1 and renderer.page.closed


@pytest.mark.parametrize('size', [(1081, 100), (1080, 0), (1080, 16001), (1080, True), (1080, None)])
async def test_a_size_outside_the_limits_is_never_captured(monkeypatch, tmp_path, size):
    renderer, result, captures = renderer_boundary(monkeypatch, tmp_path, size=size, captured=(10, 10))
    with pytest.raises(RenderingUnavailable, match='^qq_image_pixel_limit$'):
        await renderer.render_summary_async(SCOPE, result, budget_seconds=10)
    assert captures == [] and renderer.page.closed


async def test_the_pixel_limit_holds_to_the_pixel(monkeypatch, tmp_path):
    renderer, result, captures = renderer_boundary(monkeypatch, tmp_path)
    renderer.max_pixels = 1080 * 900
    assert await renderer.render_summary_async(SCOPE, result, budget_seconds=10)
    renderer.max_pixels -= 1
    with pytest.raises(RenderingUnavailable, match='^qq_image_pixel_limit$'):
        await renderer.render_summary_async(SCOPE, result, budget_seconds=10)
    assert len(captures) == 1


@pytest.mark.parametrize('captured', [(1080, 901), (1080, 899), (1079, 900)])
async def test_the_screenshot_must_have_the_reported_size(monkeypatch, tmp_path, captured):
    renderer, result, captures = renderer_boundary(monkeypatch, tmp_path, captured=captured)
    with pytest.raises(RenderingUnavailable, match='^qq_image_pixel_limit$'):
        await renderer.render_summary_async(SCOPE, result, budget_seconds=10)
    assert len(captures) == 1


@pytest.mark.parametrize('spoil', ['request', 'job_id', 'input_fingerprint', 'state'])
async def test_a_forbidden_request_or_the_state_of_another_job_is_never_captured(monkeypatch, tmp_path, spoil):
    renderer, result, captures = renderer_boundary(monkeypatch, tmp_path)
    evaluate = renderer.page.evaluate
    async def spoiled(script, value=None):
        state = await evaluate(script, value)
        if spoil == 'request':
            renderer._a_forbidden.append('active_request')
            return state
        return {**state, spoil: 'other'}
    renderer.page.evaluate = spoiled
    with pytest.raises(RenderingUnavailable, match='^qq_browser_not_ready$'):
        await renderer.render_summary_async(SCOPE, result, budget_seconds=10)
    assert captures == [] and renderer.page.closed


async def test_another_accounts_change_mid_render_still_returns_the_image(monkeypatch, tmp_path):
    # Any account change bumps the renderer's shared generation. The query service
    # re-checks this user's binding and grants after rendering, so the image is kept
    # for this reply; only caching it would be unsafe.
    renderer, result, _ = renderer_boundary(monkeypatch, tmp_path)
    renderer.cache_entries = 16
    evaluate = renderer.page.evaluate
    async def evaluate_while_another_account_changes(script, value=None):
        renderer.invalidate_account('another-user')
        return await evaluate(script, value)
    renderer.page.evaluate = evaluate_while_another_account_changes
    assert await renderer.render_summary_async(SCOPE, result, budget_seconds=10) and len(renderer.cache) == 0
    renderer.page.evaluate = evaluate
    await renderer.render_summary_async(SCOPE, result, budget_seconds=10)
    assert len(renderer.cache) == 1


async def test_cached_images_are_keyed_per_user_and_dropped_with_any_scoped_account(monkeypatch, tmp_path):
    renderer, result, captures = renderer_boundary(monkeypatch, tmp_path)
    renderer.cache_entries = 2
    scopes = [{'account_id': 'a', 'role_id': 'r', 'grant_version': 1}, {'account_id': 'b', 'role_id': 's', 'grant_version': 1}]
    shared = QueryResult({**result.payload, 'scopes': scopes}, result.fetched_at, result.state, result.complete)
    for user in ('u', 'v', 'w'):
        await renderer.render_summary_async(AccountScope(user, 'a', 'r'), shared, budget_seconds=10)
    # Identical display data never reaches another user through the cache.
    assert len(captures) == 3 and len(renderer.cache) == 2
    assert [owner for owner, _, _ in renderer.cache.values()] == [('v', frozenset('ab')), ('w', frozenset('ab'))]
    renderer.invalidate_account('w', 'c')
    assert len(renderer.cache) == 2
    renderer.invalidate_account('w', 'b')
    assert [owner[0] for owner, _, _ in renderer.cache.values()] == ['v']


async def test_a_later_page_is_refused_with_the_real_count_and_has_its_own_cache_key(monkeypatch, tmp_path):
    renderer, result, captures = renderer_boundary(monkeypatch, tmp_path)
    first = renderer.cache_key(SCOPE, result)
    result.payload['render_snapshot']['page'] = 2
    assert renderer.cache_key(SCOPE, result) != first
    with pytest.raises(RenderingPageUnavailable) as error:
        await renderer.render_summary_async(SCOPE, result, budget_seconds=10)
    assert (error.value.page, error.value.total_pages) == (2, 1) and captures == []


async def test_query_reply_passes_the_complete_input_and_refuses_a_page_there_is_not():
    from game_assistant.qq.query_routes import QqQueryService
    from game_assistant.qq.models import QqIdentity
    from game_assistant.qq.rendering import RenderedImage
    from tests.test_qq_browser_rendering import calendar, NOW

    observed = []
    class Queue:
        async def render(self, scope, result, *, budget_seconds):
            snapshot = result.payload['render_snapshot']
            observed.append(snapshot)
            return RenderedImage(screenshot((1080, 100))) if snapshot['page'] == 1 else RenderingPageUnavailable(snapshot['page'], 1)
    events = calendar(70)['display_data']['snapshots']['nte']['events']['payload']
    service = QqQueryService(None, None, SimpleNamespace(read=lambda game, cap: QueryResult(events, NOW.isoformat(), 'ok', False)),
        render_queue=Queue(), clock=lambda: NOW)
    identity = QqIdentity('app', 'group', 'g', 's')
    response = await service.query_reply(identity, 'calendar', 'nte', image_requested=True, budget_seconds=10)
    assert 'image' in response and (response['page'], response['total_pages']) == (1, 1)
    assert response['text'] == service.query(identity, 'calendar', 'nte')['text']
    assert len(observed[0]['display_data']['snapshots']['nte']['events']['payload']) == 70
    response = await service.query_reply(identity, 'calendar', 'nte', image_requested=True, budget_seconds=10, page=3)
    assert observed[1]['page'] == 3 and response == {'text': '请求第 3 页超出范围；当前共 1 页。请查询 1–1 页。'}
