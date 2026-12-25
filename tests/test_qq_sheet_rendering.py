"""The redesigned QQ pictures (render-b.html): data, pictures, encoding, page switching and real drawing."""
import asyncio
from datetime import datetime, timedelta
import importlib.util
from io import BytesIO
import json
import os
from pathlib import Path
import sys
import time
from types import SimpleNamespace

from PIL import Image
import pytest

from game_assistant import web_art
from game_assistant.accounts.models import AccountScope, QueryResult
from game_assistant.qq import a_rendering, assets, long_image_encoding, render_snapshot as shared
from game_assistant.qq.browser_rendering import BrowserRenderer, validate_snapshot
from game_assistant.qq.rendering import RenderingUnavailable

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('qq_samples', ROOT / 'scripts/qq_samples.py')
samples = importlib.util.module_from_spec(spec)
sys.modules['qq_samples'] = samples
spec.loader.exec_module(samples)

NOW = samples.NOW
SCOPE = AccountScope('fixture', 'fixture', 'fixture')
OWN = 'https://bbs-upload.tajiduo.com/20261215/own.jpeg'
CUT = OWN + '?imageMogr2/cut/616x288x68x300/format/webp'
OSS = 'https://prod-alicdn-community.kurobbs.com/forum/a.jpg?x-oss-process=image/crop,x_0,y_0,w_1920,h_1080/resize,w_1280/format,webp'


def row(payload):
    return QueryResult(payload, NOW.isoformat(), 'ok', None)


def calendar(*events, now=NOW):
    return shared.calendar_snapshot({'nte': row([{'name': f'活动 {index}', **event} for index, event in enumerate(events)])}, now)


def picture(size=(1600, 900), mode='RGB', kind='PNG', noise=False):
    output = BytesIO()
    (Image.effect_noise(size, 80).convert(mode) if noise else Image.new(mode, size, 90 if mode == 'L' else '#c75b3d')).save(output, kind)
    return output.getvalue()


# --- data

@pytest.mark.parametrize('url,kept', [
    (OWN, True), (CUT, True), (OSS, True), ('https://web.hycdn.cn/upload/a.jpg', True), ('/api/art/scene-nte.webp', True),
    ('/api/art/../../secret.webp', False), ('/api/art/not-listed.webp', False), ('/api/art/scene-nte.webp?x=1', False),
    ('https://i0.hdslb.com/bfs/new_dyn/a.jpg', True), ('https://i0.hdslb.com/bfs/a.webp', True), ('https://i1.hdslb.com/bfs/a.jpg', False),
    ('https://i0.hdslb.com/bfs/a.jpg?x=1', False), ('https://i0.hdslb.com/bfs/a.jpg@640w.webp', False), ('https://i0.hdslb.com/other/a.jpg', False),
    ('https://i0.hdslb.com/bfs/../a.jpg', False), ('https://i0.hdslb.com/bfs/%2e%2e/a.jpg', False), ('https://i0.hdslb.com/bfs/a.gif', False),
    ('http://i0.hdslb.com/bfs/a.jpg', False), ('https://i0.hdslb.com.evil.invalid/bfs/a.jpg', False), ('https://evil.invalid/a.jpg', False), ('http://web.hycdn.cn/a.jpg', False),
    (OWN + '?token=1', False), (CUT + '&x=1', False), (CUT + '#x', False), (OSS.replace('prod-alicdn-community.kurobbs.com', 'bbs-upload.tajiduo.com'), False),
    (CUT.replace('bbs-upload', 'webstatic'), False), (OSS.replace('/format,webp', '/watermark,text_x/format,webp'), False), (None, False), (5, False),
])
def test_own_pictures_are_limited_to_known_hosts_cuts_and_listed_names(url, kept):
    snapshot = calendar({'own_images': [url]})
    assert snapshot['display_data']['snapshots']['nte']['events']['payload'][0]['own_images'] == ([url] if kept else [])
    assert validate_snapshot(snapshot) == snapshot
    # The rest of the QQ pictures still refuse every query.
    if isinstance(url, str) and '?' in url:
        assert assets.safe_public_url(url) is None


async def test_bilibili_pictures_are_for_events_only():
    url, cache = 'https://i0.hdslb.com/bfs/new_dyn/a.jpg', assets.PublicAssetCache()
    assert 'i0.hdslb.com' not in assets.ALLOWED_HOSTS and assets.safe_public_url(url) is None
    assert cache.register_url(url) is None and cache.register_url(url, artwork=True) is None and cache.register_url(url, portrait=True) is None
    ref = cache.register_url(url, event=True)
    cache._store(ref, assets.sanitize_event_image(picture()))
    assert cache.get_url_png(url, event=True) and cache.get_url_png(url, artwork=True) is None and cache.get_url_png(url) is None
    assert cache.url_fingerprint(url, event=True) != 'missing' and cache.url_fingerprint(url, artwork=True) == 'missing'
    for options in ({}, {'artwork': True}):
        with pytest.raises(ValueError, match='qq_asset_invalid_url'):
            await assets._download(url, **options)
    snapshot = calendar({'own_images': [url]})
    assert list(shared.asset_requests(snapshot)) == [(url, 'event')] and not list(shared.asset_requests(snapshot, sheets=False))


async def test_bilibili_pictures_still_need_a_public_address(monkeypatch):
    async def private(*args, **kwargs):
        return [(assets.socket.AF_INET, 0, 0, '', ('127.0.0.1', 443))]
    monkeypatch.setattr(asyncio.get_running_loop(), 'getaddrinfo', private)
    with pytest.raises(ValueError, match='qq_asset_dns_private'):
        await assets._download('https://i0.hdslb.com/bfs/a.jpg', event=True)


def test_calendar_asks_for_own_pictures_then_an_unshared_notice_picture():
    cover, notice = 'https://web.hycdn.cn/cover.jpg', 'https://web.hycdn.cn/notice.jpg'
    snapshot = calendar({'own_images': [CUT, '/api/art/scene-nte.webp'], 'image_urls': [notice]}, {'image_urls': [cover, notice]}, {'image_urls': [cover]},
                        {'image_urls': ['https://web.hycdn.cn/single.jpg']}, {'own_images': [OWN], 'end_at': (NOW - timedelta(minutes=1)).isoformat()})
    assert list(shared.asset_requests(snapshot)) == [(CUT, 'event'), ('https://web.hycdn.cn/single.jpg', 'event')]
    # Without the redesigned page the calendar asks for what it always did.
    assert {mode for _, mode in shared.asset_requests(snapshot, sheets=False)} == {'artwork'}
    assert not {CUT, OWN} & {url for url, _ in shared.asset_requests(snapshot, sheets=False)}


def test_own_pictures_and_kept_scenes_change_the_cache_key(tmp_path, monkeypatch):
    renderer, _ = drawn_by(tmp_path, monkeypatch)
    renderer.asset_cache, renderer.art = assets.PublicAssetCache(), web_art.WebArt(tmp_path / 'web-art')
    def key(url=OWN):
        return renderer.cache_key(SCOPE, row({'text': 'x', 'render_snapshot': calendar({'own_images': [url]})}))
    first = key()
    assert key() == first and key(CUT) != first
    renderer.asset_cache._store(renderer.asset_cache.register_url(OWN, event=True), assets.sanitize_event_image(picture()))
    second = key()
    assert second != first
    keep(renderer.art, 'scene-nte')
    assert key() != second


# --- event pictures

async def test_event_pictures_have_their_own_size_reference_and_files(tmp_path, monkeypatch):
    asked = []
    async def download(url, **options):
        asked.append((url, options))
        return picture()
    monkeypatch.setattr(assets, '_download', download)
    cache = assets.PublicAssetCache(disk_directory=tmp_path / 'cache')
    refs = [cache.register_url(OWN, event=True), cache.register_url(OWN, artwork=True), cache.register_url(OWN)]
    assert len(set(refs)) == 3 and cache.register_url(CUT) is None and cache.register_url(OWN, artwork=True, event=True) is None
    await cache.prefetch(refs, budget_seconds=5)
    assert [Image.open(BytesIO(cache.get_png(ref))).size for ref in refs] == [(640, 360), (1080, 608), (192, 108)]
    assert [options.get('event', False) for _, options in asked] == [True, False, False]
    assert cache.get_url_png(OWN, event=True) == cache.get_png(refs[0]) and len(list((tmp_path / 'cache').glob('*.png'))) == 3
    assert assets.PublicAssetCache(disk_directory=tmp_path / 'cache').get_url_png(OWN, event=True) == cache.get_png(refs[0])
    await cache.aclose()


async def test_event_downloads_ask_the_publisher_for_a_small_copy(monkeypatch):
    sent, body = [], picture((640, 360))
    async def addresses(*args, **kwargs):
        return [(assets.socket.AF_INET, 0, 0, '', ('93.184.216.34', 443))]
    async def connect(*args, **kwargs):
        reader = asyncio.StreamReader()
        reader.feed_data(b'HTTP/1.1 200 OK\r\nContent-Type: image/png\r\nContent-Length: %d\r\n\r\n' % len(body) + body)
        reader.feed_eof()
        async def drain():
            pass
        return reader, SimpleNamespace(write=sent.append, drain=drain, close=lambda: None)
    monkeypatch.setattr(asyncio.get_running_loop(), 'getaddrinfo', addresses)
    monkeypatch.setattr(asyncio, 'open_connection', connect)
    for url in (OWN, CUT, 'https://web.hycdn.cn/a.jpg', 'https://bbs.hycdn.cn/a.jpg', 'https://i0.hdslb.com/bfs/new_dyn/a.jpg'):
        assert await assets._download(url, event=True) == body
    assert await assets._download(OWN) == body
    assert [line.split(b' ')[1].decode() for line in sent] == [
        '/20261215/own.jpeg?imageMogr2/thumbnail/640x/format/webp', '/20261215/own.jpeg?imageMogr2/cut/616x288x68x300/format/webp',
        '/a.jpg?x-oss-process=image/resize,w_640/format,webp', '/a.jpg', '/bfs/new_dyn/a.jpg@640w.webp', '/20261215/own.jpeg']
    with pytest.raises(ValueError, match='qq_asset_invalid_url'):
        await assets._download(CUT)


def test_event_pictures_keep_the_source_limits():
    with pytest.raises(ValueError, match='qq_asset_size_limit'):
        assets.sanitize_event_image(b'a' * (assets.MAX_ARTWORK_DOWNLOAD_BYTES + 1))
    with pytest.raises(ValueError, match='qq_asset_pixels'):
        assets.sanitize_event_image(picture((4001, 3000), 'L'))
    with pytest.raises(ValueError, match='qq_asset_invalid_image'):
        assets.sanitize_event_image(b'<svg/>')
    assert Image.open(BytesIO(assets.sanitize_event_image(picture((300, 100))))).size == (300, 100)


# --- the site's kept pictures

def keep(art, name, size=(1600, 900)):
    art.directory.mkdir(parents=True, exist_ok=True)
    path = art.file(name)
    path.write_bytes(picture(size, kind='WEBP'))
    return path


def test_kept_pictures_are_read_by_listed_name_only(tmp_path):
    art = web_art.WebArt(tmp_path / 'web-art')
    assert art.read('scene-nte') is None and not art.directory.exists()
    path = keep(art, 'scene-nte')
    (art.directory / 'plain.webp').write_bytes(path.read_bytes())
    assert art.read('scene-nte') == path.read_bytes()
    for name in ('plain', '../web-art/scene-nte', path.stem, '', None, 5):
        assert art.kept(name) is None and art.read(name) is None
    path.write_bytes(b'not a picture at all')
    assert art.read('scene-nte') is None
    path.write_bytes(b'')
    assert art.read('scene-nte') is None
    path.write_bytes(b'RIFF0000WEBP' + bytes(web_art.MAX_FILE_BYTES))
    assert art.read('scene-nte') is None
    path.unlink()
    path.mkdir()
    assert art.read('scene-nte') is None


def test_kept_pictures_refuse_links(tmp_path):
    art = web_art.WebArt(tmp_path / 'web-art')
    outside = keep(web_art.WebArt(tmp_path / 'other'), 'scene-nte')
    art.directory.mkdir()
    try:
        art.file('scene-nte').symlink_to(outside)
        (tmp_path / 'linked').symlink_to(outside.parent, target_is_directory=True)
    except OSError:
        pytest.skip('This account may not create links')
    assert art.read('scene-nte') is None
    assert web_art.WebArt(tmp_path / 'linked').read('scene-nte') is None


async def test_the_page_gets_kept_pictures_from_disk_and_nothing_else(tmp_path, monkeypatch):
    renderer, routes = drawn_by(tmp_path, monkeypatch)
    renderer.art = web_art.WebArt(tmp_path / 'web-art')
    path = keep(renderer.art, 'scene-nte')
    async def ask(address, kind='image'):
        answer = {}
        async def fulfill(**options):
            answer.update(options)
        async def abort():
            answer['aborted'] = True
        await routes[-1](SimpleNamespace(request=SimpleNamespace(url=address, method='GET', resource_type=kind), fulfill=fulfill, abort=abort))
        return answer
    renderer._a_entry = a_rendering.SHEET_PAGE
    await renderer._a_ready()
    assert (await ask('https://render.invalid/art/scene-nte.webp'))['body'] == path.read_bytes()
    small = await ask('https://render.invalid/art/event/scene-nte.webp')
    assert small['content_type'] == 'image/jpeg' and Image.open(BytesIO(small['body'])).size == (640, 360)
    for address in ('/art/scene-endfield.webp', '/art/unknown.webp', '/art/..%2f..%2fsecret.webp', '/art/event/../scene-nte.webp', '/art/scene-nte.webp?x=1', '/render-a.html'):
        assert await ask('https://render.invalid' + address) == {'aborted': True}, address
    assert await ask('https://render.invalid/art/scene-nte.webp', 'script') == {'aborted': True}
    renderer._a_entry = a_rendering.FORMER_PAGE
    await renderer._a_ready()
    assert await ask('https://render.invalid/art/scene-nte.webp') == {'aborted': True}


# --- the two pages

def drawn_by(tmp_path, monkeypatch):
    """A renderer on a stand-in browser; the returned list receives the request handler of every context."""
    dist = tmp_path / 'dist'
    dist.mkdir(exist_ok=True)
    for name in ('render.html', *a_rendering.SHEET_ELEMENT):
        (dist / name).write_text('<!doctype html>', encoding='utf-8')
    renderer, routes = BrowserRenderer(template='a', dist_path=str(dist)), []
    renderer.opened, renderer.open_pages, renderer._a_asset_misses = [], set(), []

    class Page:
        closed = False
        async def goto(self, address, **options):
            renderer.opened.append(address.rsplit('/', 1)[1])
            renderer.open_pages.add(self)
        def is_closed(self):
            return self.closed

    class Context:
        async def route(self, pattern, handler):
            routes.append(handler)
        async def new_page(self):
            self.page = Page()
            return self.page
        async def new_cdp_session(self, page):
            return None
        async def close(self):
            self.page.closed = True
            renderer.open_pages.discard(self.page)

    async def new_context(**options):
        return Context()
    async def start():
        renderer._browser = SimpleNamespace(new_context=new_context, is_connected=lambda: True)
    monkeypatch.setattr(renderer, '_start', start)
    return renderer, routes


async def test_one_page_is_open_at_a_time_and_a_switch_loads_the_other(tmp_path, monkeypatch):
    renderer, _ = drawn_by(tmp_path, monkeypatch)
    assert await renderer.prewarm() is True
    assert renderer.opened == ['render-b.html']
    for entry in (a_rendering.SHEET_PAGE, a_rendering.FORMER_PAGE, a_rendering.FORMER_PAGE, a_rendering.SHEET_PAGE):
        renderer._a_entry = entry
        await renderer._a_ready()
        assert len(renderer.open_pages) == 1 and renderer._a_loaded == entry
    assert renderer.opened == ['render-b.html', 'render-a.html', 'render-b.html']


async def test_a_reply_that_runs_out_of_time_leaves_the_opening_to_the_next_one(tmp_path, monkeypatch):
    # Stopping Playwright half-way once left a driver process nobody could end. Every later image was then refused.
    renderer, _ = drawn_by(tmp_path, monkeypatch)
    start, released, starts = renderer._start, asyncio.Event(), []
    async def slow_start():
        starts.append(1)
        await released.wait()
        await start()
    monkeypatch.setattr(renderer, '_start', slow_start)
    for _ in range(2):
        with pytest.raises(TimeoutError):
            await renderer._render_a(SCOPE, row({}), calendar(), time.monotonic() + .05, 'key', 0)
        assert not renderer._opening.done() and renderer.enabled
    released.set()
    renderer._a_entry = a_rendering.SHEET_PAGE
    await renderer._a_ready()
    assert starts == [1] and renderer.opened == ['render-b.html'] and renderer._a_is_open(a_rendering.SHEET_PAGE)


async def test_a_failed_opening_is_tried_again_and_a_clean_up_ends_one_that_hangs(tmp_path, monkeypatch):
    renderer, _ = drawn_by(tmp_path, monkeypatch)
    start = renderer._start
    async def broken():
        raise RenderingUnavailable('qq_browser_runtime_unavailable')
    monkeypatch.setattr(renderer, '_start', broken)
    with pytest.raises(RenderingUnavailable):
        await renderer._a_ready()
    monkeypatch.setattr(renderer, '_start', start)
    await renderer._a_ready()
    assert renderer._a_is_open(a_rendering.FORMER_PAGE)
    monkeypatch.setattr(renderer, '_start', asyncio.Event().wait)
    renderer._a_entry, renderer.opening_seconds, renderer._browser = a_rendering.SHEET_PAGE, .05, None
    with pytest.raises(TimeoutError):
        await asyncio.wait_for(renderer._a_ready(), .05)
    await renderer._recycle()
    assert renderer._opening.cancelled() and renderer.enabled


async def test_the_page_opens_while_the_pictures_are_fetched_and_the_wait_is_shorter(monkeypatch):
    from game_assistant.qq import query_routes
    from game_assistant.qq.rendering import RenderedImage, RenderQueue
    events, budgets = [], []
    class Renderer:
        open = False
        def needs_opening(self, snapshot):
            return not self.open
        async def open_for(self, snapshot):
            events.append('opening')
            await asyncio.sleep(.02)
            self.open = True
            events.append('open')
        async def render_summary_async(self, *args, **options):
            events.append('render')
            return RenderedImage(b'png')
    class Cache(assets.PublicAssetCache):
        async def prefetch(self, refs, *, budget_seconds):
            budgets.append(budget_seconds)
            await asyncio.sleep(.01)
            events.append('pictures')
            return {}
    queue = RenderQueue(Renderer())
    public = SimpleNamespace(read=lambda game, capability: row([{'name': '活动', 'own_images': [OWN]}]) if capability == 'events' else row([]))
    service = query_routes.QqQueryService(None, None, public, render_queue=queue, asset_cache=Cache(), clock=lambda: NOW)
    try:
        for _ in range(2):
            assert 'image' in await service.query_reply(samples.IDENTITY, 'calendar', 'nte', image_requested=True, budget_seconds=10)
        # The former page keeps the order it had.
        queue.renderer.open = False
        await service.query_reply(samples.IDENTITY, 'events', 'nte', image_requested=True, budget_seconds=10)
    finally:
        await queue.aclose()
    assert events[:6] == ['opening', 'pictures', 'open', 'render', 'pictures', 'render'] and 'opening' not in events[6:]
    assert budgets[0] == query_routes.COLD_PREFETCH_SECONDS and budgets[1] > 4


async def test_opening_ahead_never_disturbs_a_queue_in_use():
    from game_assistant.qq.rendering import RenderQueue
    queue = RenderQueue(SimpleNamespace(needs_opening=lambda snapshot: True, open_for=None))
    queue.pending = 1
    assert queue.open_page({}) is False
    queue.pending = 0
    async with queue.lock:
        assert queue.open_page({}) is False


async def test_a_scene_is_reduced_once(tmp_path, monkeypatch):
    renderer, _ = drawn_by(tmp_path, monkeypatch)
    renderer.art, made = web_art.WebArt(tmp_path / 'web-art'), []
    keep(renderer.art, 'scene-nte')
    monkeypatch.setattr(a_rendering, 'event_art', lambda data: made.append(1) or b'small')
    monkeypatch.setattr(a_rendering, 'EVENT_ART_KEPT', 1)
    async def fulfill(**options):
        assert options['body'] == b'small'
    for _ in range(3):
        await renderer._fulfill_art(SimpleNamespace(fulfill=fulfill), True, 'scene-nte')
    assert made == [1] and len(renderer._event_art) == 1


def test_only_the_listed_kinds_use_the_new_page(monkeypatch):
    assert BrowserRenderer._entry(calendar()) == a_rendering.SHEET_PAGE
    assert BrowserRenderer._entry(shared.filtered_events_snapshot({'nte': row([])}, 'events', NOW)) == a_rendering.FORMER_PAGE
    monkeypatch.setattr(shared, 'SHEET_KINDS', frozenset())
    assert BrowserRenderer._entry(calendar()) == a_rendering.FORMER_PAGE
    assert list(shared.asset_requests(calendar({'image_urls': [OWN]}))) == [(OWN, 'artwork')]


def test_releases_must_carry_both_pages():
    text = (ROOT / 'scripts/cloud/package_release.py').read_text(encoding='utf-8')
    assert "RENDER_PAGES = ('render.html', 'render-a.html', 'render-b.html')" in text


def test_the_updater_does_not_carry_the_new_pages_files_over():
    # Its fonts are over 300 files. With them the files kept from the previous release pass the
    # updater's limit of 512, and every later update stops with retained_public_assets_limit.
    # Only the service opens this page, always from its own release, so nothing needs the old files.
    from game_assistant.system_update_worker import RENDER_ENTRYPOINTS
    assert 'render-b.html' not in RENDER_ENTRYPOINTS


@pytest.mark.parametrize('state,passes', [({'min_font': 26}, True), ({'min_font': 25.9}, False), ({'min_font': None}, False), ({}, False),
                                          ({'min_font': 26, 'overflow': ['x']}, False), ({'min_font': 26, 'layout_issues': 1}, False), ({'min_font': 26, 'bad_names': 1}, False)])
async def test_the_new_page_is_checked_like_the_former_one_and_for_small_text(tmp_path, monkeypatch, state, passes):
    renderer, _ = drawn_by(tmp_path, monkeypatch)
    asked = {}
    class Page:
        def is_closed(self):
            return False
        async def close(self):
            pass
        async def evaluate(self, script, value=None):
            if value:
                asked.update(value)
            return {'state': 'ready', 'width': 1080, 'height': 900, 'job_id': asked['job_id'], 'input_fingerprint': asked['input_fingerprint'], **state}
        def locator(self, selector):
            assert selector == '.qq-sheet'
            raise RuntimeError('all checks passed')
    async def ready():
        renderer._a_page = Page()
    renderer._a_ready = ready
    with pytest.raises(RuntimeError if passes else RenderingUnavailable, match='all checks passed' if passes else 'qq_browser_not_ready'):
        await renderer._render_a(SCOPE, row({}), calendar(), asyncio.get_running_loop().time() + 5, 'key', 0)
    assert asked['images'] == [] and asked['art'] == []


# --- encoding

def test_new_pictures_use_smaller_jpeg_and_former_ones_keep_their_encoder(monkeypatch):
    raw = picture((1080, 900), noise=True)
    assert len(raw) > long_image_encoding.LOSSLESS_BYTES
    data, how = long_image_encoding.encode_sheet(raw)
    with Image.open(BytesIO(data)) as image:
        assert image.format == 'JPEG' and image.size == (1080, 900) and image.layer[0][1:3] == (2, 2)
    assert how['quality'] == 82
    sizes = {}
    for quality in (82, 78, 74):
        output = BytesIO()
        Image.open(BytesIO(raw)).save(output, 'JPEG', quality=quality, optimize=True, progressive=True, subsampling=2)
        sizes[quality] = output.tell()
    for quality in (78, 74):
        assert long_image_encoding.encode_sheet(raw, sizes[quality])[1]['quality'] == quality
    with pytest.raises(ValueError):
        long_image_encoding.encode_sheet(raw, sizes[74] - 1)
    small = BytesIO()
    Image.new('RGB', (1080, 900), 'navy').save(small, 'PNG')
    assert long_image_encoding.encode_sheet(small.getvalue())[0] == small.getvalue()
    # The former path still starts with a palette, then JPEG 4:4:4.
    assert long_image_encoding.encode(raw, True)[1]['format'] == 'png' and long_image_encoding.encode(raw, False)[1]['method'].startswith('JPEG 4:4:4')


# --- real drawing

def browser():
    executable, font = os.environ.get('QQ_RENDER_TEST_EXECUTABLE'), os.environ.get('QQ_RENDER_TEST_FONT')
    if not executable or not font:
        pytest.skip('Set isolated Chromium/font paths for native acceptance')
    return {'browser': executable, 'font': font, 'dist': os.environ.get('QQ_RENDER_TEST_DIST', '')}


async def test_real_samples_of_every_kind_are_drawn(tmp_path):
    rows = {line['sample']: line for line in await samples.draw(tmp_path, **browser())}
    nothing = {game: {'payload': [{'name': 'x'}], 'fetched_at': None} for game in samples.GAMES}
    assert set(rows) == {*samples.variants(nothing, NOW), *samples.later_variants(nothing, samples.fake_news(), NOW), *samples.character_variants(NOW), *samples.draw_variants(NOW), *samples.report_variants(NOW)}
    for name, line in rows.items():
        assert line['result'] == 'image', json.dumps(line, ensure_ascii=False)
        assert line['width'] == 1080 and line['height'] <= 16000 and line['bytes'] <= 1024 * 1024 and line['min_font'] >= 26, name
        assert not line['missing'], (name, line['missing'])
        assert len(list(tmp_path.glob(f'{name}.*'))) == 1
    assert rows['没有数据']['height'] < 1100 < rows['日历']['height']
    # Nobody else's games are drawn, and 1 MiB leaves room for the longest overview.
    assert rows['只有异环']['height'] < rows['我的']['height'] == 4490 and rows['帮助']['height'] == 4069
    # As tall as the approved pictures wherever the invented data has as many lines.
    assert {name: rows[name]['height'] for name in ('异环', '公告', '没绑定', '授权过期提示', '没有这个角色', '刷新')} == {'异环': 2754, '公告': 2879, '没绑定': 1543, '授权过期提示': 1017, '没有这个角色': 936, '刷新': 1113}
    approved = {'长离': 4124, '伊冯': 2887, '鸣潮角色': 2868, '终末地干员': 2460, '没有绑定的攻略': 3267, '伊冯攻略没绑定': 2817}
    assert {name: rows[name]['height'] for name in approved} == approved
    # The drawn card is a little flatter than the official one: with that one the plan is 3075 high, as approved.
    approved = {'鸣潮抽卡': 2798, '异环抽卡': 3110, '终末地抽卡': 2749, '鸣潮抽卡规划': 3073, '终末地抽卡规划': 2598, '鸣潮试抽': 1963, '异环试抽': 1868}
    assert {name: rows[name]['height'] for name in approved} == approved
    approved = {'鸣潮探索': 5224, '鸣潮挑战': 3415, '鸣潮资源': 2449, '异环探索': 2295, '异环成就': 2072, '异环房产': 2565, '异环车辆': 3758, '异环配队': 3436,
                '终末地探索': 3381, '终末地挑战': 3065, '终末地帝江号': 3001, '终末地奖章': 3201}
    assert {name: rows[name]['height'] for name in approved} == approved
    # Sixty characters stay far below every limit.
    assert all(rows[f'{game}角色六十名']['height'] < 5000 and rows[f'{game}角色六十名']['bytes'] < 800 * 1024 for game in ('鸣潮', '异环', '终末地'))


async def test_real_page_reports_missing_pictures_and_loads_every_weight(tmp_path):
    options = browser()
    renderer = BrowserRenderer(template='a', executable_path=options['browser'], font_path=options['font'], dist_path=options['dist'], asset_cache=assets.PublicAssetCache())
    events = [{'name': '缺图活动', 'category': '限时活动', 'own_images': [OWN], 'end_at': (NOW + timedelta(days=3)).isoformat()},
              {'name': '名' * 200, 'category': '限时活动', 'end_at': (NOW + timedelta(days=3)).isoformat()}]
    try:
        try:
            image = await renderer.render_summary_async(SCOPE, row({'text': 'x', 'render_snapshot': calendar(*events)}), budget_seconds=10)
        except RenderingUnavailable:
            pytest.fail(json.dumps(renderer.last_state, ensure_ascii=False))
        assert Image.open(BytesIO(image)).width == 1080
        assert renderer.last_state['missing_assets'] == ['scene-nte', '缺图活动'] and not renderer.last_state['asset_miss_hashes']
        assert {'Noto Sans SC 400', 'Noto Sans SC 700', 'Noto Sans SC 900', 'Sheet Numbers 600'} <= set(renderer.last_state['fonts'])
        assert 'Sheet Fallback' not in ' '.join(renderer.last_state['fonts'])
        # An event list is still drawn on the former page, and the next calendar on the new one.
        for snapshot, page in ((shared.filtered_events_snapshot({'nte': row(events[:1])}, 'events', NOW), 'render-a.html'), (calendar(events[0]), 'render-b.html')):
            await renderer.render_summary_async(SCOPE, row({'text': 'x', 'render_snapshot': snapshot}), budget_seconds=10)
            assert renderer._a_loaded == page and len(renderer._browser.contexts) == 1 and renderer._a_page.url.endswith(page)
    finally:
        await renderer.aclose()


async def test_real_pictures_never_change_the_height(tmp_path):
    options, end = browser(), NOW + timedelta(days=3)
    def event(index, name, category, day):
        return {'name': name, 'category': category, 'own_images': [f'https://bbs-upload.tajiduo.com/{index}.png'], 'end_at': (end + timedelta(days=day)).isoformat()}
    # A row alone, a pair of tiles, three tiles over an odd number of cells, one of them with a name that wraps.
    rows = [event(0, '单独一行', '限时活动', 0), event(1, '大图甲', '角色卡池', 1), event(2, '大图乙', '限时活动', 1),
            *(event(3 + index, f'卡池 {index}', '角色卡池', 2) for index in range(3)),
            *(event(6 + index, f'小卡 {index}' + '很长的名字' * (index == 1) * 6, '限时活动', 2) for index in range(3)),
            {**event(9, '即将开始', '限时活动', 20), 'start_at': (NOW + timedelta(days=1)).isoformat()}]
    snapshot = calendar(*rows)
    urls = [item['own_images'][0] for item in rows]
    heights = {}
    for case, size, scenes in (('own', (640, 360), None), ('scenes', None, (1600, 900)), ('square scenes', None, (800, 800)), ('letters', None, None),
                               ('narrow', (40, 640), None), ('flat', (640, 40), None), ('mixed', 'mixed', None)):
        cache = assets.PublicAssetCache()
        for index, url in enumerate(urls):
            shape = ((640, 360), (40, 640), (640, 40), None)[index % 4] if size == 'mixed' else size
            if shape:
                cache._store(cache.register_url(url, event=True), assets.sanitize_event_image(picture(shape)))
        folder = tmp_path / case
        if scenes:
            for index in range(1, 11):
                keep(web_art.WebArt(folder), f'scene-nte-city-{index}', scenes)
            keep(web_art.WebArt(folder), 'scene-nte', scenes)
        renderer = BrowserRenderer(template='a', executable_path=options['browser'], font_path=options['font'], dist_path=options['dist'], asset_cache=cache, art_directory=folder)
        try:
            image = await renderer.render_summary_async(SCOPE, row({'text': 'x', 'render_snapshot': snapshot}), budget_seconds=10)
            heights[case] = Image.open(BytesIO(image)).height
        finally:
            await renderer.aclose()
    assert len(set(heights.values())) == 1, heights


async def test_real_reply_after_ones_that_ran_out_of_time_is_drawn(tmp_path):
    options = browser()
    renderer = BrowserRenderer(template='a', executable_path=options['browser'], font_path=options['font'], dist_path=options['dist'])
    value = row({'text': 'x', 'render_snapshot': calendar({'end_at': (NOW + timedelta(days=3)).isoformat()})})
    try:
        # Too short to start a browser on any machine: this used to switch images off.
        for _ in range(3):
            with pytest.raises(TimeoutError):
                await renderer.render_summary_async(SCOPE, value, budget_seconds=.05)
        await renderer._opening
        assert Image.open(BytesIO(await renderer.render_summary_async(SCOPE, value, budget_seconds=10))).width == 1080
        assert renderer.enabled and len(renderer._browser.contexts) == 1
    finally:
        await renderer.aclose()


def test_the_log_says_which_check_refused_a_picture_and_nothing_it_shows():
    from game_assistant.qq.a_rendering import layout_codes
    state = {'state': 'ready', 'min_font': 26, 'layout_details': [{'type': 'broken-number', 'text': '212.60%', 'class': 'num'}, {'type': 'broken-number', 'text': '98.53'}, {'type': 'PRIVATE 名字'}], 'bad_names': 1}
    assert layout_codes(state) == 'bad-names,broken-number'
    assert layout_codes({'state': 'failed'}) == 'page-failed' and layout_codes({'state': 'ready', 'min_font': 30, 'layout_details': []}) == ''


async def test_numbers_as_long_as_the_real_ones_stay_on_one_line(tmp_path, monkeypatch):
    """The game writes two decimals: 212.60% in the large row once broke in two, and a text went out instead."""
    options, person = browser(), samples.fake_characters(NOW)
    role = person['tajiduo']['roles']['entries'][0]
    role['properties'] = [samples.stat(*pair) for pair in (('暴击率', '54.80%'), ('暴击伤害', '212.60%'), ('攻击力', '19320.55'), ('生命值', '160600.55'), ('通用伤害增强', '110.25%'))]
    role['weapon']['properties'] = [samples.stat('基础攻击力', '570.25'), samples.stat('暴击伤害', '136.00%')]
    for piece in role['suit']['pie']:
        piece['properties'] = [samples.stat('攻击力百分比', '112.50%', 'atkup'), samples.stat('暴击伤害', '120.00%', 'critdamagebase')]
    role['suit']['pie'] *= 4
    monkeypatch.setattr(samples, 'character_variants', lambda now: {'长数字': ('异环 真红', person)})
    (line,) = await samples.draw(tmp_path, only=['长数字'], **options)
    assert line['result'] == 'image' and line['min_font'] >= 26, line
