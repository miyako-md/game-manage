import asyncio
from datetime import datetime
from io import BytesIO
import os
from pathlib import Path
import time

from PIL import Image
import pytest

from game_assistant.accounts.models import AccountScope, QueryResult
from game_assistant.qq.browser_rendering import BrowserRenderer, validate_snapshot
from game_assistant.qq.render_snapshot import CALENDAR, calendar_snapshot, project
from game_assistant.qq.rendering import RenderQueue, RenderingUnavailable

NOW=datetime.fromisoformat('2026-10-14T12:00:00+08:00')
SCOPE=AccountScope('fixture-user','fixture-account','fixture-role')


@pytest.mark.parametrize('platform,expected',[
    ('linux',{'headless':True,'args':['--disable-gpu'],'executable_path':'fixture-chromium','chromium_sandbox':True}),
    ('win32',{'headless':True,'args':['--disable-gpu'],'executable_path':'fixture-chromium'}),
])
async def test_launch_enables_linux_chromium_sandbox_and_preserves_windows_options(monkeypatch,platform,expected):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    import playwright.async_api
    from game_assistant.qq import browser_rendering
    browser=SimpleNamespace(is_connected=lambda:True,close=AsyncMock())
    launch=AsyncMock(return_value=browser)
    runtime=SimpleNamespace(chromium=SimpleNamespace(launch=launch),stop=AsyncMock())
    monkeypatch.setattr(playwright.async_api,'async_playwright',lambda:SimpleNamespace(start=AsyncMock(return_value=runtime)))
    monkeypatch.setattr(browser_rendering,'sys',SimpleNamespace(platform=platform),raising=False)
    renderer=BrowserRenderer(executable_path='fixture-chromium')
    try:
        await renderer._start()
        launch.assert_awaited_once_with(**expected)
        await renderer._start()
        assert launch.await_count==1
    finally:await renderer.aclose()
    assert renderer._browser is None and renderer._playwright is None
    browser.close.assert_awaited_once();runtime.stop.assert_awaited_once()


async def test_linux_sandbox_launch_failure_does_not_retry_without_sandbox(monkeypatch):
    from types import SimpleNamespace
    from unittest.mock import AsyncMock
    import playwright.async_api
    from game_assistant.qq import browser_rendering
    launch=AsyncMock(side_effect=RuntimeError('fixture_sandbox_unavailable'))
    runtime=SimpleNamespace(chromium=SimpleNamespace(launch=launch),stop=AsyncMock())
    monkeypatch.setattr(playwright.async_api,'async_playwright',lambda:SimpleNamespace(start=AsyncMock(return_value=runtime)))
    monkeypatch.setattr(browser_rendering,'sys',SimpleNamespace(platform='linux'),raising=False)
    renderer=BrowserRenderer()
    try:
        with pytest.raises(RenderingUnavailable,match='^qq_browser_runtime_unavailable$'):
            await renderer._start()
        launch.assert_awaited_once_with(headless=True,args=['--disable-gpu'],chromium_sandbox=True)
        assert renderer._browser is None
    finally:await renderer.aclose()
    runtime.stop.assert_awaited_once()


def calendar(count=3):
    return calendar_snapshot({'nte':QueryResult([{'name':f'活动 {i:03}','category':'限时活动',
        'start_at':'2026-10-01T10:00:00+08:00','end_at':'2026-11-20T12:00:00+08:00',
        'source_title':'官方版本公告','source_name':'官方社区','version':'1.4'} for i in range(count)],NOW.isoformat(),'ok',False)},NOW)


def envelope(snapshot):return QueryResult({'text':'只读截图测试','render_snapshot':snapshot,'snapshot_fingerprints':['a'*64],
    'scopes':[{'account_id':SCOPE.account_id,'role_id':SCOPE.role_id,'grant_version':1}]},NOW.isoformat(),'ok',False)


def browser():
    executable=os.environ.get('QQ_RENDER_TEST_EXECUTABLE')
    font=os.environ.get('QQ_RENDER_TEST_FONT')
    if not executable or not font:pytest.skip('Set QQ_RENDER_TEST_EXECUTABLE and QQ_RENDER_TEST_FONT for isolated real Chromium acceptance')
    return BrowserRenderer(executable_path=executable,font_path=font)


def test_strict_snapshot_rejects_unknown_paths_credentials_and_unbounded_data():
    value=calendar()
    for key in ('url','html','path','token'):
        with pytest.raises(RenderingUnavailable):validate_snapshot(dict(value,**{key:'private'}))
    value['display_data']['token']='private'
    with pytest.raises(RenderingUnavailable):validate_snapshot(value)
    value=calendar();value['display_data']['games'][0]['unexpected_html']='<script>secret</script>'
    with pytest.raises(RenderingUnavailable):validate_snapshot(value)
    value=calendar();value['page']=True
    with pytest.raises(RenderingUnavailable):validate_snapshot(value)
    value=calendar();value['display_data']['games']=[{}]*2001
    with pytest.raises(RenderingUnavailable):validate_snapshot(value)


def test_identical_requests_within_a_minute_build_the_same_snapshot():
    # The snapshot is part of the image cache key, and the page shows minutes only.
    from datetime import timedelta, timezone
    beijing = timezone(timedelta(hours=8))
    first = calendar_snapshot({}, datetime(2026, 10, 16, 21, 5, 3, 120000, tzinfo=beijing))
    again = calendar_snapshot({}, datetime(2026, 10, 16, 21, 5, 41, 7, tzinfo=beijing))
    assert first == again and first['as_of'] == '2026-10-16T21:05:00+08:00'


def test_projection_only_emits_known_fields_and_official_pictures():
    value=project({'name':'活动','start_at':None,'permanent':False,'uid':'private','token':'private',
        'banner':'https://example.com/private.png','version_metadata':{'id':'1.4','password':'private'}},CALENDAR)
    assert value=={'name':'活动','start_at':None,'permanent':False,'banner':None,'version_metadata':{'id':'1.4'}}


async def test_cancelled_caller_does_not_free_async_worker_before_close():
    started=asyncio.Event();finish=asyncio.Event()
    class Renderer:
        async def render_summary_async(self,*args,**kwargs):
            started.set();await finish.wait();return b'png'
    queue=RenderQueue(Renderer(),queue_limit=1)
    task=asyncio.create_task(queue.render(SCOPE,envelope(calendar()),budget_seconds=1))
    await started.wait();task.cancel()
    with pytest.raises(asyncio.CancelledError):await task
    assert queue.pending==1
    assert await queue.render(SCOPE,envelope(calendar()),budget_seconds=.01) is None
    finish.set();await queue.aclose();assert queue.pending==0


@pytest.mark.parametrize('code,exposed', [('qq_image_size_limit',True),('qq_image_pixel_limit',True),('private_runtime_error',False)])
async def test_queue_exposes_only_known_output_limits_and_preserves_generic_fallback(code,exposed):
    class Renderer:
        async def render_summary_async(self,*args,**kwargs):raise RenderingUnavailable(code)
    queue=RenderQueue(Renderer())
    result=await queue.render(SCOPE,envelope(calendar()),budget_seconds=1)
    if exposed:assert isinstance(result,RenderingUnavailable) and str(result)==code
    else:assert result is None
    assert queue.pending==0
    await queue.aclose()


async def test_real_font_transport_uses_the_validated_original_file_for_what_the_page_lacks(monkeypatch):
    from playwright.async_api import Route
    original=Route.fulfill
    observed=[]
    async def capture(route,*args,**kwargs):
        if route.request.url.endswith('/render-font.ttf'):
            observed.append({'path':kwargs.get('path'),'inline_body':'body' in kwargs})
        return await original(route,*args,**kwargs)
    monkeypatch.setattr(Route,'fulfill',capture)
    renderer=browser()
    try:
        value=calendar(3);value['display_data']['snapshots']['nte']['events']['payload'][0]['name']='活动 㐂'
        image=await renderer.render_summary_async(SCOPE,envelope(value),budget_seconds=10)
        assert observed==[{'path':renderer.font_path,'inline_body':False}]
        assert renderer.last_state['state']=='ready' and Image.open(BytesIO(image)).width==1080
    finally:await renderer.aclose()


async def test_real_query_service_uses_complete_calendar_projection_not_truncated_card():
    from types import SimpleNamespace
    from game_assistant.qq.query_routes import QqQueryService
    from game_assistant.qq.models import QqIdentity
    renderer=browser();queue=RenderQueue(renderer)
    row=QueryResult(calendar(70)['display_data']['snapshots']['nte']['events']['payload'],NOW.isoformat(),'ok',False)
    service=QqQueryService(None,None,SimpleNamespace(read=lambda game,cap:row),render_queue=queue,clock=lambda:NOW)
    try:
        response=await service.query_reply(QqIdentity('app','group','g','s'),'calendar','nte',image_requested=True,budget_seconds=10)
        assert 'image' in response
        response=await service.query_reply(QqIdentity('app','group','g','s'),'calendar','nte',image_requested=True,budget_seconds=10,page=100)
        assert 'image' not in response and '超出范围' in response['text']
    finally:await queue.aclose()


async def test_missing_font_and_timeout_never_report_success():
    renderer=browser()
    try:
        renderer.font_path=str(Path('missing-font.ttf').resolve())
        with pytest.raises(RenderingUnavailable,match='font'):await renderer.render_summary_async(SCOPE,envelope(calendar()),budget_seconds=10)
        assert renderer.last_state is None
    finally:await renderer.aclose()


async def test_real_deadline_releases_the_queue_and_leaves_no_browser():
    renderer=browser();queue=RenderQueue(renderer)
    try:
        await renderer._start()
        assert await queue.render(SCOPE,envelope(calendar()),budget_seconds=.01) is None
        await queue.aclose()
        assert queue.pending==0 and renderer._browser is None
    finally:await renderer.aclose()


async def test_payload_without_shared_snapshot_is_refused():
    renderer=BrowserRenderer()
    for payload in ({'text':'角色'},{'text':'角色','render_snapshot':None}):
        with pytest.raises(RenderingUnavailable,match='shared_content_unavailable'):
            await renderer.render_summary_async(SCOPE,QueryResult(payload,None,'ok',False),budget_seconds=1)


async def test_hung_context_cleanup_recycles_browser_with_bounded_wait():
    renderer=BrowserRenderer();renderer.cleanup_seconds=.01
    stopped=asyncio.Event()
    class Context:
        async def close(self):await stopped.wait()
    class Browser:
        async def close(self):stopped.set()
    renderer._browser=Browser()
    started=time.monotonic()
    assert not await renderer._bounded_close(Context().close())
    await renderer._recycle()
    assert renderer._browser is None and stopped.is_set() and time.monotonic()-started<.2


class _Child:
    def __init__(self,status):self._status=status
    def status(self):return self._status


def _children(monkeypatch,*statuses):
    import psutil
    class Process:
        def children(self,recursive=False):return [_Child(status) for status in statuses]
    monkeypatch.setattr(psutil,'Process',Process)


async def test_unconfirmed_cleanup_disables_followup_browser_jobs(monkeypatch):
    renderer=BrowserRenderer();renderer.cleanup_seconds=.01
    class BrokenBrowser:
        async def close(self):raise RuntimeError('fixture_close_failed')
    renderer._browser=BrokenBrowser()
    await renderer._recycle()
    assert not renderer.enabled and renderer.disabled_reason=='qq_browser_cleanup_unconfirmed'
    # A child process that may still be the old browser keeps every later job disabled.
    import psutil
    _children(monkeypatch,psutil.STATUS_SLEEPING)
    with pytest.raises(RenderingUnavailable,match='cleanup_unconfirmed'):
        await renderer.render_summary_async(SCOPE,envelope(calendar()),budget_seconds=1)
    assert not await renderer.prewarm() and not renderer.enabled


def test_unconfirmed_cleanup_recovers_once_no_child_process_remains(monkeypatch):
    import psutil
    renderer=BrowserRenderer();renderer.enabled=False;renderer.disabled_reason='qq_browser_cleanup_unconfirmed'
    _children(monkeypatch,psutil.STATUS_ZOMBIE)
    renderer._recover_after_cleanup()
    assert renderer.enabled and renderer.disabled_reason is None
    # Other reasons for being disabled are never lifted here.
    renderer.enabled=False;renderer.disabled_reason='qq_browser_runtime_unavailable'
    _children(monkeypatch)
    renderer._recover_after_cleanup()
    assert not renderer.enabled and renderer.disabled_reason=='qq_browser_runtime_unavailable'


def build_fixture(tmp_path):
    dist = tmp_path / 'dist'
    (dist / 'assets').mkdir(parents=True)
    (dist / 'render-b.html').write_text('<!doctype html>')
    (dist / 'assets/app-abc.js').write_text('one')
    font = tmp_path / 'font.otf'
    font.write_bytes(b'OTTO' + b'\0' * 64)
    return dist, font


def test_render_cache_key_rehashes_only_files_that_changed(tmp_path, monkeypatch):
    dist, font = build_fixture(tmp_path)
    renderer = BrowserRenderer(dist_path=str(dist), font_path=str(font))
    reads = []
    read_bytes = Path.read_bytes
    monkeypatch.setattr(Path, 'read_bytes', lambda self: reads.append(self.name) or read_bytes(self))
    scope, result = AccountScope('u', 'a', 'r'), QueryResult({'text': 'x'}, None, 'ok', None)
    first = renderer.cache_key(scope, result)
    assert sorted(reads) == ['app-abc.js', 'font.otf', 'render-b.html']
    reads.clear()
    assert renderer.cache_key(scope, result) == first and reads == []
    (dist / 'assets/app-abc.js').write_text('two, a new build')
    assert renderer.cache_key(scope, result) != first and sorted(reads) == ['app-abc.js', 'render-b.html']


def test_font_sidecar_replaced_by_a_link_is_refused_after_a_cached_check(tmp_path):
    import hashlib, json
    dist, font = build_fixture(tmp_path)
    woff = dist / 'render-font.woff2'
    woff.write_bytes(b'wOF2' + b'\1' * 32)
    digest = lambda data: hashlib.sha256(data).hexdigest()
    (dist / 'render-font.json').write_text(json.dumps(dict(schema_version=1, source_sha256=digest(font.read_bytes()),
        woff2_sha256=digest(woff.read_bytes()), source_bytes=len(font.read_bytes()), woff2_bytes=len(woff.read_bytes()),
        glyph_count=1, cmap_sha256='0' * 64, glyph_order_sha256='0' * 64, hmtx_sha256='0' * 64, outline_tag='CFF ',
        outline_sha256='0' * 64, fonttools_version='4.0')))
    renderer = BrowserRenderer(dist_path=str(dist), font_path=str(font))
    assert renderer._font_resource() == (woff, 'font/woff2')
    copy = tmp_path / 'elsewhere.woff2'
    copy.write_bytes(woff.read_bytes())
    woff.unlink()
    try:
        woff.symlink_to(copy)
    except OSError:
        pytest.skip('Host does not permit creating file symlinks')
    assert renderer._font_resource() == (font, 'font/ttf')


def test_an_aged_or_oversized_browser_is_due_for_recycling():
    renderer = BrowserRenderer()
    assert renderer.recycle_due({'anon_mb': 900, 'high_mb': 896}) is None  # no browser running
    renderer._browser = object()
    renderer._launched_at = time.monotonic() - 25 * 3600
    assert renderer.recycle_due({}) == 'age'
    renderer._launched_at = time.monotonic() - 2 * 3600
    assert renderer.recycle_due({'anon_mb': 700, 'swap_mb': 100, 'high_mb': 896}) == 'memory'
    # Page cache is reclaimable: only resident plus swapped memory counts.
    assert renderer.recycle_due({'cgroup_mb': 890, 'anon_mb': 500, 'swap_mb': 0, 'high_mb': 896}) is None
    assert renderer.recycle_due({'anon_mb': 900}) is None  # no ceiling configured or readable
    renderer._launched_at = time.monotonic() - 1800
    assert renderer.recycle_due({'anon_mb': 900, 'high_mb': 896}) is None  # fresh browser: no memory churn


def test_memory_report_reads_whole_mib_from_the_service_cgroup(tmp_path, monkeypatch):
    import game_assistant.qq.browser_rendering as module
    mib = 1024 * 1024
    (tmp_path / 'memory.current').write_text(f'{700 * mib}\n')
    (tmp_path / 'memory.stat').write_text(f'anon {450 * mib + 5}\nfile {200 * mib}\n')
    (tmp_path / 'memory.swap.current').write_text(f'{40 * mib}\n')
    (tmp_path / 'memory.high').write_text('max\n')
    monkeypatch.setattr(module, '_cgroup_dir', lambda: tmp_path)
    renderer = BrowserRenderer()
    report = renderer.memory_report()
    assert (report['cgroup_mb'], report['anon_mb'], report['swap_mb']) == (700, 450, 40)
    assert 'high_mb' not in report and 'browser_age_h' not in report
    assert {'api_rss_mb', 'children_rss_mb'} <= set(report)
    assert all(type(value) in (int, float) for value in report.values())
    monkeypatch.setattr(module, '_cgroup_dir', lambda: None)
    assert not {'cgroup_mb', 'anon_mb', 'swap_mb', 'high_mb'} & set(renderer.memory_report())


async def test_refresh_browser_closes_then_warms_a_new_one():
    renderer = BrowserRenderer()
    events = []
    async def recycle():
        events.append('recycle')
    async def prewarm():
        events.append('prewarm')
        return True
    renderer._recycle, renderer.prewarm = recycle, prewarm
    assert await renderer.refresh_browser() is True
    assert events == ['recycle', 'prewarm']
